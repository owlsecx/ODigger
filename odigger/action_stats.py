from __future__ import annotations

from pathlib import Path
from typing import Dict

from .banner import show_banner
from .colour_design_system import C, color, pause
from .config import Config
from .site_database import CATEGORIES, SITES
from .ui_helpers import _hit, _info, _pad

# ══════════════════════════════════════════════════════════════
#  ACTION 5 — STATISTICS
# ══════════════════════════════════════════════════════════════


def action_stats() -> None:
    show_banner()
    print(color("  ┌─ STATISTICS & OVERVIEW", C.YELLOW + C.BOLD))
    print()

    total = len(SITES)
    _hit("Total platforms", total, C.YELLOW)
    print()

    # Category breakdown with bar chart
    print(color("  ┌─ PLATFORMS BY CATEGORY", C.ORANGE + C.BOLD))
    print()
    for cat in CATEGORIES:
        n     = sum(1 for s in SITES if s[1] == cat)
        pct   = n / total * 100
        bar_w = 28
        bar_n = int(pct / 100 * bar_w)
        bar   = color("█" * bar_n, C.CYAN) + color("░" * (bar_w - bar_n), C.DIM)
        print(
            f"  {_pad(cat, 9, C.WHITE)}"
            f"  [{bar}]"
            f"  {color(f'{n:>3}', C.YELLOW)}"
            f"  {color(f'{pct:.0f}%', C.DIM)}"
        )

    # Report files
    print()
    print(color("  ┌─ REPORTS", C.ORANGE + C.BOLD))
    rd = Path(Config.get("report_dir"))
    if rd.exists():
        reports  = list(rd.glob("odigger_*"))
        by_ext:  Dict[str, int] = {}
        for p in reports:
            by_ext[p.suffix] = by_ext.get(p.suffix, 0) + 1
        _hit("Directory",     str(rd))
        _hit("Total files",   len(reports), C.CYAN)
        for ext, cnt in sorted(by_ext.items()):
            _hit(f"  {ext} files", cnt, C.DIM)
        if reports:
            latest = max(reports, key=lambda p: p.stat().st_mtime)
            _hit("Latest",       latest.name, C.DIM)
    else:
        _info("No report directory found yet.")

    # Active configuration
    print()
    print(color("  ┌─ ACTIVE CONFIGURATION", C.ORANGE + C.BOLD))
    print()
    for k, v in sorted(Config.all().items()):
        _hit(k, v, C.CYAN)

    pause()
