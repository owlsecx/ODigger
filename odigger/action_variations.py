from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from .banner import show_banner
from .colour_design_system import C, _sep, color, pause
from .config import Config
from .identity_constants import TOOL, VERSION
from .optional_deps import HAVE_REQ
from .result_model import Result
from .scan_runner import _run_hunt
from .site_database import SITES
from .ui_helpers import _ask, _err, _info, _ok
from .username_variations import _gen_variations

# ══════════════════════════════════════════════════════════════
#  ACTION 4 — USERNAME VARIATIONS
# ══════════════════════════════════════════════════════════════


def action_variations(seed: Optional[str] = None) -> None:
    show_banner()
    print(color("  ┌─ USERNAME VARIATIONS", C.YELLOW + C.BOLD))
    print()
    _info("Auto-generates common variations and scans each one.")
    print()

    if not HAVE_REQ:
        _err("pip install requests")
        pause()
        return

    username = seed or _ask("Base username", "")
    if not username:
        _err("No username provided.")
        pause()
        return

    variants = _gen_variations(username)

    print()
    print(color(
        f"  ┌─ VARIATIONS GENERATED ({len(variants)})",
        C.YELLOW + C.BOLD,
    ))
    for i, v in enumerate(variants, 1):
        marker = color("  ← original", C.DIM) if v == username else ""
        print(f"  {color(str(i), C.DIM):<5}{color(v, C.CYAN)}{marker}")

    print()
    if _ask(f"Scan all {len(variants)} variations? (y/n)", "y").lower() != "y":
        pause()
        return

    try:
        threads = int(_ask("Threads", str(Config.get("threads"))))
        threads = max(1, min(threads, 200))
    except ValueError:
        threads = Config.get("threads")

    ts          = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    var_found:  Dict[str, List[Result]] = {}

    for idx, var in enumerate(variants, 1):
        print()
        print(color(
            f"  [{idx}/{len(variants)}]  {var}",
            C.YELLOW + C.BOLD,
        ))
        r_list, elapsed = _run_hunt(var, SITES, threads, quiet=False)
        var_found[var]  = r_list
        n = len(r_list)
        if n:
            _ok(f"{color(str(n), C.GREEN)} profile(s) found")
        else:
            _info(f"None found. ({elapsed:.1f}s)")

    # Summary
    print()
    print(_sep("═", C.YELLOW))
    print(color("  ┌─ VARIATIONS SUMMARY", C.YELLOW + C.BOLD))
    for var, r_list in var_found.items():
        if r_list:
            orig_tag = color("  ← original", C.DIM) if var == username else ""
            print(
                f"  {color('◆', C.GREEN)}"
                f"  {color(var, C.YELLOW):<26}"
                f"  {color(str(len(r_list)) + ' profiles', C.GREEN)}"
                f"{orig_tag}"
            )
        else:
            print(
                f"  {color('○', C.DIM)}"
                f"  {color(var, C.DIM):<26}"
                f"  {color('none', C.DIM)}"
            )
    print(_sep("═", C.YELLOW))

    all_results = [r for rs in var_found.values() for r in rs]
    if all_results:
        save = _ask("Export all found profiles? (y/n)", "y").lower()
        if save == "y":
            rd = Path(Config.get("report_dir"))
            rd.mkdir(parents=True, exist_ok=True)
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            out   = rd / f"odigger_variations_{username}_{stamp}.json"
            out.write_text(
                json.dumps({
                    "tool":      TOOL,
                    "version":   VERSION,
                    "base_user": username,
                    "ts":        ts,
                    "variants": {
                        v: [r.to_dict() for r in rs]
                        for v, rs in var_found.items()
                        if rs
                    },
                }, indent=2),
                encoding="utf-8",
            )
            _ok(f"Saved → {out}")

    pause()
