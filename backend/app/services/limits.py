from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models import Generation, Project


async def check_daily_quota(session: AsyncSession, anon_key: str) -> None:
    if settings.daily_generation_quota <= 0:
        return
    since = datetime.now(timezone.utc) - timedelta(days=1)
    used = await session.scalar(
        select(func.count())
        .select_from(Generation)
        .join(Project, Project.id == Generation.project_id)
        .where(Project.anon_key == anon_key, Generation.started_at >= since)
    )
    if int(used or 0) >= settings.daily_generation_quota:
        raise HTTPException(
            status_code=429,
            detail={"code": "GEN_QUOTA", "message": "今日生成次数已用完，可打开示例项目体验"},
        )
