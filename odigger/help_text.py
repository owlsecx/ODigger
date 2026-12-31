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
  │  ODigger maps a digital identity across {n_sites} platforms
  │  using concurrent HTTP scanning with confidence scoring.
  │
  MODULES
  │  1  Username Hunt      — single username, live results
  │  2  Batch Scan         — multiple usernames from a file
  │  3  Site Browser       — search & browse all platforms
  │  4  Username Variations — scan common name variants
  │  5  Statistics         — platform db & report summary
  │  6  Configuration      — proxy, threads, timeout…
  │  7  Email → Usernames  — candidates from an address
  │  8  Check Sites        — which platforms work right now
  │
  DETECTION ENGINE
  │  · HTTP status code check (404 / custom codes)
  │  · Page title and visible text matching
  │  · Control request with a random name: a site that answers the same for everybody is reported as not checked
  │  · Confidence HIGH (site tells names apart) / MEDIUM (pages differ)
  │  · Retry with exponential back-off on connection errors
  │  · Optional UA rotation across 5 browser profiles
  │
  EXPORT FORMATS
  │  [1] TXT  — plain text report
  │  [2] JSON — machine-readable full output
  │  [3] CSV  — spreadsheet import
  │  [4] All  — exports all four formats
  │  [5] HTML — styled report
  │
  CLI USAGE
  │  ODigger -u <user>
  │  ODigger -u <user> -c gaming --threads 50
  │  ODigger -u <user> --export html -o ./reports
  │  ODigger -b users.txt --proxy socks5://127.0.0.1:9050
  │  ODigger -u <user> -q | jq .profiles
  │  ODigger --variations <user>
  │  ODigger -u <user> -o report.html
  │  ODigger -u <user> --baseline old.json   (what is new)
  │  ODigger -b users.txt --resume   (after an interruption)
  │  ODigger --check-sites
  │
  OWN SITES
  │  Put them in ~/.config/odigger/sites.json or use --sites FILE. The format is shown by ODigger --help.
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
    w = 66

    def box(text: str, clr: str) -> None:
        print(color("  ║", C.CYAN) + color(f"{text:<{w}}", clr) + color("║", C.CYAN))

    print(color(f"  ╔{'═' * w}╗", C.CYAN))
    for raw_line in _HELP_TEXT.format(n_sites=len(SITES)).splitlines():
        line = raw_line.strip()
        if line.startswith("│"):
            for part in textwrap.wrap(line[1:].strip(), w - 6) or [""]:
                box(f"  │  {part}", C.WHITE)
        elif line:
            box(f"  ┌─ {line}", C.YELLOW + C.BOLD)
        else:
            box("", C.WHITE)
    print(color(f"  ╚{'═' * w}╝\n", C.CYAN))
    pause()
