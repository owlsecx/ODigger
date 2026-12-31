from __future__ import annotations

from .colour_design_system import C, color


def _ok  (msg: str) -> None: print(f"  {color('[✔]', C.GREEN)}  {msg}")
def _warn(msg: str) -> None: print(f"  {color('[!]', C.ORANGE)}  {msg}")
def _err (msg: str) -> None: print(f"  {color('[✘]', C.RED)}  {msg}")
def _info(msg: str) -> None: print(f"  {color('[*]', C.CYAN)}  {msg}")


def _hit(label: str, value, col: str = C.WHITE) -> None:
    print(color(f"  {label:<26}", C.DIM) + color(str(value), col))


def _pad(text, width: int, clr: str) -> str:
    """Colour a table cell after padding it, so columns stay aligned."""
    return color(f"{str(text):<{width}}", clr)


def _ask(prompt: str, default: str = "") -> str:
    suffix = (color(f" [{default}]", C.DIM) if default else "")
    try:
        raw = input(
            color(f"  [»] {prompt}", C.CYAN) + suffix +
            color(": ", C.CYAN)
        ).strip()
    except (EOFError, KeyboardInterrupt):
        return default
    return raw if raw else default
