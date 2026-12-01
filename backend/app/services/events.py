"""进程内事件总线：按 generation 广播 SSE 事件并保留增量补发缓冲。

单实例部署足够；多实例才需要 Redis Pub/Sub（本项目明确不做）。
"""

import asyncio
import contextlib
from collections import defaultdict
from typing import Any


class EventBus:
    def __init__(self) -> None:
        self._buffers: dict[str, list[dict[str, Any]]] = defaultdict(list)
        self._subscribers: dict[str, set[asyncio.Queue]] = defaultdict(set)
        self._cancel_flags: dict[str, asyncio.Event] = {}
        self._tasks: set[asyncio.Task] = set()
        self.finished: set[str] = set()

    # ---------- 生命周期 ----------
    def track(self, task: asyncio.Task) -> None:
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    def mark_finished(self, generation_id: str) -> None:
        self.finished.add(generation_id)

    # ---------- 取消 ----------
    def cancel_event(self, generation_id: str) -> asyncio.Event:
        if generation_id not in self._cancel_flags:
            self._cancel_flags[generation_id] = asyncio.Event()
        return self._cancel_flags[generation_id]

    def request_cancel(self, generation_id: str) -> bool:
        event = self.cancel_event(generation_id)
        if event.is_set():
            return False
        event.set()
        return True

    def is_canceled(self, generation_id: str) -> bool:
        return self.cancel_event(generation_id).is_set()

    # ---------- 发布 / 订阅 ----------
    async def publish(self, generation_id: str, event: dict[str, Any]) -> dict[str, Any]:
        buffer = self._buffers[generation_id]
        # 自增序号必须最后写入，避免业务字段（如版本序号）覆盖 SSE 的 seq
        payload = {**event, "seq": len(buffer) + 1}
        buffer.append(payload)
        for queue in list(self._subscribers.get(generation_id, ())):
            with contextlib.suppress(asyncio.QueueFull):
                queue.put_nowait(payload)
        return payload

    def replay(self, generation_id: str, last_seq: int = 0) -> list[dict[str, Any]]:
        return [event for event in self._buffers.get(generation_id, []) if event["seq"] > last_seq]

    def has_buffer(self, generation_id: str) -> bool:
        return bool(self._buffers.get(generation_id))

    async def subscribe(self, generation_id: str) -> asyncio.Queue:
        queue: asyncio.Queue = asyncio.Queue(maxsize=2048)
        self._subscribers[generation_id].add(queue)
        return queue

    async def unsubscribe(self, generation_id: str, queue: asyncio.Queue) -> None:
        self._subscribers.get(generation_id, set()).discard(queue)

    def drop(self, generation_id: str) -> None:
        self._buffers.pop(generation_id, None)
        self._subscribers.pop(generation_id, None)
        self._cancel_flags.pop(generation_id, None)
        self.finished.discard(generation_id)


bus = EventBus()
