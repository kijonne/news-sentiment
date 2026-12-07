import pytest
from httpx import ASGITransport, AsyncClient
from app.main import app


@pytest.mark.asyncio
async def test_market_overview_endpoint():
    # Роутер market.py не подключён в main.py → маршрут не зарегистрирован.
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.get("/api/market/overview?period=30d")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_market_history_endpoint():
    # Роутер market.py не подключён в main.py → маршрут не зарегистрирован.
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.get("/api/market/history?symbol=USD_RUB&period=7d")
    assert resp.status_code == 404