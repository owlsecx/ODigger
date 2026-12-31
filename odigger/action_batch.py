from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from .action_hunt import _export_choice, _stop, _threads_for
from .banner import show_banner
from .colour_design_system import C, _sep, color, pause
from .config import CONFIG_DIR, Config
from .identity_constants import TOOL, VERSION
from .optional_deps import HAVE_REQ
from .report_engine import _exact_file, export_results, save_combined_report
from .result_model import Result
from .scan_runner import _run_hunt, _show_unchecked, _sites_for
from .ui_helpers import _ask, _hit, _info, _ok, _pad
from .username_safety import offline_mode, validate_proxy, validate_username

# ══════════════════════════════════════════════════════════════
#  ACTION 2 — BATCH SCAN
# ══════════════════════════════════════════════════════════════


def action_batch(cli_args: Optional[argparse.Namespace] = None) -> None:
    quiet = bool(cli_args and cli_args.quiet)
    if not quiet:
        show_banner()
        print(color("  ┌─ BATCH USERNAME SCAN", C.YELLOW + C.BOLD))
        print()
        _info("Scan multiple usernames from a text file.")
        _info("Format: one username per line. Lines starting with # are skipped.")
        print()

    if not HAVE_REQ and not offline_mode():
        return _stop("requests not installed — run: pip install requests", cli_args)

    # ── File path ────────────────────────────────────────────
    path = Path(cli_args.file if cli_args else _ask("Usernames file", "usernames.txt")).expanduser()
    try:
        lines = [ln.strip() for ln in path.read_text(encoding="utf-8-sig").splitlines()]
        validate_proxy(Config.get("proxy"))
    except (OSError, ValueError) as exc:
        return _stop(f"Cannot use {path}: {exc}" if isinstance(exc, (OSError, UnicodeError))
                     else str(exc), cli_args)

    usernames: List[str] = []
    for ln in lines:
        if not ln or ln.startswith("#"):
            continue
        try:
            name = validate_username(ln)
        except ValueError as exc:
            print(f"  [!]  Skipped '{ln[:40]}': {exc}", file=sys.stderr)
            continue
        if name not in usernames:
            usernames.append(name)
    if not usernames:
        return _stop("No valid usernames found in file.", cli_args)

    if not quiet:
        _ok(f"Loaded {color(str(len(usernames)), C.WHITE)} usernames.")
    _scan_many(usernames, "batch", cli_args)


def _resume_file(usernames: List[str], sites: List) -> Path:
    """Where the progress of exactly this scan is kept."""
    ident = json.dumps([usernames, [s[2] for s in sites], offline_mode()])
    return CONFIG_DIR / "unfinished" / f"{hashlib.sha256(ident.encode()).hexdigest()[:20]}.json"


def _read_progress(path: Path) -> Dict[str, Dict]:
    """Finished usernames of an interrupted scan, {} when there are none."""
    try:
        done = json.loads(path.read_text(encoding="utf-8"))
        return {u: {k: [Result(**r) for r in v[k]] for k in ("hits", "missed")} for u, v in done.items()}
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return {}


def _write_progress(path: Path, found: Dict, unchecked: Dict) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({u: {
            "hits": [r.to_dict() for r in found[u]], "missed": [r.to_dict() for r in unchecked[u]],
        } for u in found}), encoding="utf-8")
    except OSError as exc:
        print(f"  [!]  Progress cannot be kept: {exc}", file=sys.stderr)


