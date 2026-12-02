from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlparse

from app.core.errors.base import AppError

BLOCKED_HOSTS = {"localhost", "metadata.google.internal"}
BLOCKED_SUFFIXES = (".localhost", ".local", ".internal")
ALLOWED_PORTS = {80, 443}


def _blocked_ip(value: str) -> bool:
    ip = ipaddress.ip_address(value)
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    return (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


def _parse_url(url: str):
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        raise AppError("COR-010", "Hanya URL http atau https yang diizinkan.", status_code=400)
    if parsed.username or parsed.password:
        raise AppError("COR-010", "URL tidak boleh memuat kredensial.", status_code=400)
    host = (parsed.hostname or "").strip().lower()
    if not host:
        raise AppError("COR-010", "URL tanpa hostname.", status_code=400)
    return parsed, host


def _check_host(host: str) -> None:
    if host in BLOCKED_HOSTS or host.endswith(BLOCKED_SUFFIXES):
        raise AppError("COR-011", "Host tidak diizinkan.", status_code=400)
    try:
        literal_ip = ipaddress.ip_address(host)
    except ValueError:
        return
    if _blocked_ip(str(literal_ip)):
        raise AppError("COR-011", "Alamat tujuan tidak diizinkan.", status_code=400)


def _check_port(parsed) -> int:
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    if port not in ALLOWED_PORTS:
        raise AppError("COR-011", "Port tidak diizinkan.", status_code=400)
    return port


def resolve_public_ip(host: str, port: int) -> str:
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise AppError("COR-010", "Hostname tidak dapat di-resolve.", status_code=400) from exc
    addresses = [info[4][0] for info in infos]
    if not addresses or any(_blocked_ip(address) for address in addresses):
        raise AppError("COR-011", "Alamat tujuan tidak diizinkan.", status_code=400)
    return addresses[0]


def assert_url_allowed(url: str) -> str:
    parsed, host = _parse_url(url)
    _check_host(host)
    port = _check_port(parsed)
    resolve_public_ip(host, port)
    return url
