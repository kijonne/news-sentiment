from datetime import datetime, date
from typing import Optional, Literal
from pydantic import BaseModel, EmailStr, Field, ConfigDict, field_validator
from app.models import SentimentLabel, UserArticleType, UserArticleStatus, ComplaintStatus
from app.validation import contains_dangerous, is_meaningless_title, meaningful_letter_count, is_valid_http_url


class CommunityPostBase(BaseModel):
    title: str = Field(min_length=1, max_length=500)
    excerpt: Optional[str] = Field(default=None, max_length=500)
    content: str = Field(min_length=1, max_length=100000)
    image_url: Optional[str] = Field(default=None, max_length=1000)
    tags: Optional[str] = Field(default=None, max_length=500)

    @field_validator("title")
    @classmethod
    def _check_title(cls, value: str) -> str:
        if contains_dangerous(value):
            raise ValueError("Заголовок содержит недопустимые символы или конструкции")
        if is_meaningless_title(value):
            raise ValueError(
                "Заголовок должен быть осмысленным: минимум 3 буквы, "
                "а не набор повторяющихся символов"
            )
        return value

    @field_validator("content")
    @classmethod
    def _check_content(cls, value: str) -> str:
        if contains_dangerous(value):
            raise ValueError("Текст публикации содержит недопустимые конструкции")
        return value

    @field_validator("excerpt", "tags")
    @classmethod
    def _check_optional(cls, value: Optional[str]) -> Optional[str]:
        if value and contains_dangerous(value):
            raise ValueError("Поле содержит недопустимые конструкции")
        return value


class CommunityPostCreate(CommunityPostBase):
    status: Optional[UserArticleStatus] = UserArticleStatus.PENDING


class CommunityPostUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=500)
    excerpt: Optional[str] = Field(default=None, max_length=500)
    content: Optional[str] = None
    image_url: Optional[str] = Field(default=None, max_length=1000)
    tags: Optional[str] = Field(default=None, max_length=500)
    status: Optional[UserArticleStatus] = None

    @field_validator("title")
    @classmethod
    def _check_title(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return value
        if contains_dangerous(value):
            raise ValueError("Заголовок содержит недопустимые символы или конструкции")
        if is_meaningless_title(value):
            raise ValueError(
                "Заголовок должен быть осмысленным: минимум 3 буквы, "
                "а не набор повторяющихся символов"
            )
        return value

    @field_validator("content")
    @classmethod
    def _check_content(cls, value: Optional[str]) -> Optional[str]:
        if value and contains_dangerous(value):
            raise ValueError("Текст публикации содержит недопустимые конструкции")
        return value


class CommunityPostModerate(BaseModel):
    """Moderation decision for a community post."""
    action: Literal["approve", "reject"]
    comment: Optional[str] = Field(default=None, max_length=2000)


class CommunityPostAuthor(BaseModel):
    id: int
    name: Optional[str] = None
    avatarUrl: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class CommunityPostResponse(BaseModel):
    id: int
    title: str
    slug: Optional[str] = None
    # В модели UserArticle поле называется ``summary``; на фронтенде и в
    # контракте API оно известно как ``excerpt``. Читаем значение из
    # ``summary`` (from_attributes), а отдаём под именем ``excerpt``.
    excerpt: Optional[str] = Field(default=None, validation_alias="summary")
    content: str
    image_url: Optional[str] = None
    tags: Optional[str] = None
    status: UserArticleStatus
    author_id: int
    published_at: Optional[datetime] = None
    views_count: int = 0
    likes_count: int = 0
    comments_count: int = 0
    is_featured: bool = False
    is_liked: bool = False
    is_bookmarked: bool = False
    created_at: datetime
    updated_at: datetime
    author: Optional[CommunityPostAuthor] = None

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class CommunityPostListResponse(BaseModel):
    items: list[CommunityPostResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


# ============================================================
# AUTH SCHEMAS
# ============================================================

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


class PasswordChange(BaseModel):
    old_password: str = Field(min_length=8, max_length=100)
    new_password: str = Field(min_length=8, max_length=100)


class UserInDB(UserBase):
    id: int
    name: Optional[str] = None
    avatar_url: Optional[str] = None
    role_id: int
    is_active: bool
    created_at: datetime
    privacy_policy_accepted: bool = False
    privacy_policy_version: str = ""
    privacy_policy_accepted_at: Optional[datetime] = None
    terms_accepted: bool = False
    terms_version: str = ""
    terms_accepted_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class UserResponse(UserInDB):
    role: str = "authorized"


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

    model_config = ConfigDict(from_attributes=True)


class ProfileUpdate(BaseModel):
    name: Optional[str] = Field(default=None, max_length=255)
    email: Optional[EmailStr] = None


# ============================================================
# ROLE SCHEMAS
# ============================================================

class RoleResponse(BaseModel):
    id: int
    name: str

    model_config = ConfigDict(from_attributes=True)


# ============================================================
# CATEGORY SCHEMAS
# ============================================================

class CategoryBase(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    slug: str = Field(min_length=1, max_length=100)


class CategoryCreate(CategoryBase):
    pass


class CategoryUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    slug: Optional[str] = Field(default=None, min_length=1, max_length=100)


class CategoryResponse(CategoryBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CategoryListResponse(BaseModel):
    items: list[CategoryResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


# ============================================================
# NEWS SOURCE SCHEMAS
# ============================================================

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
    language: str = Field(default="ru", max_length=10)
    country: Optional[str] = Field(default=None, max_length=100)
    is_active: bool = True

    @field_validator("url")
    @classmethod
    def _check_url(cls, value: str) -> str:
        if not is_valid_http_url(value):
            raise ValueError("URL должен быть абсолютной http(s)-ссылкой")
        return value

    @field_validator("rss_url")
    @classmethod
    def _check_rss_url(cls, value: Optional[str]) -> Optional[str]:
        if value is not None and not is_valid_http_url(value):
            raise ValueError("RSS URL должен быть абсолютной http(s)-ссылкой")
        return value


class NewsSourceCreate(NewsSourceBase):
    pass


class NewsSourceUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    url: Optional[str] = Field(default=None, max_length=500)
    rss_url: Optional[str] = Field(default=None, max_length=500)
    language: Optional[str] = Field(default=None, max_length=10)
    country: Optional[str] = Field(default=None, max_length=100)
    is_active: Optional[bool] = None

    @field_validator("url")
    @classmethod
    def _check_url(cls, value: Optional[str]) -> Optional[str]:
        if value is not None and not is_valid_http_url(value):
            raise ValueError("URL должен быть абсолютной http(s)-ссылкой")
        return value

    @field_validator("rss_url")
    @classmethod
    def _check_rss_url(cls, value: Optional[str]) -> Optional[str]:
        if value is not None and not is_valid_http_url(value):
            raise ValueError("RSS URL должен быть абсолютной http(s)-ссылкой")
        return value


class NewsSourceResponse(NewsSourceBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ============================================================
# ARTICLE SCHEMAS
# ============================================================

class ArticleBase(BaseModel):
    title: str = Field(min_length=1, max_length=500)
    url: str = Field(max_length=1000)
    content: Optional[str] = None
    summary: Optional[str] = None
    image_url: Optional[str] = Field(default=None, max_length=1000)
    published_at: datetime
    source_id: int
    category_id: Optional[int] = None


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
    category_id: Optional[int] = None


class ArticleResponse(ArticleBase):
    id: int
    author_id: Optional[int] = None
    sentiment_score: Optional[float] = None
    sentiment_label: Optional[SentimentLabel] = None
    sentiment_confidence: Optional[float] = None
    created_at: datetime
    updated_at: datetime
    source: Optional[NewsSourceResponse] = None
    category: Optional[CategoryResponse] = None

    model_config = ConfigDict(from_attributes=True)


class ArticleListResponse(BaseModel):
    items: list[ArticleResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


# ============================================================
# SENTIMENT ANALYSIS SCHEMAS
# ============================================================

class SentimentAnalysisBase(BaseModel):
    article_id: Optional[int] = None
    user_article_id: Optional[int] = None
    model_name: str = Field(max_length=255)
    model_version: Optional[str] = Field(default=None, max_length=100)
    sentiment_score: float = Field(ge=-1.0, le=1.0)
    sentiment_label: SentimentLabel
    confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)

    model_config = ConfigDict(protected_namespaces=())


class SentimentAnalysisCreate(SentimentAnalysisBase):
    pass


class SentimentAnalysisResponse(SentimentAnalysisBase):
    id: int
    is_current: bool
    analyzed_at: datetime
    article: Optional[ArticleResponse] = None
    user_article: Optional["UserArticleResponse"] = None

    model_config = ConfigDict(from_attributes=True, protected_namespaces=())


class SentimentAnalysisListResponse(BaseModel):
    items: list[SentimentAnalysisResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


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


# ============================================================
# USER ARTICLE SCHEMAS (Community)
# ============================================================

class UserArticleBase(BaseModel):
    title: str = Field(min_length=1, max_length=500)
    content: str = Field(min_length=1, max_length=100000)
    summary: Optional[str] = Field(default=None, max_length=2000)
    url: Optional[str] = Field(default=None, max_length=1000)
    type: UserArticleType = UserArticleType.ARTICLE
    category_id: Optional[int] = None


class UserArticleCreate(UserArticleBase):
    status: UserArticleStatus = UserArticleStatus.PENDING


class UserArticleUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=500)
    content: Optional[str] = None
    summary: Optional[str] = None
    url: Optional[str] = Field(default=None, max_length=1000)
    type: Optional[UserArticleType] = None
    status: Optional[UserArticleStatus] = None
    category_id: Optional[int] = None
    moderation_comment: Optional[str] = None


class UserArticleAuthor(BaseModel):
    id: int
    name: Optional[str] = None
    avatarUrl: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class UserArticleResponse(UserArticleBase):
    id: int
    author_id: int
    status: UserArticleStatus
    category_id: Optional[int] = None
    moderator_id: Optional[int] = None
    moderation_comment: Optional[str] = None
    moderated_at: Optional[datetime] = None
    sentiment_score: Optional[float] = None
    sentiment_label: Optional[SentimentLabel] = None
    sentiment_confidence: Optional[float] = None
    published_at: Optional[datetime] = None
    deleted_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    author: Optional[UserArticleAuthor] = None
    category: Optional[CategoryResponse] = None
    moderator: Optional[UserArticleAuthor] = None

    model_config = ConfigDict(from_attributes=True)


class UserArticleListResponse(BaseModel):
    items: list[UserArticleResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


# ============================================================
# COMMENT SCHEMAS
# ============================================================

class CommentBase(BaseModel):
    content: str = Field(min_length=1, max_length=2000)

    @field_validator("content")
    @classmethod
    def _check_content(cls, value: str) -> str:
        if contains_dangerous(value):
            raise ValueError("Комментарий содержит недопустимые конструкции")
        if meaningful_letter_count(value) < 2:
            raise ValueError("Комментарий должен содержать хотя бы 2 буквы")
        return value


class CommentCreate(CommentBase):
    user_article_id: int


class CommentUpdate(BaseModel):
    content: Optional[str] = None


class CommentResponse(CommentBase):
    id: int
    user_id: int
    user_article_id: int
    deleted_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    author: Optional[UserArticleAuthor] = None

    model_config = ConfigDict(from_attributes=True)


class CommentListResponse(BaseModel):
    items: list[CommentResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


# ============================================================
# LIKE SCHEMAS
# ============================================================

class LikeCreate(BaseModel):
    user_article_id: int


class LikeResponse(BaseModel):
    user_id: int
    user_article_id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ============================================================
# FAVORITE SCHEMAS
# ============================================================

class FavoriteCreate(BaseModel):
    user_article_id: int


class FavoriteResponse(BaseModel):
    user_id: int
    user_article_id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ============================================================
# COMPLAINT SCHEMAS
# ============================================================

class ComplaintBase(BaseModel):
    reason: str = Field(min_length=1, max_length=2000)


class ComplaintCreate(ComplaintBase):
    article_id: Optional[int] = None
    user_article_id: Optional[int] = None


class ComplaintUpdate(BaseModel):
    status: Optional[ComplaintStatus] = None
    resolution: Optional[str] = None


class ComplaintResponse(ComplaintBase):
    id: int
    user_id: int
    article_id: Optional[int] = None
    user_article_id: Optional[int] = None
    status: ComplaintStatus
    moderator_id: Optional[int] = None
    resolution: Optional[str] = None
    created_at: datetime
    resolved_at: Optional[datetime] = None
    author: Optional[UserArticleAuthor] = None
    moderator: Optional[UserArticleAuthor] = None

    model_config = ConfigDict(from_attributes=True)


class ComplaintListResponse(BaseModel):
    items: list[ComplaintResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


# ============================================================
# SCRAPING LOG SCHEMAS
# ============================================================

class ScrapingLogResponse(BaseModel):
    id: int
    source_id: Optional[int] = None
    status: str
    started_at: datetime
    finished_at: Optional[datetime] = None
    articles_found: int
    articles_created: int
    error_message: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ScrapingLogListResponse(BaseModel):
    items: list[ScrapingLogResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


# ============================================================
# CURRENCY RATE SCHEMAS
# ============================================================

class CurrencyRateBase(BaseModel):
    currency_code: str = Field(min_length=3, max_length=3)
    rate: float = Field(gt=0)
    rate_date: date
    source: str = "CBR"


class CurrencyRateCreate(CurrencyRateBase):
    pass


class CurrencyRateResponse(CurrencyRateBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CurrencyRateListResponse(BaseModel):
    items: list[CurrencyRateResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class CurrencyRateLatestResponse(BaseModel):
    currency_code: str
    rate: float
    rate_date: date
    source: str


class CurrencyRatesOverviewResponse(BaseModel):
    rates: list[CurrencyRateLatestResponse]
    updated_at: datetime


# ============================================================
# SCRAPER SCHEMAS
# ============================================================

class ScraperStatusResponse(BaseModel):
    is_running: bool
    last_run: Optional[datetime] = None
    last_run_status: Optional[str] = None
    articles_scraped: int = 0
    articles_processed: int = 0
    errors: list[str] = []


# ============================================================
# HEALTH SCHEMAS
# ============================================================

class HealthResponse(BaseModel):
    status: str
    timestamp: datetime
    version: str = "1.0.0"


# ============================================================
# CONSENT SCHEMAS
# ============================================================

class ConsentDocumentStatus(BaseModel):
    accepted: bool
    version: str
    accepted_at: Optional[str] = None


class ConsentStatusResponse(BaseModel):
    privacy_policy: ConsentDocumentStatus
    terms: ConsentDocumentStatus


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


# Forward reference resolution
UserArticleResponse.model_rebuild()
