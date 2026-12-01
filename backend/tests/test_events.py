"""事件总线：自增 seq、增量补发、业务字段不覆盖 seq、取消标记。"""

import asyncio
import unittest

from app.services.events import EventBus


class EventBusTest(unittest.TestCase):
    def setUp(self):
        self.bus = EventBus()
        self.gid = "gen-1"

    def publish(self, event):
        return asyncio.run(self.bus.publish(self.gid, event))

    def test_sequence_increments(self):
        self.assertEqual(self.publish({"type": "step"})["seq"], 1)
        self.assertEqual(self.publish({"type": "delta"})["seq"], 2)
        self.assertEqual(self.publish({"type": "done"})["seq"], 3)

    def test_business_seq_does_not_override_bus_seq(self):
        # 回归测试：version 事件里的版本号曾经覆盖过 SSE 的自增序号
        payload = self.publish({"type": "version", "seq": 99, "version_seq": 99})
        self.assertEqual(payload["seq"], 1)
        self.assertEqual(payload["version_seq"], 99)

    def test_replay_is_incremental(self):
        for _ in range(4):
            self.publish({"type": "delta", "text": "x"})
        self.assertEqual(len(self.bus.replay(self.gid, 0)), 4)
        self.assertEqual([event["seq"] for event in self.bus.replay(self.gid, 2)], [3, 4])
        self.assertTrue(self.bus.has_buffer(self.gid))

    def test_replay_unknown_generation_is_empty(self):
        self.assertEqual(self.bus.replay("nope", 0), [])
        self.assertFalse(self.bus.has_buffer("nope"))

    def test_cancel_flag(self):
        self.bus.cancel_event(self.gid)
        self.assertFalse(self.bus.is_canceled(self.gid))
        self.assertTrue(self.bus.request_cancel(self.gid))
        self.assertTrue(self.bus.is_canceled(self.gid))
        # 重复取消返回 False，避免误判
        self.assertFalse(self.bus.request_cancel(self.gid))

    def test_drop_clears_state(self):
        self.publish({"type": "step"})
        self.bus.request_cancel(self.gid)
        self.bus.mark_finished(self.gid)
        self.bus.drop(self.gid)
        self.assertFalse(self.bus.has_buffer(self.gid))
        self.assertFalse(self.bus.is_canceled(self.gid))
        self.assertNotIn(self.gid, self.bus.finished)

    def test_subscriber_receives_published_events(self):
        async def scenario():
            queue = await self.bus.subscribe(self.gid)
            await self.bus.publish(self.gid, {"type": "delta", "text": "hi"})
            event = queue.get_nowait()
            await self.bus.unsubscribe(self.gid, queue)
            return event

        event = asyncio.run(scenario())
        self.assertEqual(event["text"], "hi")
        self.assertEqual(event["seq"], 1)


if __name__ == "__main__":
    unittest.main()
