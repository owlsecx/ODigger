from __future__ import annotations

import textwrap

from .banner import show_banner
from .colour_design_system import C, _tw, color, pause
from .site_database import SITES

# ══════════════════════════════════════════════════════════════
#  HELP
# ══════════════════════════════════════════════════════════════

_HELP_TEXT = """\

  PURPOSE
  │  ODigger maps a digital identity across {n_sites}+ platforms
  │  using concurrent HTTP scanning with confidence scoring.
  │
  MODULES
  │  1  Username Hunt      — single username, live results
  │  2  Batch Scan         — multiple usernames from a file
  │  3  Site Browser       — search & browse all platforms
  │  4  Username Variations — scan common name variants
  │  5  Statistics         — platform db & report summary
  │  6  Configuration      — proxy, threads, timeout…
  │
  DETECTION ENGINE
  │  · HTTP status code check (404 / custom codes)
  │  · Response body keyword matching
  │  · Page-length confidence scoring (HIGH / MEDIUM / LOW)
  │  · Retry with exponential back-off on connection errors
  │  · Optional UA rotation across 5 browser profiles
  │
  EXPORT FORMATS
  │  [1] TXT  — plain text report
  │  [2] JSON — machine-readable full output
  │  [3] CSV  — spreadsheet import
  │  [5] HTML — styled interactive report
  │  [4] All  — exports all four formats
  │
  CLI USAGE
  │  odigger.py -u <user>
  │  odigger.py -u <user> -c gaming --threads 50
  │  odigger.py -u <user> --export html -o ./reports
  │  odigger.py -b users.txt --proxy socks5://127.0.0.1:9050
  │  odigger.py -u <user> -q | jq .profiles
  │  odigger.py --variations <user>
  │
  REQUIREMENTS
  │  pip install requests
  │  pip install requests[socks]  # for SOCKS5 proxy
  │
  OUTPUT
  │  Default directory: odigger_reports/
  │  Configurable via [6] Configuration or -o / --output
"""


def show_help() -> None:
    show_banner()
    w   = min(_tw() - 6, 64)
    bdr = color("═" * w, C.CYAN)
    txt = _HELP_TEXT.format(n_sites=len(SITES))

    print(color(f"  ╔{bdr}╗", C.CYAN))
    for raw_line in txt.splitlines():
        # Wrap long lines
        display = raw_line.rstrip()
        if display.startswith("  │"):
            prefix  = "  ║  │  "
            content = display[5:]
            for wl in (textwrap.wrap(content, w - 10) or [""]):
                padded = f"{wl:<{w - 8}}"
                print(color("  ║  │  ", C.CYAN) +
                      color(padded, C.WHITE) +
                      color("║", C.CYAN))
        elif display.strip() and not display.startswith("  │"):
            label   = display.strip()
            padded  = f"  ┌─ {label:<{w - 6}}"
            print(color("  ║", C.CYAN) +
                  color(padded, C.YELLOW + C.BOLD) +
                  color("║", C.CYAN))
        else:
            print(color(f"  ║{' ':^{w + 1}}║", C.CYAN))

    print(color(f"  ╚{bdr}╝\n", C.CYAN))
    pause()
