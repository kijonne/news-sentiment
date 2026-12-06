"""ASGI-middleware: ограничение размера тела запроса и security-заголовки."""

import json

# 6 МБ — с запасом, чтобы не ломать загрузку аватара (5 МБ) и multipart-overhead.
DEFAULT_MAX_BODY_BYTES = 6 * 1024 * 1024


class BodySizeLimitMiddleware:
    """Ограничивает размер тела запроса (в т.ч. chunked, без опоры на Content-Length)."""

    def __init__(self, app, max_body_bytes: int = DEFAULT_MAX_BODY_BYTES):
        self.app = app
        self.max_body_bytes = max_body_bytes

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        # Быстрый отказ по Content-Length.
        for name, value in scope.get("headers", []):
            if name.lower() == b"content-length":
                try:
                    if int(value) > self.max_body_bytes:
                        await self._reject(send)
                        return
                except ValueError:
                    pass
                break

        state = {"total": 0, "exceeded": False, "responded": False}

        async def rcv():
            message = await receive()
            if message["type"] == "http.request":
                state["total"] += len(message.get("body", b""))
                if state["total"] > self.max_body_bytes:
                    state["exceeded"] = True
            return message

        async def snd(message):
            if state["exceeded"]:
                if not state["responded"] and message["type"] == "http.response.start":
                    state["responded"] = True
                    body = json.dumps({"detail": "Request body too large"}).encode()
                    await send(
                        {
                            "type": "http.response.start",
                            "status": 413,
                            "headers": [
                                (b"content-type", b"application/json"),
                                (b"content-length", str(len(body)).encode()),
                            ],
                        }
                    )
                    await send({"type": "http.response.body", "body": body})
                return
            await send(message)

        await self.app(scope, rcv, snd)

    async def _reject(self, send):
        body = json.dumps({"detail": "Request body too large"}).encode()
        await send(
            {
                "type": "http.response.start",
                "status": 413,
                "headers": [
                    (b"content-type", b"application/json"),
                    (b"content-length", str(len(body)).encode()),
                ],
            }
        )
        await send({"type": "http.response.body", "body": body})


class SecurityHeadersMiddleware:
    """Добавляет базовые security-заголовки; CSP/HSTS — только в production."""

    def __init__(self, app, environment: str = "development"):
        self.app = app
        self.environment = environment

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def snd(message):
            if message["type"] == "http.response.start":
                headers = list(message.get("headers", []))
                existing = {k.lower() for k, _ in headers}

                def add(name: str, value: str):
                    key = name.lower().encode()
                    if key not in existing:
                        headers.append((key, value.encode()))
                        existing.add(key)

                add("X-Content-Type-Options", "nosniff")
                add("Referrer-Policy", "strict-origin-when-cross-origin")
                add("X-Frame-Options", "DENY")
                add("Permissions-Policy", "geolocation=(), microphone=(), camera=()")
                if self.environment == "production":
                    add("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
                    add(
                        "Content-Security-Policy",
                        "default-src 'self'; script-src 'self'; "
                        "style-src 'self' 'unsafe-inline'; img-src 'self' data: https:; "
                        "font-src 'self' data:; connect-src 'self' ws: wss:; "
                        "frame-ancestors 'none'; base-uri 'self'; form-action 'self'",
                    )
                message = {**message, "headers": headers}
            await send(message)

        await self.app(scope, receive, snd)