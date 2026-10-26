from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

import httpx
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models import MarketCategory, MarketIndicator, MarketObservation
from app.services.cbr_service import cbr_service
from app.services.eia_service import eia_service
from app.services.market_data_ext import fetch_fred_series


class MarketDataService:
    def __init__(self):
        self._client_timeout = httpx.Timeout(10.0, connect=3.0)

    async def _get_or_create_indicator(
        self,
        db: AsyncSession,
        symbol: str,
        display_name: str,
        category: MarketCategory,
        unit: str | None,
        currency: str | None,
        source_name: str,
        source_url: str | None = None,
        description: str | None = None,
        is_official: bool = True,
    ) -> MarketIndicator:
        result = await db.execute(select(MarketIndicator).where(MarketIndicator.symbol == symbol))
        indicator = result.scalar_one_or_none()
        if indicator:
            indicator.source_name = source_name
            indicator.source_url = source_url
            indicator.unit = unit
            indicator.currency = currency
            indicator.display_name = display_name
            indicator.is_active = True
            return indicator

        indicator = MarketIndicator(
            symbol=symbol,
            display_name=display_name,
            category=category,
            unit=unit,
            currency=currency,
            source_name=source_name,
            source_url=source_url,
            description=description,
            is_active=True,
        )
        db.add(indicator)
        await db.flush()
        return indicator

    async def _add_observation(
        self,
        db: AsyncSession,
        indicator: MarketIndicator,
        value: float,
        observed_at: datetime,
        source_name: str,
        source_url: str | None = None,
        is_official: bool = True,
    ) -> None:
        res = await db.execute(
            select(MarketObservation)
            .where(
                and_(
                    MarketObservation.indicator_id == indicator.id,
                    MarketObservation.observed_at == observed_at,
                )
            )
            .limit(1)
        )
        if res.scalar_one_or_none():
            return
        obs = MarketObservation(
            indicator_id=indicator.id,
            value=float(value),
            observed_at=observed_at,
            fetched_at=datetime.now(timezone.utc),
            source_name=source_name,
            source_url=source_url,
            is_official=is_official,
        )
        db.add(obs)
        await db.flush()

    async def _build_item(self, db: AsyncSession, indicator: MarketIndicator, days: int) -> dict[str, Any]:
        since = datetime.now(timezone.utc) - timedelta(days=days + 90)
        res = await db.execute(
            select(MarketObservation)
            .where(
                and_(
                    MarketObservation.indicator_id == indicator.id,
                    MarketObservation.observed_at >= since,
                )
            )
            .order_by(MarketObservation.observed_at.asc())
        )
        obs_list = res.scalars().all()

        history = []
        for o in obs_list:
            history.append(
                {
                    "observed_at": o.observed_at,
                    "value": float(o.value),
                    "fetched_at": o.fetched_at,
                }
            )

        latest_value = None
        latest_observed_at = None
        fetched_at = None
        change_abs = None
        change_pct = None

        if history:
            latest = history[-1]
            latest_value = latest["value"]
            latest_observed_at = latest["observed_at"]
            fetched_at = latest["fetched_at"]
            target = datetime.now(timezone.utc) - timedelta(days=days)
            prev = None
            for h in history:
                if h["observed_at"] <= target:
                    prev = h
                else:
                    break
            if prev is None and len(history) > 1:
                prev = history[0]
            if prev is not None and prev["value"] != 0 and abs(latest_value - prev["value"]) > 1e-18:
                change_abs = latest_value - prev["value"]
                change_pct = (change_abs / abs(prev["value"])) * 100

        return {
            "symbol": indicator.symbol,
            "display_name": indicator.display_name,
            "category": indicator.category,
            "unit": indicator.unit,
            "currency": indicator.currency,
            "latest_value": latest_value,
            "latest_observed_at": latest_observed_at,
            "fetched_at": fetched_at,
            "change_abs": change_abs,
            "change_pct": change_pct,
            "source_name": indicator.source_name,
            "source_url": indicator.source_url,
            "is_official": True,
            "is_available": latest_value is not None,
            "error_message": None if latest_value is not None else "Данные недоступны",
            "history": history[-days:] if len(history) > days else history,
        }

    async def get_overview(self, db: AsyncSession, period: str = "30d", currencies: list[str] | None = None) -> list[dict[str, Any]]:
        days_map = {"7d": 7, "30d": 30, "90d": 90}
        days = days_map.get(period, 30)
        now = datetime.now(timezone.utc)
        obs_at = now.replace(hour=0, minute=0, second=0, microsecond=0)

        items: list[dict[str, Any]] = []
        settings = get_settings()

        try:
            async with httpx.AsyncClient(timeout=self._client_timeout, headers={"User-Agent": "MoodNews/1.0"}) as client:
                try:
                    cbr_rates, cbr_date = await cbr_service.fetch_daily(client)
                    cbr_map = {r["char_code"]: r for r in cbr_rates}
                    wanted = currencies or ["USD", "EUR", "CNY", "GBP", "JPY", "INR", "TRY", "KZT"]
                    mapping = [
                        ("USD", "USD_RUB", "USD/RUB"),
                        ("EUR", "EUR_RUB", "EUR/RUB"),
                        ("CNY", "CNY_RUB", "CNY/RUB"),
                        ("GBP", "GBP_RUB", "GBP/RUB"),
                        ("JPY", "JPY_RUB", "JPY/RUB"),
                        ("INR", "INR_RUB", "INR/RUB"),
                        ("TRY", "TRY_RUB", "TRY/RUB"),
                        ("KZT", "KZT_RUB", "KZT/RUB"),
                    ]
                    for code, symbol, display in mapping:
                        if code not in wanted:
                            continue
                        if code in cbr_map:
                            r = cbr_map[code]
                            ind = await self._get_or_create_indicator(
                                db, symbol, display, MarketCategory.CURRENCY, "RUB", "RUB",
                                "Банк России", "https://www.cbr.ru/scripts/XML_daily.asp", f"Курс {r['name']} к рублю", True
                            )
                            await self._add_observation(db, ind, r["value_rub"], obs_at, ind.source_name, ind.source_url, True)
                            items.append(await self._build_item(db, ind, days))
                    if "EUR" in cbr_map and "USD" in cbr_map and cbr_map["USD"]["value_rub"] != 0:
                        ind = await self._get_or_create_indicator(
                            db, "EUR_USD", "EUR/USD", MarketCategory.CURRENCY, "USD", "USD",
                            "Банк России (расчётный)", "https://www.cbr.ru/scripts/XML_daily.asp", "Кросс-курс евро к доллару США", True
                        )
                        val = cbr_map["EUR"]["value_rub"] / cbr_map["USD"]["value_rub"]
                        await self._add_observation(db, ind, val, obs_at, ind.source_name, ind.source_url, True)
                        items.append(await self._build_item(db, ind, days))
                    if "GBP" in cbr_map and "USD" in cbr_map and cbr_map["USD"]["value_rub"] != 0:
                        ind = await self._get_or_create_indicator(
                            db, "GBP_USD", "GBP/USD", MarketCategory.CURRENCY, "USD", "USD",
                            "Банк России (расчётный)", "https://www.cbr.ru/scripts/XML_daily.asp", "Кросс-курс фунта стерлингов к доллару США", True
                        )
                        val = cbr_map["GBP"]["value_rub"] / cbr_map["USD"]["value_rub"]
                        await self._add_observation(db, ind, val, obs_at, ind.source_name, ind.source_url, True)
                        items.append(await self._build_item(db, ind, days))
                    if "JPY" in cbr_map and "USD" in cbr_map and cbr_map["USD"]["value_rub"] != 0:
                        ind = await self._get_or_create_indicator(
                            db, "USD_JPY", "USD/JPY", MarketCategory.CURRENCY, "JPY", "JPY",
                            "Банк России (расчётный)", "https://www.cbr.ru/scripts/XML_daily.asp", "Курс доллара США к японской иене", True
                        )
                        val = cbr_map["JPY"]["value_rub"] / cbr_map["USD"]["value_rub"]
                        await self._add_observation(db, ind, val, obs_at, ind.source_name, ind.source_url, True)
                        items.append(await self._build_item(db, ind, days))
                except Exception:
                    pass
        except Exception:
            pass

        try:
            await db.commit()
        except Exception:
            await db.rollback()

        return items

    async def get_history(self, db: AsyncSession, symbol: str, period: str = "30d") -> dict[str, Any] | None:
        days_map = {"7d": 7, "30d": 30, "90d": 90}
        days = days_map.get(period, 30)
        res = await db.execute(select(MarketIndicator).where(MarketIndicator.symbol == symbol))
        indicator = res.scalar_one_or_none()
        if not indicator:
            return None
        since = datetime.now(timezone.utc) - timedelta(days=days + 120)
        res_obs = await db.execute(
            select(MarketObservation)
            .where(
                and_(
                    MarketObservation.indicator_id == indicator.id,
                    MarketObservation.observed_at >= since,
                )
            )
            .order_by(MarketObservation.observed_at.asc())
        )
        obs_list = res_obs.scalars().all()
        history = []
        for o in obs_list[-days:]:
            history.append(
                {
                    "observed_at": o.observed_at,
                    "value": float(o.value),
                    "fetched_at": o.fetched_at,
                }
            )
        return {
            "symbol": indicator.symbol,
            "display_name": indicator.display_name,
            "category": indicator.category,
            "unit": indicator.unit,
            "currency": indicator.currency,
            "source_name": indicator.source_name,
            "source_url": indicator.source_url,
            "observations": history,
            "period": period,
        }


market_service = MarketDataService()
