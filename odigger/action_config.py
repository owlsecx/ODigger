from __future__ import annotations

import time

from .banner import show_banner
from .colour_design_system import C, color
from .config import CONFIG_FILE, DEFAULT_CONFIG, Config
from .ui_helpers import _ask, _info, _ok, _warn

# ══════════════════════════════════════════════════════════════
#  ACTION 6 — CONFIGURATION EDITOR
# ══════════════════════════════════════════════════════════════


def action_config() -> None:
    while True:
        show_banner()
        print(color("  ┌─ CONFIGURATION", C.YELLOW + C.BOLD))
        print()
        _info(f"Config file: {CONFIG_FILE}")
        print()

        items = sorted(Config.all().items())
        for i, (k, v) in enumerate(items, 1):
            print(
                f"  {color(str(i), C.DIM):<4}"
                f"{color(k, C.CYAN):<20}"
                f"  {color(str(v), C.WHITE)}"
            )

        print()
        print(
            f"  {color('[#]', C.YELLOW)} Edit by number   "
            f"{color('[R]', C.RED)} Reset defaults   "
            f"{color('[↩]', C.DIM)} Back"
        )
        print()
        ch = _ask("Choice", "").upper()

        if not ch or ch in ("B", "X", "Q", ""):
            break

        if ch == "R":
            if _ask("Reset ALL settings to defaults? (y/n)", "n").lower() == "y":
                for k, v in DEFAULT_CONFIG.items():
                    Config.set(k, v)
                Config.save()
                _ok("Configuration reset to defaults.")
                time.sleep(0.8)
            continue

        try:
            idx       = int(ch) - 1
            key, cur  = items[idx]
            print()
            _info(f"Current: {key} = {cur}")
            new_str   = _ask(f"New value", str(cur))

            # Type coercion
            if isinstance(cur, bool):
                new_val: object = new_str.lower() in ("true", "1", "yes", "y")
            elif isinstance(cur, int):
                new_val = int(new_str)
            elif isinstance(cur, float):
                new_val = float(new_str)
            elif new_str.lower() in ("none", "null", ""):
                new_val = None
            else:
                new_val = new_str

            Config.set(key, new_val)
            Config.save()
            _ok(f"Saved: {key} = {new_val}")
            time.sleep(0.5)

        except (ValueError, IndexError):
            _warn("Invalid input.")
            time.sleep(0.6)
