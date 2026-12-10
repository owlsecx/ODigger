from __future__ import annotations

from .banner import show_banner
from .colour_design_system import C, clear_screen, color, pause
from .config import Config
from .email_candidates import coverage_matrix, email_to_usernames
from .scan_runner import _run_hunt
from .site_database import SITES
from .ui_helpers import _ask, _err, _info, _ok
from .username_safety import set_offline_mode


def action_email_usernames() -> None:
    clear_screen()
    show_banner()
    print(color("  ┌─ EMAIL → USERNAME CANDIDATES", C.YELLOW + C.BOLD))
    print()
    email = _ask("Email address")
    if not email:
        return
    try:
        cands = email_to_usernames(email)
    except ValueError as e:
        _err(str(e)); pause(); return
    _ok(f"Generated {len(cands)} candidate username(s)")
    for i, c in enumerate(cands, 1):
        print(f"  {color(f'[{i}]', C.CYAN)}  {color(c, C.WHITE)}")
    print()
    go = _ask("Hunt all candidates offline? [y/N]", "N").lower()
    if go not in ("y", "yes"):
        pause(); return
    set_offline_mode(True)
    try:
        all_found = []
        for c in cands[:10]:
            _info(f"Hunting {c} (offline mock)...")
            found, elapsed = _run_hunt(
                c, SITES, threads=int(Config.get("threads")), quiet=True
            )
            _ok(f"{c}: {len(found)} hit(s) in {elapsed:.2f}s")
            all_found.extend(found)
        matrix = coverage_matrix(all_found)
        print()
        print(color("  ┌─ COVERAGE MATRIX", C.YELLOW + C.BOLD))
        for row in matrix["categories"]:
            cat_l = f"{row['category']:<12}"
            print(
                f"  {color(cat_l, C.CYAN)}  "
                f"hits={row['hits']:<3}  platforms={row['platforms']:<3}  "
                f"{row['coverage_pct']}%"
            )
    finally:
        set_offline_mode(False)
    pause()
