import asyncio
import json
from typing import AsyncIterator

from fastapi import APIRouter, Header, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import select

from app.db import SessionLocal
from app.models import Generation, Project
from app.services.events import bus

router = APIRouter(prefix="/api", tags=["generations"])

SSE_HEADERS = {
    "Cache-Control": "no-cache, no-transform",
    "Connection": "keep-alive",
    "X-Accel-Buffering": "no",
}


def _frame(event: dict) -> str:
    return f"id: {event.get('seq', 0)}\ndata: {json.dumps(event, ensure_ascii=False)}\n\n"


@router.get("/generations/{generation_id}/stream")
async def stream_generation(
    generation_id: str,
    anon_key: str = Query(default=""),
    last_seq: int = Query(default=0, alias="last_seq"),
    last_event_id: str | None = Header(default=None, alias="Last-Event-ID"),
    x_anon_key: str | None = Header(default=None, alias="X-Anon-Key"),
):
    key = (x_anon_key or anon_key or "").strip()
    if not key:
        raise HTTPException(status_code=401, detail="缺少匿名身份标识")

    async with SessionLocal() as session:
        generation = await session.get(Generation, generation_id)
        if generation is None:
            raise HTTPException(status_code=404, detail="生成任务不存在")
        project = await session.get(Project, generation.project_id)
        if project is None:
            raise HTTPException(status_code=404, detail="项目不存在")
        if not project.is_example and project.anon_key != key:
            raise HTTPException(status_code=403, detail="无权订阅该任务")
        status = generation.status

    try:
        cursor = max(last_seq, int(last_event_id) if last_event_id else 0)
    except ValueError:
        cursor = last_seq

    async def event_source() -> AsyncIterator[str]:
        queue = await bus.subscribe(generation_id)
        sent = cursor
        try:
            for event in bus.replay(generation_id, cursor):
                sent = max(sent, event.get("seq", 0))
                yield _frame(event)
                if event["type"] == "done":
                    return

            if status in ("done", "failed", "canceled"):
                if not bus.has_buffer(generation_id):
                    yield _frame(
                        {
                            "seq": sent + 1,
                            "type": "error",
                            "code": "SERVICE_RESTART",
                            "message": "服务刚重启，任务已中断，请重试",
                        }
                    )
                yield _frame({"seq": sent + 2, "type": "done", "generation_id": generation_id})
                return

            while True:
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=15)
                except asyncio.TimeoutError:
                    yield ": keep-alive\n\n"
                    continue
                if event.get("seq", 0) <= sent:
                    continue
                sent = max(sent, event.get("seq", 0))
                yield _frame(event)
                if event["type"] == "done":
                    return
        finally:
            await bus.unsubscribe(generation_id, queue)

    return StreamingResponse(event_source(), media_type="text/event-stream", headers=SSE_HEADERS)


@router.post("/generations/{generation_id}/cancel")
async def cancel_generation(generation_id: str, anon_key: str = Query(default=""), x_anon_key: str | None = Header(default=None, alias="X-Anon-Key")):
    key = (x_anon_key or anon_key or "").strip()
    if not key:
        raise HTTPException(status_code=401, detail="缺少匿名身份标识")

    async with SessionLocal() as session:
        generation = await session.get(Generation, generation_id)
        if generation is None:
            raise HTTPException(status_code=404, detail="生成任务不存在")
        project = await session.get(Project, generation.project_id)
        if project is None:
            raise HTTPException(status_code=404, detail="项目不存在")
        if not project.is_example and project.anon_key != key:
            raise HTTPException(status_code=403, detail="无权操作该任务")
        if generation.status not in ("running", "canceling"):
            return {"status": generation.status, "canceled": False}
        generation.status = "canceling"
        await session.commit()

    accepted = bus.request_cancel(generation_id)
    return {"status": "canceling", "canceled": accepted}


@router.get("/projects/{project_id}/generations")
async def list_generations(project_id: str, anon_key: str = Query(default=""), x_anon_key: str | None = Header(default=None, alias="X-Anon-Key")):
    key = (x_anon_key or anon_key or "").strip()
    async with SessionLocal() as session:
        project = await session.get(Project, project_id)
        if project is None:
            raise HTTPException(status_code=404, detail="项目不存在")
        if not project.is_example and project.anon_key != key:
            raise HTTPException(status_code=403, detail="无权访问该项目")
        rows = (
            await session.scalars(
                select(Generation)
                .where(Generation.project_id == project_id)
                .order_by(Generation.started_at.desc())
                .limit(20)
            )
        ).all()
    return {
        "items": [
            {
                "id": row.id,
                "message_id": row.message_id,
                "status": row.status,
                "error_code": row.error_code,
                "model": row.model,
                "started_at": row.started_at.isoformat() if row.started_at else None,
                "ended_at": row.ended_at.isoformat() if row.ended_at else None,
            }
            for row in rows
        ]
    }
