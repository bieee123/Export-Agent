from __future__ import annotations

import hashlib
from dataclasses import dataclass
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import httpx

from app.core.errors.base import AppError
from app.core.http.page_sanitizer import sanitize_page_text
from app.core.http.pinned_transport import PinnedTransport
from app.core.http.ssrf_guard import assert_url_allowed

MAX_BYTES = 2 * 1024 * 1024
MAX_REDIRECTS = 3
TIMEOUT_SECONDS = 10.0
USER_AGENT = "ExportBuyerAgent/0.1 (+https://example.com/bot)"


@dataclass(frozen=True)
class FetchedPage:
    requested_url: str
    final_url: str
    status_code: int
    content_type: str
    text: str
    content_hash: str
    robots_allowed: bool


async def _robots_allowed(client: httpx.AsyncClient, url: str) -> bool:
    parsed = urlparse(url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    assert_url_allowed(robots_url)
    try:
        response = await client.get(robots_url, timeout=TIMEOUT_SECONDS)
    except httpx.HTTPError:
        return True
    if response.status_code >= 400:
        return True
    parser = RobotFileParser()
    parser.set_url(robots_url)
    parser.parse(response.text.splitlines())
    return parser.can_fetch("*", url)


async def _read_limited(response: httpx.Response) -> bytes:
    chunks: list[bytes] = []
    total = 0
    async for chunk in response.aiter_bytes():
        total += len(chunk)
        if total > MAX_BYTES:
            raise AppError("COR-012", "Halaman melebihi batas ukuran.", status_code=400)
        chunks.append(chunk)
    return b"".join(chunks)


def _redirect_location(response: httpx.Response) -> str | None:
    if response.status_code not in {301, 302, 303, 307, 308}:
        return None
    location = response.headers.get("location")
    if not location:
        raise AppError("COR-012", "Redirect tanpa location.", status_code=400)
    return location


async def _page_from_response(
    response: httpx.Response, *, requested_url: str, final_url: str
) -> FetchedPage:
    raw = await _read_limited(response)
    content_type = response.headers.get("content-type", "")
    text = sanitize_page_text(raw.decode("utf-8", errors="ignore"))
    return FetchedPage(
        requested_url=requested_url,
        final_url=final_url,
        status_code=response.status_code,
        content_type=content_type,
        text=text,
        content_hash=hashlib.sha256(raw).hexdigest(),
        robots_allowed=True,
    )


async def _follow(url: str, http: httpx.AsyncClient) -> FetchedPage:
    current = url
    for _ in range(MAX_REDIRECTS + 1):
        assert_url_allowed(current)
        async with http.stream("GET", current) as response:
            location = _redirect_location(response)
            if location:
                current = urljoin(current, location)
                continue
            if response.status_code >= 400:
                raise AppError(
                    "COR-012",
                    f"Halaman mengembalikan status {response.status_code}.",
                    status_code=400,
                )
            return await _page_from_response(
                response, requested_url=url, final_url=current
            )
    raise AppError("COR-012", "Terlalu banyak redirect.", status_code=400)


async def fetch_page(
    url: str,
    *,
    client: httpx.AsyncClient | None = None,
) -> FetchedPage:
    assert_url_allowed(url)
    own_client = client is None
    http = client or httpx.AsyncClient(
        transport=PinnedTransport(),
        follow_redirects=False,
        timeout=TIMEOUT_SECONDS,
        headers={"User-Agent": USER_AGENT},
    )
    try:
        if not await _robots_allowed(http, url):
            return FetchedPage(
                requested_url=url,
                final_url=url,
                status_code=0,
                content_type="",
                text="",
                content_hash="",
                robots_allowed=False,
            )
        return await _follow(url, http)
    finally:
        if own_client:
            await http.aclose()
