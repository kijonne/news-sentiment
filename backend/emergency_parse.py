import asyncio

from sqlalchemy import select

from app.database import engine, AsyncSessionLocal
from app.models import NewsSource
from app.services.scraper import run_news_scraper


async def main():
    try:
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(NewsSource))
            sources = result.scalars().all()

            if not sources:
                session.add(NewsSource(name="Лента", url="https://lenta.ru", rss_url="https://lenta.ru"))
                session.add(NewsSource(name="РБК", url="https://rbc.ru", rss_url="https://rbc.ru"))
                await session.commit()
                print("Источники успешно добавлены!")

            await run_news_scraper(session)
            print("Экстренный парсинг успешно завершен!")
    except Exception as e:
        print(e)


asyncio.run(main())
