"""Безопасная загрузка внешних URL (защита от SSRF).

Проверяет схему, резолвит DNS и отклоняет внутренние/специальные адреса,
а затем подключается К УЖЕ ПРОВЕРЕННОМУ IP (DNS pinning) с сохранением
исходного Host и TLS SNI — это исключает DNS rebinding между проверкой и
подключением. Редиректы обрабатываются вручную с повторной валидацией
каждого перехода. Размер ответа ограничен, таймауты заданы.
"""

import ipaddress
import socket
from urllib.parse import urljoin, urlparse, urlunparse

import httpx

# Разрешённые схемы и порты (стандартные/частые для RSS).
_ALLOWED_SCHEMES = {"http", "https"}
_ALLOWED_PORTS = {80, 443, 8080, 8443}
_DEFAULT_PORT = {"http": 80, "https": 443}

DEFAULT_MAX_BYTES = 5 * 1024 * 1024
DEFAULT_MAX_REDIRECTS = 5
DEFAULT_TIMEOUT = 10.0


class UnsafeURLError(ValueError):
    """URL/ответ не прошёл проверку безопасности."""


def _is_safe_ip(ip) -> bool:
    # IPv4-mapped IPv6 (::ffff:127.0.0.1) проверяем как IPv4.
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    # Multicast не является глобальным unicast-адресом, но is_global может
    # возвращать True — отклоняем явно.
    if ip.is_multicast:
        return False
    # is_global == False покрывает private/loopback/link-local/reserved/
    # unspecified/unique-local и пр.
    return ip.is_global


def _resolve_public_ips(host: str, port: int) -> list:
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except Exception as exc:  # noqa: BLE001
        raise UnsafeURLError(f"Не удалось разрешить hostname: {host}") from exc

    ips = []
    for info in infos:
        addr = info[4][0]
        try:
            ips.append(ipaddress.ip_address(addr))
        except ValueError:
            continue
    if not ips:
        raise UnsafeURLError(f"Нет IP-адресов для {host}")
    # Предпочитаем IPv4 (в контейнерах часто нет IPv6-маршрута).
    ips.sort(key=lambda ip: ip.version)
    return ips


def validate_public_url(url: str) -> list:
    """Валидирует URL и возвращает список безопасных IP. Бросает UnsafeURLError."""
    if not url or not isinstance(url, str):
        raise UnsafeURLError("Пустой URL")
    parsed = urlparse(url)
    if parsed.scheme not in _ALLOWED_SCHEMES:
        raise UnsafeURLError(f"Запрещённая схема: {parsed.scheme}")
    if not parsed.hostname:
        raise UnsafeURLError("Нет hostname")
    try:
        port = parsed.port or _DEFAULT_PORT[parsed.scheme]
    except ValueError as exc:
        raise UnsafeURLError("Некорректный порт") from exc
    if port not in _ALLOWED_PORTS:
        raise UnsafeURLError(f"Запрещённый порт: {port}")

    # Если hostname уже IP-литерал.
    try:
        ip = ipaddress.ip_address(parsed.hostname)
    except ValueError:
        ip = None
    if ip is not None:
        if not _is_safe_ip(ip):
            raise UnsafeURLError("Внутренний/специальный IP-адрес")
        return [ip]

    ips = _resolve_public_ips(parsed.hostname, port)
    # Отклоняем, если ЛЮБОЙ из ответов DNS — внутренний (смешанные DNS-ответы).
    if not all(_is_safe_ip(ip) for ip in ips):
        raise UnsafeURLError("Хост резолвится во внутренний/специальный адрес")
    return ips


def _build_ip_url(parsed, ip, port: int) -> str:
    host_for_url = f"[{ip}]" if ":" in str(ip) else str(ip)
    return urlunparse(parsed._replace(netloc=f"{host_for_url}:{port}"))


async def fetch_public_url(
    url: str,
    *,
    max_bytes: int = DEFAULT_MAX_BYTES,
    max_redirects: int = DEFAULT_MAX_REDIRECTS,
    timeout: float = DEFAULT_TIMEOUT,
) -> tuple[bytes, str]:
    """Безопасно загружает URL. Возвращает (содержимое, финальный_url)."""
    current = url
    timeout_cfg = httpx.Timeout(connect=5.0, read=timeout, write=timeout, pool=5.0)

    for _ in range(max_redirects + 1):
        ips = validate_public_url(current)
        parsed = urlparse(current)
        port = parsed.port or _DEFAULT_PORT[parsed.scheme]
        ip = ips[0]
        ip_url = _build_ip_url(parsed, ip, port)

        async with httpx.AsyncClient(follow_redirects=False, timeout=timeout_cfg) as client:
            request = client.build_request(
                "GET",
                ip_url,
                headers={"Host": parsed.netloc},
                extensions={"sni_hostname": parsed.hostname},
            )
            response = await client.send(request, stream=True)

            if response.status_code in (301, 302, 303, 307, 308):
                location = response.headers.get("Location")
                await response.aclose()
                if not location:
                    return b"", current
                current = urljoin(current, location)
                continue

            response.raise_for_status()
            chunks = []
            total = 0
            async for chunk in response.aiter_bytes():
                total += len(chunk)
                if total > max_bytes:
                    await response.aclose()
                    raise UnsafeURLError("Размер ответа превышает лимит")
                chunks.append(chunk)
            await response.aclose()
            return b"".join(chunks), current

    raise UnsafeURLError("Слишком много редиректов")