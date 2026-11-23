import argparse, asyncio, json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from app.models import Article
from app.config import get_settings
from app.services.sentiment import classify_title_rubert

async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--batch", type=int, default=50)
    ap.add_argument("--limit", type=int, default=1000)
    args = ap.parse_args()
    settings = get_settings()
    engine = create_async_engine(settings.DATABASE_URL)
    Session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with Session() as session:
        stmt = select(Article).limit(args.limit)
        res = await session.execute(stmt)
        arts = res.scalars().all()
        report = []
        for a in arts:
            text = a.content or a.title or ""
            label, conf = classify_title_rubert(text)
            report.append({"id": a.id, "old_label": a.sentiment_label.value if a.sentiment_label else None, "new_label": label, "confidence": conf})
            if args.apply and not args.dry_run:
                a.sentiment_label = None  # keep schema; mapping to enum left to caller
        if args.apply and not args.dry_run:
            await session.commit()
        Path("data/reports").mkdir(parents=True, exist_ok=True)
        Path("data/reports/reanalyze_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Processed {len(arts)} articles. dry_run={args.dry_run} apply={args.apply}")
    await engine.dispose()

if __name__ == "__main__":
    asyncio.run(main())
