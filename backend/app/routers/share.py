from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.db import SessionLocal
from app.models import Project, Version
from app.schemas import version_detail

router = APIRouter(prefix="/api/share", tags=["share"])


@router.get("/{token}")
async def get_shared(token: str):
    async with SessionLocal() as session:
        version = await session.scalar(select(Version).where(Version.share_token == token))
        if version is None:
            raise HTTPException(status_code=404, detail="分享链接不存在或已失效")
        project = await session.get(Project, version.project_id)
        return {
            "project": {"id": version.project_id, "title": project.title if project else "已删除的项目"},
            "version": version_detail(version),
        }
