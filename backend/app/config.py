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
    SENTIMENT_CLASSIFIER: str = Field(default="existing", description="existing or finetuned")
    SENTIMENT_MODEL_DIR: str = Field(default="models/rubert-news-sentiment", description="local model dir")
    SENTIMENT_DEVICE: str = Field(default="auto", description="auto/cpu/cuda")
    SENTIMENT_MAX_LENGTH: int = Field(default=256, description="max tokens")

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

    # Central Bank of Russia (CBR) official reference rates
    CBR_DAILY_URL: str = Field(
        default="https://www.cbr.ru/scripts/XML_daily.asp",
        description="CBR daily reference rates XML endpoint",
    )
    CBR_DYNAMIC_URL: str = Field(
        default="https://www.cbr.ru/scripts/XML_dynamic.asp",
        description="CBR dynamic (historical) rates XML endpoint",
    )
    CBR_TIMEOUT_SECONDS: float = Field(
        default=10.0,
        description="HTTP timeout for CBR requests in seconds",
    )
    CBR_CACHE_TTL_SECONDS: int = Field(
        default=24 * 60 * 60,
        description="Server-side cache TTL for CBR daily rates (seconds)",
    )
    CBR_USER_AGENT: str = Field(
        default="MoodNews/1.0",
        description="User-Agent sent to the CBR service",
    )
    CBR_FALLBACK_ENABLED: bool = Field(
        default=True,
        description="Serve last successfully cached CBR response when the service is unavailable",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
