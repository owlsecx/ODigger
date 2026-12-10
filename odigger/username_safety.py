from __future__ import annotations

import re
from typing import Optional

from .result_model import Result

# ══════════════════════════════════════════════════════════════
#  USERNAME / SSRF SAFETY
# ══════════════════════════════════════════════════════════════

_USERNAME_RE = re.compile(r"^[A-Za-z0-9_.\-@]{1,64}$")
_BLOCKED_HOST_FRAGMENTS = (
    "localhost", "127.", "0.0.0.0", "10.", "192.168.", "169.254.",
    "[::1]", "metadata.google", "metadata.aws", "169.254.169.254",
)


def validate_username(username: str) -> str:
    """Reject usernames that could inject into URL templates (SSRF / path tricks)."""
    u = (username or "").strip()
    if not u:
        raise ValueError("Empty username")
    if any(c in u for c in ("/", "\\", "?", "#", ":", "%", " ", "\n", "\r", "\t")):
        raise ValueError("Username contains forbidden characters")
    if ".." in u or u.startswith(".") or u.startswith("@") and u.count("@") > 1:
        raise ValueError("Username failed safety checks")
    if not _USERNAME_RE.match(u):
        raise ValueError("Username must be 1-64 chars: letters, digits, _ . - @")
    return u


def validate_proxy(proxy: Optional[str]) -> Optional[str]:
    """Allow only http/https/socks5 schemes; block obvious local metadata targets."""
    if not proxy:
        return None
    proxy = proxy.strip()
    low = proxy.lower()
    if not (low.startswith("http://") or low.startswith("https://")
            or low.startswith("socks5://") or low.startswith("socks4://")):
        raise ValueError("Proxy must use http/https/socks4/socks5 scheme")
    for frag in _BLOCKED_HOST_FRAGMENTS:
        # Allow tor socks on localhost explicitly via socks5://127.0.0.1 — common for OSINT
        if frag in ("localhost", "127.") and low.startswith("socks"):
            continue
        if frag in low:
            raise ValueError(f"Proxy host blocked for safety ({frag})")
    return proxy


# Offline / dry-run mock responses for sandbox testing
_OFFLINE_MODE = False


def set_offline_mode(enabled: bool) -> None:
    global _OFFLINE_MODE
    _OFFLINE_MODE = bool(enabled)


def offline_mode() -> bool:
    return _OFFLINE_MODE


def _offline_result(username: str, site_name: str, category: str, url_tpl: str) -> "Result":
    """Deterministic offline mock: 'found' if username hash + site name is even."""
    url = url_tpl.format(username)
    seed = sum(ord(c) for c in (username + site_name))
    found = (seed % 5 == 0)
    return Result(
        site_name, category, url,
        "FOUND" if found else "NOT_FOUND",
        found,
        confidence="HIGH" if found else "HIGH",
        response_ms=0,
    )
