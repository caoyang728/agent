"""前端埋点上报入口（导出这类纯前端行为没有后端触发点）。"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.analytics import CLIENT_EVENTS, track

router = APIRouter(prefix="/api/events", tags=["events"])


class EventIn(BaseModel):
    name: str = Field(max_length=64)
    props: dict = Field(default_factory=dict)


@router.post("", status_code=202)
async def report_event(payload: EventIn):
    if payload.name not in CLIENT_EVENTS:
        raise HTTPException(status_code=422, detail="未定义的埋点事件")
    # 只保留标量，保证日志行是扁平的、可被日志系统直接解析
    scalar = {
        key: value
        for key, value in payload.props.items()
        if isinstance(value, (str, int, float, bool))
    }
    track(payload.name, **scalar)
    return {"ok": True}
