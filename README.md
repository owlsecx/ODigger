<h1 align="center">🦉 ODigger</h1>

<p align="center"><b>Username OSINT Hunter</b><br/>
100+ platforms · confidence scoring · batch & variations · email → usernames · proxy / Tor · reports</p>

<p align="center">
  <img src="https://img.shields.io/badge/Platform-Linux-0a0a0a?style=flat-square&labelColor=b30000" alt="Platform Linux"/>
  <img src="https://img.shields.io/badge/Category-OReconnaissance-0a0a0a?style=flat-square&labelColor=b30000" alt="Category OReconnaissance"/>
  <img src="https://img.shields.io/badge/License-GPL--3.0--only-0a0a0a?style=flat-square&labelColor=b30000" alt="License GPL-3.0-only"/>
  <img src="https://img.shields.io/badge/Python-3.8%2B-0a0a0a?style=flat-square&labelColor=b30000" alt="Python 3.8+"/>
  <img src="https://img.shields.io/badge/Deps-requests-0a0a0a?style=flat-square&labelColor=b30000" alt="Deps requests"/>
  <img src="https://img.shields.io/badge/OwlSec-Toolkit-0a0a0a?style=flat-square&labelColor=b30000" alt="OwlSec Toolkit"/>
  <img src="https://img.shields.io/badge/Version-1.0-0a0a0a?style=flat-square&labelColor=b30000" alt="Version 1.0"/>
</p>

<p align="center">
  <a href="https://github.com/owlsecx/ODigger/releases/tag/v1.0"><b>⬇️ Download v1.0</b></a> ·
  <a href="https://owlsec.org"><b>owlsec.org</b></a>
</p>

---

> ⚠️ **AUTHORISED USE ONLY** — Use ODigger only for lawful OSINT on identities you are authorised to investigate, and respect each platform's terms. Unauthorised use is illegal.

---

## 📌 Overview

> 🔓 **ODigger is fully open source.** The complete source code is published in this
> repository under the GNU GPL-3.0. Nothing is hidden: read it, build it, audit it.

ODigger maps a digital identity across **100+ platforms** — social, developer,
gaming, forum, creative and productivity — with concurrent HTTP scanning and
confidence scoring. It checks status codes and response-body keywords, scores
each hit HIGH / MEDIUM / LOW, rotates user agents, honours proxies (including
SOCKS5 / Tor) and exports clean TXT / JSON / CSV / HTML reports. An offline
sandbox gives deterministic mock results for testing without touching the network.

---

## 💭 Why I built this

Username enumeration is the first move in almost every OSINT engagement, and I
was tired of juggling a dozen single-purpose lookups. I wanted one offline-first
tool with a curated platform database, honest confidence scoring (not just "200
= found"), a batch mode for lists, a variation generator for the obvious
aliases, an email→username deriver, and reports I could hand over. That's ODigger.

---

## ✨ Features

- **Username hunt** across 100+ platforms with a live progress bar and found-feed
- **Confidence scoring** — status-code + body-keyword analysis, HIGH / MEDIUM / LOW
- **Batch scan** of a username list, and a **variation generator** (suffixes, prefixes, leet, separators)
- **Email → usernames** candidate derivation + per-category coverage matrix
- **Site browser** — search and browse the whole platform database by name / category
- **Proxy support** (http / https / socks4 / socks5), UA rotation, retries with back-off
- **SSRF-safe** username and proxy validation; **offline sandbox** for deterministic testing
- **Exports** — TXT / JSON / CSV / styled HTML
- Interactive menu **+** non-interactive CLI (pipe-friendly `--quiet` JSON)

---

## ⚙️ Requirements

- **Linux**
- Prebuilt binary: no Python needed
- From source: Python 3.8+ and [requests](https://pypi.org/project/requests/) (`--offline` works without it)
- Optional: SOCKS proxy support via `pip install ".[socks]"`

---

## 📥 Install / Download

**Prebuilt Linux x86-64 binary** — download `ODigger` from the
[v1.0 release](https://github.com/owlsecx/ODigger/releases/tag/v1.0):

```bash
chmod +x ODigger
./ODigger --help
```

**From source:**

```bash
git clone https://github.com/owlsecx/ODigger.git
cd ODigger
python3 -m odigger --help        # run in place
pip install .                  # or install the `ODigger` command
```

---

## 🚀 Usage

```bash
ODigger                                        # interactive menu
ODigger -u johndoe                             # hunt one username
ODigger -u johndoe -c gaming -t 50             # one category, 50 threads
ODigger -u johndoe --export html -o ./reports  # hunt + auto-export HTML
ODigger -b users.txt --proxy socks5://127.0.0.1:9050
ODigger -u johndoe -q | jq .profiles           # quiet JSON to stdout
ODigger --variations johndoe                   # scan common variants (asks before scanning)
ODigger --email jane.doe@example.com           # derive candidate usernames
ODigger -u johndoe --offline                   # sandbox (no live HTTP)
ODigger --version
```

`--help` lists every option.

---

## 🗂️ Project layout

A Python package (`odigger/`):

```
LICENSE
README.md
pyproject.toml
.gitignore
ODigger.desktop
odigger/
odigger/__init__.py
odigger/__main__.py
odigger/action_batch.py
odigger/action_config.py
odigger/action_email.py
odigger/action_hunt.py
odigger/action_sites.py
odigger/action_stats.py
odigger/action_variations.py
odigger/banner.py
odigger/cli_parser.py
odigger/colour_design_system.py
odigger/config.py
odigger/email_candidates.py
odigger/entry_point.py
odigger/help_text.py
odigger/http_check_engine.py
odigger/identity_constants.py
odigger/main_menu.py
odigger/optional_deps.py
odigger/rate_limiter.py
odigger/report_engine.py
odigger/result_model.py
odigger/scan_runner.py
odigger/site_database.py
odigger/ui_helpers.py
odigger/username_safety.py
odigger/username_variations.py
```

---

## 🔍 Transparency

ODigger is fully open source: the complete code is in this repository, so you can read
exactly what it does. **No telemetry, no analytics, no licence check-in.** It uses the Python standard library plus requests.
Verify it yourself — read the source.

Release signing, GPL compliance and vulnerability reporting:
[**TRUST.md**](https://github.com/owlsecx/owl-os/blob/main/TRUST.md)

---

## 🤝 Feedback and security

Report suspected vulnerabilities privately to **team@owlsec.org**. See the [security policy](https://github.com/owlsecx/owl-os/blob/main/SECURITY.md).

For non-security bugs and suggestions, [open an issue](https://github.com/owlsecx/ODigger/issues). Pull requests are welcome.

---

## 📦 Part of OwlSec Toolkit

This tool is part of the [OwlSec collection](https://github.com/owlsecx/owl-os#tools) of 313 open-source tools. [Owl OS 1.0 Security Core](https://owlsec.org) includes 275+ original tools and 100+ industry-standard tools.

🔗 [owlsec.org](https://owlsec.org)

---

## ©️ License

© 2026 Khaled.s.Haddad / Owlsec LLC

Released under the [GNU General Public License v3.0 only](LICENSE) (SPDX: `GPL-3.0-only`).
