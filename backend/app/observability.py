"""可观测性底座：request_id 贯穿 + 单行 JSON 日志。

- 每个 HTTP 请求分配 `request_id`（优先复用上游传入的 `X-Request-ID`），
  写入 `contextvars` 并在响应头回传；生成任务由 `asyncio.create_task` 启动，
  会自动继承发起请求的 context，所以一次生成的日志能串起来。
- 中间件是**纯 ASGI** 实现：只读 scope、只贴响应头，不包裹 body，
  避免像 BaseHTTPMiddleware 那样干扰 SSE 的流式输出。
- 日志一律单行 JSON 打到 stdout，`docker logs` 直接可 grep / 可被采集。
"""

import json
import logging
import sys
import time
import uuid
from contextvars import ContextVar
from typing import Any

from starlette.datastructures import MutableHeaders

request_id_var: ContextVar[str] = ContextVar("request_id", default="-")

access_logger = logging.getLogger("atomlite.access")
analytics_logger = logging.getLogger("atomlite.analytics")

_configured = False


def setup_logging() -> None:
    global _configured
    if _configured:
        return
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter("%(message)s"))
    for logger in (access_logger, analytics_logger):
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        # 不向上冒泡，避免被 uvicorn 的 root handler 再打一遍
        logger.propagate = False
    _configured = True


def current_request_id() -> str:
    return request_id_var.get()


def log_json(logger: logging.Logger, payload: dict[str, Any]) -> None:
    logger.info(json.dumps(payload, ensure_ascii=False, default=str))


class RequestContextMiddleware:
    def __init__(self, app) -> None:
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        incoming = dict(scope.get("headers") or []).get(b"x-request-id")
        request_id = incoming.decode("latin-1") if incoming else uuid.uuid4().hex[:12]
        token = request_id_var.set(request_id)
        started = time.perf_counter()
        status = {"code": 500}

        async def send_with_header(message):
            if message["type"] == "http.response.start":
                status["code"] = message["status"]
                MutableHeaders(scope=message).append("X-Request-ID", request_id)
            await send(message)

        try:
            await self.app(scope, receive, send_with_header)
        finally:
            log_json(
                access_logger,
                {
                    "type": "access",
                    "request_id": request_id,
                    "method": scope.get("method"),
                    # 只记 path，不记 query：anon_key 会出现在查询串里
                    "path": scope.get("path"),
                    "status": status["code"],
                    "duration_ms": round((time.perf_counter() - started) * 1000, 1),
                },
            )
            request_id_var.reset(token)
