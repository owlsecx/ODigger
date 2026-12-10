from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List

from .identity_constants import DEV, SITE, TOOL, VERSION
from .result_model import Result
from .ui_helpers import _ok

# ══════════════════════════════════════════════════════════════
#  REPORT ENGINE
# ══════════════════════════════════════════════════════════════


def _export_txt(username: str, results: List[Result],
                elapsed: float, ts: str, out: Path) -> None:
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
        "=" * 70, "",
    ]
    for cat in sorted(by_cat.keys()):
        lines.append(f"\n── {cat.upper()} ({len(by_cat[cat])}) ──")
        for r in by_cat[cat]:
            lines.append(
                f"  [{r.ts}]  [{r.confidence:<6}]  "
                f"{r.site:<22}  {r.url}"
            )
    lines += ["", "─" * 70, f"{TOOL}  ·  {DEV}  ·  {SITE}"]
    out.write_text("\n".join(lines), encoding="utf-8")


def _export_json(username: str, results: List[Result],
                 elapsed: float, ts: str, out: Path) -> None:
    data = {
        "tool":      TOOL,
        "version":   VERSION,
        "username":  username,
        "started":   ts,
        "elapsed_s": round(elapsed, 3),
        "found":     len(results),
        "profiles":  [r.to_dict() for r in results],
    }
    out.write_text(json.dumps(data, indent=2), encoding="utf-8")


def _export_csv(username: str, results: List[Result],
                elapsed: float, ts: str, out: Path) -> None:
    with open(out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "site", "category", "url", "status",
            "found", "confidence", "response_ms", "ts",
        ])
        writer.writeheader()
        writer.writerows(r.to_dict() for r in results)


