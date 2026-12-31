from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from .banner import show_banner
from .colour_design_system import C, _sep, color, pause
from .compare import compare_reports, comparison_html, load_report, print_comparison
from .config import Config
from .optional_deps import HAVE_REQ
from .result_model import Result
from .report_engine import export_results
from .scan_runner import _run_hunt, _show_unchecked, _sites_for
from .site_database import CATEGORIES
from .ui_helpers import _ask, _err, _hit, _info, _ok, _pad, _warn
from .username_safety import offline_mode, validate_proxy, validate_username

# ══════════════════════════════════════════════════════════════
#  ACTION 1 — SINGLE USERNAME HUNT
# ══════════════════════════════════════════════════════════════


def _stop(msg: str, cli_args) -> None:
    """End an action with an error: exit code 2 on the command line."""
    if cli_args:
        print(f"ERROR: {msg}", file=sys.stderr)
        sys.exit(2)
    _err(msg)
    pause()


def _threads_for(cli_args) -> int:
    threads = Config.get("threads")     # --threads is already stored there
    if not cli_args:
        try:
            threads = int(_ask("Threads", str(threads)))
        except ValueError:
            _warn(f"Not a number — using {threads}")
    return max(1, min(int(threads), 200))


def _export_choice(cli_args) -> str:
    """Format asked for by --export or by the auto_export setting."""
    if cli_args and cli_args.export:
        return cli_args.export
    return Config.get("export_format") if Config.get("auto_export") else ""


def finish_comparison(old: Dict, new: Dict, cli_args) -> None:
    """Show or save a comparison; exit code 3 = new profiles."""
    diff = compare_reports(old, new)
    if cli_args.quiet:
        print(json.dumps({k: [dict(zip(("username", "site", "url"), row)) for row in v]
                          for k, v in diff.items()}, indent=2))
    else:
        print_comparison(diff)
    if cli_args.output:
        out = Path(cli_args.output).expanduser()
        try:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(comparison_html(diff, old, new), encoding="utf-8")
        except OSError as exc:
            _stop(f"cannot write {out}: {exc}", cli_args)
        if not cli_args.quiet:
            _ok(f"Saved → {out}")
    sys.exit(3 if diff["new"] else 0)


def action_hunt(cli_args: Optional[argparse.Namespace] = None) -> None:
    quiet = bool(cli_args and cli_args.quiet)
    if not quiet:
        show_banner()
        print(color("  ┌─ USERNAME HUNT", C.YELLOW + C.BOLD))
        print()

    if not HAVE_REQ and not offline_mode():
        return _stop("requests not installed — run: pip install requests", cli_args)

    # ── Username ────────────────────────────────────────────
    username = cli_args.username if cli_args else _ask("Target username", "")
    try:
        username = validate_username(username)
        validate_proxy(Config.get("proxy"))
    except ValueError as e:
        return _stop(str(e), cli_args)

    # ── Category filter ─────────────────────────────────────
    sites_to_scan = _sites_for(cli_args.category if cli_args else None)
    if not cli_args:
        print()
        print(color("  ┌─ CATEGORY FILTER", C.YELLOW + C.BOLD))
        for i, cat in enumerate(CATEGORIES, 1):
            print(f"  {_pad(i, 3, C.DIM)}"
                  f"{_pad(cat, 10, C.CYAN)}"
                  f"{color(f'({len(_sites_for(cat))} sites)', C.DIM)}")
        print(f"  {_pad(0, 3, C.DIM)}"
              f"{color('All categories', C.WHITE)}")
        print()
        cat_ch = _ask("Category (0 = all)", "0")
        if cat_ch.isdigit() and 1 <= int(cat_ch) <= len(CATEGORIES):
            sites_to_scan = _sites_for(CATEGORIES[int(cat_ch) - 1])
        elif cat_ch != "0":
            _warn("Unknown category — scanning all.")

    threads = _threads_for(cli_args)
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
        _hit("Proxy",          Config.get("proxy") or "none",   C.DIM)
        _hit("SSL verify",     Config.get("verify_ssl"),        C.DIM)
        print(_sep())
        print()

    results, unchecked, elapsed = _run_hunt(
        username, sites_to_scan, threads, quiet=quiet,
    )
    fmt        = _export_choice(cli_args)
    report_dir = Path(Config.get("report_dir"))
    if cli_args and cli_args.baseline:
        old = load_report(cli_args.baseline)
        new = {"when": ts, "users": {username}, "found": {(username, r.site): r.url for r in results},
               "blind": {(username, r.site) for r in unchecked}}
        return finish_comparison(old, new, cli_args)

    # ── Quiet/CLI JSON output ────────────────────────────────
    if quiet:
        print(json.dumps({
            "username":    username,
            "found":       len(results),
            "elapsed":     round(elapsed, 3),
            "simulated":   offline_mode(),
            "profiles":    [r.to_dict() for r in results],
            "not_checked": [{"site": r.site, "status": r.status} for r in unchecked],
        }, indent=2))
        if fmt and not export_results(username, results, elapsed, ts, fmt, report_dir,
                                      quiet=True, unchecked=unchecked):
            sys.exit(1)
        return

    # ── Summary ─────────────────────────────────────────────
    print()
    print(_sep())
    print(color("  ┌─ SUMMARY", C.YELLOW + C.BOLD))
    _hit("Username",       color(username, C.YELLOW), "")
    _hit("Sites checked",  f"{total - len(unchecked)} of {total}")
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
    _show_unchecked(unchecked)

    # ── Found profiles by category ───────────────────────────
    if results:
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
                    f"  {_pad(r.site, 16, C.WHITE)}"
                    f"  {color(r.url, C.CYAN)}"
                )
    else:
        print()
        _info("No profiles found on the platforms that could be checked.")

    # ── Export ───────────────────────────────────────────────
    if not fmt and results and not cli_args:
        print()
        print(
            f"  {color('[1]', C.GREEN)} TXT"
            f"  {color('[2]', C.GREEN)} JSON"
            f"  {color('[3]', C.GREEN)} CSV"
            f"  {color('[4]', C.GREEN)} All"
            f"  {color('[5]', C.GREEN)} HTML"
            f"  {color('[Enter]', C.DIM)} Skip"
        )
        fmt = _ask("Export format", "")
    if fmt:
        print()
        saved = export_results(username, results, elapsed, ts, fmt, report_dir,
                               unchecked=unchecked)
        if cli_args and not saved:
            sys.exit(1)

    if not cli_args:
        pause()
