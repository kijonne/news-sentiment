from datetime import datetime
from enum import Enum as PyEnum
from sqlalchemy import (
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    Numeric,
    Boolean,
    func,
    CheckConstraint,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class SentimentLabel(str, PyEnum):
    POSITIVE = "positive"
    NEUTRAL = "neutral"
    NEGATIVE = "negative"


class UserArticleType(str, PyEnum):
    ARTICLE = "article"
    REVIEW = "review"
    CRITIQUE = "critique"


class UserArticleStatus(str, PyEnum):
    DRAFT = "draft"
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class ComplaintStatus(str, PyEnum):
    NEW = "new"
    IN_REVIEW = "in_review"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


class Role(Base):
    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)

    users: Mapped[list["User"]] = relationship(back_populates="role_rel", lazy="selectin")


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    avatar_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    
    role_id: Mapped[int] = mapped_column(ForeignKey("roles.id", ondelete="RESTRICT"), nullable=False)
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)
    
    privacy_policy_accepted: Mapped[bool] = mapped_column(default=False, nullable=False)
    privacy_policy_version: Mapped[str] = mapped_column(String(20), default="", nullable=False)
    privacy_policy_accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    terms_accepted: Mapped[bool] = mapped_column(default=False, nullable=False)
    terms_version: Mapped[str] = mapped_column(String(20), default="", nullable=False)
    terms_accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    password_changed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    role_rel: Mapped["Role"] = relationship(back_populates="users", lazy="selectin")
    articles: Mapped[list["Article"]] = relationship(back_populates="author", lazy="selectin")
    consent_logs: Mapped[list["ConsentLog"]] = relationship(back_populates="user", lazy="selectin")
    user_articles: Mapped[list["UserArticle"]] = relationship(back_populates="author", lazy="selectin", foreign_keys="UserArticle.author_id")
    moderated_articles: Mapped[list["UserArticle"]] = relationship(back_populates="moderator", lazy="selectin", foreign_keys="UserArticle.moderator_id")
    comments: Mapped[list["Comment"]] = relationship(back_populates="user", lazy="selectin")
    likes: Mapped[list["Like"]] = relationship(back_populates="user", lazy="selectin")
    favorites: Mapped[list["Favorite"]] = relationship(back_populates="user", lazy="selectin", cascade="all, delete-orphan")
    complaints: Mapped[list["Complaint"]] = relationship(back_populates="user", lazy="selectin", foreign_keys="Complaint.user_id")
    moderated_complaints: Mapped[list["Complaint"]] = relationship(back_populates="moderator", lazy="selectin", foreign_keys="Complaint.moderator_id")

    @property
    def name(self) -> str | None:
        return self.full_name

    @property
    def avatarUrl(self) -> str | None:
        return self.avatar_url

    @property
    def privacyPolicyAccepted(self) -> bool:
        return self.privacy_policy_accepted

    @property
    def privacyPolicyVersion(self) -> str | None:
        return self.privacy_policy_version

    @property
    def privacyPolicyAcceptedAt(self) -> datetime | None:
        return self.privacy_policy_accepted_at

    @property
    def termsAccepted(self) -> bool:
        return self.terms_accepted

    @property
    def termsVersion(self) -> str | None:
        return self.terms_version

    @property
    def termsAcceptedAt(self) -> datetime | None:
        return self.terms_accepted_at

    @property
    def role(self) -> str:
        return self.role_rel.name if self.role_rel else "authorized"


class ConsentLog(Base):
    __tablename__ = "consent_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    consent_type: Mapped[str] = mapped_column(String(50), nullable=False)
    action: Mapped[str] = mapped_column(String(50), nullable=False)
    version: Mapped[str] = mapped_column(String(20), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    user: Mapped["User"] = relationship(back_populates="consent_logs", lazy="selectin")

    __table_args__ = (
        Index("ix_consent_logs_user", "user_id", "created_at"),
        Index("ix_consent_logs_user_type_created", "user_id", "consent_type", "created_at"),
    )


class NewsSource(Base):
    __tablename__ = "news_sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    url: Mapped[str] = mapped_column(String(500), unique=True, nullable=False)
    rss_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    language: Mapped[str] = mapped_column(String(10), default="ru", nullable=False)
    country: Mapped[str | None] = mapped_column(String(100), nullable=True)
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    articles: Mapped[list["Article"]] = relationship(back_populates="source", lazy="selectin")


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    slug: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    articles: Mapped[list["Article"]] = relationship(back_populates="category", lazy="selectin")
    user_articles: Mapped[list["UserArticle"]] = relationship(back_populates="category", lazy="selectin")


class Article(Base):
    __tablename__ = "articles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    url: Mapped[str] = mapped_column(String(1000), unique=True, nullable=False, index=True)
    content: Mapped[str | None] = mapped_column(Text, nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    image_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)

    author_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("news_sources.id", ondelete="RESTRICT"), nullable=False, index=True)
    category_id: Mapped[int | None] = mapped_column(ForeignKey("categories.id", ondelete="SET NULL"), nullable=True, index=True)

    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)

    sentiment_score: Mapped[float | None] = mapped_column(Numeric(5, 4), nullable=True, index=True)
    sentiment_label: Mapped[SentimentLabel | None] = mapped_column(
        Enum(SentimentLabel, name="sentiment_label", create_constraint=False), nullable=True, index=True
    )
    sentiment_confidence: Mapped[float | None] = mapped_column(Numeric(5, 4), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    author: Mapped["User"] = relationship(back_populates="articles", lazy="selectin")
    source: Mapped["NewsSource"] = relationship(back_populates="articles", lazy="selectin")
    category: Mapped["Category"] = relationship(back_populates="articles", lazy="selectin")
    sentiment_analyses: Mapped[list["SentimentAnalysis"]] = relationship(back_populates="article", lazy="selectin", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_articles_published_sentiment", "published_at", "sentiment_label"),
        Index("ix_articles_source_published", "source_id", "published_at"),
        CheckConstraint("sentiment_score IS NULL OR (sentiment_score >= -1 AND sentiment_score <= 1)", name="articles_sentiment_score_check"),
        CheckConstraint("sentiment_confidence IS NULL OR (sentiment_confidence >= 0 AND sentiment_confidence <= 1)", name="articles_sentiment_confidence_check"),
    )


class UserArticle(Base):
    __tablename__ = "user_articles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    title: Mapped[str] = mapped_column(String(500), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    url: Mapped[str | None] = mapped_column(String(1000), unique=True, nullable=True)
    image_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    tags: Mapped[str | None] = mapped_column(String(500), nullable=True)

    type: Mapped[UserArticleType] = mapped_column(
        Enum(UserArticleType, name="user_article_type", create_constraint=False), nullable=False
    )
    status: Mapped[UserArticleStatus] = mapped_column(
        Enum(UserArticleStatus, name="user_article_status", create_constraint=False), nullable=False, default=UserArticleStatus.DRAFT, index=True
    )

    category_id: Mapped[int | None] = mapped_column(ForeignKey("categories.id", ondelete="SET NULL"), nullable=True, index=True)
    moderator_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    moderation_comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    moderated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    sentiment_score: Mapped[float | None] = mapped_column(Numeric(5, 4), nullable=True)
    sentiment_label: Mapped[SentimentLabel | None] = mapped_column(
        Enum(SentimentLabel, name="sentiment_label", create_constraint=False), nullable=True
    )
    sentiment_confidence: Mapped[float | None] = mapped_column(Numeric(5, 4), nullable=True)

    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    author: Mapped["User"] = relationship(back_populates="user_articles", lazy="selectin", foreign_keys=[author_id])
    moderator: Mapped["User | None"] = relationship(back_populates="moderated_articles", lazy="selectin", foreign_keys=[moderator_id])
    category: Mapped["Category | None"] = relationship(back_populates="user_articles", lazy="selectin")
    comments: Mapped[list["Comment"]] = relationship(back_populates="user_article", lazy="selectin", cascade="all, delete-orphan")
    likes: Mapped[list["Like"]] = relationship(back_populates="user_article", lazy="selectin", cascade="all, delete-orphan")
    favorites: Mapped[list["Favorite"]] = relationship(back_populates="user_article", lazy="selectin", cascade="all, delete-orphan")
    complaints: Mapped[list["Complaint"]] = relationship(back_populates="user_article", lazy="selectin", cascade="all, delete-orphan")
    sentiment_analyses: Mapped[list["SentimentAnalysis"]] = relationship(back_populates="user_article", lazy="selectin", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_user_articles_status_published", "status", "published_at"),
        CheckConstraint("sentiment_score IS NULL OR (sentiment_score >= -1 AND sentiment_score <= 1)", name="user_articles_sentiment_score_check"),
        CheckConstraint("sentiment_confidence IS NULL OR (sentiment_confidence >= 0 AND sentiment_confidence <= 1)", name="user_articles_sentiment_confidence_check"),
    )

    @property
    def likes_count(self) -> int:
        return len(self.likes) if self.likes is not None else 0

    @property
    def comments_count(self) -> int:
        if not self.comments:
            return 0
        return sum(1 for c in self.comments if c.deleted_at is None)


class Comment(Base):
    __tablename__ = "comments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    user_article_id: Mapped[int] = mapped_column(ForeignKey("user_articles.id", ondelete="CASCADE"), nullable=False, index=True)

    content: Mapped[str] = mapped_column(Text, nullable=False)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    user: Mapped["User"] = relationship(back_populates="comments", lazy="selectin")
    user_article: Mapped["UserArticle"] = relationship(back_populates="comments", lazy="selectin")

    @property
    def author(self) -> "User":
        return self.user


class Like(Base):
    __tablename__ = "likes"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    user_article_id: Mapped[int] = mapped_column(ForeignKey("user_articles.id", ondelete="CASCADE"), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    user: Mapped["User"] = relationship(back_populates="likes", lazy="selectin")
    user_article: Mapped["UserArticle"] = relationship(back_populates="likes", lazy="selectin")

    __table_args__ = (
        Index("ix_likes_user_article_id", "user_article_id"),
    )


class Favorite(Base):
    __tablename__ = "favorites"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    user_article_id: Mapped[int] = mapped_column(ForeignKey("user_articles.id", ondelete="CASCADE"), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    user: Mapped["User"] = relationship(back_populates="favorites", lazy="selectin")
    user_article: Mapped["UserArticle"] = relationship(back_populates="favorites", lazy="selectin")

    __table_args__ = (
        Index("ix_favorites_user_article_id", "user_article_id"),
    )


class Complaint(Base):
    __tablename__ = "complaints"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    article_id: Mapped[int | None] = mapped_column(ForeignKey("articles.id", ondelete="CASCADE"), nullable=True)
    user_article_id: Mapped[int | None] = mapped_column(ForeignKey("user_articles.id", ondelete="CASCADE"), nullable=True)

    reason: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[ComplaintStatus] = mapped_column(
        Enum(ComplaintStatus, name="complaint_status", create_constraint=False), nullable=False, default=ComplaintStatus.NEW, index=True
    )

    moderator_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    resolution: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped["User"] = relationship(back_populates="complaints", lazy="selectin", foreign_keys=[user_id])
    article: Mapped["Article | None"] = relationship(lazy="selectin")
    user_article: Mapped["UserArticle | None"] = relationship(back_populates="complaints", lazy="selectin")
    moderator: Mapped["User | None"] = relationship(back_populates="moderated_complaints", lazy="selectin", foreign_keys=[moderator_id])

    __table_args__ = (
        CheckConstraint("((article_id IS NOT NULL)::int + (user_article_id IS NOT NULL)::int) = 1", name="complaints_one_target_check"),
    )


class ScrapingLog(Base):
    __tablename__ = "scraping_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    source_id: Mapped[int | None] = mapped_column(ForeignKey("news_sources.id", ondelete="SET NULL"), nullable=True, index=True)

    status: Mapped[str] = mapped_column(String(30), nullable=False, index=True)

    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    articles_found: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    articles_created: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    source: Mapped["NewsSource | None"] = relationship(lazy="selectin")

    __table_args__ = (
        CheckConstraint("articles_found >= 0", name="scraping_logs_articles_found_check"),
        CheckConstraint("articles_created >= 0", name="scraping_logs_articles_created_check"),
        CheckConstraint("finished_at IS NULL OR finished_at >= started_at", name="scraping_logs_finished_at_check"),
    )


class CurrencyRate(Base):
    __tablename__ = "currency_rates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    currency_code: Mapped[str] = mapped_column(String(3), nullable=False)
    rate: Mapped[float] = mapped_column(Numeric(18, 8), nullable=False)
    rate_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)  # stored as date
    source: Mapped[str] = mapped_column(String(100), nullable=False, default="CBR")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        UniqueConstraint("currency_code", "rate_date", name="ix_currency_rates_currency_code_rate_date"),
        Index("ix_currency_rates_rate_date", "rate_date"),
        CheckConstraint("rate > 0", name="currency_rates_rate_check"),
    )


class SentimentAnalysis(Base):
    __tablename__ = "sentiment_analysis"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    article_id: Mapped[int | None] = mapped_column(ForeignKey("articles.id", ondelete="CASCADE"), nullable=True, index=True)
    user_article_id: Mapped[int | None] = mapped_column(ForeignKey("user_articles.id", ondelete="CASCADE"), nullable=True, index=True)

    model_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    model_version: Mapped[str | None] = mapped_column(String(100), nullable=True)

    sentiment_score: Mapped[float] = mapped_column(Numeric(5, 4), nullable=False)
    sentiment_label: Mapped[SentimentLabel] = mapped_column(
        Enum(SentimentLabel, name="sentiment_label", create_constraint=False), nullable=False
    )
    confidence: Mapped[float | None] = mapped_column(Numeric(5, 4), nullable=True)

    is_current: Mapped[bool] = mapped_column(default=True, nullable=False, index=True)
    analyzed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )

    article: Mapped["Article | None"] = relationship(back_populates="sentiment_analyses", lazy="selectin")
    user_article: Mapped["UserArticle | None"] = relationship(back_populates="sentiment_analyses", lazy="selectin")

    __table_args__ = (
        CheckConstraint("((article_id IS NOT NULL)::int + (user_article_id IS NOT NULL)::int) = 1", name="sentiment_analysis_one_target_check"),
        CheckConstraint("sentiment_score >= -1 AND sentiment_score <= 1", name="sentiment_analysis_score_check"),
        CheckConstraint("confidence IS NULL OR (confidence >= 0 AND confidence <= 1)", name="sentiment_analysis_confidence_check"),
    )


class RefreshToken(Base):
    """Серверная сессия (refresh-токен). Хранится только хеш токена."""

    __tablename__ = "refresh_tokens"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # SHA-256 хеш непрозрачного refresh-токена (открытый токен НЕ хранится).
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    # Идентификатор цепочки ротации (UUID): все токены одной сессии.
    family_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    replaced_by: Mapped[int | None] = mapped_column(
        ForeignKey("refresh_tokens.id", ondelete="SET NULL"), nullable=True
    )
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped["User"] = relationship(lazy="selectin")

    __table_args__ = (
        Index("ix_refresh_tokens_user_revoked", "user_id", "revoked_at"),
        Index("ix_refresh_tokens_family", "family_id"),
    )
