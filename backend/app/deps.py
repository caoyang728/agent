from typing import Annotated

from fastapi import Depends, Header, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.models import Project

DbSession = Annotated[AsyncSession, Depends(get_db)]


async def get_anon_key(
    x_anon_key: Annotated[str | None, Header(alias="X-Anon-Key")] = None,
    anon_key: Annotated[str | None, Query()] = None,
) -> str:
    key = (x_anon_key or anon_key or "").strip()
    if not key:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="缺少匿名身份标识")
    return key


AnonKey = Annotated[str, Depends(get_anon_key)]


async def load_project(session: AsyncSession, project_id: str, anon_key: str) -> Project:
    project = await session.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="项目不存在")
    if not project.is_example and project.anon_key != anon_key:
        raise HTTPException(status_code=403, detail="无权访问该项目")
    return project


def ensure_writable(project: Project, anon_key: str) -> None:
    if project.is_example and project.anon_key != anon_key:
        raise HTTPException(status_code=403, detail="示例项目为只读，请先复制为自己的项目")
