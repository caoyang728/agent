"""版本号并发控制与回滚。版本是唯一真相：回滚也产生新版本，不删除历史。"""

import re

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Message, Project, Version


async def next_message_seq(session: AsyncSession, project_id: str) -> int:
    current = await session.scalar(
        select(func.coalesce(func.max(Message.seq), 0)).where(Message.project_id == project_id)
    )
    return int(current or 0) + 1


async def next_seq(session: AsyncSession, project_id: str) -> int:
    # 行级锁：保证同项目内 seq 单调递增且不重复
    await session.execute(select(Project.id).where(Project.id == project_id).with_for_update())
    current = await session.scalar(
        select(func.coalesce(func.max(Version.seq), 0)).where(Version.project_id == project_id)
    )
    return int(current or 0) + 1


async def create_version(
    session: AsyncSession,
    project_id: str,
    *,
    code_html: str,
    label_body: str,
    source: str,
    spec: dict | None = None,
    is_rollback_of: str | None = None,
    message_id: str | None = None,
) -> Version:
    seq = await next_seq(session, project_id)
    version = Version(
        project_id=project_id,
        seq=seq,
        label=f"V{seq} · {label_body}",
        code_html=code_html,
        spec=spec or {},
        source=source,
        is_rollback_of=is_rollback_of,
        message_id=message_id,
    )
    session.add(version)
    await session.flush()

    project = await session.get(Project, project_id)
    if project is not None:
        project.current_version_id = version.id
    return version


def summarize(text: str, limit: int = 14) -> str:
    cleaned = re.sub(r"\s+", " ", (text or "").strip())
    cleaned = re.sub(r"^(请|帮我|我想|我要|给我|麻烦)?\s*", "", cleaned)
    if not cleaned:
        return "未命名"
    return cleaned[:limit] + ("…" if len(cleaned) > limit else "")
