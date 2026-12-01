"""LLM 适配层：OpenAI 兼容协议（DeepSeek 默认），带超时、限流与解析兜底。"""

import json
import re
from collections.abc import AsyncIterator

import httpx

from app.config import settings
from app.llm import mock
from app.services import prompts


class LLMError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class LLMClient:
    def __init__(self) -> None:
        self.use_mock = settings.use_mock_llm
        self.model = settings.llm_model

    # ------------------------------------------------------------------ spec
    async def generate_spec(
        self,
        prompt: str,
        title: str,
        base_spec: dict | None = None,
        base_size: int = 0,
        base_seq: int = 0,
    ) -> dict:
        if self.use_mock:
            return mock.mock_spec(prompt, base_spec, title)

        base_context = ""
        if base_spec:
            base_context = prompts.SPEC_EDIT_CONTEXT.format(
                seq=base_seq, spec=json.dumps(base_spec, ensure_ascii=False, indent=2), size=base_size
            )
        messages = [
            {"role": "system", "content": prompts.SPEC_SYSTEM},
            {"role": "user", "content": prompts.SPEC_USER.format(title=title, prompt=prompt, base_context=base_context)},
        ]
        text = await self._chat(messages, temperature=0.3, max_tokens=3000, json_mode=True)
        parsed = self._parse_json(text)
        if parsed is None:
            parsed = mock.mock_spec(prompt, base_spec, title)
        parsed.setdefault("title", mock._short_title(prompt))
        parsed.setdefault("kind", mock.detect_kind(prompt, None))
        parsed.setdefault("sections", [])
        parsed.setdefault("interactions", [])
        parsed.setdefault("acceptance", [])
        return parsed

    # ------------------------------------------------------------------ build
    async def stream_html(
        self,
        prompt: str,
        spec: dict,
        base_html: str | None,
        base_seq: int = 0,
        repair_reason: str = "",
    ) -> AsyncIterator[str]:
        if self.use_mock:
            async for chunk in mock.stream_html(prompt, base_html, spec):
                yield chunk
            return

        base_block = ""
        if base_html:
            base_block = prompts.BUILD_EDIT_BLOCK.format(seq=base_seq, code=base_html)
        user_content = prompts.BUILD_USER.format(
            spec=json.dumps(spec, ensure_ascii=False, indent=2), prompt=prompt, base_block=base_block
        )
        if repair_reason:
            user_content += "\n\n" + prompts.BUILD_REPAIR_USER.format(reason=repair_reason)
        messages = [
            {"role": "system", "content": prompts.BUILD_SYSTEM},
            {"role": "user", "content": user_content},
        ]
        async for chunk in self._chat_stream(messages, temperature=0.5, max_tokens=settings.llm_max_tokens):
            yield chunk

    # ------------------------------------------------------------- transport
    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {settings.llm_api_key}",
            "Content-Type": "application/json",
        }

    def _endpoint(self) -> str:
        return settings.llm_base_url.rstrip("/") + "/chat/completions"

    async def _chat(
        self, messages: list[dict], *, temperature: float, max_tokens: int, json_mode: bool = False
    ) -> str:
        payload: dict = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        try:
            async with httpx.AsyncClient(timeout=settings.llm_timeout_seconds) as client:
                response = await client.post(self._endpoint(), headers=self._headers(), json=payload)
        except httpx.TimeoutException as exc:
            raise LLMError("MODEL_TIMEOUT", "模型响应超时") from exc
        except httpx.HTTPError as exc:
            raise LLMError("MODEL_UNAVAILABLE", f"模型服务不可达：{exc}") from exc

        if response.status_code == 429:
            raise LLMError("MODEL_RATE_LIMIT", "模型服务繁忙（429）")
        if response.status_code >= 400:
            raise LLMError("MODEL_UNAVAILABLE", f"模型返回 {response.status_code}：{response.text[:300]}")

        data = response.json()
        choices = data.get("choices") or []
        if not choices:
            raise LLMError("OUTPUT_INVALID", "模型没有返回内容")
        choice = choices[0]
        content = choice.get("message", {}).get("content", "") or ""
        if choice.get("finish_reason") == "length" and not content.strip():
            raise LLMError("OUTPUT_TRUNCATED", "模型输出被截断（达到 token 上限）")
        return content

    async def _chat_stream(
        self, messages: list[dict], *, temperature: float, max_tokens: int
    ) -> AsyncIterator[str]:
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": True,
        }
        finish_reason: str | None = None
        tail = ""
        try:
            async with httpx.AsyncClient(timeout=settings.llm_timeout_seconds) as client:
                async with client.stream(
                    "POST", self._endpoint(), headers=self._headers(), json=payload
                ) as response:
                    if response.status_code == 429:
                        raise LLMError("MODEL_RATE_LIMIT", "模型服务繁忙（429）")
                    if response.status_code >= 400:
                        body = await response.aread()
                        raise LLMError(
                            "MODEL_UNAVAILABLE", f"模型返回 {response.status_code}：{body[:300]!r}"
                        )
                    async for line in response.aiter_lines():
                        if not line or not line.startswith("data:"):
                            continue
                        chunk = line[5:].strip()
                        if not chunk or chunk == "[DONE]":
                            continue
                        try:
                            event = json.loads(chunk)
                        except json.JSONDecodeError:
                            continue
                        choices = event.get("choices") or []
                        if not choices:
                            continue
                        choice = choices[0]
                        if choice.get("finish_reason"):
                            finish_reason = choice["finish_reason"]
                        delta = choice.get("delta") or {}
                        # 推理型模型会先推 reasoning_content，这里只消费正文
                        text = delta.get("content")
                        if text:
                            tail = (tail + text)[-4096:]
                            yield text
        except httpx.TimeoutException as exc:
            raise LLMError("MODEL_TIMEOUT", "模型响应超时") from exc
        except httpx.HTTPError as exc:
            raise LLMError("MODEL_UNAVAILABLE", f"模型服务不可达：{exc}") from exc

        if finish_reason == "length" and "</html>" not in tail.lower():
            raise LLMError("OUTPUT_TRUNCATED", "模型输出被截断（达到 token 上限）")

    @staticmethod
    def _parse_json(text: str) -> dict | None:
        text = (text or "").strip()
        if text.startswith("```"):
            text = re.sub(r"^```[a-zA-Z]*\s*", "", text)
            text = re.sub(r"\s*```$", "", text)
        try:
            value = json.loads(text)
            return value if isinstance(value, dict) else None
        except json.JSONDecodeError:
            match = re.search(r"\{[\s\S]*\}", text)
            if not match:
                return None
            try:
                value = json.loads(match.group(0))
                return value if isinstance(value, dict) else None
            except json.JSONDecodeError:
                return None


llm = LLMClient()
