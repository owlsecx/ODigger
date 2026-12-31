from __future__ import annotations

import html
import random
import re
import time
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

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

def _build_session(proxy: Optional[str] = None) -> "requests.Session":
    session = requests.Session()
    # Accept-Encoding stays at what requests can decode: asking for "br"
    # returned unreadable pages.
    session.headers.update({
        "User-Agent":      USER_AGENTS[0],
        "Accept":          "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        "DNT":             "1",
        "Upgrade-Insecure-Requests": "1",
    })
    if proxy:
        session.proxies.update({"http": proxy, "https": proxy})
    return session


@dataclass
class _Page:
    code:   int
    ms:     int
    raw:    str     # page title + og:title as received
    title:  str     # the same with the username replaced by {}
    text:   str     # visible text, lower case


# Words that also sit in scripts and menus of normal pages: only the title counts
_TITLE_ONLY = {"404", "not found", "page not found", "error", "whoops"}


def _read_page(resp, username: str, ms: int) -> _Page:
    body  = resp.text
    title = re.search(r"(?is)<title[^>]*>(.*?)</title>", body)
    og    = re.search(r"(?is)<meta[^>]+og:title[^>]*>", body)
    og    = re.search(r"(?is)content=(\"[^\"]*\"|'[^']*')", og.group(0)) if og else None
    raw   = html.unescape(" | ".join((title.group(1) if title else "",
                                      og.group(1)[1:-1] if og else "")))
    raw   = " ".join(raw.split())
    named = re.sub(r"(?i)(?<!\w)" + re.escape(username) + r"(?!\w)", "{}", raw)
    text  = re.sub(r"(?is)<(script|style)\b.*?</\1\s*>", " ", body)
    return _Page(resp.status_code, ms, raw, named, text.lower())


def _says_missing(page: _Page, markers: List[str]) -> bool:
    for m in [x.lower() for x in markers] + ["404", "not found"]:
        if m in _TITLE_ONLY:
            if re.search(r"(?<!\w)" + re.escape(m) + r"(?!\w)", page.title.lower()):
                return True
        elif m in page.text:
            return True
    return False


def _fetch(url: str, username: str, session: "requests.Session", timeout: int,
           retries: int, rate_limiter: RateLimiter, verify_ssl: bool,
           agent: Optional[str] = None) -> Tuple[Optional[_Page], str]:
    """GET one page. Returns (page, "") or (None, error status)."""
    error = "ERR_CONNECTION"
    for attempt in range(max(1, retries)):
        if attempt:
            time.sleep(0.5 * 2 ** (attempt - 1))
        try:
            rate_limiter.wait()
            headers = {"User-Agent": agent} if agent else None
            t0   = time.monotonic()
            resp = session.get(url, timeout=timeout, allow_redirects=True,
                               verify=verify_ssl, headers=headers)
            return _read_page(resp, username, int((time.monotonic() - t0) * 1000)), ""
        except requests.exceptions.Timeout:
            error = "ERR_TIMEOUT"
        except requests.exceptions.ConnectionError:
            error = "ERR_CONNECTION"
        except Exception as exc:
            return None, f"ERR_{type(exc).__name__}"
    return None, error


_agents: Dict[str, str] = {}


def _agent_for(site_name: str) -> str:
    """User agent for one site, the same for the whole run.

    A phone and a desktop browser get different pages, so a profile and its
    control can only be compared when both were asked for by the same one."""
    return _agents.setdefault(site_name, random.choice(USER_AGENTS))


def _nobody() -> str:
    """A name that nobody has."""
    return random.choice("qxz") + "".join(
        random.choice("bcdfghjkmnpqrstvwxz23456789") for _ in range(13))


def _judge(page: _Page, control: Optional[_Page], not_found_codes: List[int],
           not_found_text: List[str]) -> Tuple[str, str]:
    """(status, confidence) of a page that looks like a profile."""
    if control is None:
        return "UNCONFIRMED", "LOW"
    if control.code in not_found_codes or (
            control.code == 200 and _says_missing(control, not_found_text)):
        return "FOUND", "HIGH"
    if control.code == 200:
        if page.raw == control.raw or page.title == control.title:
            return "SAME_FOR_ALL", "LOW"
        return "FOUND", "MEDIUM"
    # the site refused the control: only a title with the username says something
    return ("FOUND", "MEDIUM") if "{}" in page.title else ("UNCONFIRMED", "LOW")


def _check_one(
        username:     str,
        site:         Tuple,
        session:      "requests.Session",
        timeout:      int,
        retries:      int,
        rate_limiter: RateLimiter,
        verify_ssl:   bool,
        rotate_ua:    bool,
        controls:     Dict[str, Optional[_Page]],
) -> Result:
    """Check one platform.

    Many sites answer 200 for every name. So before a hit is reported the same
    site is asked for a random name nobody has (the control), and the profile
    only counts when the two answers differ. Controls are kept for the whole run.
    A busy site now and then gives one odd answer, so a hit is asked for again,
    together with a new control, and must be the same both times."""
    site_name, category, url_tpl, not_found_codes, not_found_text, notes = site

    # Hard-validate username again at check-time
    try:
        username = validate_username(username)
    except ValueError:
        return Result(site_name, category, url_tpl, "ERR_BADUSER", False)

    url = url_tpl.format(username)

    def result(status: str, found: bool = False, conf: str = "HIGH", ms: int = 0) -> Result:
        return Result(site_name, category, url, status, found, confidence=conf, response_ms=ms)

    if offline_mode():
        return _offline_result(username, site_name, category, url_tpl)
    if notes.startswith("requires") and not username.isdigit():
        return result("NEEDS_ID", conf="LOW")
    if "//{}." in url_tpl and not re.fullmatch(r"(?i)[a-z0-9](?:[a-z0-9-]*[a-z0-9])?", username):
        return result("NOT_FOUND")      # cannot be a host name, so cannot exist there

    options = (session, timeout, retries, rate_limiter, verify_ssl,
               _agent_for(site_name) if rotate_ua else None)
    page, error = _fetch(url, username, *options)
    if page is None:
        return result(error, conf="LOW")
    if page.code in not_found_codes:
        return result("NOT_FOUND", ms=page.ms)
    if page.code != 200:
        return result(f"STATUS_{page.code}", conf="LOW", ms=page.ms)
    if _says_missing(page, not_found_text):
        return result("NOT_FOUND", ms=page.ms)

    if controls.get(site_name) is None:
        nobody = _nobody()
        controls[site_name], _ = _fetch(url_tpl.format(nobody), nobody, *options)
    status, conf = _judge(page, controls[site_name], not_found_codes, not_found_text)
    if status != "FOUND":
        return result(status, conf=conf, ms=page.ms)

    again, _ = _fetch(url, username, *options)
    if again is None or again.code != 200 or _says_missing(again, not_found_text):
        return result("UNCONFIRMED", conf="LOW", ms=page.ms)
    nobody = _nobody()
    control, _ = _fetch(url_tpl.format(nobody), nobody, *options)
    status, second = _judge(again, control, not_found_codes, not_found_text)
    if status != "FOUND":
        return result(status, conf="LOW", ms=page.ms)
    return result("FOUND", True, "HIGH" if conf == second == "HIGH" else "MEDIUM", page.ms)
