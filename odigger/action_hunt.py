from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from .banner import show_banner
from .colour_design_system import C, _sep, color, pause
from .config import Config
from .optional_deps import HAVE_REQ
from .result_model import Result
from .report_engine import export_results
from .scan_runner import _run_hunt
from .site_database import CATEGORIES, SITES
from .ui_helpers import _ask, _err, _hit, _info, _warn
from .username_safety import offline_mode, validate_username

# ══════════════════════════════════════════════════════════════
#  ACTION 1 — SINGLE USERNAME HUNT
# ══════════════════════════════════════════════════════════════


def action_hunt(cli_args: Optional[argparse.Namespace] = None) -> None:
    quiet_early = bool(cli_args and getattr(cli_args, "quiet", False))
    if not quiet_early:
        show_banner()
        print(color("  ┌─ USERNAME HUNT", C.YELLOW + C.BOLD))
        print()

    if not HAVE_REQ and not offline_mode():
        _err("requests not installed — run: pip install requests")
        if not cli_args:
            pause()
        return

    # ── Username ────────────────────────────────────────────
    username = ""
    if cli_args and getattr(cli_args, "username", None):
        username = cli_args.username.strip()
    if not username:
        username = _ask("Target username", "")
    if not username:
        _err("No username provided.")
        if not cli_args:
            pause()
        return

    try:
        username = validate_username(username)
    except ValueError as e:
        _err(str(e))
        if not cli_args:
            pause()
        return

    # ── Category filter ─────────────────────────────────────
    sites_to_scan = SITES

    if cli_args and getattr(cli_args, "category", None):
        cat = cli_args.category.lower()
        if cat in CATEGORIES:
            sites_to_scan = [s for s in SITES if s[1] == cat]
        else:
            _warn(f"Unknown category '{cat}' — scanning all.")
    elif not cli_args:
        print()
        print(color("  ┌─ CATEGORY FILTER", C.YELLOW + C.BOLD))
        for i, cat in enumerate(CATEGORIES, 1):
            n = sum(1 for s in SITES if s[1] == cat)
            print(f"  {color(str(i), C.DIM):<5}"
                  f"{color(cat, C.CYAN):<16}"
                  f"{color(f'({n} sites)', C.DIM)}")
        print(f"  {color('0', C.DIM):<5}"
              f"{color('All categories', C.WHITE)}")
        print()
        cat_ch = _ask("Category (0 = all)", "0")
        if cat_ch != "0":
            try:
                chosen = CATEGORIES[int(cat_ch) - 1]
                sites_to_scan = [s for s in SITES if s[1] == chosen]
            except (ValueError, IndexError):
                sites_to_scan = SITES

    # ── Threads ─────────────────────────────────────────────
    threads = Config.get("threads")
    if cli_args and getattr(cli_args, "threads", None):
        threads = max(1, min(int(cli_args.threads), 200))
    elif not cli_args:
        try:
            threads = int(_ask("Threads", str(Config.get("threads"))))
            threads = max(1, min(threads, 200))
        except ValueError:
            pass

    proxy   = (getattr(cli_args, "proxy", None) if cli_args else None)
    quiet   = (getattr(cli_args, "quiet", False) if cli_args else False)
    total   = len(sites_to_scan)
    ts      = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    if not quiet:
        print()
        print(_sep())
        _hit("Username",       color(username, C.YELLOW), "")
        _hit("Platforms",      total)
        _hit("Threads",        threads, C.CYAN)
        _hit("Timeout",        f"{Config.get('timeout')}s",    C.DIM)
        _hit("Retries",        Config.get("retries"),           C.DIM)
        _hit("Proxy",          proxy or Config.get("proxy") or "none", C.DIM)
        _hit("SSL verify",     Config.get("verify_ssl"),        C.DIM)
        print(_sep())
        print()

    results, elapsed = _run_hunt(
        username, sites_to_scan, threads,
        quiet=quiet, cli_proxy=proxy,
    )

    # ── Summary ─────────────────────────────────────────────
    if not quiet:
        print()
        print(_sep())
        print(color("  ┌─ SUMMARY", C.YELLOW + C.BOLD))
        _hit("Username",       color(username, C.YELLOW), "")
        _hit("Sites checked",  total)
        _hit("Profiles found", len(results),
              C.GREEN if results else C.DIM)
        _hit("Elapsed",        f"{elapsed:.2f}s")
        if results:
            avg = sum(r.response_ms for r in results) // len(results)
            _hit("Avg response",  f"{avg}ms", C.DIM)
            high   = sum(1 for r in results if r.confidence == "HIGH")
            medium = sum(1 for r in results if r.confidence == "MEDIUM")
            _hit("Confidence",
                  f"HIGH={high}  MEDIUM={medium}",
                  C.DIM)
        print(_sep())

    if not results:
        if not quiet:
            print()
            _info("No profiles found for this username.")
            pause()
        return

    # ── Found profiles by category ───────────────────────────
    if not quiet:
        print()
        print(color("  ┌─ FOUND PROFILES", C.YELLOW + C.BOLD))
        by_cat: Dict[str, List[Result]] = {}
        for r in results:
            by_cat.setdefault(r.category, []).append(r)

        for cat in sorted(by_cat.keys()):
            print()
            print(color(
                f"  ┌─ {cat.upper()} ({len(by_cat[cat])})",
                C.ORANGE + C.BOLD,
            ))
            for r in by_cat[cat]:
                sym = {"HIGH": "◆", "MEDIUM": "◇", "LOW": "○"}.get(r.confidence, "◆")
                col = {"HIGH": C.GREEN, "MEDIUM": C.YELLOW, "LOW": C.DIM}.get(r.confidence, C.WHITE)
                print(
                    f"  {color(sym, col)}"
                    f"  {color(r.site, C.WHITE):<22}"
                    f"  {color(r.url, C.CYAN)}"
                )

    # ── Quiet/CLI JSON output ────────────────────────────────
    if quiet:
        data = {
            "username": username,
            "found":    len(results),
            "elapsed":  round(elapsed, 3),
            "profiles": [r.to_dict() for r in results],
        }
        print(json.dumps(data, indent=2))
        # Auto-export if requested
        if cli_args and getattr(cli_args, "export", None):
            export_results(
                username, results, elapsed, ts,
                cli_args.export,
                Path(Config.get("report_dir")),
                quiet=True,
            )
        return

    # ── Interactive export ───────────────────────────────────
    print()
    print(
        f"  {color('[1]', C.GREEN)} TXT"
        f"  {color('[2]', C.GREEN)} JSON"
        f"  {color('[3]', C.GREEN)} CSV"
        f"  {color('[5]', C.GREEN)} HTML"
        f"  {color('[4]', C.GREEN)} All"
        f"  {color('[Enter]', C.DIM)} Skip"
    )
    fmt = input(color("  [»] Export format: ", C.CYAN)).strip()
    if fmt:
        export_results(
            username, results, elapsed, ts, fmt,
            Path(Config.get("report_dir")),
        )

    pause()
