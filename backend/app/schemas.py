from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


def iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def project_brief(project) -> dict[str, Any]:
    return {
        "id": project.id,
        "title": project.title,
        "prompt": project.prompt,
        "is_example": project.is_example,
        "current_version_id": project.current_version_id,
        "share_token": project.share_token,
        "created_at": iso(project.created_at),
        "updated_at": iso(project.updated_at),
    }


def message_out(message) -> dict[str, Any]:
    return {
        "id": message.id,
        "seq": message.seq,
        "role": message.role,
        "content": message.content,
        "status": message.status,
        "meta": message.meta or {},
        "created_at": iso(message.created_at),
    }


def version_meta(version) -> dict[str, Any]:
    return {
        "id": version.id,
        "seq": version.seq,
        "label": version.label,
        "source": version.source,
        "is_rollback_of": version.is_rollback_of,
        "message_id": version.message_id,
        "size": len(version.code_html or ""),
        "created_at": iso(version.created_at),
    }


def version_detail(version) -> dict[str, Any]:
    data = version_meta(version)
    data["code_html"] = version.code_html
    data["spec"] = version.spec or {}
    return data


class CreateProjectIn(BaseModel):
    prompt: str = Field(min_length=2, max_length=4000)


class RenameIn(BaseModel):
    title: str = Field(min_length=1, max_length=120)


class CreateMessageIn(BaseModel):
    content: str = Field(min_length=1, max_length=4000)
    base_version_id: str | None = None


class FeedbackIn(BaseModel):
    value: str = Field(pattern="^(up|down)$")
