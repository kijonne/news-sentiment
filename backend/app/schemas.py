from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field, ConfigDict
from app.models import SentimentLabel, PostStatus, MarketCategory


class CommunityPostBase(BaseModel):
    title: str = Field(min_length=1, max_length=500)
    excerpt: Optional[str] = Field(default=None, max_length=500)
    content: str = Field(min_length=1)
    image_url: Optional[str] = Field(default=None, max_length=1000)
    tags: Optional[str] = Field(default=None, max_length=500)


class CommunityPostCreate(CommunityPostBase):
    status: Optional[PostStatus] = PostStatus.PENDING


class CommunityPostUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=500)
    excerpt: Optional[str] = Field(default=None, max_length=500)
    content: Optional[str] = None
    image_url: Optional[str] = Field(default=None, max_length=1000)
    tags: Optional[str] = Field(default=None, max_length=500)
    status: Optional[PostStatus] = None


class CommunityPostAuthor(BaseModel):
    id: int
    name: Optional[str] = None
    avatarUrl: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class CommunityPostResponse(BaseModel):
    id: int
    title: str
    slug: Optional[str] = None
    excerpt: Optional[str] = None
    content: str
    image_url: Optional[str] = None
    tags: Optional[str] = None
    status: PostStatus
    author_id: int
    published_at: Optional[datetime] = None
    views_count: int = 0
    likes_count: int = 0
    comments_count: int = 0
    is_featured: bool = False
    created_at: datetime
    updated_at: datetime
    author: Optional[CommunityPostAuthor] = None

    model_config = ConfigDict(from_attributes=True)


class CommunityPostListResponse(BaseModel):
    items: list[CommunityPostResponse]
    total: int
    page: int
    page_size: int
    total_pages: int



class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    email: Optional[str] = None


class UserBase(BaseModel):
    email: EmailStr
    full_name: Optional[str] = None


class UserCreate(UserBase):
    password: str = Field(min_length=8, max_length=100)
    privacy_policy_accepted: bool = True
    privacy_policy_version: str = Field(min_length=1, max_length=20)
    terms_accepted: bool = True
    terms_version: str = Field(min_length=1, max_length=20)


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    is_active: Optional[bool] = None


class PasswordChange(BaseModel):
    old_password: str = Field(min_length=8, max_length=100)
    new_password: str = Field(min_length=8, max_length=100)


class UserInDB(UserBase):
    id: int
    name: Optional[str] = None
    avatar_url: Optional[str] = None
    role: str = "analyst"
    is_active: bool
    is_superuser: bool
    created_at: datetime
    privacy_policy_accepted: bool = False
    privacy_policy_version: str = ""
    privacy_policy_accepted_at: Optional[datetime] = None
    terms_accepted: bool = False
    terms_version: str = ""
    terms_accepted_at: Optional[datetime] = None
    telegram_notifications_enabled: bool = False

    model_config = ConfigDict(from_attributes=True)


class UserResponse(UserInDB):
    pass


class ProfileResponse(BaseModel):
    id: int
    name: Optional[str] = None
    email: EmailStr
    avatarUrl: Optional[str] = None
    role: str = "analyst"
    createdAt: Optional[datetime] = None
    privacyPolicyAccepted: bool = False
    privacyPolicyVersion: str = ""
    termsAccepted: bool = False
    termsVersion: str = ""
    telegramNotificationsEnabled: bool = False

    model_config = ConfigDict(from_attributes=True)


class ProfileUpdate(BaseModel):
    name: Optional[str] = Field(default=None, max_length=255)
    email: Optional[EmailStr] = None


class SourceListItemResponse(BaseModel):
    id: int
    name: str
    url: str
    rss_url: Optional[str] = None
    language: str
    country: Optional[str] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime
    last_article_at: Optional[datetime] = None
    articles_count: int = 0
    avg_score: Optional[float] = None
    share: float = 0.0

    model_config = ConfigDict(from_attributes=True)


