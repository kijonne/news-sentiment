"""Currency rate service - fetches CBR rates and stores in CurrencyRate table."""

from __future__ import annotations

import logging
from datetime import date, datetime, timedelta, timezone
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models import CurrencyRate
from app.services.cbr_service import CBRService, cbr_service

logger = logging.getLogger(__name__)

# Only these 4 currencies as per spec
IMPORTANT_CURRENCIES = ["USD", "EUR", "CNY", "RUB"]


class CurrencyRateService:
    def __init__(self):
        self._client_timeout = httpx.Timeout(10.0, connect=3.0)

    async def fetch_and_store_rates(self, db: AsyncSession) -> int:
        """Fetch latest CBR rates and store in CurrencyRate table.
        Returns number of rates stored/updated."""
        settings = get_settings()
        client = httpx.AsyncClient(timeout=self._client_timeout)
        try:
            rates, observed_date_str, is_stale = await cbr_service.get_daily(client)
            if not rates:
                logger.warning("No rates returned from CBR")
                return 0

            cbr_date = cbr_service.parse_date(observed_date_str) or datetime.now(timezone.utc).date()
            if isinstance(cbr_date, datetime):
                cbr_date = cbr_date.date()

            stored = 0
            for r in rates:
                char_code = r.get("char_code")
                if char_code not in IMPORTANT_CURRENCIES:
                    continue

                rate_value = float(r.get("value_rub", 0))
                if rate_value <= 0:
                    continue

                # Upsert: check if exists for this currency and date
                existing = await db.execute(
                    select(CurrencyRate).where(
                        CurrencyRate.currency_code == char_code,
                        CurrencyRate.rate_date == cbr_date,
                    )
                )
                currency_rate = existing.scalar_one_or_none()

                if currency_rate:
                    currency_rate.rate = rate_value
                    currency_rate.source = "CBR"
                else:
                    currency_rate = CurrencyRate(
                        currency_code=char_code,
                        rate=rate_value,
                        rate_date=cbr_date,
                        source="CBR",
                    )
                    db.add(currency_rate)

                stored += 1

            # Add RUB = 1.0 (base currency)
            rub_existing = await db.execute(
                select(CurrencyRate).where(
                    CurrencyRate.currency_code == "RUB",
                    CurrencyRate.rate_date == cbr_date,
                )
            )
            if not rub_existing.scalar_one_or_none():
                rub_rate = CurrencyRate(
                    currency_code="RUB",
                    rate=1.0,
                    rate_date=cbr_date,
                    source="CBR",
                )
                db.add(rub_rate)
                stored += 1

            await db.commit()
            logger.info(f"Stored {stored} currency rates for {cbr_date}")
            return stored

        except Exception as e:
            logger.error(f"Failed to fetch/store CBR rates: {e}")
            await db.rollback()
            return 0
        finally:
            await client.aclose()

    async def backfill_history(self, db: AsyncSession, days: int = 30) -> int:
        """Backfill historical rates for important currencies."""
        client = httpx.AsyncClient(timeout=self._client_timeout)
        try:
            end_date = date.today()
            start_date = end_date - timedelta(days=days)
            stored = 0

            for currency_code in ["USD", "EUR", "CNY"]:  # RUB is always 1.0
                val_nm_rq = CBRService.CURRENCY_IDS.get(currency_code)
                if not val_nm_rq:
                    continue

                records = await cbr_service.get_dynamic(client, val_nm_rq, start_date, end_date)
                for rec in records:
                    rate_date = rec.get("date")
                    rate_value = rec.get("value_rub")
                    if not rate_date or not rate_value:
                        continue

                    if isinstance(rate_date, datetime):
                        rate_date = rate_date.date()

                    existing = await db.execute(
                        select(CurrencyRate).where(
                            CurrencyRate.currency_code == currency_code,
                            CurrencyRate.rate_date == rate_date,
                        )
                    )
                    if existing.scalar_one_or_none():
                        continue

                    currency_rate = CurrencyRate(
                        currency_code=currency_code,
                        rate=float(rate_value),
                        rate_date=rate_date,
                        source="CBR",
                    )
                    db.add(currency_rate)
                    stored += 1

            # Add RUB = 1.0 for all dates
            for i in range(days + 1):
                d = end_date - timedelta(days=i)
                existing = await db.execute(
                    select(CurrencyRate).where(
                        CurrencyRate.currency_code == "RUB",
                        CurrencyRate.rate_date == d,
                    )
                )
                if not existing.scalar_one_or_none():
                    currency_rate = CurrencyRate(
                        currency_code="RUB",
                        rate=1.0,
                        rate_date=d,
                        source="CBR",
                    )
                    db.add(currency_rate)
                    stored += 1

            await db.commit()
            logger.info(f"Backfilled {stored} historical currency rates")
            return stored

        except Exception as e:
            logger.error(f"Failed to backfill currency history: {e}")
            await db.rollback()
            return 0
        finally:
            await client.aclose()


currency_rate_service = CurrencyRateService()