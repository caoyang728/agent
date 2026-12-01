import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text, update

from app.config import settings
from app.db import Base, SessionLocal, engine
from app.models import Generation
from app.observability import RequestContextMiddleware, setup_logging
from app.routers import events, generations, messages, projects, share, versions
from app.services.seed import seed_examples

setup_logging()


async def _wait_for_db(retries: int = 30) -> None:
    for _ in range(retries):
        try:
            async with engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
            return
        except Exception:  # noqa: BLE001 - 启动期只关心"还没就绪"
            await asyncio.sleep(1)
    raise RuntimeError("数据库在预期时间内未就绪")


async def _mark_stale_generations() -> None:
    async with SessionLocal() as session:
        await session.execute(
            update(Generation)
            .where(Generation.status.in_(["running", "canceling"]))
            .values(status="failed", error_code="SERVICE_RESTART", error_message="服务重启导致任务中断")
        )
        await session.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await _wait_for_db()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await _mark_stale_generations()
    if settings.seed_examples:
        await seed_examples()
    yield
    await engine.dispose()


app = FastAPI(title=settings.app_name, version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 放在 CORS 之后添加 = 更外层，未捕获异常也能记到 request_id
app.add_middleware(RequestContextMiddleware)

app.include_router(projects.router)
app.include_router(projects.examples_router)
app.include_router(messages.router)
app.include_router(generations.router)
app.include_router(versions.router)
app.include_router(share.router)
app.include_router(events.router)


@app.get("/api/health")
async def health():
    return {
        "status": "ok",
        "app": settings.app_name,
        "mock_llm": settings.use_mock_llm,
        "model": settings.llm_model,
    }


@app.get("/")
async def root():
    # 直接访问 API 端口时给出明确指引，避免被误判为服务异常
    return {
        "app": settings.app_name,
        "message": "这是 AtomLite 的 API 服务，前端入口在 nginx（默认 http://localhost/）",
        "health": "/api/health",
        "docs": "/docs",
    }