class SourceListResponse(BaseModel):
    items: list[SourceListItemResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class SourceTrendInfo(BaseModel):
    articles_current: int = 0
    articles_previous: int = 0
    articles_delta: int = 0
    avg_score_current: float = 0.0
    avg_score_previous: float = 0.0
    avg_score_delta: float = 0.0


class SourceStatsResponse(BaseModel):
    source_id: int
    name: str
    url: str
    is_active: bool
    articles: int
    share: float
    avg_score: float
    positive: int = 0
    negative: int = 0
    neutral: int = 0
    last_article_at: Optional[datetime] = None
    trend: Optional[SourceTrendInfo] = None

    model_config = ConfigDict(from_attributes=True)


class SourceSummaryResponse(BaseModel):
    total_sources: int
    active_sources: int
    total_articles: int
    avg_score: float
    last_update: Optional[datetime] = None


class NewsSourceBase(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    url: str = Field(max_length=500)
    rss_url: Optional[str] = Field(default=None, max_length=500)
    language: str = Field(default="en", max_length=10)
    country: Optional[str] = Field(default=None, max_length=100)
    is_active: bool = True


class NewsSourceCreate(NewsSourceBase):
    pass


class NewsSourceUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    url: Optional[str] = Field(default=None, max_length=500)
    rss_url: Optional[str] = Field(default=None, max_length=500)
    language: Optional[str] = Field(default=None, max_length=10)
    country: Optional[str] = Field(default=None, max_length=100)
    is_active: Optional[bool] = None


class NewsSourceResponse(NewsSourceBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ArticleBase(BaseModel):
    title: str = Field(min_length=1, max_length=500)
    url: str = Field(max_length=1000)
    content: Optional[str] = None
    summary: Optional[str] = None
    image_url: Optional[str] = Field(default=None, max_length=1000)
    published_at: datetime
    source_id: int


class ArticleCreate(ArticleBase):
    pass


class ArticleUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=500)
    content: Optional[str] = None
    summary: Optional[str] = None
    image_url: Optional[str] = Field(default=None, max_length=1000)
    sentiment_score: Optional[float] = Field(default=None, ge=-1.0, le=1.0)
    sentiment_label: Optional[SentimentLabel] = None
    sentiment_confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)


class ArticleResponse(ArticleBase):
    id: int
    author_id: Optional[int] = None
    sentiment_score: Optional[float] = None
    sentiment_label: Optional[SentimentLabel] = None
    sentiment_confidence: Optional[float] = None
    created_at: datetime
    updated_at: datetime
    source: Optional[NewsSourceResponse] = None

    model_config = ConfigDict(from_attributes=True)


class ArticleListResponse(BaseModel):
    items: list[ArticleResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class SentimentLogBase(BaseModel):
    article_id: int
    model_name: str = Field(max_length=100)
    raw_score: float = Field(ge=-1.0, le=1.0)
    label: SentimentLabel
    confidence: float = Field(ge=0.0, le=1.0)
    processing_time_ms: int

    model_config = ConfigDict(protected_namespaces=())


class SentimentLogCreate(SentimentLogBase):
    pass


class SentimentLogResponse(SentimentLogBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True, protected_namespaces=())


class SentimentStatsResponse(BaseModel):
    total_articles: int
    positive_count: int
    negative_count: int
    neutral_count: int
    positive_percentage: float
    negative_percentage: float
    neutral_percentage: float
    average_score: float


class SentimentTrendPoint(BaseModel):
    date: str
    sentiment_score: float
    positive: int
    negative: int
    neutral: int
    avg_score: float
    positive_avg_score: float = 0.0
    negative_avg_score: float = 0.0


class SentimentTrendResponse(BaseModel):
    date: str
    sentiment: float
    count: int
    positive: Optional[float] = None
    negative: Optional[float] = None


class AnalyticsSummaryResponse(BaseModel):
    currentIndex: int
    change: int
    positive: int
    negative: int
    neutral: int
    totalArticles: int = 0


class AnalyticsTopicResponse(BaseModel):
    topic: str
    index: int
    trend: int


class AnalyticsHeatmapPoint(BaseModel):
    date: str
    count: int
    avgScore: float


class AnalyticsSourceComparison(BaseModel):
    sourceName: str
    positive: int
    neutral: int
    negative: int


class SentimentBySource(BaseModel):
    source_id: int
    source_name: str
    total_articles: int
    positive_count: int
    negative_count: int
    neutral_count: int
    avg_score: float


class ScraperStatusResponse(BaseModel):
    is_running: bool
    last_run: Optional[datetime] = None
    last_run_status: Optional[str] = None
    articles_scraped: int = 0
    articles_processed: int = 0
    errors: list[str] = []


class HealthResponse(BaseModel):
    status: str
    timestamp: datetime
    version: str = "1.0.0"


class ConsentDocumentStatus(BaseModel):
    accepted: bool
    version: str
    accepted_at: Optional[str] = None


class ConsentStatusResponse(BaseModel):
    privacy_policy: ConsentDocumentStatus
    terms: ConsentDocumentStatus
    telegram_notifications: bool


class ConsentLogEntry(BaseModel):
    id: int
    consent_type: str
    action: str
    version: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ConsentLogListResponse(BaseModel):
    items: list[ConsentLogEntry]
    total: int
    page: int
    page_size: int
    total_pages: int


class TelegramConsentUpdate(BaseModel):
    enabled: bool


class ConsentWithdrawRequest(BaseModel):
    consent_type: str = Field(..., pattern=r"^[a-z_]+$")

class MarketObservationItem(BaseModel):
    observed_at: datetime
    value: float
    fetched_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class MarketIndicatorItem(BaseModel):
    symbol: str
    display_name: str
    category: MarketCategory
    unit: Optional[str] = None
    currency: Optional[str] = None
    latest_value: Optional[float] = None
    latest_observed_at: Optional[datetime] = None
    fetched_at: Optional[datetime] = None
    change_abs: Optional[float] = None
    change_pct: Optional[float] = None
    source_name: str
    source_url: Optional[str] = None
    is_official: bool = True
    is_available: bool = True
    error_message: Optional[str] = None
    history: list[MarketObservationItem] = []

    model_config = ConfigDict(from_attributes=True)


class MarketOverviewResponse(BaseModel):
    items: list[MarketIndicatorItem]
    updated_at: datetime


class MarketHistoryResponse(BaseModel):
    symbol: str
    display_name: str
    category: MarketCategory
    unit: Optional[str] = None
    currency: Optional[str] = None
    source_name: str
    source_url: Optional[str] = None
    observations: list[MarketObservationItem]
    period: str
