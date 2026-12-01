"""两段式生成管线（Spec → Build）。

设计要点：
- 生成与 HTTP 请求解耦，作为后台协程运行；前端用 SSE 订阅，刷新/断线不丢进度。
- SSE 流里不持有数据库 session，每个 DB 操作用独立短会话。
- 每个阶段都推送 step 事件，前端据此渲染步骤卡。
"""

import asyncio
import time
from typing import Any

from sqlalchemy import func, select

from app.config import settings
from app.db import SessionLocal
from app.llm.client import LLMError, llm
from app.models import Generation, GenerationStep, Message, Project, Version, utcnow
from app.services.analytics import track
from app.services.events import bus
from app.services.versions import create_version, summarize

STEP_NAMES = {
    "understand": "理解需求",
    "spec": "生成规格",
    "code": "编写代码",
    "preview": "产出预览",
}


class Limiter:
    """全局并发生成上限，超出的任务排队并向前端回报排位。"""

    def __init__(self, limit: int) -> None:
        self.sem = asyncio.Semaphore(max(1, limit))
        self.waiting = 0

    async def acquire(self, generation_id: str) -> None:
        if not self.sem.locked():
            await self.sem.acquire()
            return
        self.waiting += 1
        try:
            await bus.publish(generation_id, {"type": "queue", "position": self.waiting})
            await asyncio.wait_for(self.sem.acquire(), timeout=120)
        finally:
            self.waiting -= 1

    def release(self) -> None:
        self.sem.release()


limiter = Limiter(settings.max_concurrent_generations)


# ---------------------------------------------------------------- db helpers
async def _patch_message(message_id: str | None, patch) -> None:
    if not message_id:
        return
    async with SessionLocal() as session:
        message = await session.get(Message, message_id)
        if message is None:
            return
        meta = dict(message.meta or {})
        patch(meta)
        message.meta = meta
        await session.commit()


async def _set_step(
    generation_id: str,
    message_id: str | None,
    key: str,
    status: str,
    detail: dict | None = None,
    duration_ms: int | None = None,
) -> None:
    name = STEP_NAMES.get(key, key)
    payload: dict[str, Any] = {"type": "step", "key": key, "name": name, "status": status}
    if detail:
        payload["detail"] = detail
    await bus.publish(generation_id, payload)

    async with SessionLocal() as session:
        existing = await session.scalar(
            select(GenerationStep)
            .where(GenerationStep.generation_id == generation_id, GenerationStep.key == key)
            .order_by(GenerationStep.started_at.desc())
            .limit(1)
        )
        if existing is None:
            session.add(
                GenerationStep(
                    generation_id=generation_id,
                    key=key,
                    name=name,
                    status=status,
                    detail=detail or {},
                    ended_at=utcnow() if status in ("done", "failed") else None,
                )
            )
        else:
            existing.status = status
            if detail:
                existing.detail = {**(existing.detail or {}), **detail}
            if status in ("done", "failed") and existing.ended_at is None:
                existing.ended_at = utcnow()
        await session.commit()

    def patch(meta: dict) -> None:
        steps = list(meta.get("steps") or [])
        entry = {"key": key, "name": name, "status": status, "detail": detail or {}}
        if duration_ms is not None:
            entry["duration_ms"] = duration_ms
        for index, item in enumerate(steps):
            if item.get("key") == key:
                steps[index] = {**item, **entry}
                break
        else:
            steps.append(entry)
        meta["steps"] = steps

    await _patch_message(message_id, patch)


async def _finish_generation(generation_id: str, status: str, code: str | None, message: str | None) -> None:
    async with SessionLocal() as session:
        generation = await session.get(Generation, generation_id)
        if generation is None:
            return
        generation.status = status
        generation.error_code = code
        generation.error_message = message
        generation.ended_at = utcnow()
        await session.commit()


# ------------------------------------------------------------------ pipeline
def _validate(html: str) -> str | None:
    if not html.strip():
        return "EMPTY"
    lowered = html.lower()
    if "<html" not in lowered or "</html>" not in lowered:
        return "NO_HTML"
    if len(html.encode("utf-8")) > settings.max_html_bytes:
        return "TOO_LARGE"
    return None


INTERACTIVE_TAGS = ("<button", "<a ", "<input", "<form", "<select", "<textarea")


def _self_check(html: str) -> list[str]:
    """产物自检：找出「看起来能跑但缺关键件」的问题，用于自动回修一轮。"""
    lowered = html.lower()
    issues: list[str] = []
    if "<title" not in lowered:
        issues.append("缺少 <title>")
    if not any(tag in lowered for tag in INTERACTIVE_TAGS):
        issues.append("没有任何可交互元素")
    if "--primary" not in html:
        issues.append("缺少主色变量 --primary")
    return issues


