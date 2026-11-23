from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models import MarketCategory, MarketIndicator, MarketObservation
from app.services.cbr_service import CBRService, cbr_service
from app.services.eia_service import eia_service
from app.services.market_data_ext import fetch_fred_series

logger = logging.getLogger(__name__)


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

    async def _backfill_cbr_history(
        self,
        db: AsyncSession,
        indicator: MarketIndicator,
        client: httpx.AsyncClient,
        code: str,
        days: int,
        latest_observed_at: datetime,
    ) -> None:
        """Backfill historical CBR observations for a single currency.

        Uses the official CBR dynamic endpoint so 7d/30d/90d comparisons are
        based on real historical observations rather than the latest rate.
        Weekends and holidays are naturally skipped because CBR publishes no
        rates on non-business days.
        """
        val_nm_rq = CBRService.CURRENCY_IDS.get(code)
        if not val_nm_rq:
            return
        end = latest_observed_at
        start = end - timedelta(days=max(days, 30) + 30)
        try:
            records = await cbr_service.get_dynamic(client, val_nm_rq, start, end)
        except Exception as e:
            logger.warning("CBR dynamic history failed for %s: %s", code, e)
            return
        for rec in records:
            try:
                obs_dt = rec["date"]
                if obs_dt.tzinfo is None:
                    obs_dt = obs_dt.replace(tzinfo=timezone.utc)
                await self._add_observation(
                    db, indicator, rec["value_rub"], obs_dt,
                    indicator.source_name, indicator.source_url, True,
                )
            except Exception:
                continue

    async def _backfill_cross_history(
        self,
        db: AsyncSession,
        indicator: MarketIndicator,
        client: httpx.AsyncClient,
        base_code: str,
        quote_code: str,
        days: int,
        latest_observed_at: datetime,
    ) -> None:
        """Backfill computed cross-rate observations from historical CBR rates."""
        base_id = CBRService.CURRENCY_IDS.get(base_code)
        quote_id = CBRService.CURRENCY_IDS.get(quote_code)
        if not base_id or not quote_id:
            return
        end = latest_observed_at
        start = end - timedelta(days=max(days, 30) + 30)
        try:
            base_records = await cbr_service.get_dynamic(client, base_id, start, end)
            quote_records = await cbr_service.get_dynamic(client, quote_id, start, end)
        except Exception as e:
            logger.warning("CBR cross history failed for %s/%s: %s", base_code, quote_code, e)
            return
        quote_map: dict[datetime, float] = {}
        for rec in quote_records:
            if rec["value_rub"] != 0:
                quote_map[rec["date"]] = rec["value_rub"]
        for rec in base_records:
            q = quote_map.get(rec["date"])
            if not q:
                continue
            try:
                obs_dt = rec["date"]
                if obs_dt.tzinfo is None:
                    obs_dt = obs_dt.replace(tzinfo=timezone.utc)
                await self._add_observation(
                    db, indicator, rec["value_rub"] / q, obs_dt,
                    indicator.source_name, indicator.source_url, True,
                )
            except Exception:
                continue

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
                    cbr_rates, cbr_date_str, is_stale = await cbr_service.get_daily(client)
                    cbr_map = {r["char_code"]: r for r in cbr_rates}
                    cbr_observed_at = cbr_service.parse_date(cbr_date_str) or obs_at
                    cbr_source_url = cbr_service.DAILY_URL
                    wanted = currencies or None

                    for r in cbr_rates:
                        code = r["char_code"]
                        if wanted is not None and code not in wanted:
                            continue
                        symbol = f"{code}_RUB"
                        display = f"{code}/RUB"
                        ind = await self._get_or_create_indicator(
                            db, symbol, display, MarketCategory.CURRENCY, "RUB", "RUB",
                            "Банк России", cbr_source_url, f"Курс {r['name']} к рублю", True
                        )
                        await self._add_observation(db, ind, r["value_rub"], cbr_observed_at, ind.source_name, ind.source_url, True)
                        await self._backfill_cbr_history(db, ind, client, code, days, cbr_observed_at)
                        items.append(await self._build_item(db, ind, days))

                    cross_specs = [
                        ("EUR_USD", "EUR/USD", "USD", "USD", "Европа/США", "EUR", "USD"),
                        ("GBP_USD", "GBP/USD", "USD", "USD", "Фунт стерлингов/США", "GBP", "USD"),
                        ("USD_JPY", "USD/JPY", "JPY", "JPY", "США/Японская иена", "USD", "JPY"),
                    ]
                    for symbol, display, unit, currency, desc, base_code, quote_code in cross_specs:
                        base = cbr_map.get(base_code)
                        quote = cbr_map.get(quote_code)
                        if not base or not quote or quote["value_rub"] == 0:
                            continue
                        if wanted is not None and base_code not in wanted and quote_code not in wanted:
                            continue
                        ind = await self._get_or_create_indicator(
                            db, symbol, display, MarketCategory.CURRENCY, unit, currency,
                            "Банк России (расчётный)", cbr_source_url, desc, True
                        )
                        val = base["value_rub"] / quote["value_rub"]
                        await self._add_observation(db, ind, val, cbr_observed_at, ind.source_name, ind.source_url, True)
                        await self._backfill_cross_history(db, ind, client, base_code, quote_code, days, cbr_observed_at)
                        items.append(await self._build_item(db, ind, days))
                except Exception as e:
                    logger.warning("CBR overview fetch failed: %s", e)
        except Exception as e:
            logger.warning("CBR overview client failed: %s", e)

        settings = get_settings()
        eia_key = getattr(settings, "EIA_API_KEY", "") or ""
        if eia_key:
            eia_specs = [
                ("BRENT", "Brent crude oil", "petroleum/pri/spt", {"product": ["EPCBRENT"]}, "$/BBL", "USD"),
                ("WTI", "WTI crude oil", "petroleum/pri/spt", {"product": ["EPCWTI"]}, "$/BBL", "USD"),
                ("HENRY_HUB", "Henry Hub natural gas", "natural-gas/pri/fut", {"series": ["RNGWHHD"]}, "$/MMBTU", "USD"),
            ]
            for symbol, display, route, facets, unit, currency in eia_specs:
                try:
                    async with httpx.AsyncClient(timeout=self._client_timeout, headers={"User-Agent": "MoodNews/1.0"}) as c:
                        data = await eia_service.fetch_series(c, eia_key, route, facets=facets, frequency="daily", sort=[{"column":"period","direction":"desc"}], length=120)
                except Exception:
                    data = None
                if not data:
                    continue
                rows = data.get("response", {}).get("data", [])
                ind = await self._get_or_create_indicator(
                    db, symbol, display, MarketCategory.COMMODITY, unit, currency,
                    "U.S. EIA", "https://api.eia.gov/v2/", f"{display} (EIA)", True
                )
                for r in rows:
                    period_str = r.get("period")
                    val = r.get("value")
                    if period_str is None or val is None:
                        continue
                    try:
                        dt = datetime.fromisoformat(period_str)
                        if dt.tzinfo is None:
                            dt = dt.replace(tzinfo=timezone.utc)
                        await self._add_observation(db, ind, float(val), dt, ind.source_name, ind.source_url, True)
                    except Exception:
                        continue
                items.append(await self._build_item(db, ind, days))
        # note: TTF not integrated (no reliable free source verified)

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
