from __future__ import annotations

from typing import List

# ══════════════════════════════════════════════════════════════
#  USERNAME VARIATION GENERATOR
# ══════════════════════════════════════════════════════════════


def _gen_variations(base: str) -> List[str]:
    b       = base.lower()
    results = [base]

    # Common suffixes
    for sfx in ("_", ".", "1", "2", "0", "99", "123",
                "x", "official", "_real", "_hq", "me", "irl"):
        v = b + sfx
        if v not in results:
            results.append(v)

    # Common prefixes
    for pfx in ("the", "real", "its", "iam", "official"):
        v = pfx + b
        if v not in results:
            results.append(v)

    # Mid-separator variants
    if len(b) > 4:
        mid = len(b) // 2
        for sep_c in (".", "_"):
            v = b[:mid] + sep_c + b[mid:]
            if v not in results:
                results.append(v)

    # Leet speak
    leet = {"a": "4", "e": "3", "i": "1", "o": "0", "s": "5"}
    leet_ver = "".join(leet.get(c, c) for c in b)
    if leet_ver != b and leet_ver not in results:
        results.append(leet_ver)

    return results[:20]
