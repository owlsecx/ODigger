from __future__ import annotations

import sys
import time

from .action_batch import action_batch
from .action_check_sites import action_check_sites
from .action_config import action_config
from .action_email import action_email_usernames
from .action_hunt import action_hunt
from .action_sites import action_sites
from .action_stats import action_stats
from .action_variations import action_variations
from .banner import show_banner
from .colour_design_system import C, _sep, clear_screen, color
from .config import Config
from .help_text import show_help
from .identity_constants import DEV, SITE, TOOL
from .optional_deps import HAVE_REQ
from .site_database import SITES
from .ui_helpers import _pad, _warn

# ══════════════════════════════════════════════════════════════
#  MAIN MENU
# ══════════════════════════════════════════════════════════════


def main_menu() -> None:
    while True:
        show_banner()

        req_s = (
            color("✔ requests", C.GREEN)
            if HAVE_REQ
            else color("✘ pip install requests", C.RED)
        )
        info_s = color(
            f"· {len(SITES)} platforms"
            f"  · threads={Config.get('threads')}"
            f"  · timeout={Config.get('timeout')}s",
            C.DIM,
        )
        proxy_val = Config.get("proxy")
        if proxy_val:
            info_s += color(f"  · proxy={proxy_val}", C.ORANGE)

        print(f"  {req_s}  {info_s}")
        print()

        menu_items = [
            ("1", "Username Hunt",        "search one username across all platforms"),
            ("2", "Batch Scan",           "scan multiple usernames from file"),
            ("3", "Site Browser",         f"search & browse {len(SITES)} platforms"),
            ("4", "Username Variations",  "check common name variants automatically"),
            ("5", "Statistics",           "platform database & report overview"),
            ("6", "Configuration",        "edit proxy, threads, timeouts & more"),
            ("7", "Email → Usernames",    "derive candidates from email + coverage matrix"),
            ("8", "Check Sites",          "which platforms work from here right now"),
        ]
        for key, name, desc in menu_items:
            print(
                f"  {color(f'[{key}]', C.YELLOW)}"
                f"  {_pad(name, 20, C.WHITE)}"
                f" {color(f'─ {desc}', C.DIM)}"
            )

        print()
        print(
            f"  {color('[H]', C.CYAN)}  {color('Help / Usage', C.CYAN)}"
            f"                       "
            f"{color('[X]', C.RED)}  {color('Exit', C.RED)}"
        )
        print()
        print(_sep())

        try:
            choice = input(color("  [»] Select: ", C.CYAN)).strip().upper()
        except (EOFError, KeyboardInterrupt):
            choice = "X"

        if   choice == "1": action_hunt()
        elif choice == "2": action_batch()
        elif choice == "3": action_sites()
        elif choice == "4": action_variations()
        elif choice == "5": action_stats()
        elif choice == "6": action_config()
        elif choice == "7": action_email_usernames()
        elif choice == "8": action_check_sites()
        elif choice == "H": show_help()
        elif choice in ("X", "Q", "0"):
            clear_screen()
            print(color(
                f"\n  [✔] {TOOL} closed.  {DEV}  ·  {SITE}\n",
                C.CYAN,
            ))
            sys.exit(0)
        else:
            _warn("Invalid choice.")
            time.sleep(0.5)
