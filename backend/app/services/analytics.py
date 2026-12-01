"""埋点最小集。

设计取舍：不为 6 个事件单独建表，直接以单行 JSON 打日志。
好处是零迁移、`docker logs | grep '"type": "event"'` 就能看到漏斗；
真要接数据仓库时，把这层换成写入即可，调用点不用动。
"""

from datetime import datetime, timezone
from typing import Any

from app.observability import analytics_logger, current_request_id, log_json

# 允许前端上报的事件（纯前端行为，后端没有天然触发点）
CLIENT_EVENTS = frozenset({"export_clicked"})


def track(event: str, **fields: Any) -> None:
    payload: dict[str, Any] = {
        "type": "event",
        "event": event,
        "request_id": current_request_id(),
        "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    payload.update({key: value for key, value in fields.items() if value is not None})
    log_json(analytics_logger, payload)
