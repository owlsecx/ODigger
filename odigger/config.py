from __future__ import annotations

import json
from pathlib import Path
from typing import Dict

from .username_safety import validate_proxy

# ══════════════════════════════════════════════════════════════
#  CONFIGURATION
# ══════════════════════════════════════════════════════════════

CONFIG_DIR          = Path.home() / ".config" / "odigger"
CONFIG_FILE         = CONFIG_DIR / "config.json"
REPORT_DIR_DEFAULT  = Path("odigger_reports")

DEFAULT_CONFIG: Dict = {
    "threads":      30,
    "timeout":      8,
    "delay":        0.0,
    "proxy":        None,
    "report_dir":   str(REPORT_DIR_DEFAULT),
    "auto_export":  False,
    "export_format":"all",
    "retries":      2,
    "rotate_ua":    True,
    "verify_ssl":   True,
    "color":        True,
}
_LIMITS = {"threads": (1, 200), "timeout": (1, 300), "retries": (1, 10), "delay": (0, 60)}


def check_setting(key: str, value):
    """Return the value in the right type, or raise ValueError."""
    default = DEFAULT_CONFIG[key]
    if isinstance(default, bool):
        if isinstance(value, bool):
            return value
        text = str(value).strip().lower()
        if text in ("true", "1", "yes", "y", "on"):
            return True
        if text in ("false", "0", "no", "n", "off"):
            return False
        raise ValueError("use true or false")
    if key == "proxy":
        text = "" if value is None else str(value).strip()
        return None if text.lower() in ("", "none", "null") else validate_proxy(text)
    if key == "export_format":
        if str(value).lower() not in ("txt", "json", "csv", "html", "all"):
            raise ValueError("use txt, json, csv, html or all")
        return str(value).lower()
    if key in _LIMITS:
        lo, hi = _LIMITS[key]
        number = type(default)(value)
        if not lo <= number <= hi:
            raise ValueError(f"use a number from {lo} to {hi}")
        return number
    if not str(value).strip():
        raise ValueError("a value is required")
    return str(value)


class Config:
    _data: Dict = {}

    @classmethod
    def load(cls) -> None:
        cls._data = dict(DEFAULT_CONFIG)
        try:
            on_disk = json.loads(CONFIG_FILE.read_text("utf-8"))
        except (OSError, ValueError):
            return
        if not isinstance(on_disk, dict):
            return
        for k, v in on_disk.items():
            if k in DEFAULT_CONFIG:
                try:
                    cls._data[k] = check_setting(k, v)
                except ValueError:
                    pass                # hand-edited value of the wrong type

    @classmethod
    def save(cls) -> None:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        CONFIG_FILE.write_text(
            json.dumps(cls._data, indent=2), encoding="utf-8"
        )

    @classmethod
    def get(cls, key: str):
        return cls._data.get(key, DEFAULT_CONFIG.get(key))

    @classmethod
    def set(cls, key: str, value) -> None:
        cls._data[key] = value

    @classmethod
    def all(cls) -> Dict:
        return dict(cls._data)
