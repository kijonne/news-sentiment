from __future__ import annotations

import csv
import io
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx


async def fetch_fred_series(series_id: str, client: httpx.AsyncClient) -> list[tuple[datetime, float]]:
    try:
        url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}"
        resp = await client.get(url)
        resp.raise_for_status()
        text = resp.text
        f = io.StringIO(text)
        reader = csv.DictReader(f)
        out = []
        for row in reader:
            date_str = row.get('observation_date') or row.get('DATE')
            val_str = None
            for k,v in row.items():
                if k and k.lower() != 'observation_date' and k != 'DATE':
                    val_str = v
                    break
            if not date_str or val_str in (None, '.', ''):
                continue
            try:
                dt = datetime.fromisoformat(date_str)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                val = float(val_str)
                out.append((dt, val))
            except Exception:
                continue
        return out
    except Exception:
        return []
