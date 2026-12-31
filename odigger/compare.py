from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Tuple

from .colour_design_system import C, color
from .htmlkit import html_page, html_table, html_tiles
from .identity_constants import DEV, SITE, TOOL, VERSION
from .ui_helpers import _ok, _pad

# ══════════════════════════════════════════════════════════════
#  COMPARISON OF TWO REPORTS
# ══════════════════════════════════════════════════════════════

def load_report(path: str) -> Dict:
    """Profiles of a saved JSON report (single hunt, batch or variations)."""
    try:
        data = json.loads(Path(path).expanduser().read_text(encoding="utf-8"))
    except ValueError as exc:
        raise ValueError(f"{path}: not valid JSON ({exc})")
    if isinstance(data, dict) and isinstance(data.get("profiles"), list) and data.get("username"):
        hits, missed = {data["username"]: data["profiles"]}, {data["username"]: data.get("not_checked", [])}
    elif isinstance(data, dict) and isinstance(data.get("results"), dict):
        hits, missed = data["results"], data.get("not_checked", {})
    else:
        raise ValueError(f"{path}: not an {TOOL} JSON report")
    return {
        "when":  data.get("started") or data.get("ts") or "",
        "found": {(u, p["site"]): p["url"] for u, ps in hits.items() for p in ps},
        "users": set(hits),
        "blind": {(u, s["site"]) for u, ss in missed.items() for s in ss},
    }


def compare_reports(old: Dict, new: Dict) -> Dict[str, List[Tuple[str, str, str]]]:
    """Profiles that appeared, disappeared, or cannot be judged now."""
    rows = lambda keys, side: sorted((u, s, side["found"][(u, s)]) for u, s in keys)
    lost = {k for k in old["found"] if k not in new["found"] and k[0] in new["users"]}
    return {
        "new":     rows((k for k in new["found"] if k not in old["found"] and k[0] in old["users"]), new),
        "gone":    rows(lost - new["blind"], old),
        "unknown": rows(lost & new["blind"], old),
    }


COMPARE_TITLES = {"new": "New profiles", "gone": "Gone", "unknown": "Found before, not checkable now"}


def print_comparison(diff: Dict) -> None:
    for kind, clr in (("new", C.GREEN), ("gone", C.RED), ("unknown", C.DIM)):
        if diff[kind]:
            print(color(f"\n  ┌─ {COMPARE_TITLES[kind].upper()} ({len(diff[kind])})", C.YELLOW + C.BOLD))
            for user, site, url in diff[kind]:
                print(f"    {_pad(user, 20, C.WHITE)}  {_pad(site, 16, clr)}  {color(url, C.DIM)}")
    if not any(diff.values()):
        _ok("No differences.")


def comparison_html(diff: Dict, old: Dict, new: Dict) -> str:
    body = html_tiles([(COMPARE_TITLES[k], len(diff[k]), "profile(s)") for k in COMPARE_TITLES])
    for kind, title in COMPARE_TITLES.items():
        if diff[kind]:
            body += f"<h2>{title}</h2>" + html_table(["Username", "Platform", "Address"], diff[kind])
    return html_page(TOOL, VERSION, f"{DEV} · {SITE}", "comparison",
                     [("Old", old["when"]), ("New", new["when"])], body)
