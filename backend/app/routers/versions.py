import secrets

from fastapi import APIRouter, HTTPException, Response
from sqlalchemy import func, select

from app.config import settings
from app.deps import AnonKey, DbSession, ensure_writable, load_project
from app.models import Message, Project, Version
from app.schemas import message_out, project_brief, version_detail, version_meta
from app.services.analytics import track
from app.services.versions import create_version, next_message_seq

router = APIRouter(prefix="/api", tags=["versions"])


async def _load_version(session, version_id: str, anon_key: str) -> tuple[Version, Project]:
    version = await session.get(Version, version_id)
    if version is None:
        raise HTTPException(status_code=404, detail="版本不存在")
    project = await load_project(session, version.project_id, anon_key)
    return version, project


@router.get("/projects/{project_id}/versions")
async def list_versions(project_id: str, anon_key: AnonKey, session: DbSession):
    project = await load_project(session, project_id, anon_key)
    versions = (
        await session.scalars(
            select(Version).where(Version.project_id == project.id).order_by(Version.seq.desc())
        )
    ).all()
    return {
        "items": [version_meta(v) for v in versions],
        "current_version_id": project.current_version_id,
        "limit": settings.max_versions_per_project,
    }


@router.get("/versions/{version_id}")
async def get_version(version_id: str, anon_key: AnonKey, session: DbSession):
    version, _ = await _load_version(session, version_id, anon_key)
    return {"version": version_detail(version)}


@router.post("/versions/{version_id}/rollback")
async def rollback_version(version_id: str, anon_key: AnonKey, session: DbSession):
    source, project = await _load_version(session, version_id, anon_key)
    ensure_writable(project, anon_key)

    version = await create_version(
        session,
        project.id,
        code_html=source.code_html,
        label_body=f"回滚至 V{source.seq}",
        source="rollback",
        spec=source.spec or {},
        is_rollback_of=source.id,
    )
    message = Message(
        project_id=project.id,
        seq=await next_message_seq(session, project.id),
        role="system",
        content=f"已回滚到 V{source.seq}，并生成新版本 V{version.seq}。后续修改将基于该版本继续。",
        status="done",
        meta={"kind": "rollback", "version_id": version.id, "rolled_back_from": source.id},
    )
    session.add(message)
    await session.commit()

    track(
        "version_rolled_back",
        project_id=project.id,
        from_version=source.id,
        from_seq=source.seq,
        version_id=version.id,
        version_seq=version.seq,
    )

    return {
        "version": version_detail(version),
        "message": message_out(message),
        "project": {"id": project.id, "current_version_id": version.id},
    }


@router.post("/versions/{version_id}/share")
async def share_version(version_id: str, anon_key: AnonKey, session: DbSession):
    version, project = await _load_version(session, version_id, anon_key)
    ensure_writable(project, anon_key)
    if not version.share_token:
        version.share_token = secrets.token_urlsafe(9)
        await session.commit()
    return {
        "token": version.share_token,
        "path": f"/s/{version.share_token}",
        "version": version_meta(version),
    }


@router.delete("/versions/{version_id}")
async def delete_version(version_id: str, anon_key: AnonKey, session: DbSession):
    version, project = await _load_version(session, version_id, anon_key)
    ensure_writable(project, anon_key)

    if project.current_version_id == version.id:
        raise HTTPException(
            status_code=409,
            detail={"code": "VERSION_CURRENT", "message": "当前版本不能删除，请先切换到其他版本"},
        )
    total = await session.scalar(
        select(func.count()).select_from(Version).where(Version.project_id == project.id)
    )
    if int(total or 0) <= 1:
        raise HTTPException(
            status_code=409, detail={"code": "VERSION_LAST", "message": "至少要保留一个版本"}
        )

    await session.delete(version)
    await session.commit()
    return Response(status_code=204)


@router.post("/versions/{version_id}/remix")
async def remix_version(version_id: str, anon_key: AnonKey, session: DbSession):
    source, project = await _load_version(session, version_id, anon_key)

    new_project = Project(
        anon_key=anon_key,
        title=f"{project.title} · Remix V{source.seq}"[:120],
        prompt=project.prompt,
    )
    session.add(new_project)
    await session.flush()

    version = Version(
        project_id=new_project.id,
        seq=1,
        label=f"V1 · Remix 自 V{source.seq}",
        code_html=source.code_html,
        spec=source.spec or {},
        source="remix",
        is_rollback_of=source.id,
    )
    session.add(version)
    await session.flush()
    new_project.current_version_id = version.id

    session.add(
        Message(
            project_id=new_project.id,
            seq=await next_message_seq(session, new_project.id),
            role="system",
            content=f"已从「{project.title}」的 V{source.seq} 分叉，后续修改都在这个新项目里进行。",
            status="done",
            meta={"kind": "remix", "version_id": version.id, "from_project": project.id},
        )
    )
    await session.commit()
    track("project_created", project_id=new_project.id, source="remix", from_project=project.id)
    track(
        "version_created",
        project_id=new_project.id,
        version_id=version.id,
        version_seq=version.seq,
        source="remix",
    )
    return {"project": project_brief(new_project), "version": version_meta(version)}
