from __future__ import annotations

import argparse
from typing import Optional

from .action_batch import _scan_many
from .action_hunt import _stop
from .banner import show_banner
from .colour_design_system import C, color, pause
from .config import Config
from .optional_deps import HAVE_REQ
from .ui_helpers import _ask, _info, _pad
from .username_safety import offline_mode, validate_proxy, validate_username
from .username_variations import _gen_variations

# ══════════════════════════════════════════════════════════════
#  ACTION 4 — USERNAME VARIATIONS
# ══════════════════════════════════════════════════════════════


def action_variations(cli_args: Optional[argparse.Namespace] = None) -> None:
    quiet = bool(cli_args and cli_args.quiet)
    if not quiet:
        show_banner()
        print(color("  ┌─ USERNAME VARIATIONS", C.YELLOW + C.BOLD))
        print()
        _info("Auto-generates common variations and scans each one.")
        print()

    if not HAVE_REQ and not offline_mode():
        return _stop("requests not installed — run: pip install requests", cli_args)

    username = cli_args.variations if cli_args else _ask("Base username", "")
    try:
        username = validate_username(username)
        validate_proxy(Config.get("proxy"))
    except ValueError as e:
        return _stop(str(e), cli_args)

    variants = [v for v in _gen_variations(username) if len(v) <= 64]
    if not quiet:
        print(color(
            f"  ┌─ VARIATIONS GENERATED ({len(variants)})",
            C.YELLOW + C.BOLD,
        ))
        for i, v in enumerate(variants, 1):
            marker = color("  ← original", C.DIM) if v == username else ""
            print(f"  {_pad(i, 4, C.DIM)}{color(v, C.CYAN)}{marker}")
        print()
        if _ask(f"Scan all {len(variants)} variations? (y/n)", "y").lower() not in ("y", "yes"):
            if not cli_args:
                pause()
            return
    _scan_many(variants, "variations", cli_args, base=username)
