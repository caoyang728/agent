from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.deps import AnonKey, DbSession, ensure_writable, load_project
from app.llm.client import llm
from app.models import Generation, Message, Version
from app.schemas import CreateMessageIn, FeedbackIn, message_out
from app.services import pipeline
from app.services.limits import check_daily_quota
from app.services.versions import next_message_seq

router = APIRouter(prefix="/api", tags=["messages"])


@router.post("/projects/{project_id}/messages")
async def create_message(project_id: str, payload: CreateMessageIn, anon_key: AnonKey, session: DbSession):
    project = await load_project(session, project_id, anon_key)
    ensure_writable(project, anon_key)

    content = payload.content.strip()
    if not content:
        raise HTTPException(status_code=422, detail="指令不能为空")

    await check_daily_quota(session, anon_key)

    base_version_id = payload.base_version_id or project.current_version_id
    if base_version_id:
        base = await session.get(Version, base_version_id)
        if base is None or base.project_id != project.id:
            base_version_id = project.current_version_id

    seq = await next_message_seq(session, project.id)
    user_message = Message(project_id=project.id, seq=seq, role="user", content=content, status="done")
    agent_message = Message(
        project_id=project.id, seq=seq + 1, role="agent", content="", status="running", meta={"steps": []}
    )
    session.add_all([user_message, agent_message])
    await session.flush()

    generation = Generation(
        project_id=project.id,
        message_id=agent_message.id,
        base_version_id=base_version_id,
        status="running",
        model=llm.model if not llm.use_mock else "mock-llm",
        prompt=content,
    )
    session.add(generation)
    try:
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        raise HTTPException(
            status_code=409, detail={"code": "GEN_BUSY", "message": "当前有任务进行中，完成后再继续"}
        ) from exc

    pipeline.spawn(generation.id)

    return {
        "user_message": message_out(user_message),
        "agent_message": message_out(agent_message),
        "generation_id": generation.id,
        "base_version_id": base_version_id,
    }


@router.post("/messages/{message_id}/feedback")
async def feedback(message_id: str, payload: FeedbackIn, anon_key: AnonKey, session: DbSession):
    message = await session.get(Message, message_id)
    if message is None:
        raise HTTPException(status_code=404, detail="消息不存在")
    project = await load_project(session, message.project_id, anon_key)
    ensure_writable(project, anon_key)

    meta = dict(message.meta or {})
    meta["feedback"] = payload.value
    message.meta = meta
    await session.commit()
    return {"message": message_out(message)}


@router.get("/projects/{project_id}/messages")
async def list_messages(project_id: str, anon_key: AnonKey, session: DbSession):
    project = await load_project(session, project_id, anon_key)
    messages = (
        await session.scalars(
            select(Message).where(Message.project_id == project.id).order_by(Message.seq.asc())
        )
    ).all()
    return {"items": [message_out(m) for m in messages]}
