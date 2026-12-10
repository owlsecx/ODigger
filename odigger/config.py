from __future__ import annotations

import json
from pathlib import Path
from typing import Dict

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


class Config:
    _data: Dict = {}

    @classmethod
    def load(cls) -> None:
        cls._data = dict(DEFAULT_CONFIG)
        if CONFIG_FILE.exists():
            try:
                on_disk = json.loads(CONFIG_FILE.read_text("utf-8"))
                for k, v in on_disk.items():
                    if k in cls._data:
                        cls._data[k] = v
            except Exception:
                pass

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
