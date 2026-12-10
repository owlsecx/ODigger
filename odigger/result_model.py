from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict

# ══════════════════════════════════════════════════════════════
#  DATA CLASSES
# ══════════════════════════════════════════════════════════════


@dataclass
class Result:
    site:        str
    category:    str
    url:         str
    status:      str            # FOUND / NOT_FOUND / ERR_xxx / STATUS_xxx
    found:       bool
    confidence:  str = "HIGH"  # HIGH / MEDIUM / LOW
    response_ms: int = 0
    ts: str = field(
        default_factory=lambda: datetime.now().strftime("%H:%M:%S")
    )

    def to_dict(self) -> Dict:
        return {
            "site":        self.site,
            "category":    self.category,
            "url":         self.url,
            "status":      self.status,
            "found":       self.found,
            "confidence":  self.confidence,
            "response_ms": self.response_ms,
            "ts":          self.ts,
        }
