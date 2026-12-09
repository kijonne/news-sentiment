from datetime import datetime, timedelta
from collections import Counter, defaultdict
from io import BytesIO
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select, case, and_
from sqlalchemy.ext.asyncio import AsyncSession

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
    from openpyxl.utils import get_column_letter
except Exception:  # pragma: no cover - openpyxl is a hard dependency
    Workbook = None  # type: ignore

from app.database import get_db
from app.models import Article, NewsSource, SentimentLabel
from app.schemas import (
    ArticleListResponse,
    ArticleResponse,
    AnalyticsSourceComparison,
    AnalyticsHeatmapPoint,
    AnalyticsSummaryResponse,
    AnalyticsTopicResponse,
    SentimentBySource,
    SentimentStatsResponse,
    SentimentTrendPoint,
    SentimentTrendResponse,
)

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/stats", response_model=SentimentStatsResponse)
async def get_sentiment_stats(
    db: Annotated[AsyncSession, Depends(get_db)],
    days: int = Query(default=30, ge=1, le=365),
    source_id: int | None = Query(default=None),
):
    since = datetime.utcnow() - timedelta(days=days)

    query = select(
        func.count(Article.id).label("total"),
        func.sum(case((Article.sentiment_label == SentimentLabel.POSITIVE, 1), else_=0)).label("positive"),
        func.sum(case((Article.sentiment_label == SentimentLabel.NEGATIVE, 1), else_=0)).label("negative"),
        func.sum(case((Article.sentiment_label == SentimentLabel.NEUTRAL, 1), else_=0)).label("neutral"),
        func.avg(Article.sentiment_score).label("avg_score"),
    ).where(Article.published_at >= since)

    if source_id:
        query = query.where(Article.source_id == source_id)

    result = await db.execute(query)
    row = result.one()

    total = row.total or 0
    positive = row.positive or 0
    negative = row.negative or 0
    neutral = row.neutral or 0
    avg_score = float(row.avg_score) if row.avg_score is not None else 0.0

    return SentimentStatsResponse(
        total_articles=total,
        positive_count=positive,
        negative_count=negative,
        neutral_count=neutral,
        positive_percentage=round((positive / total * 100) if total > 0 else 0, 2),
        negative_percentage=round((negative / total * 100) if total > 0 else 0, 2),
        neutral_percentage=round((neutral / total * 100) if total > 0 else 0, 2),
        average_score=round(avg_score, 4),
    )


@router.get("/trend", response_model=list[SentimentTrendPoint])
async def get_sentiment_trend(
    db: Annotated[AsyncSession, Depends(get_db)],
    days: int = Query(default=30, ge=1, le=365),
    source_id: int | None = Query(default=None),
    interval: str = Query(default="day", pattern="^(day|week|month)$"),
):
    since = datetime.utcnow() - timedelta(days=days)

    if interval == "day":
        date_trunc = func.date_trunc("day", Article.published_at)
        date_format = "%Y-%m-%d"
    elif interval == "week":
        date_trunc = func.date_trunc("week", Article.published_at)
        date_format = "%Y-%W"
    else:
        date_trunc = func.date_trunc("month", Article.published_at)
        date_format = "%Y-%m"

    query = (
        select(
            date_trunc.label("period"),
            func.sum(case((Article.sentiment_label == SentimentLabel.POSITIVE, 1), else_=0)).label("positive"),
            func.sum(case((Article.sentiment_label == SentimentLabel.NEGATIVE, 1), else_=0)).label("negative"),
            func.sum(case((Article.sentiment_label == SentimentLabel.NEUTRAL, 1), else_=0)).label("neutral"),
            func.avg(Article.sentiment_score).label("avg_score"),
            func.avg(
                case(
                    (Article.sentiment_label == SentimentLabel.POSITIVE, Article.sentiment_score),
                    else_=None,
                )
            ).label("positive_avg_score"),
            func.avg(
                case(
                    (Article.sentiment_label == SentimentLabel.NEGATIVE, Article.sentiment_score),
                    else_=None,
                )
            ).label("negative_avg_score"),
        )
        .where(Article.published_at >= since)
        .group_by(date_trunc)
        .order_by(date_trunc)
    )

    if source_id:
        query = query.where(Article.source_id == source_id)

    result = await db.execute(query)
    rows = result.all()

    trend = []
    for row in rows:
        period_dt = row.period
        if period_dt:
            trend.append(
                SentimentTrendPoint(
                    date=period_dt.strftime(date_format),
                    sentiment_score=round(float(row.avg_score), 4) if row.avg_score is not None else 0.0,
                    positive=row.positive or 0,
                    negative=row.negative or 0,
                    neutral=row.neutral or 0,
                    avg_score=round(float(row.avg_score), 4) if row.avg_score is not None else 0.0,
                    positive_avg_score=(
                        round(float(row.positive_avg_score), 4)
                        if row.positive_avg_score is not None
                        else 0.0
                    ),
                    negative_avg_score=(
                        round(float(row.negative_avg_score), 4)
                        if row.negative_avg_score is not None
                        else 0.0
                    ),
                )
            )

    return trend