def _clean_output(raw: str) -> str:
    text = (raw or "").strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines)
    start = text.lower().find("<!doctype")
    if start == -1:
        start = text.lower().find("<html")
    end = text.lower().rfind("</html>")
    if start != -1 and end != -1:
        text = text[start : end + 7]
    return text.strip()


async def run_generation(generation_id: str) -> None:
    bus.cancel_event(generation_id)
    started = time.perf_counter()

    async with SessionLocal() as session:
        generation = await session.get(Generation, generation_id)
        if generation is None:
            return
        project = await session.get(Project, generation.project_id)
        message = await session.get(Message, generation.message_id)
        base = await session.get(Version, generation.base_version_id) if generation.base_version_id else None
        if project is None or message is None:
            return
        # message 是本次生成挂载的「智能体消息」，content 为空；
        # 用户指令存在 generation.prompt（创建时写入），这才是本轮需求。
        prompt = generation.prompt or message.content or project.prompt
        project_id = project.id
        project_title = project.title
        message_id = message.id
        base_html = base.code_html if base else None
        base_spec = (base.spec if base and base.spec else None)
        base_seq = base.seq if base else 0
        base_id = base.id if base else None

    try:
        track(
            "generation_started",
            generation_id=generation_id,
            project_id=project_id,
            mode="edit" if base_html else "initial",
            model=llm.model if not llm.use_mock else "mock-llm",
            prompt_chars=len(prompt),
        )
        try:
            await limiter.acquire(generation_id)
        except asyncio.TimeoutError:
            await _fail(generation_id, message_id, "GEN_QUEUE_FULL", "排队超时，请稍后重试", started)
            return

        try:
            # ---------- 1. 理解需求 ----------
            t0 = time.perf_counter()
            await _set_step(generation_id, message_id, "understand", "running")
            kind_hint = "增量修改" if base_html else "首版创建"
            await asyncio.sleep(0)
            await _set_step(
                generation_id,
                message_id,
                "understand",
                "done",
                {
                    "mode": kind_hint,
                    "base_version": f"V{base_seq}" if base_seq else "无",
                    "prompt_chars": len(prompt),
                },
                int((time.perf_counter() - t0) * 1000),
            )
            if bus.is_canceled(generation_id):
                raise asyncio.CancelledError

            # ---------- 2. 生成规格 ----------
            t0 = time.perf_counter()
            await _set_step(generation_id, message_id, "spec", "running")
            spec = await llm.generate_spec(
                prompt,
                project_title,
                base_spec=base_spec,
                base_size=len(base_html or ""),
                base_seq=base_seq,
            )
            await _set_step(
                generation_id,
                message_id,
                "spec",
                "done",
                {
                    "title": spec.get("title", ""),
                    "sections": [s.get("name", "") for s in spec.get("sections", [])],
                },
                int((time.perf_counter() - t0) * 1000),
            )
            if bus.is_canceled(generation_id):
                raise asyncio.CancelledError

            # ---------- 3. 编写代码 ----------
            t0 = time.perf_counter()
            await _set_step(generation_id, message_id, "code", "running")

            async def collect(repair_reason: str = "") -> str:
                """流式收集代码并按「400 字符或 120ms」合并推送 delta，避免数千个 SSE 帧。"""
                text = ""
                bucket = ""
                last_flush = time.perf_counter()
                async for chunk in llm.stream_html(
                    prompt, spec, base_html, base_seq=base_seq, repair_reason=repair_reason
                ):
                    if bus.is_canceled(generation_id):
                        raise asyncio.CancelledError
                    text += chunk
                    bucket += chunk
                    if len(bucket) >= 400 or (time.perf_counter() - last_flush) >= 0.12:
                        await bus.publish(generation_id, {"type": "delta", "target": "code", "text": bucket})
                        bucket = ""
                        last_flush = time.perf_counter()
                if bucket:
                    await bus.publish(generation_id, {"type": "delta", "target": "code", "text": bucket})
                return text

            html = _clean_output(await collect())
            reason = _validate(html)
            issues = _self_check(html) if not reason else []

            # 产物不可用、或自检发现明显缺件时，自动回修一轮
            if reason or issues:
                repair_reason = reason or "；".join(issues)
                await bus.publish(
                    generation_id,
                    {
                        "type": "notice",
                        "level": "warn",
                        "message": f"自检未通过（{repair_reason}），自动回修一次",
                    },
                )
                html = _clean_output(await collect(repair_reason=repair_reason))
                reason = _validate(html)
                if reason:
                    code = "VERSION_TOO_LARGE" if reason == "TOO_LARGE" else "OUTPUT_INVALID"
                    raise LLMError(code, f"生成结果不可用：{reason}")
                issues = _self_check(html)

            await _set_step(
                generation_id,
                message_id,
                "code",
                "done",
                {"chars": len(html), "self_check": issues or ["passed"]},
                int((time.perf_counter() - t0) * 1000),
            )

            # ---------- 4. 产出预览（落库成版本） ----------
            t0 = time.perf_counter()
            await _set_step(generation_id, message_id, "preview", "running")

            async with SessionLocal() as session:
                version_count = await session.scalar(
                    select(func.count()).select_from(Version).where(Version.project_id == project_id)
                )
                if int(version_count or 0) >= settings.max_versions_per_project:
                    raise LLMError("VERSION_LIMIT", "版本数已达上限")
                label_body = summarize(prompt if base_html else spec.get("title", project_title), 14)
                version = await create_version(
                    session,
                    project_id,
                    code_html=html,
                    label_body=label_body,
                    source="edit" if base_html else "initial",
                    spec=spec,
                    message_id=message_id,
                )
                # 首版把项目标题从「截断的需求原文」换成模型给出的真实标题
                final_title = project_title
                if not base_html:
                    spec_title = str(spec.get("title") or "").strip()
                    if spec_title:
                        project_row = await session.get(Project, project_id)
                        if project_row is not None:
                            project_row.title = spec_title[:24]
                            final_title = project_row.title
                await session.commit()
                version_id, version_seq, version_label = version.id, version.seq, version.label

            track(
                "version_created",
                project_id=project_id,
                version_id=version_id,
                version_seq=version_seq,
                source="edit" if base_html else "initial",
                bytes=len(html.encode("utf-8")),
            )

            await _set_step(
                generation_id,
                message_id,
                "preview",
                "done",
                {"version": f"V{version_seq}", "bytes": len(html.encode("utf-8"))},
                int((time.perf_counter() - t0) * 1000),
            )

            duration_ms = int((time.perf_counter() - started) * 1000)
            await _patch_message(
                message_id,
                lambda meta: meta.update(
                    {
                        "version_id": version_id,
                        "version_seq": version_seq,
                        "duration_ms": duration_ms,
                        "model": llm.model if not llm.use_mock else "mock-llm",
                        "error": None,
                    }
                ),
            )
            async with SessionLocal() as session:
                msg = await session.get(Message, message_id)
                if msg is not None:
                    msg.status = "done"
                    msg.content = f"已生成 V{version_seq}（{len(html)} 字符），右侧可以直接试用。"
                    await session.commit()

            await _finish_generation(generation_id, "done", None, None)
            await bus.publish(
                generation_id,
                {
                    "type": "version",
                    "id": version_id,
                    "version_seq": version_seq,
                    "label": version_label,
                    "source": "edit" if base_html else "initial",
                    "base_version_id": base_id,
                },
            )
            await bus.publish(
                generation_id,
                {
                    "type": "done",
                    "generation_id": generation_id,
                    "duration_ms": duration_ms,
                    "project_title": final_title,
                },
            )
        except asyncio.CancelledError:
            await _cancel(generation_id, message_id, started)
        except LLMError as exc:
            await _fail(generation_id, message_id, exc.code, exc.message, started)
        finally:
            limiter.release()
    finally:
        bus.mark_finished(generation_id)


