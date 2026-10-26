from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

import httpx


class EIAService:
    BASE_URL = "https://api.eia.gov/v2/"

    async def fetch_series(self, client: httpx.AsyncClient, api_key: str, route: str, facets: dict[str, list[str]] | None = None, frequency: str = "daily", sort: list[dict] | None = None, length: int = 1000) -> dict[str, Any]:
        if not api_key:
            raise ValueError("EIA_API_KEY not configured")
        url = self.BASE_URL + route + "/data/"
        params = {
            "api_key": api_key,
            "frequency": frequency,
            "data[0]": "value",
            "sort[0][column]": "period",
            "sort[0][direction]": "asc",
            "offset": 0,
            "length": length,
        }
        if facets:
            for k, vals in facets.items():
                for i, v in enumerate(vals):
                    params[f"facets[{k}][{i}]"] = v
        if sort:
            for i, s in enumerate(sort):
                params[f"sort[{i}][column]"] = s["column"]
                params[f"sort[{i}][direction]"] = s.get("direction", "asc")
        resp = await client.get(url, params=params)
        resp.raise_for_status()
        return resp.json()


eia_service = EIAService()