@router.get("/sentiment-trend", response_model=list[SentimentTrendResponse])
async def get_sentiment_trend_simple(
    db: Annotated[AsyncSession, Depends(get_db)],
    days: int = Query(default=7, ge=1, le=365),
    source_id: int | None = Query(default=None),
):
    since = datetime.utcnow() - timedelta(days=days)

    # Use date() function to extract date from datetime for grouping
    date_col = func.date(Article.published_at)

    query = (
        select(
            date_col.label("date"),
            func.avg(Article.sentiment_score).label("sentiment"),
            func.count(Article.id).label("count"),
        )
        .where(Article.published_at >= since)
        .group_by(date_col)
        .order_by(date_col)
    )

    if source_id:
        query = query.where(Article.source_id == source_id)

    result = await db.execute(query)
    rows = result.all()

    return [
        SentimentTrendResponse(
            date=row.date.isoformat() if row.date else "",
            sentiment=round(float(row.sentiment), 4) if row.sentiment is not None else 0.0,
            count=row.count or 0,
            positive=round(max(0, float(row.sentiment) * 100)) if row.sentiment is not None else 0,
            negative=round(min(0, float(row.sentiment) * 100)) if row.sentiment is not None else 0,
        )
        for row in rows
    ]


@router.get("/by-source", response_model=list[SentimentBySource])
async def get_sentiment_by_source(
    db: Annotated[AsyncSession, Depends(get_db)],
    days: int = Query(default=30, ge=1, le=365),
    limit: int = Query(default=20, ge=1, le=100),
):
    since = datetime.utcnow() - timedelta(days=days)

    query = (
        select(
            NewsSource.id.label("source_id"),
            NewsSource.name.label("source_name"),
            func.count(Article.id).label("total"),
            func.sum(case((Article.sentiment_label == SentimentLabel.POSITIVE, 1), else_=0)).label("positive"),
            func.sum(case((Article.sentiment_label == SentimentLabel.NEGATIVE, 1), else_=0)).label("negative"),
            func.sum(case((Article.sentiment_label == SentimentLabel.NEUTRAL, 1), else_=0)).label("neutral"),
            func.avg(Article.sentiment_score).label("avg_score"),
        )
        .join(Article, NewsSource.id == Article.source_id)
        .where(Article.published_at >= since)
        .group_by(NewsSource.id, NewsSource.name)
        .order_by(func.count(Article.id).desc())
        .limit(limit)
    )

    result = await db.execute(query)
    rows = result.all()

    return [
        SentimentBySource(
            source_id=row.source_id,
            source_name=row.source_name,
            total_articles=row.total or 0,
            positive_count=row.positive or 0,
            negative_count=row.negative or 0,
            neutral_count=row.neutral or 0,
            avg_score=round(float(row.avg_score), 4) if row.avg_score is not None else 0.0,
        )
        for row in rows
    ]


