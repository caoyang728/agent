from fastapi import APIRouter, HTTPException, Response
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.deps import AnonKey, DbSession, ensure_writable, load_project
from app.llm.client import llm
from app.models import Generation, Message, Project, Version
from app.schemas import (
    CreateProjectIn,
    RenameIn,
    message_out,
    project_brief,
    version_meta,
)
from app.services import pipeline
from app.services.analytics import track
from app.services.limits import check_daily_quota
from app.services.versions import next_message_seq, summarize

router = APIRouter(prefix="/api/projects", tags=["projects"])
examples_router = APIRouter(prefix="/api/examples", tags=["examples"])


@router.post("")
async def create_project(payload: CreateProjectIn, anon_key: AnonKey, session: DbSession):
    prompt = payload.prompt.strip()
    if len(prompt) < 2:
        raise HTTPException(status_code=422, detail="需求描述太短")

    await check_daily_quota(session, anon_key)

    project = Project(anon_key=anon_key, title=summarize(prompt, 18), prompt=prompt)
    session.add(project)
    await session.flush()

    user_message = Message(project_id=project.id, seq=1, role="user", content=prompt, status="done")
    agent_message = Message(
        project_id=project.id, seq=2, role="agent", content="", status="running", meta={"steps": []}
    )
    session.add_all([user_message, agent_message])
    await session.flush()

    generation = Generation(
        project_id=project.id,
        message_id=agent_message.id,
        base_version_id=None,
        status="running",
        model=llm.model if not llm.use_mock else "mock-llm",
        prompt=prompt,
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

    track("project_created", project_id=project.id, prompt_chars=len(prompt), source="blank")

    return {
        "project": project_brief(project),
        "user_message": message_out(user_message),
        "agent_message": message_out(agent_message),
        "generation_id": generation.id,
    }


@router.get("")
async def list_projects(anon_key: AnonKey, session: DbSession):
    projects = (
        await session.scalars(
            select(Project)
            .where(Project.anon_key == anon_key, Project.is_example.is_(False))
            .order_by(Project.updated_at.desc())
        )
    ).all()
    ids = [p.id for p in projects]
    counts: dict[str, int] = {}
    if ids:
        rows = await session.execute(
            select(Version.project_id, func.count()).where(Version.project_id.in_(ids)).group_by(Version.project_id)
        )
        counts = {row[0]: int(row[1]) for row in rows.all()}

    return {
        "items": [{**project_brief(p), "version_count": counts.get(p.id, 0)} for p in projects]
    }


@examples_router.get("")
async def list_examples(session: DbSession):
    projects = (
        await session.scalars(
            select(Project).where(Project.is_example.is_(True)).order_by(Project.created_at.asc())
        )
    ).all()
    items = []
    for project in projects:
        version = None
        if project.current_version_id:
            version = await session.get(Version, project.current_version_id)
        items.append(
            {
                **project_brief(project),
                "version_count": int(
                    await session.scalar(
                        select(func.count()).select_from(Version).where(Version.project_id == project.id)
                    )
                    or 0
                ),
                "current_version": version_meta(version) if version else None,
            }
        )
    return {"items": items}


@router.get("/{project_id}")
async def get_project(project_id: str, anon_key: AnonKey, session: DbSession):
    project = await load_project(session, project_id, anon_key)
    messages = (
        await session.scalars(
            select(Message).where(Message.project_id == project.id).order_by(Message.seq.asc())
        )
    ).all()
    versions = (
        await session.scalars(
            select(Version).where(Version.project_id == project.id).order_by(Version.seq.desc())
        )
    ).all()
    current = await session.get(Version, project.current_version_id) if project.current_version_id else None

    readonly = project.is_example and project.anon_key != anon_key
    return {
        "project": project_brief(project),
        "readonly": readonly,
        "messages": [message_out(m) for m in messages],
        "versions": [version_meta(v) for v in versions],
        "current_version": version_meta(current) if current else None,
    }


@router.patch("/{project_id}")
async def rename_project(project_id: str, payload: RenameIn, anon_key: AnonKey, session: DbSession):
    project = await load_project(session, project_id, anon_key)
    ensure_writable(project, anon_key)
    project.title = payload.title.strip()
    await session.commit()
    return {"project": project_brief(project)}


@router.delete("/{project_id}")
async def delete_project(project_id: str, anon_key: AnonKey, session: DbSession):
    project = await load_project(session, project_id, anon_key)
    ensure_writable(project, anon_key)
    await session.delete(project)
    await session.commit()
    return Response(status_code=204)


@router.post("/{project_id}/fork")
async def fork_project(project_id: str, anon_key: AnonKey, session: DbSession):
    source = await load_project(session, project_id, anon_key)
    base = await session.get(Version, source.current_version_id) if source.current_version_id else None

    project = Project(
        anon_key=anon_key,
        title=f"{source.title}（副本）"[:120],
        prompt=source.prompt,
    )
    session.add(project)
    await session.flush()

    session.add(
        Message(
            project_id=project.id,
            seq=await next_message_seq(session, project.id),
            role="system",
            content=f"已从「{source.title}」复制，可以继续在对话里修改。",
            status="done",
        )
    )
    if base is not None:
        version = Version(
            project_id=project.id,
            seq=1,
            label=f"V1 · 复制自 V{base.seq}",
            code_html=base.code_html,
            spec=base.spec or {},
            source="remix",
            is_rollback_of=base.id,
        )
        session.add(version)
        await session.flush()
        project.current_version_id = version.id

    await session.commit()
    track("project_created", project_id=project.id, source="fork", from_project=source.id)
    return {"project": project_brief(project)}
