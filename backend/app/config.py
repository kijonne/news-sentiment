from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    APP_NAME: str = "news-sentiment-monolith"
    DEBUG: bool = False

    DATABASE_URL: str = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/news_sentiment",
        description="Async PostgreSQL connection string",
    )

    REDIS_URL: str = Field(
        default="redis://localhost:6379/0",
        description="Redis connection string for caching",
    )

    SECRET_KEY: str = Field(
        default="your-super-secret-key-change-in-production",
        description="Secret key for JWT token signing",
    )

    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30 * 24 * 60  # 30 days

    SCRAPER_INTERVAL_MINUTES: int = 30
    SENTIMENT_BATCH_SIZE: int = 50

    TELEGRAM_BOT_TOKEN: str = Field(
        default="",
        description="Telegram bot token for anomaly notifications",
    )
    TELEGRAM_CHAT_ID: str = Field(
        default="",
        description="Telegram chat ID for notifications",
    )

    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:5174", "http://127.0.0.1:5174"]

    CONSENT_PRIVACY_POLICY_VERSION: str = "1.0"
    CONSENT_TERMS_VERSION: str = "1.0"

    EIA_API_KEY: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()
    EIA_API_KEY: str = Field(
        default="",
        description="EIA Open Data API key",
    )

    EIA_API_KEY: str = ""
