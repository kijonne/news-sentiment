import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.config import get_settings
from app.api import auth, analytics
from app.database import init_db, close_db, AsyncSessionLocal
from app.services.scraper import scraper_service, seed_initial_sources
from app.websocket import manager

settings = get_settings()

logging.basicConfig(
    level=logging.INFO if not settings.DEBUG else logging.DEBUG,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()


async def scheduled_scraper_job():
    """Background job that runs the scraper with a fresh DB session."""
    logger.info("Running scheduled scraper job")
    async with AsyncSessionLocal() as db:
        await scraper_service.run_scraper(db)


async def startup_initialization():
    """Initialize database and seed default sources on startup."""
    logger.info("Starting up...")
    await init_db()

    # Seed initial sources
    async with AsyncSessionLocal() as db:
        added = await seed_initial_sources(db)
        if added > 0:
            logger.info(f"Seeded {added} initial news sources")

    # Configure scheduler
    scheduler.add_job(
        scheduled_scraper_job,
        trigger=IntervalTrigger(minutes=15),
        id="scraper_job",
        name="News Scraper",
        replace_existing=True,
    )
    scheduler.start()
    logger.info("Scheduler started with 15 min interval")

    # Run scraper immediately on startup
    logger.info("Running initial scraper job...")
    await scheduled_scraper_job()


async def shutdown_cleanup():
    """Cleanup on application shutdown."""
    logger.info("Shutting down...")
    scheduler.shutdown()
    await close_db()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await startup_initialization()
    try:
        yield
    finally:
        await shutdown_cleanup()


app = FastAPI(
    title=settings.APP_NAME,
    description="News Sentiment Analysis API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api")
app.include_router(analytics.router, prefix="/api")


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except Exception:
        manager.disconnect(websocket)


@app.get("/health", tags=["Health"])
async def health_check():
    return {
        "status": "healthy",
        "scheduler_running": scheduler.running,
        "scraper_running": scraper_service.is_running,
    }


@app.get("/scraper/status", tags=["Scraper"])
async def scraper_status():
    return {
        "is_running": scraper_service.is_running,
        "last_run": scraper_service.last_run,
        "last_run_status": scraper_service.last_run_status,
        "articles_scraped": scraper_service.articles_scraped,
        "articles_processed": scraper_service.articles_processed,
        "errors": scraper_service.errors,
    }


@app.post("/scraper/run", tags=["Scraper"])
async def trigger_scraper():
    if scraper_service.is_running:
        return {"status": "already_running"}
    async with AsyncSessionLocal() as db:
        await scraper_service.run_scraper(db)
    return {"status": "completed"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
    )