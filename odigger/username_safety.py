from __future__ import annotations

import ipaddress
import re
from typing import Optional
from urllib.parse import urlsplit

from .result_model import Result

# ══════════════════════════════════════════════════════════════
#  USERNAME / SSRF SAFETY
# ══════════════════════════════════════════════════════════════

_USERNAME_RE = re.compile(r"^[A-Za-z0-9_.\-@]{1,64}$")
_BLOCKED_PROXY_NETS = [ipaddress.ip_network(n) for n in (
    "0.0.0.0/32", "10.0.0.0/8", "192.168.0.0/16", "169.254.0.0/16", "fe80::/10",
)]


def validate_username(username: str) -> str:
    """Reject usernames that could inject into URL templates (SSRF / path tricks)."""
    u = (username or "").strip()
    if u.startswith("@"):
        u = u[1:]                       # people often paste "@name"
    if not u:
        raise ValueError("Empty username")
    if any(c in u for c in ("/", "\\", "?", "#", ":", "%", " ", "\n", "\r", "\t")):
        raise ValueError("Username contains forbidden characters")
    if ".." in u or u.startswith("."):
        raise ValueError("Username failed safety checks")
    if not _USERNAME_RE.match(u):
        raise ValueError("Username must be 1-64 chars: letters, digits, _ . - @")
    return u


def validate_proxy(proxy: Optional[str]) -> Optional[str]:
    """Allow only http/https/socks schemes; block obvious local metadata targets."""
    if not proxy or not proxy.strip():
        return None
    proxy = proxy.strip()
    try:
        parts = urlsplit(proxy)
        host  = (parts.hostname or "").lower()
        parts.port                      # raises ValueError when not a number
    except ValueError:
        raise ValueError(f"Invalid proxy URL: {proxy}")
    if parts.scheme.lower() not in ("http", "https", "socks5", "socks5h", "socks4"):
        raise ValueError("Proxy must use http/https/socks4/socks5 scheme")
    if not host:
        raise ValueError(f"Invalid proxy URL: {proxy}")
    if host in ("metadata.google.internal", "metadata.aws.internal"):
        raise ValueError(f"Proxy host blocked for safety ({host})")
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        ip = None
    # Tor listens on this machine, so socks on localhost is allowed
    if host == "localhost" or (ip and ip.is_loopback):
        if not parts.scheme.lower().startswith("socks"):
            raise ValueError(f"Proxy host blocked for safety ({host})")
    elif ip and any(ip.version == net.version and ip in net for net in _BLOCKED_PROXY_NETS):
        raise ValueError(f"Proxy host blocked for safety ({host})")
    return proxy


# Offline / dry-run mock responses for sandbox testing
_OFFLINE_MODE = False


def set_offline_mode(enabled: bool) -> None:
    global _OFFLINE_MODE
    _OFFLINE_MODE = bool(enabled)


def offline_mode() -> bool:
    return _OFFLINE_MODE


def _offline_result(username: str, site_name: str, category: str, url_tpl: str) -> "Result":
    """Deterministic simulated answer, clearly marked as such in every output."""
    url = url_tpl.format(username)
    seed = sum(ord(c) for c in (username + site_name))
    found = (seed % 5 == 0)
    return Result(
        site_name, category, url,
        "SIMULATED_FOUND" if found else "NOT_FOUND",
        found,
        confidence="LOW",
        response_ms=0,
    )
