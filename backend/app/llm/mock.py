"""MOCK_LLM：无模型 key 时的确定性实现，保证全链路可演示。"""

import asyncio
import re

from app.llm import templates

COLORS = [
    (("绿", "绿松", "green", "emerald"), ("#059669", "#ecfdf5")),
    (("蓝", "蓝绿", "blue", "sky"), ("#2563eb", "#eff6ff")),
    (("紫", "violet", "purple"), ("#7c3aed", "#f5f3ff")),
    (("粉", "pink", "rose"), ("#db2777", "#fdf2f8")),
    (("橙", "橘", "orange", "amber"), ("#ea580c", "#fff7ed")),
    (("红", "red"), ("#dc2626", "#fef2f2")),
    (("黑", "深色", "dark", "black"), ("#111827", "#f3f4f6")),
    (("青", "teal", "cyan"), ("#0d9488", "#f0fdfa")),
]

KIND_KEYWORDS = {
    "landing": ("落地页", "官网", "首页", "landing", "品牌", "介绍页", "订阅页"),
    "kanban": ("看板", "任务", "待办", "kanban", "board", "todo", "进度"),
    "form": ("报名", "问卷", "登记", "收集", "表单", "form", "signup"),
    "personal": ("个人主页", "简历", "作品集", "portfolio", "resume", "profile"),
}


def extract_color(text: str) -> tuple[str, str] | None:
    lowered = (text or "").lower()
    for words, value in COLORS:
        if any(word in lowered for word in words):
            return value
    return None


def detect_kind(prompt: str, base_html: str | None) -> str:
    lowered = (prompt or "").lower()
    order = list(KIND_KEYWORDS)
    scores = {kind: sum(lowered.count(word) for word in words) for kind, words in KIND_KEYWORDS.items()}
    best = max(order, key=lambda kind: (scores[kind], -order.index(kind)))
    if scores[best] > 0:
        return best
    if base_html:
        if "data-col=" in base_html or "拖拽卡片" in base_html:
            return "kanban"
        if "提交报名" in base_html or "<table" in base_html:
            return "form"
        if "技能栈" in base_html:
            return "personal"
    return "landing"


def mock_spec(prompt: str, base_spec: dict | None = None, title: str = "") -> dict:
    kind = detect_kind(prompt, None if not base_spec else base_spec.get("__html__"))
    base_spec = base_spec or {}
    name = base_spec.get("title") or title or _short_title(prompt)
    presets = {
        "landing": {
            "sections": [
                {"name": "首屏", "purpose": "一句话讲清楚价值主张", "elements": ["主标题", "副文案", "双 CTA", "数据卡片"]},
                {"name": "特色", "purpose": "说明差异化", "elements": ["三张特性卡"]},
                {"name": "价格", "purpose": "让用户做选择", "elements": ["三档方案卡", "高亮推荐"]},
                {"name": "订阅表单", "purpose": "完成转化", "elements": ["邮箱输入", "口味选择", "提交按钮", "成功提示"]},
            ],
            "interactions": ["点击 CTA 平滑滚动", "选择方案后回填", "提交表单校验邮箱并提示成功"],
            "acceptance": ["点击『开始订阅』能滚到表单区", "邮箱为空或格式错误时有提示", "提交成功后显示确认文案"],
        },
        "kanban": {
            "sections": [
                {"name": "顶栏", "purpose": "展示标题与快速新增", "elements": ["标题", "输入框", "添加按钮"]},
                {"name": "看板", "purpose": "三列展示任务流转", "elements": ["待处理列", "进行中列", "已完成列", "计数"]},
            ],
            "interactions": ["回车新增任务", "拖拽卡片跨列移动", "删除卡片后计数同步"],
            "acceptance": ["新增任务出现在待处理列", "拖拽后卡片与计数变化", "删除后卡片消失"],
        },
        "form": {
            "sections": [
                {"name": "表单", "purpose": "收集报名信息", "elements": ["姓名", "手机号", "邮箱", "场次", "方向多选", "备注"]},
                {"name": "记录表", "purpose": "即时回显已提交数据", "elements": ["记录表格", "空状态"]},
            ],
            "interactions": ["必填校验", "方向标签多选", "提交后写入记录表", "重置清空表单"],
            "acceptance": ["手机号不合法时报错", "多选标签可切换", "提交后记录表新增一行"],
        },
        "personal": {
            "sections": [
                {"name": "名片", "purpose": "自我介绍", "elements": ["头像", "姓名", "一句话简介"]},
                {"name": "技能与项目", "purpose": "呈现能力", "elements": ["技能标签", "项目列表"]},
                {"name": "联系", "purpose": "留下联系方式", "elements": ["邮箱输入", "发送按钮"]},
            ],
            "interactions": ["点击数据卡片可交互", "邮箱校验后提示成功"],
            "acceptance": ["点击技能/项目区无报错", "邮箱格式错误有红色提示"],
        },
    }
    preset = presets[kind]
    return {
        "title": name,
        "summary": prompt[:60],
        "kind": kind,
        "sections": preset["sections"],
        "interactions": preset["interactions"],
        "data": "页面内存",
        "acceptance": preset["acceptance"],
    }


def _short_title(prompt: str) -> str:
    text = re.sub(r"^(请|帮我|我想|我要|给我|麻烦|做一个|做个|帮我做)\s*", "", (prompt or "").strip())
    text = re.sub(r"[，。,.!！?？].*$", "", text).strip()
    if not text:
        return "未命名应用"
    return text[:16]


def render_html(prompt: str, base_html: str | None, spec: dict) -> str:
    color = extract_color(prompt)
    # 增量修改：如果只是换主题，直接在原产物上改 CSS 变量，产生真实 diff
    if base_html and color:
        patched = re.sub(r"--primary:\s*[^;]+;", f"--primary:{color[0]};", base_html, count=1)
        patched = re.sub(r"--primary-soft:\s*[^;]+;", f"--primary-soft:{color[1]};", patched, count=1)
        if patched != base_html:
            return patched

    kind = spec.get("kind") or detect_kind(prompt, base_html)
    template = {
        "landing": templates.LANDING,
        "kanban": templates.KANBAN,
        "form": templates.FORM,
        "personal": templates.PERSONAL,
    }.get(kind, templates.LANDING)

    primary, soft = color or ("#059669", "#ecfdf5")
    title = spec.get("title") or _short_title(prompt)
    tagline = (spec.get("summary") or prompt or "用一句话描述你的应用").strip()
    if len(tagline) > 60:
        tagline = tagline[:60] + "…"

    return (
        template.replace("__PRIMARY__", primary)
        .replace("__SOFT__", soft)
        .replace("__TITLE__", title)
        .replace("__TAGLINE__", tagline)
    )


async def stream_html(prompt: str, base_html: str | None, spec: dict, chunk_size: int = 480):
    html = render_html(prompt, base_html, spec)
    for index in range(0, len(html), chunk_size):
        await asyncio.sleep(0.02)
        yield html[index : index + chunk_size]
