from __future__ import annotations

import argparse
import textwrap

from .config import CONFIG_FILE
from .custom_sites import SITES_FILE
from .identity_constants import DEV, SITE, TOOL, VERSION
from .site_database import CATEGORIES, SITES

# ══════════════════════════════════════════════════════════════
#  CLI ARGUMENT PARSER
# ══════════════════════════════════════════════════════════════


def _positive(text: str) -> int:
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError("must be 1 or more")
    return value


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=TOOL,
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
          %(prog)s -u johndoe -o johndoe.html
          %(prog)s -u johndoe --baseline last-month.json
          %(prog)s -b users.txt --resume
          %(prog)s --sites my-sites.json -u johndoe
          %(prog)s --check-sites -c forum

        Site file  : [{{"name": "My Forum", "category": "forum",
                       "url": "https://forum.example.org/u/{{}}",
                       "not_found_text": ["no such member"]}}]
        Categories : {', '.join(CATEGORIES)}
        Platforms  : {len(SITES)}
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

    mode.add_argument("--check-sites",      action="store_true",
                      help="Test which platforms can be checked from here (exit 1 if one is down)")
    mode.add_argument("--compare",          nargs=2, metavar=("OLD", "NEW"),
                      help="Compare two JSON reports (exit 3 if there are new profiles)")

    parser.add_argument("--baseline",       metavar="OLD",
                        help="With -u: compare with an earlier JSON report")
    parser.add_argument("--resume",         action="store_true",
                        help="With -b / --variations: continue an interrupted scan")
    parser.add_argument("--sites",          metavar="FILE",
                        help=f"Add your own sites from a JSON file (also read from {SITES_FILE})")
    parser.add_argument("-c", "--category", metavar="CAT",
                        type=str.lower,
                        help=f"Limit to category: {', '.join(CATEGORIES)}")
    parser.add_argument("-t", "--threads",  metavar="N",
                        type=_positive, default=None,
                        help="Worker threads (default from config)")
    parser.add_argument("--timeout",        metavar="S",
                        type=_positive, default=None,
                        help="Request timeout in seconds")
    parser.add_argument("--proxy",          metavar="PROXY",
                        help="Proxy URL (http/https/socks5)")
    parser.add_argument("-o", "--output",   metavar="PATH",
                        help="Report folder, or one file such as alice.html (format from the name)")
    parser.add_argument("--export",         metavar="FMT",
                        choices=["txt", "json", "csv", "html", "all"],
                        help="Auto-export format: txt/json/csv/html/all")
    parser.add_argument("-q", "--quiet",    action="store_true",
                        help="JSON output to stdout only (pipe-friendly)")
    parser.add_argument("--no-color",       action="store_true",
                        help="Disable ANSI colour output")
    parser.add_argument("--offline",        action="store_true",
                        help="Sandbox mode: simulated results, no site is contacted")
    parser.add_argument("--email",          metavar="ADDR",
                        help="Derive username candidates from email and exit")
    parser.add_argument("--version",        action="version",
                        version=f"{TOOL} {VERSION}")

    return parser
