from __future__ import annotations

import argparse
import textwrap

from .config import CONFIG_FILE
from .identity_constants import DEV, SITE, TOOL, VERSION
from .site_database import CATEGORIES, SITES

# ══════════════════════════════════════════════════════════════
#  CLI ARGUMENT PARSER
# ══════════════════════════════════════════════════════════════


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=TOOL.lower(),
        description=f"{TOOL} {VERSION} — Username OSINT Hunter  [{DEV} · {SITE}]",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent(f"""
        Examples:
          %(prog)s -u johndoe
          %(prog)s -u johndoe -c gaming -t 50
          %(prog)s -u johndoe --export html -o ./my_reports
          %(prog)s -b users.txt --proxy socks5://127.0.0.1:9050
          %(prog)s -u johndoe -q | jq .profiles
          %(prog)s --variations johndoe

        Categories : {', '.join(CATEGORIES)}
        Platforms  : {len(SITES)}+
        Config     : {CONFIG_FILE}
        """),
    )

    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("-u", "--username",   metavar="USER",
                      help="Single username to hunt")
    mode.add_argument("-b", "--file",       metavar="FILE",
                      help="Batch scan: file with one username per line")
    mode.add_argument("--variations",       metavar="USER",
                      help="Scan common variations of a username")

    parser.add_argument("-c", "--category", metavar="CAT",
                        help=f"Limit to category: {', '.join(CATEGORIES)}")
    parser.add_argument("-t", "--threads",  metavar="N",
                        type=int, default=None,
                        help="Worker threads (default from config)")
    parser.add_argument("--timeout",        metavar="S",
                        type=int, default=None,
                        help="Request timeout in seconds")
    parser.add_argument("--proxy",          metavar="PROXY",
                        help="Proxy URL (http/https/socks5)")
    parser.add_argument("-o", "--output",   metavar="DIR",
                        help="Report output directory")
    parser.add_argument("--export",         metavar="FMT",
                        choices=["txt", "json", "csv", "html", "all"],
                        help="Auto-export format: txt/json/csv/html/all")
    parser.add_argument("-q", "--quiet",    action="store_true",
                        help="JSON output to stdout only (pipe-friendly)")
    parser.add_argument("--no-color",       action="store_true",
                        help="Disable ANSI colour output")
    parser.add_argument("--offline",        action="store_true",
                        help="Sandbox mode: no live HTTP (deterministic mocks)")
    parser.add_argument("--email",          metavar="ADDR",
                        help="Derive username candidates from email and exit")
    parser.add_argument("--version",        action="version",
                        version=f"{TOOL} {VERSION}")

    return parser
