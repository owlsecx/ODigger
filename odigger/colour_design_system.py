from __future__ import annotations

import os
import shutil
import sys

# ══════════════════════════════════════════════════════════════
#  COLOUR / TERMINAL
# ══════════════════════════════════════════════════════════════


class C:
    RED     = "\033[91m"
    GREEN   = "\033[92m"
    YELLOW  = "\033[93m"
    CYAN    = "\033[96m"
    WHITE   = "\033[97m"
    BOLD    = "\033[1m"
    RESET   = "\033[0m"
    MAGENTA = "\033[95m"
    BLUE    = "\033[94m"
    DIM     = "\033[2m"
    ORANGE  = "\033[38;5;208m"


_COLOR_ENABLED = True


def set_color_enabled(value: bool) -> None:
    """Toggle ANSI colour output at runtime (used by --no-color)."""
    global _COLOR_ENABLED
    _COLOR_ENABLED = bool(value)


def color(text: str, clr: str) -> str:
    if not _COLOR_ENABLED:
        return str(text)
    return clr + str(text) + C.RESET


def _tw() -> int:
    return shutil.get_terminal_size((80, 24)).columns


def _sep(char: str = "─", col: str = C.CYAN) -> str:
    w = min(_tw() - 2, 72)
    return color(char * w, col)


def clear_screen() -> None:
    if sys.stdout.isatty():
        os.system("cls" if os.name == "nt" else "clear")


def pause() -> None:
    try:
        input(color("\n  [↩] Press Enter to continue...", C.YELLOW))
    except EOFError:
        print()
