"""内置示例项目：没有模型额度时也能直接体验完整链路。"""

from sqlalchemy import func, select

from app.db import SessionLocal
from app.llm import mock
from app.models import Message, Project, Version

EXAMPLES = [
    {
        "title": "手冲咖啡订阅落地页",
        "prompt": "做一个手冲咖啡订阅落地页，包含三档价格表和订阅表单，主色调用墨绿",
        "edits": ["把整体主题换成紫色，价格区更突出一些"],
    },
    {
        "title": "团队任务看板",
        "prompt": "做一个团队任务看板，支持拖拽任务卡片和快速新增",
        "edits": [],
    },
]


def _steps(chars: int | None = None) -> list[dict]:
    steps = [
        {"key": "understand", "name": "理解需求", "status": "done", "detail": {"mode": "示例项目"}},
        {"key": "spec", "name": "生成规格", "status": "done", "detail": {"sections": ["首屏", "内容区", "操作区"]}},
        {"key": "code", "name": "编写代码", "status": "done", "detail": {"chars": chars or 0}},
        {"key": "preview", "name": "产出预览", "status": "done", "detail": {}},
    ]
    return steps


async def seed_examples() -> None:
    async with SessionLocal() as session:
        existing = await session.scalar(
            select(func.count()).select_from(Project).where(Project.is_example.is_(True))
        )
        if int(existing or 0) > 0:
            return

        for item in EXAMPLES:
            prompt = item["prompt"]
            spec = mock.mock_spec(prompt, None, item["title"])
            html = mock.render_html(prompt, None, spec)

            project = Project(
                anon_key="example",
                title=item["title"],
                prompt=prompt,
                is_example=True,
            )
            session.add(project)
            await session.flush()

            seq_counter = 1
            session.add(
                Message(
                    project_id=project.id,
                    seq=seq_counter,
                    role="user",
                    content=prompt,
                    status="done",
                    meta={"seed": True},
                )
            )

            versions: list[Version] = []
            base_html: str | None = None
            prompts = [prompt] + item.get("edits", [])
            for index, current_prompt in enumerate(prompts):
                current_spec = (
                    spec
                    if index == 0
                    else mock.mock_spec(current_prompt, {**spec, "__html__": base_html or ""}, item["title"])
                )
                html = mock.render_html(current_prompt, base_html, current_spec)
                seq = index + 1
                version = Version(
                    project_id=project.id,
                    seq=seq,
                    label=f"V{seq} · {'初版' if index == 0 else mock._short_title(current_prompt)}",
                    code_html=html,
                    spec={k: v for k, v in current_spec.items() if k != "__html__"},
                    source="initial" if index == 0 else "edit",
                )
                session.add(version)
                await session.flush()
                versions.append(version)
                base_html = html

                if index > 0:
                    seq_counter += 1
                    session.add(
                        Message(
                            project_id=project.id,
                            seq=seq_counter,
                            role="user",
                            content=current_prompt,
                            status="done",
                            meta={"seed": True},
                        )
                    )

                seq_counter += 1
                session.add(
                    Message(
                        project_id=project.id,
                        seq=seq_counter,
                        role="agent",
                        content=f"已生成 {version.label}，右侧可以直接试用。",
                        status="done",
                        meta={
                            "steps": _steps(len(html)),
                            "version_id": version.id,
                            "version_seq": seq,
                            "duration_ms": 4200,
                            "model": "mock-llm",
                            "seed": True,
                        },
                    )
                )

            project.current_version_id = versions[-1].id
        await session.commit()
