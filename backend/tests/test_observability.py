"""可观测性：request_id 贯穿请求与后台任务、埋点为单行 JSON。"""

import asyncio
import json
import logging
import unittest

from app.observability import RequestContextMiddleware, current_request_id, request_id_var
from app.services.analytics import track


def _fake_app(status: int = 200):
    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": status, "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})

    return app


def _run(middleware, scope):
    sent = []

    async def receive():
        return {"type": "http.request"}

    async def send(message):
        sent.append(message)

    asyncio.run(middleware(scope, receive, send))
    return sent


def _header(message, name: bytes) -> bytes | None:
    for key, value in message["headers"]:
        if key.lower() == name:
            return value
    return None


class RequestContextMiddlewareTest(unittest.TestCase):
    def scope(self, headers=None):
        return {"type": "http", "method": "GET", "path": "/api/health", "headers": headers or []}

    def test_generates_request_id_and_echoes_header(self):
        sent = _run(RequestContextMiddleware(_fake_app()), self.scope())
        request_id = _header(sent[0], b"x-request-id")
        self.assertIsNotNone(request_id)
        self.assertEqual(len(request_id.decode()), 12)

    def test_reuses_incoming_request_id(self):
        scope = self.scope([(b"x-request-id", b"trace-abc")])
        sent = _run(RequestContextMiddleware(_fake_app()), scope)
        self.assertEqual(_header(sent[0], b"x-request-id"), b"trace-abc")

    def test_context_is_reset_after_request(self):
        _run(RequestContextMiddleware(_fake_app()), self.scope())
        self.assertEqual(current_request_id(), "-")

    def test_background_task_inherits_request_id(self):
        # 生成任务由 create_task 起，应继承发起请求的 request_id
        async def scenario():
            async def child():
                return current_request_id()

            token = request_id_var.set("trace-gen")
            try:
                return await asyncio.create_task(child())
            finally:
                request_id_var.reset(token)

        self.assertEqual(asyncio.run(scenario()), "trace-gen")

    def test_lifespan_scope_passes_through(self):
        sent = []

        async def receive():
            return {"type": "lifespan.startup"}

        async def send(message):
            sent.append(message)

        asyncio.run(RequestContextMiddleware(_fake_app())({"type": "lifespan"}, receive, send))
        self.assertEqual(sent[0]["status"], 200)


class AnalyticsTest(unittest.TestCase):
    def setUp(self):
        self.capture = []

        class _Handler(logging.Handler):
            def emit(inner, record):  # noqa: N805 - logging 约定
                self.capture.append(record.getMessage())

        self.handler = _Handler()
        self.logger = logging.getLogger("atomlite.analytics")
        # 测试里不跑 setup_logging，默认级别会过滤掉 INFO，这里显式打开
        self.level = self.logger.level
        self.logger.setLevel(logging.INFO)
        self.logger.addHandler(self.handler)

    def tearDown(self):
        self.logger.removeHandler(self.handler)
        self.logger.setLevel(self.level)

    def test_track_emits_single_line_json(self):
        track("version_created", project_id="p1", version_seq=2)
        self.assertEqual(len(self.capture), 1)
        line = self.capture[0]
        self.assertNotIn("\n", line)
        payload = json.loads(line)
        self.assertEqual(payload["type"], "event")
        self.assertEqual(payload["event"], "version_created")
        self.assertEqual(payload["version_seq"], 2)
        self.assertIn("ts", payload)

    def test_track_drops_none_fields(self):
        track("generation_failed", code="MODEL_TIMEOUT", error_message=None)
        payload = json.loads(self.capture[0])
        self.assertNotIn("error_message", payload)

    def test_track_carries_request_id(self):
        token = request_id_var.set("trace-123")
        try:
            track("export_clicked", version_seq=1)
        finally:
            request_id_var.reset(token)
        self.assertEqual(json.loads(self.capture[0])["request_id"], "trace-123")


if __name__ == "__main__":
    unittest.main()
