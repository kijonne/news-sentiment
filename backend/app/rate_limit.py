"""Простое ограничение частоты запросов (rate limiting).

Реализация без внешних зависимостей: in-memory, фиксированное окно по IP.
Ключ — (область, IP клиента). IP берётся из ``request.client.host``;
заголовок ``X-Forwarded-For`` намеренно НЕ используется, чтобы нельзя было
подделать IP через произвольный заголовок. Если приложение развёрнуто за
доверенным reverse-proxy, корректный IP должен проставлять сам прокси
(например, через ``--proxy-headers``/``forwarded-allow-ips`` в uvicorn),
а не клиент.

ОГРАНИЧЕНИЕ: состояние хранится в памяти процесса. При запуске нескольких
worker-процессов лимит считается отдельно в каждом процессе (в текущем
docker-compose backend работает в один процесс, поэтому это корректно).
Для multi-worker/production следует вынести счётчики в общий стор (Redis).
"""

import time
from collections import defaultdict, deque
from threading import Lock

from fastapi import HTTPException, Request, status

_lock = Lock()
_buckets: dict[str, deque[float]] = defaultdict(deque)


def _client_ip(request: Request) -> str:
    client = request.client
    return client.host if client else "unknown"


def rate_limit(scope: str, limit: int, window_seconds: float):
    """Dependency-фабрика: не более ``limit`` запросов за ``window_seconds`` на IP."""

    async def checker(request: Request) -> None:
        ip = _client_ip(request)
        key = f"{scope}:{ip}"
        now = time.monotonic()
        with _lock:
            bucket = _buckets[key]
            # Отбрасываем устаревшие отметки.
            while bucket and now - bucket[0] >= window_seconds:
                bucket.popleft()
            if len(bucket) >= limit:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Слишком много запросов. Попробуйте позже.",
                )
            bucket.append(now)

    return checker