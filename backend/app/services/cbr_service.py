from __future__ import annotations

import re
from datetime import datetime, timedelta
from typing import Any

import httpx


class CBRService:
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

    async def fetch_daily(self, client: httpx.AsyncClient, date: datetime | None = None) -> tuple[list[dict[str, Any]], str]:
        url = "https://www.cbr.ru/scripts/XML_daily.asp"
        params = {}
        if date is not None:
            params["date_req"] = date.strftime("%d/%m/%Y")
        resp = await client.get(url, params=params)
        resp.raise_for_status()
        try:
            text = resp.content.decode("windows-1251", errors="replace")
        except Exception:
            text = resp.text
        rates = []
        for m in re.finditer(r'<Valute[^>]*>(.*?)</Valute>', text, re.S):
            block = m.group(1)
            mc = re.search(r'<CharCode>([A-Z]{3})</CharCode>', block)
            mnm = re.search(r'<Name>(.*?)</Name>', block)
            mnv = re.search(r'<Nominal>(\d+)</Nominal>', block)
            mv = re.search(r'<Value>([0-9,]+)</Value>', block)
            vid = re.search(r'<Valute[^>]*ID="([^"]+)"', m.group(0))
            if mc and mv and mnv:
                try:
                    value_rub = float(mv.group(1).replace(",", ".")) / float(mnv.group(1))
                    rates.append({
                        "char_code": mc.group(1),
                        "name": mnm.group(1) if mnm else mc.group(1),
                        "nominal": int(mnv.group(1)),
                        "value": float(mv.group(1).replace(",", ".")),
                        "value_rub": value_rub,
                        "id": vid.group(1) if vid else None,
                    })
                except Exception:
                    continue
        # extract date
        md = re.search(r'Date="([^"]+)"', text)
        obs_date = md.group(1) if md else (date.strftime("%d/%m/%Y") if date else "")
        return rates, obs_date

    async def fetch_dynamic(self, client: httpx.AsyncClient, val_nm_rq: str, date_req1: datetime, date_req2: datetime) -> list[dict[str, Any]]:
        url = "https://www.cbr.ru/scripts/XML_dynamic.asp"
        params = {
            "date_req1": date_req1.strftime("%d/%m/%Y"),
            "date_req2": date_req2.strftime("%d/%m/%Y"),
            "VAL_NM_RQ": val_nm_rq,
        }
        resp = await client.get(url, params=params)
        resp.raise_for_status()
        try:
            text = resp.content.decode("windows-1251", errors="replace")
        except Exception:
            text = resp.text
        results = []
        for m in re.finditer(r'<Record[^>]*Date="([^"]+)"[^>]*>(.*?)</Record>', text, re.S):
            d = m.group(1)
            block = m.group(2)
            mnv = re.search(r'<Nominal>(\d+)</Nominal>', block)
            mv = re.search(r'<Value>([0-9,]+)</Value>', block)
            if mv and mnv:
                try:
                    value = float(mv.group(1).replace(",", "."))
                    nominal = int(mnv.group(1))
                    results.append({
                        "date": d,
                        "value": value,
                        "nominal": nominal,
                        "value_rub": value / nominal,
                    })
                except Exception:
                    continue
        return results


cbr_service = CBRService()
