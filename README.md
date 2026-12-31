<h1 align="center">🦉 ODigger</h1>

<p align="center"><b>Username OSINT Hunter</b><br/>
99 platforms · confidence scoring · batch & variations · email → usernames · proxy / Tor · reports</p>

<p align="center">
  <img src="https://img.shields.io/badge/Platform-Linux-0a0a0a?style=flat-square&labelColor=b30000"/>
  <img src="https://img.shields.io/badge/Category-ORecon-0a0a0a?style=flat-square&labelColor=b30000"/>
  <img src="https://img.shields.io/badge/License-GPL--3.0--only-0a0a0a?style=flat-square&labelColor=b30000"/>
  <img src="https://img.shields.io/badge/Python-3.8%2B-0a0a0a?style=flat-square&labelColor=b30000"/>
  <img src="https://img.shields.io/badge/Deps-requests-0a0a0a?style=flat-square&labelColor=b30000"/>
  <img src="https://img.shields.io/badge/OwlSec-Toolkit-0a0a0a?style=flat-square&labelColor=b30000"/>
  <img src="https://img.shields.io/badge/Version-2.0.0-0a0a0a?style=flat-square&labelColor=b30000"/>
</p>

<p align="center">
  <a href="https://github.com/owlsecx/ODigger/releases/tag/v2.0.0"><b>⬇️ Download v2.0.0</b></a> ·
  <a href="https://owlsec.org"><b>owlsec.org</b></a>
</p>

---

> ⚠️ **AUTHORISED USE ONLY** — Use ODigger only for lawful OSINT on identities you are authorised to investigate, and respect each platform's terms. Unauthorised use is illegal.

---

## 📌 Overview

> 🔓 **ODigger is fully open source.** The complete source code is published in this
> repository under the GNU GPL-3.0. Nothing is hidden: read it, build it, audit it.

ODigger maps a digital identity across **99 platforms** — social, developer,
gaming, forum, creative and productivity — with concurrent HTTP scanning and
confidence scoring. Every hit is compared with the answer the same site gives for
a random name nobody has, so sites that answer "200" to everything are listed as
not checked instead of found, and a hit has to be the same twice. It rotates user agents, honours proxies (including
SOCKS5 / Tor) and exports clean TXT / JSON / CSV / HTML reports. An offline
sandbox gives simulated results, marked as such, for testing without touching the
network.

---

## 💭 Why I built this

Username enumeration is the first move in almost every OSINT engagement, and I
was tired of juggling a dozen single-purpose lookups. I wanted one offline-first
tool with a curated platform database, honest confidence scoring (not just "200
= found"), a batch mode for lists, a variation generator for the obvious
aliases, an email→username deriver, and reports I could hand over. That's ODigger.

---

## ✨ Features

- **Username hunt** across 99 platforms with a live progress bar and found-feed
- **Confidence scoring** — status code, page title and a control request, HIGH / MEDIUM
- **Honest gaps** — platforms that block the request or answer the same for every name are listed
- **Batch scan** of a username list that can be **resumed** after an interruption, and a
  **variation generator** (suffixes, prefixes, leet, separators)
- **Your own sites** from a JSON file, next to or instead of the built-in ones
- **Site check** — which platforms work, block the request or are down right now
- **Comparison** with an earlier report — new profiles, and those that are gone
- **Email → usernames** candidate derivation + per-category coverage matrix
- **Site browser** — search and browse the whole platform database by name / category
- **Proxy support** (http / https / socks4 / socks5), UA rotation, retries with back-off
- **SSRF-safe** username and proxy validation; **offline sandbox** for deterministic testing
- **Exports** — TXT / JSON / CSV / HTML (one self-contained page), also combined for a batch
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
[v2.0.0 release](https://github.com/owlsecx/ODigger/releases/tag/v2.0.0):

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
ODigger -u johndoe -o johndoe.html             # one file, format from its name
ODigger -u johndoe --baseline last-month.json  # what is new (exit code 3)
ODigger --compare old.json new.json -o diff.html
ODigger -b users.txt --resume                  # continue an interrupted scan
ODigger --sites my-sites.json -u johndoe       # with your own sites
ODigger --check-sites                          # which platforms work (exit code 1 if one is down)
ODigger --variations johndoe                   # scan common variants (asks before scanning)
ODigger --email jane.doe@example.com           # derive candidate usernames
ODigger -u johndoe --offline                   # sandbox (no live HTTP)
ODigger --version
```

`--help` lists every option.

Your own sites go into `~/.config/odigger/sites.json` or a file given with `--sites`. `name`,
`category` and `url` are required, `{}` stands for the username:

```json
[{"name": "My Forum", "category": "forum", "url": "https://forum.example.org/u/{}",
  "not_found_codes": [404], "not_found_text": ["no such member"]}]
```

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
odigger/action_check_sites.py
odigger/action_config.py
odigger/action_email.py
odigger/action_hunt.py
odigger/action_sites.py
odigger/action_stats.py
odigger/action_variations.py
odigger/banner.py
odigger/cli_parser.py
odigger/colour_design_system.py
odigger/compare.py
odigger/config.py
odigger/custom_sites.py
odigger/email_candidates.py
odigger/entry_point.py
odigger/help_text.py
odigger/htmlkit.py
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
