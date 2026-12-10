from __future__ import annotations

from .colour_design_system import C, _sep, clear_screen, color
from .identity_constants import DEV, SITE, TOOL, VERSION, YEAR

# ══════════════════════════════════════════════════════════════
#  BANNER
# ══════════════════════════════════════════════════════════════


def show_banner() -> None:
    clear_screen()
    print(color(r"""
 ██████╗ ██████╗ ██╗ ██████╗  ██████╗ ███████╗██████╗
 ██╔══██╗██╔══██╗██║██╔════╝ ██╔════╝ ██╔════╝██╔══██╗
 ██║  ██║██║  ██║██║██║  ███╗██║  ███╗█████╗  ██████╔╝
 ██║  ██║██║  ██║██║██║   ██║██║   ██║██╔══╝  ██╔══██╗
 ██████╔╝██████╔╝██║╚██████╔╝╚██████╔╝███████╗██║  ██║
 ╚═════╝ ╚═════╝ ╚═╝ ╚═════╝  ╚═════╝ ╚══════╝╚═╝  ╚═╝""",
              C.YELLOW))
    print(
        color(f"  {TOOL}", C.YELLOW + C.BOLD) +
        color(f"  —  Username OSINT Hunter  {VERSION}", C.WHITE)
    )
    print(
        color(f"  {DEV}", C.CYAN) +
        color(f"  ·  {SITE}", C.CYAN) +
        color(f"  ·  {YEAR}", C.DIM)
    )
    print(_sep())
