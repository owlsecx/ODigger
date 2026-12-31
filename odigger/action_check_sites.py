from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, List, Optional, Tuple

from .action_hunt import _stop, _threads_for
from .banner import show_banner
from .colour_design_system import C, color, pause
from .config import Config
from .http_check_engine import _agent_for, _build_session, _fetch, _nobody, _says_missing
from .identity_constants import TOOL, VERSION
from .optional_deps import HAVE_REQ
from .rate_limiter import RateLimiter
from .scan_runner import _sites_for
from .ui_helpers import _info, _ok, _pad, _warn
from .username_safety import offline_mode, validate_proxy

# ══════════════════════════════════════════════════════════════
#  ACTION 8 — CHECK THE SITES
# ══════════════════════════════════════════════════════════════

SITE_STATES = {
    "ok":      ("Working", "says clearly that a name does not exist"),
    "unclear": ("Unclear", "answers a made-up name with a normal page; hits need the page comparison"),
    "refused": ("Refused", "blocks this program or asks for a login"),
    "dead":    ("No answer", "no connection or no answer in time"),
}


def _site_state(site: Tuple, options: Tuple) -> Tuple[str, str]:
    """Ask a site for a name nobody has and see whether it says so."""
    name, _, url_tpl, codes, texts, _ = site
    *common, rotate_ua = options
    nobody = _nobody()
    page, error = _fetch(url_tpl.format(nobody), nobody, *common, _agent_for(name) if rotate_ua else None)
    if page is None:
        return "dead", error[4:].lower().replace("_", " ")
    if page.code in codes or (page.code == 200 and _says_missing(page, texts)):
        return "ok", f"{page.ms}ms"
    if page.code == 200:
        return "unclear", "HTTP 200 for a made-up name"
    return ("dead" if page.code >= 500 else "refused"), f"HTTP {page.code}"


def action_check_sites(cli_args: Optional[argparse.Namespace] = None) -> None:
    """Which platforms can be checked from here at the moment."""
    quiet = bool(cli_args and cli_args.quiet)
    if not quiet:
        show_banner()
        print(color("  ┌─ SITE CHECK", C.YELLOW + C.BOLD))
        print()
    if not HAVE_REQ:
        return _stop("requests not installed — run: pip install requests", cli_args)
    if offline_mode():
        return _stop("the site check needs the network, it cannot run with --offline", cli_args)
    try:
        session = _build_session(validate_proxy(Config.get("proxy")))
    except ValueError as exc:
        return _stop(str(exc), cli_args)
    sites   = _sites_for(cli_args.category if cli_args else None)
    options = (session, int(Config.get("timeout")), int(Config.get("retries")),
               RateLimiter(float(Config.get("delay"))), bool(Config.get("verify_ssl")), bool(Config.get("rotate_ua")))
    if not quiet:
        _info(f"Asking {len(sites)} platforms for a name nobody has …")
    with ThreadPoolExecutor(max_workers=_threads_for(cli_args)) as pool:
        states = list(pool.map(lambda s: _site_state(s, options), sites))
    groups: Dict[str, List[Tuple[str, str]]] = {k: [] for k in SITE_STATES}
    for site, (state, detail) in zip(sites, states):
        groups[state].append((site[0], detail))
    if quiet:
        print(json.dumps({"tool": TOOL, "version": VERSION, "kind": "site check", "sites": {
            k: [{"site": s, "detail": d} for s, d in v] for k, v in groups.items()}}, indent=2))
    else:
        for state, clr in (("ok", C.GREEN), ("unclear", C.YELLOW), ("refused", C.ORANGE), ("dead", C.RED)):
            title, meaning = SITE_STATES[state]
            print()
            print(color(f"  ┌─ {title.upper()} ({len(groups[state])})", clr + C.BOLD) + color(f"  {meaning}", C.DIM))
            for name, detail in sorted(groups[state]):
                print(f"    {_pad(name, 18, C.WHITE)}{color(detail, C.DIM)}")
        print()
        (_warn if groups["dead"] else _ok)(
            f"{len(groups['ok'])} of {len(sites)} platforms work, {len(groups['dead'])} do not answer")
    if cli_args:
        sys.exit(1 if groups["dead"] else 0)
    pause()
