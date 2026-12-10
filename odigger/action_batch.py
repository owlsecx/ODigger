from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from .banner import show_banner
from .colour_design_system import C, _sep, color, pause
from .config import Config
from .identity_constants import TOOL, VERSION
from .optional_deps import HAVE_REQ
from .result_model import Result
from .scan_runner import _run_hunt
from .site_database import SITES
from .ui_helpers import _ask, _err, _hit, _info, _ok

# ══════════════════════════════════════════════════════════════
#  ACTION 2 — BATCH SCAN
# ══════════════════════════════════════════════════════════════


def action_batch(cli_args: Optional[argparse.Namespace] = None) -> None:
    show_banner()
    print(color("  ┌─ BATCH USERNAME SCAN", C.YELLOW + C.BOLD))
    print()
    _info("Scan multiple usernames from a text file.")
    _info("Format: one username per line. Lines starting with # are skipped.")
    print()

    if not HAVE_REQ:
        _err("pip install requests")
        if not cli_args:
            pause()
        return

    # ── File path ────────────────────────────────────────────
    if cli_args and getattr(cli_args, "file", None):
        path = Path(cli_args.file)
    else:
        path = Path(_ask("Usernames file", "usernames.txt"))

    if not path.exists():
        _err(f"File not found: {path}")
        if not cli_args:
            pause()
        return

    try:
        usernames = [
            ln.strip()
            for ln in path.read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.strip().startswith("#")
        ]
    except Exception as exc:
        _err(f"Cannot read file: {exc}")
        if not cli_args:
            pause()
        return

    if not usernames:
        _err("No usernames found in file.")
        if not cli_args:
            pause()
        return

    _ok(f"Loaded {color(str(len(usernames)), C.WHITE)} usernames.")

    threads = Config.get("threads")
    if cli_args and getattr(cli_args, "threads", None):
        threads = max(1, min(int(cli_args.threads), 200))
    else:
        try:
            threads = int(_ask("Threads per username",
                               str(Config.get("threads"))))
            threads = max(1, min(threads, 200))
        except ValueError:
            pass

    proxy      = (getattr(cli_args, "proxy", None) if cli_args else None)
    ts         = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    all_found: Dict[str, List[Result]] = {}

    for idx, username in enumerate(usernames, 1):
        print()
        print(_sep("─", C.DIM))
        print(color(
            f"  [{idx}/{len(usernames)}]  Scanning: {username}",
            C.YELLOW + C.BOLD,
        ))
        print()

        results, elapsed = _run_hunt(
            username, SITES, threads,
            quiet=False, cli_proxy=proxy,
        )
        all_found[username] = results

        n = len(results)
        if n:
            _ok(f"{color(str(n), C.GREEN)} profile(s) found "
                f"in {elapsed:.1f}s")
            for r in results:
                print(
                    f"    {color('◆', C.GREEN)}"
                    f"  {color(r.site, C.WHITE):<22}"
                    f"  {color(r.url, C.CYAN)}"
                )
        else:
            _info(f"No profiles found.  ({elapsed:.1f}s)")

    # ── Batch summary ────────────────────────────────────────
    print()
    print(_sep("═", C.YELLOW))
    print(color("  ┌─ BATCH COMPLETE", C.YELLOW + C.BOLD))
    total_found = sum(len(v) for v in all_found.values())
    _hit("Usernames scanned",    len(usernames))
    _hit("Total profiles found", total_found,
          C.GREEN if total_found else C.DIM)

    with_hits = [u for u, rs in all_found.items() if rs]
    if with_hits:
        _hit("Usernames with hits",  len(with_hits), C.GREEN)
    print(_sep("═", C.YELLOW))

    # ── Export ───────────────────────────────────────────────
    if any(all_found.values()):
        save = _ask("Save batch report? (y/n)", "y").lower()
        if save == "y":
            rd = Path(Config.get("report_dir"))
            rd.mkdir(parents=True, exist_ok=True)
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            out   = rd / f"odigger_batch_{stamp}.json"
            data  = {
                "tool":    TOOL,
                "version": VERSION,
                "ts":      ts,
                "summary": {
                    "usernames": len(usernames),
                    "with_hits": len(with_hits),
                    "total_profiles": total_found,
                },
                "results": {
                    u: [r.to_dict() for r in rs]
                    for u, rs in all_found.items()
                },
            }
            out.write_text(json.dumps(data, indent=2), encoding="utf-8")
            _ok(f"Batch report saved → {out}")

    if not cli_args:
        pause()