def _export_html(username: str, results: List[Result],
                 elapsed: float, ts: str, out: Path) -> None:
    by_cat: Dict[str, List[Result]] = {}
    for r in results:
        by_cat.setdefault(r.category, []).append(r)

    rows = ""
    for r in results:
        conf_cls = {
            "HIGH":   "conf-high",
            "MEDIUM": "conf-med",
            "LOW":    "conf-low",
        }.get(r.confidence, "conf-high")
        rows += (
            f"<tr>"
            f"<td>{r.site}</td>"
            f"<td><span class='cat-badge'>{r.category}</span></td>"
            f"<td><a href='{r.url}' target='_blank'>{r.url}</a></td>"
            f"<td><span class='conf-badge {conf_cls}'>{r.confidence}</span></td>"
            f"<td>{r.response_ms}ms</td>"
            f"<td>{r.ts}</td>"
            f"</tr>\n"
        )

    cat_cards = ""
    for cat in sorted(by_cat.keys()):
        items = "".join(
            f"<li><a href='{r.url}' target='_blank'>{r.site}</a></li>"
            for r in by_cat[cat]
        )
        cat_cards += (
            f"<div class='cat-card'>"
            f"<h3>{cat.upper()}</h3>"
            f"<p class='cat-count'>{len(by_cat[cat])}</p>"
            f"<ul>{items}</ul>"
            f"</div>"
        )

    html = (
        "<!DOCTYPE html>\n"
        "<html lang='en'>\n"
        "<head>\n"
        "<meta charset='UTF-8'>\n"
        "<meta name='viewport' content='width=device-width, initial-scale=1.0'>\n"
        f"<title>ODigger Report — {username}</title>\n"
        "<style>\n"
        "  :root {--bg:#0d1117;--surface:#161b22;--border:#30363d;"
        "--text:#e6edf3;--muted:#8b949e;--accent:#f0a500;"
        "--green:#3fb950;--blue:#58a6ff;--red:#f85149;"
        "--orange:#db6d28;--font:'JetBrains Mono','Fira Code','Consolas',monospace;}\n"
        "  *{box-sizing:border-box;margin:0;padding:0;}\n"
        "  body{background:var(--bg);color:var(--text);font-family:var(--font);font-size:14px;}\n"
        "  a{color:var(--blue);text-decoration:none;} a:hover{text-decoration:underline;}\n"
        "  header{background:var(--surface);border-bottom:1px solid var(--border);padding:24px 40px;}\n"
        "  header h1{color:var(--accent);font-size:1.8rem;letter-spacing:3px;}\n"
        "  header p{color:var(--muted);font-size:.85rem;margin-top:6px;}\n"
        "  .meta{display:flex;gap:32px;padding:16px 40px;"
        "background:var(--surface);border-bottom:1px solid var(--border);flex-wrap:wrap;}\n"
        "  .meta-item{display:flex;flex-direction:column;}\n"
        "  .meta-label{font-size:.7rem;color:var(--muted);text-transform:uppercase;letter-spacing:1px;}\n"
        "  .meta-value{font-size:1rem;font-weight:bold;}\n"
        "  .accent{color:var(--accent);} .green{color:var(--green);}\n"
        "  main{padding:32px 40px;}\n"
        "  h2{color:var(--accent);margin-bottom:16px;font-size:.85rem;text-transform:uppercase;"
        "letter-spacing:2px;border-bottom:1px solid var(--border);padding-bottom:8px;}\n"
        "  .cat-grid{display:flex;flex-wrap:wrap;gap:14px;margin-bottom:40px;}\n"
        "  .cat-card{background:var(--surface);border:1px solid var(--border);"
        "border-radius:8px;padding:16px;min-width:170px;}\n"
        "  .cat-card h3{color:var(--orange);font-size:.75rem;text-transform:uppercase;"
        "letter-spacing:1px;margin-bottom:6px;}\n"
        "  .cat-count{color:var(--green);font-size:1.4rem;font-weight:bold;margin-bottom:8px;}\n"
        "  .cat-card ul{list-style:none;}\n"
        "  .cat-card ul li{font-size:.78rem;color:var(--muted);padding:2px 0;}\n"
        "  table{width:100%;border-collapse:collapse;font-size:.85rem;}\n"
        "  th{background:var(--surface);color:var(--muted);text-align:left;"
        "padding:10px 14px;border-bottom:2px solid var(--border);"
        "text-transform:uppercase;font-size:.72rem;letter-spacing:1px;}\n"
        "  td{padding:10px 14px;border-bottom:1px solid var(--border);vertical-align:middle;}\n"
        "  tr:hover td{background:rgba(255,255,255,.025);}\n"
        "  td a{word-break:break-all;}\n"
        "  .cat-badge{background:rgba(240,165,0,.12);color:var(--accent);"
        "border-radius:4px;padding:2px 8px;font-size:.72rem;}\n"
        "  .conf-badge{border-radius:4px;padding:2px 8px;font-size:.72rem;font-weight:bold;}\n"
        "  .conf-high{background:rgba(63,185,80,.12);color:var(--green);}\n"
        "  .conf-med{background:rgba(88,166,255,.12);color:var(--blue);}\n"
        "  .conf-low{background:rgba(248,81,73,.12);color:var(--red);}\n"
        "  footer{padding:20px 40px;text-align:center;color:var(--muted);"
        "font-size:.78rem;border-top:1px solid var(--border);}\n"
        "</style>\n"
        "</head>\n"
        "<body>\n"
        "<header>\n"
        "  <h1>⬡ ODIGGER</h1>\n"
        f"  <p>Username OSINT Hunter &nbsp;·&nbsp; {TOOL} {VERSION} "
        f"&nbsp;·&nbsp; {DEV} &nbsp;·&nbsp; {SITE}</p>\n"
        "</header>\n"
        "<div class='meta'>\n"
        f"  <div class='meta-item'><span class='meta-label'>Target</span>"
        f"<span class='meta-value accent'>{username}</span></div>\n"
        f"  <div class='meta-item'><span class='meta-label'>Profiles Found</span>"
        f"<span class='meta-value green'>{len(results)}</span></div>\n"
        f"  <div class='meta-item'><span class='meta-label'>Elapsed</span>"
        f"<span class='meta-value'>{elapsed:.2f}s</span></div>\n"
        f"  <div class='meta-item'><span class='meta-label'>Scanned</span>"
        f"<span class='meta-value'>{ts}</span></div>\n"
        "</div>\n"
        "<main>\n"
        "  <h2>Results by Category</h2>\n"
        f"  <div class='cat-grid'>{cat_cards}</div>\n"
        "  <h2>All Found Profiles</h2>\n"
        "  <table>\n"
        "    <thead><tr>"
        "<th>Platform</th><th>Category</th><th>URL</th>"
        "<th>Confidence</th><th>Response</th><th>Time</th>"
        "</tr></thead>\n"
        f"    <tbody>{rows}</tbody>\n"
        "  </table>\n"
        "</main>\n"
        f"<footer><p>Generated by {TOOL} {VERSION} &nbsp;·&nbsp; "
        f"{DEV} &nbsp;·&nbsp; {SITE} &nbsp;·&nbsp; {ts}</p></footer>\n"
        "</body>\n"
        "</html>"
    )
    out.write_text(html, encoding="utf-8")


def export_results(
        username:   str,
        results:    List[Result],
        elapsed:    float,
        ts:         str,
        fmt:        str,
        report_dir: Path,
        quiet:      bool = False,
) -> List[Path]:
    """Export to one or more formats. Returns list of created paths."""
    report_dir.mkdir(parents=True, exist_ok=True)
    stamp   = datetime.now().strftime("%Y%m%d_%H%M%S")
    base    = report_dir / f"odigger_{username}_{stamp}"
    produced: List[Path] = []

    do_txt  = fmt in ("1", "txt",  "all", "4")
    do_json = fmt in ("2", "json", "all", "4")
    do_csv  = fmt in ("3", "csv",  "all", "4")
    do_html = fmt in ("5", "html", "all", "4")

    if do_txt:
        p = Path(str(base) + ".txt")
        _export_txt(username, results, elapsed, ts, p)
        if not quiet: _ok(f"TXT  → {p}")
        produced.append(p)

    if do_json:
        p = Path(str(base) + ".json")
        _export_json(username, results, elapsed, ts, p)
        if not quiet: _ok(f"JSON → {p}")
        produced.append(p)

    if do_csv:
        p = Path(str(base) + ".csv")
        _export_csv(username, results, elapsed, ts, p)
        if not quiet: _ok(f"CSV  → {p}")
        produced.append(p)

    if do_html:
        p = Path(str(base) + ".html")
        _export_html(username, results, elapsed, ts, p)
        if not quiet: _ok(f"HTML → {p}")
        produced.append(p)

    return produced
