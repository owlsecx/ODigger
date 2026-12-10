from __future__ import annotations

import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Optional, Tuple

from .colour_design_system import C, _tw, color
from .config import Config
from .http_check_engine import _build_session, _check_one
from .rate_limiter import RateLimiter
from .result_model import Result
from .ui_helpers import _err, _warn
from .username_safety import validate_proxy, validate_username

# ══════════════════════════════════════════════════════════════
#  CORE SCAN RUNNER
# ══════════════════════════════════════════════════════════════


def _run_hunt(
        username:      str,
        sites_to_scan: List[Tuple],
        threads:       int,
        quiet:         bool = False,
        cli_proxy:     Optional[str] = None,
) -> Tuple[List[Result], float]:
    """Run the scan loop. Returns (found_results, elapsed_seconds)."""

    timeout    = int(Config.get("timeout"))
    retries    = int(Config.get("retries"))
    delay      = float(Config.get("delay"))
    rotate_ua  = bool(Config.get("rotate_ua"))
    verify_ssl = bool(Config.get("verify_ssl"))
    proxy      = cli_proxy or Config.get("proxy")
    try:
        username = validate_username(username)
        proxy = validate_proxy(proxy) if proxy else None
    except ValueError as ve:
        if not quiet:
            _err(str(ve))
        return [], 0.0

    rate_lim  = RateLimiter(delay)
    session   = _build_session(proxy=proxy)

    total      = len(sites_to_scan)
    results:   List[Result] = []
    counter    = {"done": 0, "found": 0}
    lock       = threading.Lock()
    print_lock = threading.Lock()
    stop_evt   = threading.Event()

    if not quiet:
        print(color("  ┌─ LIVE RESULTS", C.YELLOW + C.BOLD))
        print()

    # ── Progress bar thread ──────────────────────────────────
    def _progress() -> None:
        while not stop_evt.is_set():
            time.sleep(0.35)
            with lock:
                done  = counter["done"]
                found = counter["found"]
            if total == 0:
                continue
            pct   = done / total * 100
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
            print(line, end="", flush=True)

    prog_t: Optional[threading.Thread] = None
    if not quiet:
        prog_t = threading.Thread(target=_progress, daemon=True)
        prog_t.start()

    # ── Worker ────────────────────────────────────────────────
    def _do(site_entry: Tuple) -> None:
        name, cat, url_tpl, nf_codes, nf_text, _notes = site_entry
        r = _check_one(
            username, name, cat, url_tpl,
            nf_codes, nf_text, session,
            timeout, retries, rate_lim,
            verify_ssl, rotate_ua,
        )
        with lock:
            counter["done"] += 1
            if r.found:
                counter["found"] += 1
                results.append(r)

        if r.found and not quiet:
            conf_col = {
                "HIGH":   C.GREEN,
                "MEDIUM": C.YELLOW,
                "LOW":    C.DIM,
            }.get(r.confidence, C.WHITE)
            tag = color(f"[{r.confidence}]", conf_col)
            with print_lock:
                print(
                    f"\r  {color('[FOUND]', C.GREEN + C.BOLD)}"
                    f"  {color(r.site, C.WHITE):<20}"
                    f"  {color(r.category, C.DIM):<10}"
                    f"  {tag:<14}"
                    f"  {color(r.url, C.CYAN)}"
                )

    t_start = time.time()

    try:
        with ThreadPoolExecutor(max_workers=threads) as ex:
            futs = {ex.submit(_do, s): s for s in sites_to_scan}
            for fut in as_completed(futs):
                try:
                    fut.result()
                except Exception:
                    pass
    except KeyboardInterrupt:
        stop_evt.set()
        if not quiet:
            _warn("\nScan interrupted by user.")

    stop_evt.set()
    if prog_t:
        prog_t.join(timeout=1.0)
    if not quiet:
        print("\r" + " " * max(_tw() - 2, 10) + "\r", end="")

    return results, time.time() - t_start
