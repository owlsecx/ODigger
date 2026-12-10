from __future__ import annotations

import time

from .banner import show_banner
from .colour_design_system import C, color
from .site_database import CATEGORIES, SITES
from .ui_helpers import _ask, _warn

# ══════════════════════════════════════════════════════════════
#  ACTION 3 — SITE BROWSER
# ══════════════════════════════════════════════════════════════


def action_sites() -> None:
    while True:
        show_banner()
        print(color(
            f"  ┌─ SITE LIBRARY  ({len(SITES)} platforms)",
            C.YELLOW + C.BOLD,
        ))
        print()

        query = _ask("Search keyword (Enter to browse all)", "").lower()
        print()

        if query:
            filtered = [
                s for s in SITES
                if query in s[0].lower() or
                   query in s[1].lower() or
                   query in s[2].lower()
            ]
            if not filtered:
                _warn(f"No platforms match '{query}'.")
                time.sleep(1.0)
                continue

            print(color(
                f"  ┌─ SEARCH: '{query}'  ({len(filtered)} results)",
                C.ORANGE + C.BOLD,
            ))
            print()
            for name, cat, url_tpl, _, _, notes in filtered:
                base = url_tpl.split("/")[2] if "//" in url_tpl else url_tpl
                note = color(f"  ← {notes}", C.DIM) if notes else ""
                print(
                    f"    {color(name, C.WHITE):<24}"
                    f"  {color(cat, C.CYAN):<12}"
                    f"  {color(base, C.DIM)}"
                    f"{note}"
                )
        else:
            for cat in CATEGORIES:
                cat_list = [s for s in SITES if s[1] == cat]
                print(color(
                    f"  ┌─ {cat.upper()} ({len(cat_list)})",
                    C.ORANGE + C.BOLD,
                ))
                for name, _, url_tpl, _, _, notes in cat_list:
                    base = url_tpl.split("/")[2] if "//" in url_tpl else url_tpl
                    note = color(f"  ← {notes}", C.DIM) if notes else ""
                    print(
                        f"    {color(name, C.WHITE):<24}"
                        f"  {color(base, C.DIM)}"
                        f"{note}"
                    )
                print()

        print()
        print(
            f"  {color('[S]', C.CYAN)} New search"
            f"   {color('[↩]', C.DIM)} Back to menu"
        )
        ch = input(color("  [»] : ", C.CYAN)).strip().upper()
        if ch != "S":
            break
