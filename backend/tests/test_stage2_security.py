"""Тесты Stage 2: SSRF (mock DNS/HTTP), RBAC служебных API, лимит тела запроса."""

import pytest

from app.api.auth import create_access_token
from app.models import User
from app.services import safe_fetch
from app.services.safe_fetch import UnsafeURLError, fetch_public_url, validate_public_url


def auth_headers(user: User) -> dict:
    return {"Authorization": f"Bearer {create_access_token({'sub': user.email})}"}


def _patch_dns(monkeypatch, ip: str):
    def fake_getaddrinfo(host, port, *args, **kwargs):
        return [(2, 1, 6, "", (ip, port))]

    monkeypatch.setattr(safe_fetch.socket, "getaddrinfo", fake_getaddrinfo)


# ---------------------------------------------------------------------------
# S-13: SSRF — validate_public_url
# ---------------------------------------------------------------------------


def test_ssrf_rejects_ip_literals():
    for url in [
        "http://127.0.0.1/",
        "http://10.0.0.1/",
        "http://192.168.1.1/",
        "http://172.16.0.1/",
        "http://169.254.169.254/latest/meta-data/",
        "http://0.0.0.0/",
        "http://[::1]/",
        "http://[fe80::1]/",
        "http://[::ffff:127.0.0.1]/",  # IPv4-mapped IPv6
        "http://224.0.0.1/",  # multicast
    ]:
        with pytest.raises(UnsafeURLError):
            validate_public_url(url)


def test_ssrf_rejects_bad_scheme_and_port():
    for url in [
        "file:///etc/passwd",
        "gopher://127.0.0.1/",
        "ftp://example.com/",
        "http://example.com:22/",
        "http://example.com:5432/",
    ]:
        with pytest.raises(UnsafeURLError):
            validate_public_url(url)


def test_ssrf_rejects_internal_dns(monkeypatch):
    _patch_dns(monkeypatch, "10.1.2.3")
    with pytest.raises(UnsafeURLError):
        validate_public_url("https://evil.example/")


def test_ssrf_rejects_mixed_dns(monkeypatch):
    # Один из ответов — внутренний → отклоняем весь хост.
    def fake_getaddrinfo(host, port, *args, **kwargs):
        return [
            (2, 1, 6, "", ("93.184.216.34", port)),
            (2, 1, 6, "", ("127.0.0.1", port)),
        ]

    monkeypatch.setattr(safe_fetch.socket, "getaddrinfo", fake_getaddrinfo)
    with pytest.raises(UnsafeURLError):
        validate_public_url("https://mixed.example/")


def test_ssrf_allows_public(monkeypatch):
    _patch_dns(monkeypatch, "93.184.216.34")
    ips = validate_public_url("https://example.com/rss")
    assert ips and str(ips[0]) == "93.184.216.34"


# ---------------------------------------------------------------------------
# S-13: redirects
# ---------------------------------------------------------------------------


class _FakeResp:
    def __init__(self, status, headers=None, body=b""):
        self.status_code = status
        self.headers = headers or {}
        self._body = body

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError("http error")

    async def aiter_bytes(self):
        yield self._body

    async def aclose(self):
        pass


class _FakeClient:
    def __init__(self, responses):
        self.responses = responses
        self.i = 0
        self.requested = []

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    def build_request(self, method, url, headers=None, extensions=None):
        self.requested.append(url)
        return {"url": url}

    async def send(self, request, stream=False):
        resp = self.responses[self.i]
        self.i += 1
        return resp


@pytest.mark.asyncio
async def test_redirect_to_internal_is_blocked(monkeypatch):
    _patch_dns(monkeypatch, "93.184.216.34")
    fake = _FakeClient([_FakeResp(302, {"Location": "http://127.0.0.1/secret"})])
    monkeypatch.setattr(safe_fetch.httpx, "AsyncClient", lambda *a, **k: fake)
    with pytest.raises(UnsafeURLError):
        await fetch_public_url("https://example.com/rss")


@pytest.mark.asyncio
async def test_public_fetch_returns_body(monkeypatch):
    _patch_dns(monkeypatch, "93.184.216.34")
    fake = _FakeClient([_FakeResp(200, body=b"<rss>ok</rss>")])
    monkeypatch.setattr(safe_fetch.httpx, "AsyncClient", lambda *a, **k: fake)
    data, final = await fetch_public_url("https://example.com/rss")
    assert data == b"<rss>ok</rss>"
    assert final == "https://example.com/rss"


@pytest.mark.asyncio
async def test_oversized_response_blocked(monkeypatch):
    _patch_dns(monkeypatch, "93.184.216.34")
    fake = _FakeClient([_FakeResp(200, body=b"x" * (safe_fetch.DEFAULT_MAX_BYTES + 10))])
    monkeypatch.setattr(safe_fetch.httpx, "AsyncClient", lambda *a, **k: fake)
    with pytest.raises(UnsafeURLError):
        await fetch_public_url("https://example.com/rss")


# ---------------------------------------------------------------------------
# S-03: RBAC на служебных API
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_service_apis_require_moderator(client, make_user):
    assert (await client.get("/api/scraping-logs")).status_code == 401
    assert (await client.get("/api/sentiment-analysis")).status_code == 401

    user = await make_user("authorized")
    assert (await client.get("/api/scraping-logs", headers=auth_headers(user))).status_code == 403
    assert (await client.get("/api/sentiment-analysis", headers=auth_headers(user))).status_code == 403

    moderator = await make_user("moderator")
    assert (await client.get("/api/scraping-logs", headers=auth_headers(moderator))).status_code == 200
    assert (await client.get("/api/sentiment-analysis", headers=auth_headers(moderator))).status_code == 200


# ---------------------------------------------------------------------------
# S-14: лимит размера тела
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_body_size_limit_returns_413(client):
    big = b"x" * (7 * 1024 * 1024)
    r = await client.post(
        "/api/auth/register",
        content=big,
        headers={"Content-Type": "application/json"},
    )
    assert r.status_code == 413