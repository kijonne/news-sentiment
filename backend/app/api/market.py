from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.services.market_data import market_service
from app.schemas import MarketOverviewResponse, MarketHistoryResponse

router = APIRouter(prefix="/market", tags=["Market"])


@router.get("/overview", response_model=MarketOverviewResponse)
async def get_market_overview(
    db: Annotated[AsyncSession, Depends(get_db)],
    period: str = Query(default="30d", pattern="^(7d|30d|90d)$"),
    currencies: str | None = Query(default=None),
):
    try:
        curr_list = None
        if currencies:
            curr_list = [c.strip().upper() for c in currencies.split(",") if c.strip()]
        items = await market_service.get_overview(db, period=period, currencies=curr_list)
        return MarketOverviewResponse(items=items, updated_at=datetime.utcnow())
    except Exception as e:
        raise HTTPException(status_code=500, detail="Failed to load market data")


@router.get("/history", response_model=MarketHistoryResponse)
async def get_market_history(
    db: Annotated[AsyncSession, Depends(get_db)],
    symbol: str = Query(..., min_length=1, max_length=50),
    period: str = Query(default="30d", pattern="^(7d|30d|90d)$"),
):
    try:
        result = await market_service.get_history(db, symbol=symbol, period=period)
        if not result:
            raise HTTPException(status_code=404, detail="Symbol not found")
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail="Failed to load market history")