def _error_meta(code: str, message: str, started: float, status: str) -> dict:
    return {
        "error": {
            "code": code,
            "message": message,
            "model": llm.model if not llm.use_mock else "mock-llm",
            "duration_ms": int((time.perf_counter() - started) * 1000),
        },
        "status": status,
    }


async def _fail(generation_id: str, message_id: str, code: str, message: str, started: float) -> None:
    duration_ms = int((time.perf_counter() - started) * 1000)
    track("generation_failed", generation_id=generation_id, code=code, duration_ms=duration_ms)
    await bus.publish(generation_id, {"type": "error", "code": code, "message": message})
    await _patch_message(message_id, lambda meta: meta.update(_error_meta(code, message, started, "failed")))
    async with SessionLocal() as session:
        msg = await session.get(Message, message_id)
        if msg is not None:
            msg.status = "failed"
            await session.commit()
    await _finish_generation(generation_id, "failed", code, message)
    await bus.publish(generation_id, {"type": "done", "generation_id": generation_id, "duration_ms": duration_ms})


async def _cancel(generation_id: str, message_id: str, started: float) -> None:
    duration_ms = int((time.perf_counter() - started) * 1000)
    await bus.publish(generation_id, {"type": "error", "code": "CANCELED", "message": "已停止生成"})
    await _patch_message(message_id, lambda meta: meta.update(_error_meta("CANCELED", "已停止生成", started, "canceled")))
    async with SessionLocal() as session:
        msg = await session.get(Message, message_id)
        if msg is not None:
            msg.status = "canceled"
            await session.commit()
    await _finish_generation(generation_id, "canceled", "CANCELED", "用户主动停止")
    await bus.publish(generation_id, {"type": "done", "generation_id": generation_id, "duration_ms": duration_ms})


def spawn(generation_id: str) -> None:
    task = asyncio.create_task(run_generation(generation_id))
    bus.track(task)