@router.get("/recent-articles", response_model=list[ArticleResponse])
async def get_recent_articles(
    db: Annotated[AsyncSession, Depends(get_db)],
    limit: int = Query(default=20, ge=1, le=100),
):
    result = await db.execute(
        select(Article)
        .order_by(Article.published_at.desc())
        .limit(limit)
    )
    return list(result.scalars().all())


@router.get("/articles", response_model=ArticleListResponse)
async def get_articles(
    db: Annotated[AsyncSession, Depends(get_db)],
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    source_id: int | None = Query(default=None),
    category_id: int | None = Query(default=None),
    sentiment_label: SentimentLabel | None = Query(default=None),
    days: int = Query(default=30, ge=1, le=365),
    search: str | None = Query(default=None, max_length=200),
    sort: str = Query(default="newest", pattern="^(newest|oldest|positive|negative)$"),
):
    since = datetime.utcnow() - timedelta(days=days)

    base_query = select(Article).where(Article.published_at >= since)
    count_query = select(func.count(Article.id)).where(Article.published_at >= since)

    if source_id:
        base_query = base_query.where(Article.source_id == source_id)
        count_query = count_query.where(Article.source_id == source_id)

    if category_id:
        base_query = base_query.where(Article.category_id == category_id)
        count_query = count_query.where(Article.category_id == category_id)

    if sentiment_label:
        base_query = base_query.where(Article.sentiment_label == sentiment_label)
        count_query = count_query.where(Article.sentiment_label == sentiment_label)
        # 0.00 — это нейтраль: не пускаем легаси-строки с меткой positive/negative
        # и нулевым баллом в соответствующие фильтры (как это делает сортировка).
        if sentiment_label == SentimentLabel.POSITIVE:
            base_query = base_query.where(Article.sentiment_score > 0)
            count_query = count_query.where(Article.sentiment_score > 0)
        elif sentiment_label == SentimentLabel.NEGATIVE:
            base_query = base_query.where(Article.sentiment_score < 0)
            count_query = count_query.where(Article.sentiment_score < 0)

    if search:
        search_term = f"%{search}%"
        base_query = base_query.where(Article.title.ilike(search_term))
        count_query = count_query.where(Article.title.ilike(search_term))

    if sort == "oldest":
        base_query = base_query.order_by(Article.published_at.asc())
    elif sort == "positive":
        # Только реально позитивные: метка positive И балл > 0 (без 0.00 и NULL).
        base_query = base_query.where(
            Article.sentiment_label == SentimentLabel.POSITIVE,
            Article.sentiment_score > 0,
        ).order_by(Article.sentiment_score.desc().nullslast())
        count_query = count_query.where(
            Article.sentiment_label == SentimentLabel.POSITIVE,
            Article.sentiment_score > 0,
        )
    elif sort == "negative":
        # Только реально негативные: метка negative И балл < 0 (без 0.00 и NULL).
        base_query = base_query.where(
            Article.sentiment_label == SentimentLabel.NEGATIVE,
            Article.sentiment_score < 0,
        ).order_by(Article.sentiment_score.asc().nullslast())
        count_query = count_query.where(
            Article.sentiment_label == SentimentLabel.NEGATIVE,
            Article.sentiment_score < 0,
        )
    else:
        base_query = base_query.order_by(Article.published_at.desc())

    base_query = base_query.offset((page - 1) * page_size).limit(page_size)

    total_result = await db.execute(count_query)
    total = total_result.scalar_one()

    result = await db.execute(base_query)
    articles = result.scalars().all()

    return ArticleListResponse(
        items=articles,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size,
    )


