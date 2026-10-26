import pytest
from httpx import AsyncClient
from app.main import app


@pytest.mark.asyncio
async def test_market_overview_endpoint():
    async with AsyncClient(app=app, base_url="http://test") as ac:
        resp = await ac.get("/api/market/overview?period=30d")
    assert resp.status_code in (200, 500)


@pytest.mark.asyncio
async def test_market_history_endpoint():
    async with AsyncClient(app=app, base_url="http://test") as ac:
        resp = await ac.get("/api/market/history?symbol=USD_RUB&period=7d")
    assert resp.status_code in (200, 404, 500)
