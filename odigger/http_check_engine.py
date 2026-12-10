from __future__ import annotations

import random
import time
from typing import List, Optional

from .optional_deps import requests
from .rate_limiter import RateLimiter
from .result_model import Result
from .username_safety import _offline_result, offline_mode, validate_username

# ══════════════════════════════════════════════════════════════
#  USER AGENTS
# ══════════════════════════════════════════════════════════════

USER_AGENTS: List[str] = [
    ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
     "AppleWebKit/537.36 (KHTML, like Gecko) "
     "Chrome/124.0.0.0 Safari/537.36"),
    ("Mozilla/5.0 (Macintosh; Intel Mac OS X 14_4) "
     "AppleWebKit/605.1.15 (KHTML, like Gecko) "
     "Version/17.4.1 Safari/605.1.15"),
    ("Mozilla/5.0 (X11; Linux x86_64; rv:125.0) "
     "Gecko/20100101 Firefox/125.0"),
    ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
     "AppleWebKit/537.36 (KHTML, like Gecko) "
     "Chrome/124.0.0.0 Safari/537.36 Edg/124.0.0.0"),
    ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_4 like Mac OS X) "
     "AppleWebKit/605.1.15 (KHTML, like Gecko) "
     "Version/17.4 Mobile/15E148 Safari/604.1"),
]


# ══════════════════════════════════════════════════════════════
#  CHECK ENGINE
# ══════════════════════════════════════════════════════════════

def _build_session(proxy: Optional[str] = None,
                   ua: Optional[str] = None) -> "requests.Session":
    session = requests.Session()
    session.headers.update({
        "User-Agent":      ua or USER_AGENTS[0],
        "Accept":          "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, deflate, br",
        "DNT":             "1",
        "Connection":      "keep-alive",
        "Upgrade-Insecure-Requests": "1",
    })
    if proxy:
        session.proxies.update({"http": proxy, "https": proxy})
    return session


def _check_one(
        username:        str,
        site_name:       str,
        category:        str,
        url_tpl:         str,
        not_found_codes: List[int],
        not_found_text:  List[str],
        session:         "requests.Session",
        timeout:         int,
        retries:         int,
        rate_limiter:    RateLimiter,
        verify_ssl:      bool,
        rotate_ua:       bool,
) -> Result:
    # Hard-validate username again at check-time
    try:
        username = validate_username(username)
    except ValueError as ve:
        return Result(site_name, category, url_tpl, f"ERR_BADUSER", False)

    url = url_tpl.format(username)
    # SSRF: ensure rendered URL stays on http(s) and does not target metadata/link-local
    low_url = url.lower()
    if not (low_url.startswith("http://") or low_url.startswith("https://")):
        return Result(site_name, category, url, "ERR_BADURL", False)
    if any(frag in low_url for frag in ("169.254.169.254", "metadata.google", "/latest/meta-data")):
        return Result(site_name, category, url, "ERR_BLOCKED", False)

    if offline_mode():
        return _offline_result(username, site_name, category, url_tpl)

    for attempt in range(max(1, retries)):
        try:
            rate_limiter.wait()

            if rotate_ua:
                session.headers["User-Agent"] = random.choice(USER_AGENTS)

            t0      = time.monotonic()
            resp    = session.get(
                url, timeout=timeout,
                allow_redirects=True,
                verify=verify_ssl,
            )
            resp_ms = int((time.monotonic() - t0) * 1000)
            code    = resp.status_code

            # Explicit not-found status codes
            if code in not_found_codes:
                return Result(site_name, category, url,
                              "NOT_FOUND", False,
                              confidence="HIGH", response_ms=resp_ms)

            # Body keyword analysis
            body_l = resp.text.lower()
            for nft in not_found_text:
                if nft.lower() in body_l:
                    return Result(site_name, category, url,
                                  "NOT_FOUND", False,
                                  confidence="HIGH", response_ms=resp_ms)

            # 200 OK — profile likely exists
            if code == 200:
                conf = "HIGH" if len(resp.text) > 1800 else "MEDIUM"
                return Result(site_name, category, url,
                              "FOUND", True,
                              confidence=conf, response_ms=resp_ms)

            # Redirect not reaching 200
            if 300 <= code < 400:
                return Result(site_name, category, url,
                              f"REDIRECT_{code}", False,
                              confidence="LOW", response_ms=resp_ms)

            return Result(site_name, category, url,
                          f"STATUS_{code}", False,
                          confidence="LOW", response_ms=resp_ms)

        except requests.exceptions.ConnectionError:
            if attempt < retries - 1:
                time.sleep(0.5 * (attempt + 1))
                continue
            return Result(site_name, category, url, "ERR_CONNECTION", False)
        except requests.exceptions.Timeout:
            if attempt < retries - 1:
                continue
            return Result(site_name, category, url, "ERR_TIMEOUT", False)
        except Exception as exc:
            return Result(site_name, category, url,
                          f"ERR_{type(exc).__name__}", False)

    return Result(site_name, category, url, "ERR_MAXRETRY", False)