def _scan_many(usernames: List[str], kind: str,
               cli_args: Optional[argparse.Namespace], base: str = "") -> None:
    """Scan a list of names and report them together (batch and variations)."""
    quiet   = bool(cli_args and cli_args.quiet)
    sites   = _sites_for(cli_args.category if cli_args else None)
    threads = _threads_for(cli_args)
    ts      = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    fmt     = _export_choice(cli_args)
    controls:  Dict = {}
    found:     Dict[str, List[Result]] = {}
    unchecked: Dict[str, List[Result]] = {}
    saved_ok = True
    stopped: List[bool] = []

    progress = _resume_file(usernames, sites)
    done     = _read_progress(progress)
    if done and not (cli_args.resume if cli_args else _ask(
            f"An interrupted scan has {len(done)} of {len(usernames)} names done. Continue it? (y/n)", "y"
    ).lower() in ("y", "yes")):
        if cli_args:
            print(f"  [!]  An interrupted scan of this list has {len(done)} name(s) done; "
                  "--resume continues it. Starting again.", file=sys.stderr)
        done = {}
    for username, kept in done.items():
        found[username], unchecked[username] = kept["hits"], kept["missed"]
    if done and not quiet:
        _ok(f"Continuing: {len(done)} of {len(usernames)} usernames are already done.")

    for idx, username in enumerate(usernames, 1):
        if username in found:
            continue
        if not quiet:
            print()
            print(_sep("─", C.DIM))
            print(color(
                f"  [{idx}/{len(usernames)}]  Scanning: {username}",
                C.YELLOW + C.BOLD,
            ))
            print()
        hits, missed, elapsed = _run_hunt(
            username, sites, threads, quiet=quiet, controls=controls,
            on_interrupt=lambda: stopped.append(True),
        )
        if stopped:
            break                       # half a scan must not look like a whole one
        found[username], unchecked[username] = hits, missed
        _write_progress(progress, found, unchecked)
        if not quiet:
            note = f"{len(missed)} of {len(sites)} platforms could not be checked, {elapsed:.1f}s"
            if hits:
                _ok(f"{color(str(len(hits)), C.GREEN)} profile(s) found  ({note})")
            else:
                _info(f"No profiles found  ({note})")
        if fmt and hits and not _exact_file(Path(Config.get("report_dir"))):
            saved_ok = bool(export_results(
                username, hits, elapsed, ts, fmt, Path(Config.get("report_dir")),
                quiet=quiet, unchecked=missed)) and saved_ok

    if not stopped:
        progress.unlink(missing_ok=True)
    left        = [u for u in usernames if u not in found]
    found       = {u: found[u] for u in usernames if u in found}
    total_found = sum(len(v) for v in found.values())
    with_hits   = [u for u, rs in found.items() if rs]
    data = {
        "tool":      TOOL,
        "version":   VERSION,
        "kind":      kind,
        "ts":        ts,
        "simulated": offline_mode(),
        "unfinished": left,
        "summary": {
            "usernames":      len(found),
            "with_hits":      len(with_hits),
            "total_profiles": total_found,
        },
        "results": {u: [r.to_dict() for r in rs] for u, rs in found.items()},
        "not_checked": {u: [{"site": r.site, "status": r.status} for r in rs]
                        for u, rs in unchecked.items()},
    }
    if fmt in ("html", "json", "all") and found:
        saved_ok = save_combined_report(f"odigger_{kind}", data, quiet) and saved_ok
    if quiet:
        print(json.dumps(data, indent=2))
        if stopped:
            sys.exit(130)
        if not saved_ok:
            sys.exit(1)
        return

    # ── Summary ──────────────────────────────────────────────
    print()
    print(_sep("═", C.YELLOW))
    print(color(f"  ┌─ {kind.upper()} {'STOPPED' if stopped else 'COMPLETE'}", C.YELLOW + C.BOLD))
    _hit("Usernames scanned",    f"{len(found)} of {len(usernames)}")
    _hit("Usernames with hits",  len(with_hits), C.GREEN if with_hits else C.DIM)
    _hit("Total profiles found", total_found, C.GREEN if total_found else C.DIM)
    for u, rs in found.items():
        print(
            f"  {color('◆' if rs else '○', C.GREEN if rs else C.DIM)}"
            f"  {_pad(u, 26, C.YELLOW if rs else C.DIM)}"
            f"  {color(f'{len(rs)} profile(s)' if rs else 'none', C.GREEN if rs else C.DIM)}"
            f"{color('  ← original', C.DIM) if u == base else ''}"
        )
    print(_sep("═", C.YELLOW))
    if found:
        _show_unchecked(unchecked[list(found)[-1]])
    if stopped:
        _info(f"{len(left)} username(s) left. Start the same scan again"
              + (" with --resume" if cli_args else "") + " to continue.")

    if not cli_args:
        if total_found and not fmt and _ask("Save combined report, JSON and HTML? (y/n)", "y").lower() in ("y", "yes"):
            save_combined_report(f"odigger_{kind}", data)
        pause()
    elif stopped:
        sys.exit(130)
    elif not saved_ok:
        sys.exit(1)
