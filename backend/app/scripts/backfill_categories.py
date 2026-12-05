"""Безопасное заполнение category_id для существующих статей.

Режимы:
  --dry-run   (по умолчанию) — только показывает статистику классификации,
              не изменяет БД.
  --apply     — реально записывает category_id для статей, где classifier
              вернул категорию с достаточной уверенностью. Статьи, у которых
              category_id уже задан, не перезаписываются.

Никогда не изменяет текст, заголовки, тональность и прочие данные статей.
Откат возможен стандартными средствами БД (транзакция отменяется при ошибке).
"""

import argparse
import asyncio
import sys
from collections import Counter
from typing import Optional

sys.path.insert(0, "/home/lina/news-sentiment/backend")

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Article, Category
from app.services.classifier import classify


async def backfill(apply: bool = False) -> None:
    async for db in get_db():
        # Загружаем справочник категорий (slug -> id)
        result = await db.execute(select(Category))
        categories = {c.slug: c.id for c in result.scalars().all()}

        # Берём только статьи без категории
        result = await db.execute(
            select(Article.id, Article.title, Article.summary, Article.content)
            .where(Article.category_id.is_(None))
            .order_by(Article.id)
        )
        rows = result.all()

        total = len(rows)
        classified: Counter = Counter()
        examples: dict[str, list[tuple[int, str]]] = {k: [] for k in categories}
        skipped_already = 0

        print(f"Всего статей без category_id: {total}")
        print(f"Категорий в справочнике: {len(categories)}")
        print()

        updates: list[tuple[int, Optional[int]]] = []

        for row in rows:
            article_id, title, summary, content = row
            slug = classify(title, summary or "", content or "")
            if slug and slug in categories:
                classified[slug] += 1
                if len(examples[slug]) < 3:
                    examples[slug].append((article_id, title[:70]))
                updates.append((article_id, categories[slug]))
            else:
                updates.append((article_id, None))

        print("Распределение по категориям (предварительно):")
        for slug in sorted(categories.keys()):
            n = classified.get(slug, 0)
            print(f"  {slug:<12} {n:>5}")
        print(f"  {'NULL (не определено)':<12} {total - sum(classified.values()):>5}")
        print()

        if not apply:
            print("Режим dry-run: изменения в БД не вносятся.")
            print("Запустите с --apply для реального обновления.")
            print("\nПримеры классификации:")
            for slug, items in examples.items():
                if items:
                    print(f"\n[{slug}]")
                    for aid, title in items:
                        print(f"  #{aid}: {title}")
            return

        # Реальное обновление
        batch = 100
        applied = 0
        for i in range(0, len(updates), batch):
            chunk = updates[i : i + batch]
            for article_id, cat_id in chunk:
                if cat_id is not None:
                    await db.execute(
                        update(Article)
                        .where(Article.id == article_id)
                        .where(Article.category_id.is_(None))  # не перезаписывать
                        .values(category_id=cat_id)
                    )
                    applied += 1
            await db.commit()

        print(f"Применено обновлений: {applied} из {total}")
        print("Готово.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Бэкллил category_id для статей")
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Реально обновить БД (по умолчанию только preview)",
    )
    args = parser.parse_args()
    asyncio.run(backfill(apply=args.apply))


if __name__ == "__main__":
    main()
