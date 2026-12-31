from __future__ import annotations

import csv
import html
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from .config import Config
from .htmlkit import html_bars, html_chip, html_page, html_search, html_table, html_tiles
from .identity_constants import DEV, SITE, TOOL, VERSION
from .result_model import Result
from .ui_helpers import _err, _ok
from .username_safety import offline_mode

# ══════════════════════════════════════════════════════════════
#  REPORT ENGINE
# ══════════════════════════════════════════════════════════════


def _export_txt(username: str, results: List[Result],
                elapsed: float, ts: str, out: Path,
                unchecked: List[Result]) -> None:
    by_cat: Dict[str, List[Result]] = {}
    for r in results:
        by_cat.setdefault(r.category, []).append(r)

    lines = [
        f"{TOOL} {VERSION}  ·  {DEV}  ·  {SITE}",
        "=" * 70,
        f"Username  : {username}",
        f"Started   : {ts}",
        f"Profiles  : {len(results)}",
        f"Elapsed   : {elapsed:.2f}s",
        f"Unchecked : {len(unchecked)} platform(s) gave no usable answer",
        *(["SIMULATED : sandbox data, no site was contacted"] if offline_mode() else []),
        "=" * 70, "",
    ]
    for cat in sorted(by_cat.keys()):
        lines.append(f"\n── {cat.upper()} ({len(by_cat[cat])}) ──")
        for r in by_cat[cat]:
            lines.append(
                f"  [{r.ts}]  [{r.confidence:<6}]  "
                f"{r.site:<22}  {r.url}"
            )
    if unchecked:
        lines += ["", "── NOT CHECKED ──"]
        lines += [f"  {r.site:<22}  {r.status}" for r in unchecked]
    lines += ["", "─" * 70, f"{TOOL}  ·  {DEV}  ·  {SITE}"]
    out.write_text("\n".join(lines), encoding="utf-8")


def _export_json(username: str, results: List[Result],
                 elapsed: float, ts: str, out: Path,
                unchecked: List[Result]) -> None:
    data = {
        "tool":      TOOL,
        "version":   VERSION,
        "username":  username,
        "started":   ts,
        "elapsed_s": round(elapsed, 3),
        "simulated": offline_mode(),
        "found":     len(results),
        "profiles":  [r.to_dict() for r in results],
        "not_checked": [{"site": r.site, "status": r.status} for r in unchecked],
    }
    out.write_text(json.dumps(data, indent=2), encoding="utf-8")


def _export_csv(username: str, results: List[Result],
                elapsed: float, ts: str, out: Path,
                unchecked: List[Result]) -> None:
    with open(out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "site", "category", "url", "status",
            "found", "confidence", "response_ms", "ts",
        ])
        writer.writeheader()
        writer.writerows(r.to_dict() for r in results)


CONFIDENCE_SEVERITY = {"HIGH": "good", "MEDIUM": "low", "LOW": "info"}


def _profile_rows(profiles: List[Dict]) -> List[List]:
    """Table rows with a link that only ever opens a web address."""
    rows = []
    for p in profiles:
        url = html.escape(str(p["url"]))
        link = f'<a href="{url}" target="_blank" rel="noopener noreferrer">{url}</a>' \
            if str(p["url"]).startswith(("http://", "https://")) else url
        rows.append([p["site"], p["category"], (link, "b"),
                     (html_chip(p["confidence"].lower(), CONFIDENCE_SEVERITY.get(p["confidence"], "info")), "n"),
                     (f"{p['response_ms']} ms", "n"), (html.escape(str(p["ts"])), "n")])
    return rows


PROFILE_HEADERS = ["Platform", "Category", "Address", "Confidence", "Answer", "Time"]
SIMULATED_NOTE  = '<div class="card"><b>Simulated:</b> sandbox data, no site was contacted</div>\n'


def _export_html(username: str, results: List[Result],
                 elapsed: float, ts: str, out: Path,
                 unchecked: List[Result]) -> None:
    by_cat: Dict[str, int] = {}
    for r in results:
        by_cat[r.category] = by_cat.get(r.category, 0) + 1
    body = SIMULATED_NOTE if offline_mode() else ""
    body += html_tiles([
        ("Profiles found", len(results), f"in {len(by_cat)} categories"),
        ("High confidence", sum(r.confidence == "HIGH" for r in results), "the site tells names apart"),
        ("Not checked", len(unchecked), "platforms gave no usable answer"),
        ("Elapsed", f"{elapsed:.1f}s", "whole scan")])
    if by_cat:
        body += html_bars("Profiles by category", sorted(by_cat.items(), key=lambda x: (-x[1], x[0])))
    body += "<h2>Profiles</h2>" + html_search("Filter by platform, category, address…")
    body += html_table(PROFILE_HEADERS, _profile_rows([r.to_dict() for r in results]), find=True)
    if unchecked:
        body += "<h2>Not checked</h2>" + html_table(["Platform", "Reason"], [[r.site, r.status] for r in unchecked])
    out.write_text(html_page(
        TOOL, VERSION, f"{DEV} · {SITE}", f"profiles of {username}",
        [("Username", username), ("Started", ts)], body,
        "a profile with this name does not prove who owns it"), encoding="utf-8")


