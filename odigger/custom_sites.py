from __future__ import annotations

import json
import re
from pathlib import Path
from typing import List, Tuple

from .config import CONFIG_DIR
from .site_database import CATEGORIES, SITES

# ══════════════════════════════════════════════════════════════
#  OWN SITES FROM A FILE
# ══════════════════════════════════════════════════════════════

# [{"name": "My Forum", "category": "forum", "url": "https://forum.example.org/u/{}",
#   "not_found_codes": [404], "not_found_text": ["no such member"]}]
# Only name, category and url are required. {} stands for the username. A name
# that is already in the library replaces the built-in entry.

SITES_FILE = CONFIG_DIR / "sites.json"


def read_sites(path: Path) -> List[Tuple]:
    """Read and check a site file; raises OSError / ValueError."""
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except ValueError as exc:
        raise ValueError(f"{path}: not valid JSON ({exc})")
    if not isinstance(data, list):
        raise ValueError(f"{path}: expected a list of sites")
    sites = []
    for i, entry in enumerate(data, 1):
        def wrong(what: str) -> ValueError:
            return ValueError(f"{path}: site {i}: {what}")
        if not isinstance(entry, dict):
            raise wrong("expected name, category and url")
        name, cat, url = (str(entry.get(k) or "").strip() for k in ("name", "category", "url"))
        if not name or len(name) > 40:
            raise wrong("name is missing or longer than 40 characters")
        if not re.fullmatch(r"[a-z][a-z0-9-]{1,14}", cat.lower()):
            raise wrong("category must be one short word")
        if not re.fullmatch(r"https?://[^\s{}]*\{\}[^\s{}]*", url):
            raise wrong("url must start with http(s):// and contain {} once")
        codes = entry.get("not_found_codes", [404])
        texts = entry.get("not_found_text", [])
        if not isinstance(codes, list) or not all(isinstance(c, int) for c in codes):
            raise wrong("not_found_codes must be a list of numbers")
        if not isinstance(texts, list) or not all(isinstance(t, str) and t for t in texts):
            raise wrong("not_found_text must be a list of texts")
        sites.append((name, cat.lower(), url, codes, texts, ""))
    return sites


def add_sites(path: Path) -> int:
    """Put the sites of a file into the library; returns how many."""
    new = read_sites(path)
    by_name = {s[0].lower(): i for i, s in enumerate(SITES)}
    for site in new:
        if site[0].lower() in by_name:
            SITES[by_name[site[0].lower()]] = site
        else:
            by_name[site[0].lower()] = len(SITES)
            SITES.append(site)
    CATEGORIES[:] = sorted({s[1] for s in SITES})
    return len(new)
