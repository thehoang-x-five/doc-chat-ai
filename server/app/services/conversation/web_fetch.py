"""Bounded public HTTPS fetches with DNS pinned to prevalidated addresses."""
from __future__ import annotations

import asyncio
import ipaddress
import json
import socket
from html.parser import HTMLParser
from urllib.parse import urlsplit, urlunsplit

import aiohttp
import httpx


def public_ip(value: str) -> bool:
    ip = ipaddress.ip_address(value)
    ip = ip.ipv4_mapped if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped else ip
    return ip.is_global and not ip.is_multicast and not ip.is_reserved


def public_url(value: str, domains: list[str]) -> tuple[str, str]:
    if len(value) > 2048 or any(ord(c) < 33 for c in value):
        raise ValueError("WEB_URL_INVALID")
    parsed = urlsplit(value)
    host = (parsed.hostname or "").encode("idna").decode("ascii").lower().rstrip(".")
    if (parsed.scheme != "https" or parsed.username is not None or parsed.password is not None
            or parsed.port not in {None, 443} or not host or "%" in host
            or host == "localhost" or host.endswith((".localhost", ".local", ".internal"))):
        raise ValueError("WEB_URL_NOT_PUBLIC_HTTPS")
    try:
        ipaddress.ip_address(host)
    except ValueError:
        if "." not in host:
            raise ValueError("WEB_URL_INVALID_HOST") from None
    else:
        if not public_ip(host):
            raise ValueError("WEB_URL_PRIVATE_ADDRESS")
    if domains and not any(host == d or host.endswith("." + d) for d in domains):
        raise ValueError("WEB_DOMAIN_NOT_ALLOWED")
    return urlunsplit(("https", parsed.netloc, parsed.path or "/", parsed.query, "")), host


class PinnedResolver(aiohttp.abc.AbstractResolver):
    def __init__(self, host, addresses):
        self.host, self.addresses = host, addresses

    async def resolve(self, host, port=443, family=socket.AF_UNSPEC):
        if host.rstrip(".").lower() != self.host or port != 443:
            raise ValueError("WEB_DNS_SCOPE_CHANGED")
        return [{"hostname": host, "host": address, "port": port,
                 "family": socket.AF_INET6 if ":" in address else socket.AF_INET,
                 "proto": 0, "flags": socket.AI_NUMERICHOST} for address in self.addresses]

    async def close(self):
        pass


class PageText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts, self.skipped = [], []

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style", "form", "noscript", "svg", "iframe"}:
            self.skipped.append(tag)
        if not self.skipped and tag in {"p", "div", "br", "li", "h1", "h2", "h3", "tr"}:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if self.skipped and tag == self.skipped[-1]:
            self.skipped.pop()

    def handle_data(self, data):
        if not self.skipped:
            self.parts.append(data)


async def fetch_page(url: str, domains: list[str]) -> tuple[str, str]:
    # Redirects are deliberately rejected; do not resolve/check then let a
    # different HTTP stack resolve again (DNS rebinding / TOCTOU).
    url, host = public_url(url, domains)
    rows = await asyncio.wait_for(asyncio.get_running_loop().getaddrinfo(
        host, 443, family=socket.AF_UNSPEC, type=socket.SOCK_STREAM), timeout=4)
    addresses = sorted({item[4][0] for item in rows})
    if not addresses or not all(public_ip(address) for address in addresses):
        raise ValueError("WEB_DNS_NOT_PUBLIC")
    connector = aiohttp.TCPConnector(resolver=PinnedResolver(host, addresses), use_dns_cache=False)
    async with aiohttp.ClientSession(connector=connector, trust_env=False,
            cookie_jar=aiohttp.DummyCookieJar(), auto_decompress=False,
            timeout=aiohttp.ClientTimeout(total=8), headers={"Accept-Encoding": "identity"}) as client:
        async with client.get(url, allow_redirects=False) as response:
            if response.status != 200 or response.headers.get("Content-Encoding", "identity").lower() != "identity":
                raise ValueError("WEB_FETCH_REJECTED")
            content_type = response.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
            if content_type not in {"text/html", "text/plain", "application/xhtml+xml"}:
                raise ValueError("WEB_MIME_REJECTED")
            body = bytearray()
            async for block in response.content.iter_chunked(16384):
                body.extend(block)
                if len(body) > 512 * 1024:
                    raise ValueError("WEB_BODY_TOO_LARGE")
            text = body.decode("utf-8", errors="replace")
            if content_type != "text/plain":
                parser = PageText()
                parser.feed(text)
                text = " ".join(parser.parts)
            text = "\n".join(line.strip() for line in text.splitlines() if line.strip())[:12000]
            if len(text) < 40:
                raise ValueError("WEB_CONTENT_EMPTY")
            return url, text


async def search_public(query: str, api_key: str) -> list[dict]:
    # Only this exact owner-approved query goes to the fixed search endpoint.
    async with httpx.AsyncClient(trust_env=False, follow_redirects=False, timeout=8) as client:
        async with client.stream("GET", "https://api.search.brave.com/res/v1/web/search",
                params={"q": query, "count": 4}, headers={"X-Subscription-Token": api_key, "Accept-Encoding": "identity"}) as response:
            if response.status_code != 200 or response.headers.get("content-encoding", "identity").lower() != "identity":
                raise ValueError("WEB_SEARCH_UNAVAILABLE")
            body = bytearray()
            async for block in response.aiter_raw():
                body.extend(block)
                if len(body) > 128 * 1024:
                    raise ValueError("WEB_SEARCH_BODY_TOO_LARGE")
            data = json.loads(body)
    return [{"url": str(row.get("url") or ""), "title": str(row.get("title") or "")[:300]}
            for row in (data.get("web") or {}).get("results", [])[:4] if isinstance(row, dict)]