def combined_html(data: Dict) -> str:
    """One page for a batch or variations scan."""
    summary = data["summary"]
    body = SIMULATED_NOTE if data["simulated"] else ""
    body += html_tiles([("Usernames", summary["usernames"], "scanned"),
                        ("With profiles", summary["with_hits"], "usernames"),
                        ("Profiles", summary["total_profiles"], "in total")])
    hits = {u: ps for u, ps in data["results"].items() if ps}
    if hits:
        body += html_bars("Profiles per username", sorted(
            ((u, len(ps)) for u, ps in hits.items()), key=lambda x: (-x[1], x[0]))[:30])
        body += "<h2>Profiles</h2>" + html_search("Filter by username, platform, address…")
    for user, profiles in hits.items():
        body += (f'<details class="find" open><summary>{html.escape(user)} ({len(profiles)})</summary>'
                 + html_table(PROFILE_HEADERS, _profile_rows(profiles)) + "</details>\n")
    nothing = [u for u in data["results"] if u not in hits]
    if nothing:
        body += f'<h2>Nothing found</h2><div class="card">{html.escape(", ".join(nothing))}</div>'
    if data.get("unfinished"):
        body += f'<h2>Not scanned yet</h2><div class="card">{html.escape(", ".join(data["unfinished"]))}</div>'
    return html_page(TOOL, VERSION, f"{DEV} · {SITE}", f"{data['kind']} scan", [("Started", data["ts"])], body,
                     "a profile with this name does not prove who owns it")


def export_results(
        username:   str,
        results:    List[Result],
        elapsed:    float,
        ts:         str,
        fmt:        str,
        report_dir: Path,
        quiet:      bool = False,
        unchecked:  Optional[List[Result]] = None,
) -> List[Path]:
    """Export to one or more formats. Returns list of created paths."""
    kinds = {
        "1": "txt", "2": "json", "3": "csv", "5": "html",
        "txt": "txt", "json": "json", "csv": "csv", "html": "html",
    }
    fmt = fmt.strip().lower()
    if fmt in ("4", "all"):
        wanted = ["txt", "json", "csv", "html"]
    elif fmt in kinds:
        wanted = [kinds[fmt]]
    else:
        _err(f"Unknown export format '{fmt}' — nothing was saved.")
        return []

    writers = {"txt": _export_txt, "json": _export_json,
               "csv": _export_csv, "html": _export_html}
    produced: List[Path] = []
    try:
        exact = _exact_file(report_dir)
        if not exact:
            base = _report_base(report_dir, f"odigger_{username}")
        for kind in wanted:
            p = exact or Path(f"{base}.{kind}")
            writers[kind](username, results, elapsed, ts, p, unchecked or [])
            if not quiet:
                _ok(f"{kind.upper():<4} → {p}")
            produced.append(p)
    except OSError as exc:
        print(f"  [✘]  Could not save the report: {exc}", file=sys.stderr)
        return []
    return produced


def _exact_file(report_dir: Path) -> Optional[Path]:
    """--output names one report file (alice.html), not a folder."""
    if report_dir.suffix.lower() not in (".txt", ".json", ".csv", ".html") or report_dir.is_dir():
        return None
    report_dir.parent.mkdir(parents=True, exist_ok=True)
    return report_dir


def _report_base(report_dir: Path, name: str) -> Path:
    """Path without extension that no earlier report uses."""
    report_dir.mkdir(parents=True, exist_ok=True)
    stem = f"{name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    base, n = report_dir / stem, 2
    while list(report_dir.glob(base.name + ".*")):
        base, n = report_dir / f"{stem}_{n}", n + 1
    return base


def save_combined_report(name: str, data: Dict, quiet: bool = False) -> bool:
    """Write a combined report (batch / variations) as JSON and HTML."""
    folder = Path(Config.get("report_dir"))
    text = {".json": json.dumps(data, indent=2), ".html": combined_html(data)}
    try:
        exact = _exact_file(folder)
        base  = None if exact else _report_base(folder, name)
        files = {exact: text[exact.suffix.lower()]} if exact else {
            Path(f"{base}{ext}"): content for ext, content in text.items()}
        for out, content in files.items():
            out.write_text(content, encoding="utf-8")
            if not quiet:
                _ok(f"Saved → {out}")
    except OSError as exc:
        print(f"  [✘]  Could not save the report: {exc}", file=sys.stderr)
        return False
    return True
