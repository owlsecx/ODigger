from __future__ import annotations

from typing import Dict, List

from .banner import show_banner
from .colour_design_system import C, color, pause
from .config import Config
from .email_candidates import coverage_matrix, email_to_usernames
from .optional_deps import HAVE_REQ
from .result_model import Result
from .scan_runner import _run_hunt
from .site_database import SITES
from .ui_helpers import _ask, _err, _info, _ok, _pad, _warn
from .username_safety import offline_mode, validate_proxy


def action_email_usernames() -> None:
    show_banner()
    print(color("  ┌─ EMAIL → USERNAME CANDIDATES", C.YELLOW + C.BOLD))
    print()
    email = _ask("Email address")
    if not email:
        return
    try:
        cands = email_to_usernames(email)
        validate_proxy(Config.get("proxy"))
    except ValueError as e:
        _err(str(e)); pause(); return
    _ok(f"Generated {len(cands)} candidate username(s)")
    for i, c in enumerate(cands, 1):
        print(f"  {_pad(f'[{i}]', 5, C.CYAN)} {color(c, C.WHITE)}")
    print()
    if not HAVE_REQ and not offline_mode():
        _warn("Install requests to hunt them: pip install requests"); pause(); return
    chosen = cands[:10]
    go = _ask(f"Hunt the first {len(chosen)} candidate(s) now? [y/N]", "N").lower()
    if go not in ("y", "yes"):
        pause(); return
    all_found: List[Result] = []
    controls: Dict = {}
    for c in chosen:
        _info(f"Hunting {c} ...")
        found, unchecked, elapsed = _run_hunt(
            c, SITES, threads=int(Config.get("threads")), quiet=True, controls=controls
        )
        _ok(f"{c}: {len(found)} hit(s), {len(unchecked)} platform(s) not checked, "
            f"{elapsed:.1f}s")
        for r in found:
            print(f"       {_pad(r.site, 16, C.WHITE)}  {color(r.url, C.CYAN)}")
        all_found.extend(found)
    matrix = coverage_matrix(all_found)
    print()
    print(color("  ┌─ COVERAGE MATRIX", C.YELLOW + C.BOLD))
    for row in matrix["categories"]:
        print(
            f"  {_pad(row['category'], 12, C.CYAN)}  "
            f"hits={row['hits']:<3}  platforms={row['platforms']:<3}  "
            f"{row['coverage_pct']}%"
        )
    pause()
