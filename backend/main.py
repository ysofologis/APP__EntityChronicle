from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import APP_TITLE, APP_VERSION, NEWS_POLL_INTERVAL_MIN, SCHEDULER_ENABLED
from database import init_db, close_db
from services.scheduler_service import start_scheduler

log = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    if SCHEDULER_ENABLED:
        start_scheduler(interval_minutes=NEWS_POLL_INTERVAL_MIN)
        log.info("Scheduler auto-started (interval=%d min)", NEWS_POLL_INTERVAL_MIN)
    yield
    await close_db()


app = FastAPI(title=APP_TITLE, version=APP_VERSION, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health():
    return {"status": "ok", "app": APP_TITLE, "version": APP_VERSION}


# ── Register routers ───────────────────────────────────────────────
from routers.entities import router as entities_router
from routers.aspects import router as aspects_router
from routers.news import router as news_router
from routers.alerts import router as alerts_router
from routers.scheduler import router as scheduler_router

from routers.imports import router as imports_router
from routers.search import router as search_router
from routers.graph import router as graph_router
from routers.dashboard import router as dashboard_router
from routers.notifications import router as notifications_router

app.include_router(entities_router, prefix="/api/entities", tags=["entities"])
app.include_router(aspects_router, prefix="/api/entities", tags=["aspects"])
app.include_router(news_router, prefix="/api", tags=["news"])
app.include_router(alerts_router, prefix="/api", tags=["alerts"])
app.include_router(scheduler_router, prefix="/api", tags=["scheduler"])
app.include_router(imports_router, prefix="/api", tags=["import"])
app.include_router(search_router, prefix="/api", tags=["search"])
app.include_router(graph_router, prefix="/api", tags=["graph"])
app.include_router(dashboard_router, prefix="/api", tags=["dashboard"])
app.include_router(notifications_router, prefix="/api", tags=["notifications"])
