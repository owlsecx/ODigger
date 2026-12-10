from __future__ import annotations

import re
from typing import Dict, List

from .result_model import Result
from .site_database import SITES
from .username_safety import validate_username

# ══════════════════════════════════════════════════════════════
#  EMAIL → USERNAME CANDIDATES + COVERAGE MATRIX
# ══════════════════════════════════════════════════════════════


def email_to_usernames(email: str) -> List[str]:
    """Derive likely usernames from an email local-part."""
    email = (email or "").strip().lower()
    if "@" not in email or email.count("@") != 1:
        raise ValueError("Not a valid email address")
    local, domain = email.split("@", 1)
    # Reuse username validator pieces
    local = re.sub(r"[^a-z0-9._\-]", "", local)
    if not local:
        raise ValueError("Email local-part empty after sanitise")
    parts = [p for p in re.split(r"[._\-]+", local) if p]
    cands = [local]
    if len(parts) >= 2:
        first, last = parts[0], parts[-1]
        cands += [
            first + last,
            first + "." + last,
            first + "_" + last,
            first[0] + last,
            first + last[0] if last else first,
            last + first,
            first,
            last,
        ]
    # domain-flavoured
    dom = domain.split(".")[0]
    cands += [local + dom, dom + local]
    # dedupe preserve order + validate
    out = []
    seen = set()
    for c in cands:
        c = c.strip("._-")
        if not c or c in seen:
            continue
        try:
            c = validate_username(c)
        except ValueError:
            continue
        seen.add(c)
        out.append(c)
    return out[:25]


def coverage_matrix(results: List["Result"]) -> Dict:
    """Per-category hit coverage summary."""
    by_cat: Dict[str, Dict[str, int]] = {}
    for r in results:
        bucket = by_cat.setdefault(r.category, {"found": 0, "total_hits": 0})
        if r.found:
            bucket["found"] += 1
            bucket["total_hits"] += 1
    # also include site inventory totals
    inventory = {}
    for _name, cat, *_rest in SITES:
        inventory[cat] = inventory.get(cat, 0) + 1
    matrix = []
    for cat, total in sorted(inventory.items()):
        found = by_cat.get(cat, {}).get("found", 0)
        matrix.append({
            "category": cat,
            "platforms": total,
            "hits": found,
            "coverage_pct": round(100.0 * found / total, 1) if total else 0.0,
        })
    return {"categories": matrix, "total_platforms": len(SITES)}
