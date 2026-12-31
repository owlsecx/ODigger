from __future__ import annotations

import atexit
import json
import os
import signal
import threading
import sys
from pathlib import Path

from .action_batch import action_batch
from .action_check_sites import action_check_sites
from .action_hunt import action_hunt, finish_comparison
from .action_variations import action_variations
from .cli_parser import _build_parser
from .colour_design_system import C, clear_screen, color, set_color_enabled
from .compare import load_report
from .config import Config
from .custom_sites import SITES_FILE, add_sites
from .email_candidates import email_to_usernames
from .identity_constants import DEV, SITE, TOOL
from .main_menu import main_menu
from .site_database import CATEGORIES
from .username_safety import set_offline_mode, validate_proxy

# ══════════════════════════════════════════════════════════════
#  ENTRY POINT
# ══════════════════════════════════════════════════════════════


def single_interrupt() -> None:
    """Make one Ctrl+C count once.

    A packaged program receives it twice, and the second one would break off
    the clean-up that the first one started."""
    armed = True

    def rearm():
        nonlocal armed
        armed = True

    def handler(signum, frame):
        nonlocal armed
        if not armed:           # the second one arrives while the first is raised
            return
        armed = False
        timer = threading.Timer(0.7, rearm)
        timer.daemon = True
        timer.start()
        raise KeyboardInterrupt

    signal.signal(signal.SIGINT, handler)
    atexit.register(signal.signal, signal.SIGINT, signal.SIG_IGN)


def main() -> None:
    single_interrupt()
    Config.load()
    if SITES_FILE.exists():
        try:
            add_sites(SITES_FILE)
        except (OSError, ValueError) as exc:
            print(f"  [!]  Own sites not loaded: {exc}", file=sys.stderr)
    if (not Config.get("color") or not sys.stdout.isatty()
            or os.environ.get("NO_COLOR")):
        set_color_enabled(False)

    # ── Non-interactive (CLI) mode ───────────────────────────
    if len(sys.argv) > 1:
        parser = _build_parser()
        args   = parser.parse_args()

        if args.no_color:
            set_color_enabled(False)

        if args.sites:
            try:
                add_sites(Path(args.sites).expanduser())
            except (OSError, ValueError) as exc:
                print(f"ERROR: {exc}", file=sys.stderr)
                sys.exit(2)
        if args.category and args.category not in CATEGORIES:
            parser.error(f"unknown category '{args.category}' (choose from {', '.join(CATEGORIES)})")
        if args.baseline and not args.username:
            parser.error("--baseline works with -u; --compare takes two saved reports")
        if args.resume and not (args.file or args.variations):
            parser.error("--resume works with -b or --variations")
        kind = Path(args.output).suffix.lower().lstrip(".") if args.output else ""
        if args.compare or args.baseline:
            if args.output and kind != "html":
                parser.error("a comparison is saved as .html")
            try:
                if args.compare:
                    finish_comparison(load_report(args.compare[0]), load_report(args.compare[1]), args)
                load_report(args.baseline)          # a bad file must fail before the scan
            except (OSError, ValueError, KeyError, TypeError) as exc:
                print(f"ERROR: {exc}", file=sys.stderr)
                sys.exit(2)
        elif kind in ("txt", "json", "csv", "html") and not Path(args.output).is_dir():
            if args.export and args.export != kind:
                parser.error(f"--output names a .{kind} file but --export says {args.export}")
            if not args.username and kind not in ("json", "html"):
                parser.error("the combined report of several names is .json or .html")
            args.export = kind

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
        if args.offline:
            set_offline_mode(True)

        if args.email:
            try:
                cands = email_to_usernames(args.email)
            except ValueError as e:
                print(f"ERROR: {e}", file=sys.stderr)
                sys.exit(2)
            print(json.dumps({"email": args.email, "candidates": cands}, indent=2))
            return

        if args.username:
            action_hunt(cli_args=args)
        elif args.file:
            action_batch(cli_args=args)
        elif args.variations:
            action_variations(cli_args=args)
        elif args.check_sites:
            action_check_sites(cli_args=args)
        else:
            parser.error("nothing to do: use -u, -b, --variations, --email, --check-sites or --compare")
        return

    # ── Interactive (TUI) mode ───────────────────────────────
    def _sig_handler(sig, frame):
        clear_screen()
        print(color(
            f"\n  [!] {TOOL} interrupted.  {DEV}  ·  {SITE}\n",
            C.YELLOW,
        ))
        sys.exit(0)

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
