from datetime import date, datetime
from typing import Annotated
from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select, distinct
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import CurrencyRate
from app.schemas import (
    CurrencyRateResponse,
    CurrencyRateListResponse,
    CurrencyRateLatestResponse,
    CurrencyRatesOverviewResponse,
)

router = APIRouter(prefix="/currency-rates", tags=["Currency Rates"])


IMPORTANT_CURRENCIES = ["RUB", "USD", "EUR", "CNY"]


@router.get("", response_model=CurrencyRateListResponse)
async def list_currency_rates(
    db: Annotated[AsyncSession, Depends(get_db)],
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    currency_code: str | None = Query(default=None, max_length=3),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
):
    base_query = select(CurrencyRate)
    count_query = select(func.count(CurrencyRate.id))

    if currency_code:
        base_query = base_query.where(CurrencyRate.currency_code == currency_code.upper())
        count_query = count_query.where(CurrencyRate.currency_code == currency_code.upper())

    if start_date:
        base_query = base_query.where(CurrencyRate.rate_date >= start_date)
        count_query = count_query.where(CurrencyRate.rate_date >= start_date)

    if end_date:
        base_query = base_query.where(CurrencyRate.rate_date <= end_date)
        count_query = count_query.where(CurrencyRate.rate_date <= end_date)

    base_query = base_query.order_by(CurrencyRate.rate_date.desc(), CurrencyRate.currency_code)
    base_query = base_query.offset((page - 1) * page_size).limit(page_size)

    total_result = await db.execute(count_query)
    total = total_result.scalar_one()
    result = await db.execute(base_query)
    items = result.scalars().all()

    return CurrencyRateListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size,
    )


@router.get("/latest", response_model=CurrencyRatesOverviewResponse)
async def get_latest_rates(
    db: Annotated[AsyncSession, Depends(get_db)],
    currencies: str | None = Query(default=None, description="Comma-separated currency codes, e.g. USD,EUR,RUB"),
):
    """Get latest rate for each currency (or specified currencies)."""
    target_currencies = [c.strip().upper() for c in currencies.split(",")] if currencies else IMPORTANT_CURRENCIES

    # Subquery to get latest date per currency
    subq = (
        select(
            CurrencyRate.currency_code,
            func.max(CurrencyRate.rate_date).label("max_date")
        )
        .where(CurrencyRate.currency_code.in_(target_currencies))
        .group_by(CurrencyRate.currency_code)
        .subquery()
    )

    query = (
        select(CurrencyRate)
        .join(
            subq,
            (CurrencyRate.currency_code == subq.c.currency_code) &
            (CurrencyRate.rate_date == subq.c.max_date)
        )
        .order_by(CurrencyRate.currency_code)
    )

    result = await db.execute(query)
    rates = result.scalars().all()

    return CurrencyRatesOverviewResponse(
        rates=[
            CurrencyRateLatestResponse(
                currency_code=r.currency_code,
                rate=float(r.rate),
                rate_date=r.rate_date,
                source=r.source,
            )
            for r in rates
        ],
        updated_at=datetime.utcnow(),
    )


@router.get("/history/{currency_code}", response_model=CurrencyRateListResponse)
async def get_currency_history(
    currency_code: str,
    db: Annotated[AsyncSession, Depends(get_db)],
    days: int = Query(default=30, ge=1, le=365),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
):
    from datetime import timedelta
    end_date = date.today()
    start_date = end_date - timedelta(days=days)

    base_query = select(CurrencyRate).where(
        CurrencyRate.currency_code == currency_code.upper(),
        CurrencyRate.rate_date >= start_date,
        CurrencyRate.rate_date <= end_date,
    )
    count_query = select(func.count(CurrencyRate.id)).where(
        CurrencyRate.currency_code == currency_code.upper(),
        CurrencyRate.rate_date >= start_date,
        CurrencyRate.rate_date <= end_date,
    )

    base_query = base_query.order_by(CurrencyRate.rate_date.desc())
    base_query = base_query.offset((page - 1) * page_size).limit(page_size)

    total_result = await db.execute(count_query)
    total = total_result.scalar_one()
    result = await db.execute(base_query)
    items = result.scalars().all()

    return CurrencyRateListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size,
    )


@router.get("/available-currencies")
async def get_available_currencies(
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(
        select(distinct(CurrencyRate.currency_code)).order_by(CurrencyRate.currency_code)
    )
    currencies = [row[0] for row in result.all()]
    return {"currencies": currencies}
