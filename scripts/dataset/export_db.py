import argparse
import asyncio
import csv
import json
import os
import sys
from datetime import datetime
from pathlib import Path

# Allow running from repo root
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from app.models import Article, NewsSource, SentimentLabel
from app.config import get_settings


async def export(output: str, limit: int | None = None):
    settings = get_settings()
    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    rows = []
    async with async_session() as session:
        stmt = select(Article, NewsSource).join(NewsSource, Article.source_id == NewsSource.id)
        if limit:
            stmt = stmt.limit(limit)
        result = await session.execute(stmt)
        for article, source in result.all():
            rows.append({
                "article_id": article.id,
                "title": article.title,
                "content": article.content or "",
                "summary": article.summary or "",
                "url": article.url,
                "published_at": article.published_at.isoformat() if article.published_at else "",
                "source": source.name if source else "",
                "source_id": article.source_id,
                "sentiment_label": article.sentiment_label.value if article.sentiment_label else "",
                "sentiment_score": article.sentiment_score if article.sentiment_score is not None else "",
                "sentiment_confidence": article.sentiment_confidence if article.sentiment_confidence is not None else "",
                "author_id": article.author_id if article.author_id is not None else "",
                "created_at": article.created_at.isoformat() if article.created_at else "",
            })
    await engine.dispose()

    out = Path(output)
    out.parent.mkdir(parents=True, exist_ok=True)
    if output.endswith(".jsonl"):
        with open(out, "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
    else:
        with open(out, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else [])
            w.writeheader()
            for r in rows:
                w.writerow(r)
    print(f"Exported {len(rows)} articles to {out}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", default="data/raw/moodnews_export.csv")
    ap.add_argument("--limit", type=int, default=None)
    args = ap.parse_args()
    asyncio.run(export(args.output, args.limit))


if __name__ == "__main__":
    main()