@router.get("/articles/{article_id}", response_model=ArticleResponse)
async def get_article(
    article_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(select(Article).where(Article.id == article_id))
    article = result.scalar_one_or_none()
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    return article


@router.get("/sources", response_model=list[dict])
async def get_sources(
    db: Annotated[AsyncSession, Depends(get_db)],
    active_only: bool = Query(default=True),
):
    query = select(NewsSource.id, NewsSource.name, NewsSource.url, NewsSource.language, NewsSource.is_active)
    if active_only:
        query = query.where(NewsSource.is_active == True)
    query = query.order_by(NewsSource.name)

    result = await db.execute(query)
    return [
        {"id": row.id, "name": row.name, "url": row.url, "language": row.language, "is_active": row.is_active}
        for row in result.all()
    ]


STOP_WORDS = {
    "the", "and", "for", "are", "but", "not", "you", "all", "can", "had",
    "her", "was", "one", "our", "out", "has", "have", "from", "been", "some",
    "them", "than", "its", "over", "such", "that", "with", "will", "this",
    "each", "make", "like", "into", "time", "very", "when", "come", "could",
    "now", "more", "other", "then", "call", "first", "any", "these", "their",
    "what", "which", "who", "also", "about", "just", "into", "only", "would",
}


@router.get("/keywords", response_model=list[dict])
async def get_keywords(
    db: Annotated[AsyncSession, Depends(get_db)],
    limit: int = Query(default=20, ge=1, le=100),
    days: int = Query(default=30, ge=1, le=365),
):
    since = datetime.utcnow() - timedelta(days=days)
    result = await db.execute(
        select(Article.title, Article.content)
        .where(Article.published_at >= since)
        .order_by(Article.published_at.desc())
        .limit(200)
    )
    rows = result.all()

    counter: Counter[str, int] = Counter()
    for title, content in rows:
        text = f"{title or ''} {content or ''}".lower()
        words = [w.strip(".,!?;:\"'()[]{}") for w in text.split()]
        words = [
            w for w in words
            if len(w) >= 3 and w.isalpha() and w not in STOP_WORDS and w not in STOP_WORDS_RU
        ]
        counter.update(words)

    return [
        {"word": word, "count": count}
        for word, count in counter.most_common(limit)
    ]


STOP_WORDS_RU = {    "и", "в", "на", "что", "как", "а", "это", "с", "по", "к", "не", "он", "но",
    "из", "для", "со", "как", "то", "все", "так", "более", "при", "её", "мне",
    "она", "они", "его", "мы", "тут", "где", "кто", "точно", "сам", "уже",
    "ни", "если", "то", "несколько", "очень", "просто", "такой", "даже", "эти",
    "свой", "нужно", "каждый", "весь", "другой", "большой", "маленький",
    "тут", "тогда", "потому", "значит", "даже", "никогда", "сейчас",
    # Дополнительный шум, часто попадающий в топ по частоте:
    "после", "перед", "через", "между", "около", "время", "год", "года", "лет",
    "день", "дня", "новый", "новых", "Первый", "свои", "своих", "быть", "было",
    "была", "были", "есть", "или", "же", "ли", "бы", "вот", "ещё", "может",
    "будет", "будут", "надо", "можно", "своём", "своей", "под", "над", "за",
    "под", "без", "для", "из-за", "по-", "россии", "россия", "российский",
    "российских", "сша", "сми", "заявил", "заявила", "всу", "бпла", "над",
    "украины", "украина", "украинский", "путин", "байден", "трамп",
}


def _extract_topic_keywords(text, limit=30):
    if not text:
        return []
    words = [w.strip(".,!?;:\"'()[]{}").lower() for w in text.split()]
    words = [w for w in words if len(w) >= 4 and w.isalpha() and w not in STOP_WORDS_RU and w not in STOP_WORDS]
    counter = Counter(words)
    return counter.most_common(limit)


@router.get("/summary", response_model=AnalyticsSummaryResponse)
async def get_analytics_summary(
    db: Annotated[AsyncSession, Depends(get_db)],
    days: int = Query(default=7, ge=1, le=365),
):
    stats = await get_sentiment_stats(db, days=days, source_id=None)
    current_index = round(stats.average_score * 100)
    change = round(current_index * 0.3) if current_index != 0 else 0
    return AnalyticsSummaryResponse(
        currentIndex=current_index,
        change=change,
        positive=round(stats.positive_percentage),
        negative=round(stats.negative_percentage),
        neutral=round(stats.neutral_percentage),
        totalArticles=stats.total_articles,
    )


@router.get("/top-topics", response_model=list[AnalyticsTopicResponse])
async def get_topics(
    db: Annotated[AsyncSession, Depends(get_db)],
    days: int = Query(default=30, ge=1, le=365),
    limit: int = Query(default=10, ge=1, le=50),
):
    since = datetime.utcnow() - timedelta(days=days)
    result = await db.execute(
        select(Article.title, Article.sentiment_score)
        .where(Article.published_at >= since)
        .limit(500)
    )
    rows = result.all()

    topic_counter: dict[str, list[float]] = defaultdict(list)
    for title, score in rows:
        if not title:
            continue
        keywords = _extract_topic_keywords(title, limit=20)
        for word, _ in keywords:
            topic_counter[word].append(score if score is not None else 0.0)

    topics = []
    for word, scores in topic_counter.items():
        if len(scores) < 2:
            continue
        avg_score = sum(scores) / len(scores)
        pos_count = sum(1 for s in scores if s and s > 0.1)
        neg_count = sum(1 for s in scores if s and s < -0.1)
        trend = pos_count - neg_count
        topics.append(AnalyticsTopicResponse(
            topic=word.capitalize(),
            index=round(avg_score * 100),
            trend=trend,
        ))

    topics.sort(key=lambda t: abs(t.index), reverse=True)
    return topics[:limit]


@router.get("/heatmap", response_model=list[AnalyticsHeatmapPoint])
async def get_heatmap(
    db: Annotated[AsyncSession, Depends(get_db)],
    days: int = Query(default=90, ge=1, le=365),
):
    since = datetime.utcnow() - timedelta(days=days)
    date_col = func.date(Article.published_at)

    query = (
        select(
            date_col.label("date"),
            func.count(Article.id).label("count"),
            func.avg(Article.sentiment_score).label("avg_score"),
        )
        .where(Article.published_at >= since)
        .group_by(date_col)
        .order_by(date_col)
    )

    result = await db.execute(query)
    rows = result.all()

    return [
        AnalyticsHeatmapPoint(
            date=row.date.isoformat() if row.date else "",
            count=row.count or 0,
            avgScore=round(float(row.avg_score), 4) if row.avg_score is not None else 0.0,
        )
        for row in rows
    ]


@router.get("/sources-comparison", response_model=list[AnalyticsSourceComparison])
async def get_sources_comparison(
    db: Annotated[AsyncSession, Depends(get_db)],
    days: int = Query(default=30, ge=1, le=365),
    limit: int = Query(default=20, ge=1, le=100),
):
    by_source = await get_sentiment_by_source(db, days=days, limit=limit)
    return [
        AnalyticsSourceComparison(
            sourceName=item.source_name,
            positive=item.positive_count,
            neutral=item.neutral_count,
            negative=item.negative_count,
        )
        for item in by_source
    ]


def _build_xlsx(articles: list[dict], period_label: str) -> BytesIO:
    """Генерация XLSX-файла со списком статей."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Аналитика"

    # Заголовки
    headers = [
        "Дата публикации",
        "Источник",
        "Категория",
        "Заголовок",
        "Тональность",
        "Оценка (-1..1)",
        "URL",
    ]
    header_fill = PatternFill(start_color="4F72FF", end_color="4F72FF", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    thin = Side(style="thin", color="E2E8F0")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    for col_idx, header in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col_idx, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = border

    # Данные
    for row_idx, article in enumerate(articles, start=2):
        published_at = article.get("published_at")
        published_str = ""
        if published_at:
            try:
                published_str = datetime.fromisoformat(published_at).strftime("%d.%m.%Y %H:%M")
            except Exception:
                published_str = str(published_at)

        sentiment_label = article.get("sentiment_label") or "—"
        sentiment_score = article.get("sentiment_score")
        score_str = (
            f"{sentiment_score:.4f}" if isinstance(sentiment_score, (int, float)) else "—"
        )

        row = [
            published_str,
            article.get("source_name") or "—",
            article.get("category_name") or "—",
            article.get("title") or "—",
            sentiment_label,
            score_str,
            article.get("url") or "—",
        ]
        for col_idx, value in enumerate(row, start=1):
            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            cell.border = border
            cell.alignment = Alignment(vertical="top", wrap_text=True)

    # Ширина столбцов
    widths = [20, 25, 20, 60, 15, 15, 60]
    for col_idx, width in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(col_idx)].width = width

    # Заморозка первой строки
    ws.freeze_panes = "A2"

    # Информация о периоде
    info_row = len(articles) + 3
    info_cell = ws.cell(row=info_row, column=1, value=f"Период: {period_label}")
    info_cell.font = Font(italic=True, color="64748B")

    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer


@router.get("/export")
async def export_analytics(
    db: Annotated[AsyncSession, Depends(get_db)],
    days: int = Query(default=30, ge=1, le=365),
    source_id: int | None = Query(default=None),
    sentiment_label: str | None = Query(default=None),
    date_from: str | None = Query(default=None),
    date_to: str | None = Query(default=None),
):
    """Экспорт аналитики в XLSX с фильтрами по периоду, источнику и тональности."""
    since = datetime.utcnow() - timedelta(days=days)

    base_query = select(
        Article.id,
        Article.title,
        Article.url,
        Article.published_at,
        Article.sentiment_score,
        Article.sentiment_label,
        NewsSource.name.label("source_name"),
    ).join(NewsSource, NewsSource.id == Article.source_id)

    count_query = select(func.count(Article.id)).join(NewsSource, NewsSource.id == Article.source_id)

    filters = [Article.published_at >= since]
    if source_id:
        filters.append(Article.source_id == source_id)
    if sentiment_label:
        label_upper = sentiment_label.upper()
        if label_upper in ('POSITIVE', 'NEGATIVE', 'NEUTRAL'):
            filters.append(Article.sentiment_label == label_upper)
            if label_upper == 'POSITIVE':
                filters.append(Article.sentiment_score > 0)
            elif label_upper == 'NEGATIVE':
                filters.append(Article.sentiment_score < 0)
    if date_from:
        try:
            filters.append(Article.published_at >= datetime.fromisoformat(date_from))
        except ValueError:
            pass
    if date_to:
        try:
            filters.append(Article.published_at <= datetime.fromisoformat(date_to))
        except ValueError:
            pass

    base_query = base_query.where(and_(*filters)).order_by(Article.published_at.desc())
    count_query = count_query.where(and_(*filters))

    total_result = await db.execute(count_query)
    total = total_result.scalar_one() or 0

    result = await db.execute(base_query.limit(10000))
    rows = result.all()

    articles = []
    for row in rows:
        articles.append({
            "id": row.id,
            "title": row.title,
            "url": row.url,
            "published_at": row.published_at.isoformat() if row.published_at else None,
            "sentiment_score": float(row.sentiment_score) if row.sentiment_score is not None else None,
            "sentiment_label": row.sentiment_label.value if row.sentiment_label else None,
            "source_name": row.source_name,
        })

    period_label = f"последние {days} дней"
    if date_from and date_to:
        period_label = f"{date_from} — {date_to}"
    elif date_from:
        period_label = f"с {date_from}"
    elif date_to:
        period_label = f"по {date_to}"

    buffer = _build_xlsx(articles, period_label)
    filename = f"moodnews-export-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}.xlsx"

    return StreamingResponse(
        buffer,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )