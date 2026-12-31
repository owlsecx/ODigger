from __future__ import annotations

import sys
import textwrap
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Callable, Dict, List, Optional, Tuple

from .colour_design_system import C, _tw, color
from .config import Config
from .http_check_engine import _build_session, _check_one
from .rate_limiter import RateLimiter
from .result_model import Result
from .site_database import SITES
from .ui_helpers import _pad, _warn
from .username_safety import offline_mode, validate_proxy, validate_username

# ══════════════════════════════════════════════════════════════
#  CORE SCAN RUNNER
# ══════════════════════════════════════════════════════════════


def _sites_for(category: Optional[str]) -> List[Tuple]:
    return [s for s in SITES if not category or s[1] == category]


def _show_unchecked(unchecked: List[Result]) -> None:
    """Say which platforms gave no usable answer, and why."""
    reasons: Dict[str, List[str]] = {}
    for r in unchecked:
        if r.status == "SAME_FOR_ALL":
            why = "same page for every name"
        elif r.status == "UNCONFIRMED":
            why = "looked like a profile, but not when asked again"
        elif r.status == "NEEDS_ID":
            why = "needs a numeric user ID"
        elif r.status.startswith("STATUS_"):
            why = f"refused the request ({r.status[7:]})"
        elif r.status == "ERR_TIMEOUT":
            why = "no answer in time"
        else:
            why = "connection failed"
        reasons.setdefault(why, []).append(r.site)
    if not reasons:
        return
    print()
    _warn(f"{len(unchecked)} platform(s) could not be checked:")
    for why, names in sorted(reasons.items(), key=lambda x: -len(x[1])):
        text = f"{why}: {', '.join(sorted(names))}"
        for line in textwrap.wrap(text, max(40, min(_tw(), 100) - 8)):
            print(f"       {color(line, C.DIM)}")


def _run_hunt(
        username:      str,
        sites_to_scan: List[Tuple],
        threads:       int,
        quiet:         bool = False,
        controls:      Optional[Dict] = None,
        on_interrupt:  Optional[Callable[[], None]] = None,
) -> Tuple[List[Result], List[Result], float]:
    """Run the scan loop. Returns (found, not checked, elapsed_seconds).

    Raises ValueError for an invalid username or proxy."""

    timeout    = int(Config.get("timeout"))
    retries    = int(Config.get("retries"))
    rotate_ua  = bool(Config.get("rotate_ua"))
    verify_ssl = bool(Config.get("verify_ssl"))
    username   = validate_username(username)
    proxy      = validate_proxy(Config.get("proxy"))
    controls   = {} if controls is None else controls

    rate_lim  = RateLimiter(float(Config.get("delay")))
    session   = None if offline_mode() else _build_session(proxy=proxy)

    total      = len(sites_to_scan)
    results:   List[Result] = []
    unchecked: List[Result] = []
    counter    = {"done": 0, "found": 0}
    lock       = threading.Lock()
    print_lock = threading.Lock()
    stop_evt   = threading.Event()

    if not quiet:
        if offline_mode():
            _warn("Sandbox mode: the results are simulated, no site is contacted.")
        print(color("  ┌─ LIVE RESULTS", C.YELLOW + C.BOLD))
        print()

    # ── Progress bar thread ──────────────────────────────────
    def _progress() -> None:
        while not stop_evt.wait(0.35):
            with lock:
                done  = counter["done"]
                found = counter["found"]
            pct   = done / max(total, 1) * 100
            w     = max(10, min(_tw() - 42, 46))
            bar_n = int(pct / 100 * w)
            bar   = (color("█" * bar_n, C.YELLOW) +
                     color("░" * (w - bar_n), C.DIM))
            line  = (
                f"\r  [{bar}]"
                f" {color(f'{pct:5.1f}%', C.YELLOW)}"
                f"  {color(f'found={found}', C.GREEN)}"
                f"  {color(f'{done}/{total}', C.DIM)}"
                f"   "
            )
            with print_lock:
                print(line, end="", flush=True)

    show_bar = not quiet and sys.stdout.isatty()
    prog_t: Optional[threading.Thread] = None
    if show_bar:
        prog_t = threading.Thread(target=_progress, daemon=True)
        prog_t.start()

    # ── Worker ────────────────────────────────────────────────
    def _do(site: Tuple) -> None:
        if stop_evt.is_set():
            return
        r = _check_one(username, site, session, timeout, retries, rate_lim,
                       verify_ssl, rotate_ua, controls)
        with lock:
            counter["done"] += 1
            if r.found:
                counter["found"] += 1
                results.append(r)
            elif r.status != "NOT_FOUND":
                unchecked.append(r)

        if r.found and not quiet:
            conf_col = {
                "HIGH":   C.GREEN,
                "MEDIUM": C.YELLOW,
                "LOW":    C.DIM,
            }.get(r.confidence, C.WHITE)
            with print_lock:
                if show_bar:
                    print("\r" + " " * max(_tw() - 2, 10) + "\r", end="")
                print(
                    f"  {color('[FOUND]', C.GREEN + C.BOLD)}"
                    f"  {_pad(r.site, 16, C.WHITE)}"
                    f"  {_pad(r.category, 9, C.DIM)}"
                    f"  {_pad(f'[{r.confidence}]', 9, conf_col)}"
                    f"  {color(r.url, C.CYAN)}"
                )

    t_start = time.time()
    with ThreadPoolExecutor(max_workers=max(1, min(int(threads), 200))) as ex:
        futs = [ex.submit(_do, s) for s in sites_to_scan]
        try:
            for fut in as_completed(futs):
                fut.result()
        except KeyboardInterrupt:
            stop_evt.set()
            for fut in futs:
                fut.cancel()
            if on_interrupt:
                on_interrupt()
            print(file=sys.stderr)
            print("  [!] Scan interrupted, showing what was found so far.", file=sys.stderr)
        finally:
            stop_evt.set()              # also ends the bar if a worker failed

    if prog_t:
        prog_t.join(timeout=1.0)
        print("\r" + " " * max(_tw() - 2, 10) + "\r", end="")

    order = {s[0]: i for i, s in enumerate(sites_to_scan)}
    results.sort(key=lambda r: order[r.site])
    unchecked.sort(key=lambda r: order[r.site])
    return results, unchecked, time.time() - t_start
