from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any
from xml.etree import ElementTree

import httpx


class CBRService:
    """Official Central Bank of Russia (CBR) reference-rate service.

    Uses the public XML endpoints:
      - https://www.cbr.ru/scripts/XML_daily.asp   (latest daily rates)
      - https://www.cbr.ru/scripts/XML_dynamic.asp (historical daily rates)

    Rates are normalized to one unit of foreign currency (Value / Nominal).
    """

    CURRENCY_IDS = {
        "USD": "R01235",
        "EUR": "R01239",
        "GBP": "R01035",
        "JPY": "R01820",
        "CNY": "R01375",
        "CHF": "R01775",
        "INR": "R01270",
        "TRY": "R01700J",
        "KZT": "R01335",
    }

    DAILY_URL = "https://www.cbr.ru/scripts/XML_daily.asp"
    DYNAMIC_URL = "https://www.cbr.ru/scripts/XML_dynamic.asp"

    def __init__(self, daily_url: str | None = None, dynamic_url: str | None = None) -> None:
        self.DAILY_URL = daily_url or self.DAILY_URL
        self.DYNAMIC_URL = dynamic_url or self.DYNAMIC_URL
        self._cache: dict[str, Any] = {
            "rates": None,
            "observed_date": None,
            "observed_at": None,
            "fetched_at": None,
            "expires_at": None,
            "is_stale": False,
        }
        self._dynamic_cache: dict[str, tuple[list[dict[str, Any]], datetime]] = {}
        self._ttl_override: int | None = None

    # ── caching ──────────────────────────────────────────────────────

    def _cache_fresh(self) -> bool:
        expires_at = self._cache.get("expires_at")
        return bool(expires_at and datetime.now(timezone.utc) < expires_at)

    def _store_cache(
        self,
        rates: list[dict[str, Any]],
        observed_date: str | None,
        observed_at: datetime | None,
        is_stale: bool = False,
    ) -> None:
        now = datetime.now(timezone.utc)
        ttl = self._cache_ttl_seconds()
        self._cache.update({
            "rates": rates,
            "observed_date": observed_date,
            "observed_at": observed_at,
            "fetched_at": now,
            "expires_at": now + timedelta(seconds=ttl),
            "is_stale": is_stale,
        })

    def set_cache_ttl(self, seconds: int) -> None:
        """Override the cache TTL (used by tests)."""
        self._ttl_override = int(seconds)

    def _cache_ttl_seconds(self) -> int:
        override = getattr(self, "_ttl_override", None)
        if override is not None:
            return override
        try:
            from app.config import get_settings
            ttl = get_settings().CBR_CACHE_TTL_SECONDS
            return int(ttl) if ttl and ttl > 0 else 24 * 60 * 60
        except Exception:
            return 24 * 60 * 60

    def _cache_fresh_or_stale(self) -> tuple[list[dict[str, Any]] | None, str | None, datetime | None, bool]:
        """Return cached rates if available, with a staleness flag."""
        rates = self._cache.get("rates")
        if rates is None:
            return None, None, None, False
        return (
            rates,
            self._cache.get("observed_date"),
            self._cache.get("observed_at"),
            bool(self._cache.get("is_stale", False)),
        )

    async def get_daily(
        self,
        client: httpx.AsyncClient,
        force_refresh: bool = False,
    ) -> tuple[list[dict[str, Any]], str, bool]:
        """Return the latest daily rates, using the in-memory cache.

        Returns a tuple of (rates, observed_date_str, is_stale).
        ``is_stale`` is True when the served data comes from a previous
        successful fetch (CBR was unavailable on this attempt).
        """
        if not force_refresh and self._cache_fresh():
            cached = self._cache
            return cached["rates"], cached["observed_date"] or "", False

        try:
            rates, obs_str = await self.fetch_daily(client)
            observed_at = self._parse_date(obs_str)
            self._store_cache(rates, obs_str, observed_at, is_stale=False)
            return rates, obs_str, False
        except Exception:
            cached_rates, cached_date, cached_obs, _ = self._cache_fresh_or_stale()
            if cached_rates is not None:
                self._store_cache(cached_rates, cached_date, cached_obs, is_stale=True)
                return cached_rates, cached_date or "", True
            raise

    # ── low-level XML parsing ────────────────────────────────────────

    @staticmethod
    def _decode_response(resp: httpx.Response) -> str:
        try:
            return resp.content.decode("windows-1251", errors="replace")
        except Exception:
            return resp.text

    @staticmethod
    def _parse_value(text: str | None) -> float | None:
        if text is None:
            return None
        cleaned = text.strip().replace(" ", "").replace(",", ".")
        try:
            return float(cleaned)
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _parse_nominal(text: str | None) -> int:
        if text is None:
            return 1
        cleaned = text.strip()
        try:
            n = int(float(cleaned))
            return n if n > 0 else 1
        except (TypeError, ValueError):
            return 1

    @staticmethod
    def _parse_date(text: str | None) -> datetime | None:
        if not text:
            return None
        for fmt in ("%d.%m.%Y", "%Y-%m-%d"):
            try:
                return datetime.strptime(text.strip(), fmt)
            except (TypeError, ValueError):
                continue
        return None

    @staticmethod
    def parse_date(text: str | None) -> datetime | None:
        """Public alias for ``_parse_date`` used by callers."""
        return CBRService._parse_date(text)

    @classmethod
    def _parse_daily_xml(cls, xml_text: str) -> tuple[list[dict[str, Any]], datetime | None]:
        """Parse the XML_daily.asp payload into normalized rates."""
        root = ElementTree.fromstring(xml_text)
        observed_date = cls._parse_date(root.get("Date"))

        rates: list[dict[str, Any]] = []
        for valute in root.findall("Valute"):
            char_code_el = valute.find("CharCode")
            name_el = valute.find("Name")
            nominal_el = valute.find("Nominal")
            value_el = valute.find("Value")
            if char_code_el is None or value_el is None:
                continue
            char_code = (char_code_el.text or "").strip().upper()
            if not char_code:
                continue
            name = (name_el.text or char_code).strip() if name_el is not None else char_code
            nominal = cls._parse_nominal(nominal_el.text if nominal_el is not None else None)
            value = cls._parse_value(value_el.text)
            if value is None:
                continue
            rates.append({
                "char_code": char_code,
                "name": name,
                "nominal": nominal,
                "value": value,
                "value_rub": value / nominal,
                "id": valute.get("ID"),
            })
        return rates, observed_date

    @classmethod
    def _parse_dynamic_xml(cls, xml_text: str) -> list[dict[str, Any]]:
        """Parse the XML_dynamic.asp payload into historical daily records."""
        root = ElementTree.fromstring(xml_text)
        results: list[dict[str, Any]] = []
        for record in root.findall("Record"):
            date_dt = cls._parse_date(record.get("Date"))
            nominal_el = record.find("Nominal")
            value_el = record.find("Value")
            if date_dt is None or value_el is None:
                continue
            value = cls._parse_value(value_el.text)
            if value is None:
                continue
            nominal = cls._parse_nominal(nominal_el.text if nominal_el is not None else None)
            results.append({
                "date": date_dt,
                "value": value,
                "nominal": nominal,
                "value_rub": value / nominal,
            })
        return results

    # ── public API ───────────────────────────────────────────────────

    async def fetch_daily(
        self,
        client: httpx.AsyncClient,
        date: datetime | None = None,
    ) -> tuple[list[dict[str, Any]], str]:
        """Fetch the latest daily rates.

        Returns a tuple of (rates, observed_date_str). ``observed_date_str``
        is the observation date in DD.MM.YYYY format as reported by CBR.
        """
        params = {}
        if date is not None:
            params["date_req"] = date.strftime("%d/%m/%Y")
        resp = await client.get(self.DAILY_URL, params=params)
        resp.raise_for_status()
        xml_text = self._decode_response(resp)
        rates, observed_date = self._parse_daily_xml(xml_text)
        obs_str = observed_date.strftime("%d.%m.%Y") if observed_date else ""
        return rates, obs_str

    async def fetch_dynamic(
        self,
        client: httpx.AsyncClient,
        val_nm_rq: str,
        date_req1: datetime,
        date_req2: datetime,
    ) -> list[dict[str, Any]]:
        """Fetch historical daily rates for a currency between two dates."""
        params = {
            "date_req1": date_req1.strftime("%d/%m/%Y"),
            "date_req2": date_req2.strftime("%d/%m/%Y"),
            "VAL_NM_RQ": val_nm_rq,
        }
        resp = await client.get(self.DYNAMIC_URL, params=params)
        resp.raise_for_status()
        xml_text = self._decode_response(resp)
        return self._parse_dynamic_xml(xml_text)

    async def get_dynamic(
        self,
        client: httpx.AsyncClient,
        val_nm_rq: str,
        date_req1: datetime,
        date_req2: datetime,
    ) -> list[dict[str, Any]]:
        """Fetch historical daily rates for a currency between two dates.

        Uses the cached latest rates to avoid repeated network calls when the
        requested range is covered by the daily cache. Falls back to the live
        dynamic endpoint for arbitrary historical ranges.
        """
        # Serve from the dynamic cache when the exact range was already fetched.
        cache_key = f"{val_nm_rq}:{date_req1.isoformat()}:{date_req2.isoformat()}"
        cached = self._dynamic_cache.get(cache_key)
        if cached and cached[1] > datetime.now(timezone.utc) - timedelta(seconds=self._cache_ttl_seconds()):
            return cached[0]

        # If the requested range is within the cached daily observation,
        # return the matching cached rate (if present) without a network call.
        cached_date = self._cache.get("observed_at")
        cached_rates = self._cache.get("rates")
        if (
            cached_rates
            and cached_date
            and date_req1 <= cached_date <= date_req2
        ):
            code = self._code_for_val_nm(val_nm_rq)
            if code:
                for r in cached_rates:
                    if r["char_code"] == code:
                        result = [{
                            "date": cached_date,
                            "value": r["value"],
                            "nominal": r["nominal"],
                            "value_rub": r["value_rub"],
                        }]
                        self._dynamic_cache[cache_key] = (result, datetime.now(timezone.utc))
                        return result
        result = await self.fetch_dynamic(client, val_nm_rq, date_req1, date_req2)
        self._dynamic_cache[cache_key] = (result, datetime.now(timezone.utc))
        return result

    @staticmethod
    def _code_for_val_nm(val_nm_rq: str) -> str | None:
        """Map a CBR VAL_NM_RQ id back to a 3-letter currency code."""
        if not val_nm_rq:
            return None
        for code, vid in CBRService.CURRENCY_IDS.items():
            if vid == val_nm_rq:
                return code
        return None


cbr_service = CBRService()
