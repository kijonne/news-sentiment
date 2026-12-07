import logging
import os
from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from jose import JWTError, jwt
from sqlalchemy import select

from app.config import get_settings
from app.api import auth, analytics, profile, privacy, sources, community
from app.api import roles, categories, user_articles, comments, likes, complaints, favorites
from app.api import scraping_logs, currency_rates, sentiment_analysis
from app.database import init_db, close_db, AsyncSessionLocal, seed_initial_roles
from app.api.deps import require_admin, require_moderator
from app.rate_limit import rate_limit
from app.middleware import BodySizeLimitMiddleware, SecurityHeadersMiddleware
from app.services.scraper import scraper_service, seed_initial_sources
from app.services.parsers import parse_all_sources
from app.services import cbr_service as cbr_service_module
from app.services.currency_service import currency_rate_service
from app.websocket import manager
from app.models import User

settings = get_settings()

# Configure the CBR service from settings (URLs can be overridden via env).
cbr_service_module.cbr_service.DAILY_URL = settings.CBR_DAILY_URL
cbr_service_module.cbr_service.DYNAMIC_URL = settings.CBR_DYNAMIC_URL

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


async def scheduled_parser_job():
    """Background job that runs dedicated source parsers and saves to DB."""
    logger.info("Running dedicated parser job")
    async with AsyncSessionLocal() as db:
        try:
            await scraper_service.scrape_with_parsers(db)
        except Exception as e:
            logger.error(f"Parser job error: {e}")


async def scheduled_currency_job():
    """Background job that fetches CBR currency rates and stores them."""
    logger.info("Running scheduled currency rates job")
    async with AsyncSessionLocal() as db:
        try:
            await currency_rate_service.fetch_and_store_rates(db)
        except Exception as e:
            logger.error(f"Currency job error: {e}")


async def startup_initialization():
    """Initialize database and seed default sources on startup."""
    logger.info("Starting up...")
    await init_db()

    # Seed system roles (idempotent) and initial sources
    async with AsyncSessionLocal() as db:
        added_roles = await seed_initial_roles(db)
        if added_roles > 0:
            logger.info(f"Seeded {added_roles} system roles")

        added = await seed_initial_sources(db)
        if added > 0:
            logger.info(f"Seeded {added} initial news sources")

    # Configure scheduler
    scheduler.add_job(
        scheduled_scraper_job,
        trigger=IntervalTrigger(minutes=settings.SCRAPER_INTERVAL_MINUTES),
        id="scraper_job",
        name="News Scraper",
        replace_existing=True,
    )
    scheduler.add_job(
        scheduled_parser_job,
        trigger=IntervalTrigger(minutes=10),
        id="parser_job",
        name="Dedicated Source Parsers",
        replace_existing=True,
    )
    scheduler.add_job(
        scheduled_currency_job,
        trigger=IntervalTrigger(minutes=60),
        id="currency_job",
        name="CBR Currency Rates",
        replace_existing=True,
    )
    scheduler.start()
    logger.info(
        "Scheduler started with %s/10/60 min interval",
        settings.SCRAPER_INTERVAL_MINUTES,
    )

    # Run jobs immediately on startup
    logger.info("Running initial scraper job...")
    await scheduled_scraper_job()

    logger.info("Running initial parser job...")
    await scheduled_parser_job()

    logger.info("Running initial currency rates job...")
    await scheduled_currency_job()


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
    # В production публичная документация/Swagger отключены.
    docs_url=None if settings.ENVIRONMENT == "production" else "/docs",
    redoc_url=None if settings.ENVIRONMENT == "production" else "/redoc",
    openapi_url=None if settings.ENVIRONMENT == "production" else "/openapi.json",
)

# Security-заголовки (внутренний слой) и лимит тела запроса (внешний слой).
app.add_middleware(SecurityHeadersMiddleware, environment=settings.ENVIRONMENT)
app.add_middleware(BodySizeLimitMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api")
app.include_router(analytics.router, prefix="/api")
app.include_router(profile.router)
app.include_router(privacy.router, prefix="/api")
app.include_router(sources.router, prefix="/api")
app.include_router(community.router, prefix="/api")
app.include_router(roles.router, prefix="/api")
app.include_router(categories.router, prefix="/api")
app.include_router(user_articles.router, prefix="/api")
app.include_router(comments.router, prefix="/api")
app.include_router(likes.router, prefix="/api")
app.include_router(favorites.router, prefix="/api")
app.include_router(complaints.router, prefix="/api")
app.include_router(scraping_logs.router, prefix="/api")
app.include_router(currency_rates.router, prefix="/api")
app.include_router(sentiment_analysis.router, prefix="/api")

uploads_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "uploads"))
app.mount("/uploads", StaticFiles(directory=uploads_dir), name="uploads")


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    # Проверка Origin (защита от Cross-Site WebSocket Hijacking).
    origin = websocket.headers.get("origin")
    if origin and origin not in settings.CORS_ORIGINS:
        await websocket.close(code=1008)
        return

    # Токен: заголовок Authorization (non-browser) или query-параметр token.
    token = websocket.headers.get("authorization")
    if not token:
        token = websocket.query_params.get("token")
    if token and token.lower().startswith("bearer "):
        token = token[7:]
    if not token:
        await websocket.close(code=1008)
        return

    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        email = payload.get("sub")
        if not email:
            raise ValueError("no sub")
    except (JWTError, ValueError):
        await websocket.close(code=1008)
        return

    async with AsyncSessionLocal() as db:
        result = await db.execute(select(User).where(User.email.ilike(email)))
        user = result.scalar_one_or_none()
    if not user or not user.is_active:
        await websocket.close(code=1008)
        return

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
async def scraper_status(_user=Depends(require_moderator)):
    return {
        "is_running": scraper_service.is_running,
        "last_run": scraper_service.last_run,
        "last_run_status": scraper_service.last_run_status,
        "articles_scraped": scraper_service.articles_scraped,
        "articles_processed": scraper_service.articles_processed,
        "errors": scraper_service.errors,
    }


@app.post("/scraper/run", tags=["Scraper"], dependencies=[Depends(rate_limit("scraper", 3, 300))])
async def trigger_scraper(_user=Depends(require_admin)):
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