from __future__ import annotations

import json
import signal
import sys

from .action_batch import action_batch
from .action_hunt import action_hunt
from .action_variations import action_variations
from .cli_parser import _build_parser
from .colour_design_system import C, clear_screen, color, set_color_enabled
from .config import Config
from .email_candidates import email_to_usernames
from .identity_constants import DEV, SITE, TOOL
from .main_menu import main_menu
from .optional_deps import HAVE_REQ
from .username_safety import (
    offline_mode, set_offline_mode, validate_proxy, validate_username,
)

# ══════════════════════════════════════════════════════════════
#  ENTRY POINT
# ══════════════════════════════════════════════════════════════


def main() -> None:
    Config.load()

    # ── Non-interactive (CLI) mode ───────────────────────────
    if len(sys.argv) > 1:
        parser = _build_parser()
        args   = parser.parse_args()

        if args.no_color:
            set_color_enabled(False)

        if args.timeout:
            Config.set("timeout", args.timeout)
        if args.threads:
            Config.set("threads", args.threads)
        if args.output:
            Config.set("report_dir", args.output)
        if args.proxy:
            try:
                Config.set("proxy", validate_proxy(args.proxy))
            except ValueError as e:
                print(f"ERROR: {e}", file=sys.stderr)
                sys.exit(2)
        if getattr(args, "offline", False):
            set_offline_mode(True)

        if getattr(args, "email", None):
            try:
                cands = email_to_usernames(args.email)
            except ValueError as e:
                print(f"ERROR: {e}", file=sys.stderr)
                sys.exit(2)
            print(json.dumps({"email": args.email, "candidates": cands}, indent=2))
            return

        if not HAVE_REQ and not offline_mode():
            print(
                f"ERROR: requests library not found.\n"
                f"Install with: pip install requests",
                file=sys.stderr,
            )
            sys.exit(1)

        if args.username:
            try:
                validate_username(args.username)
            except ValueError as e:
                print(f"ERROR: {e}", file=sys.stderr)
                sys.exit(2)
            action_hunt(cli_args=args)
        elif args.file:
            action_batch(cli_args=args)
        elif args.variations:
            action_variations(seed=args.variations)
        else:
            parser.print_help()
        return

    # ── Interactive (TUI) mode ───────────────────────────────
    def _sig_handler(sig, frame):
        clear_screen()
        print(color(
            f"\n  [!] {TOOL} interrupted.  {DEV}  ·  {SITE}\n",
            C.YELLOW,
        ))
        sys.exit(0)

    signal.signal(signal.SIGINT,  _sig_handler)
    signal.signal(signal.SIGTERM, _sig_handler)

    try:
        main_menu()
    except KeyboardInterrupt:
        clear_screen()
        print(color(
            f"\n  [!] {TOOL} interrupted.  {DEV}  ·  {SITE}\n",
            C.YELLOW,
        ))
        sys.exit(0)


if __name__ == "__main__":
    main()
