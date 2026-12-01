"""The desk: the open Notepad windows, seen through one narrow seam.

This is the only module that touches Notepad. Everything else is written
against the `Desk` protocol, and tests use a fake desk. `RealDesk` refuses to
be built inside a pytest run, so no test can read or move the real windows,
even if the code under test is wrong.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from typing import Protocol

ALLOW_ENV = "NOTEPAD_SEARCH_ALLOW_REAL_DESK"


@dataclass(frozen=True)
class Win:
    hwnd: int
    title: str


@dataclass(frozen=True)
class LoadedTab:
    window: int      # the window's hwnd
    control: int     # the tab's text control hwnd
    text: str


class Desk(Protocol):
    def windows(self) -> list[Win]: ...
    def loaded_tabs(self, window: Win) -> list[LoadedTab]: ...
    def tab_count(self, window: Win) -> int: ...          # slow; loaded or not
    def is_window(self, hwnd: int) -> bool: ...
    def read(self, control: int) -> str: ...
    def foreground(self) -> int: ...
    def focus(self, hwnd: int) -> bool: ...                # takes the foreground
    def load_window(self, window: Win) -> int: ...         # takes the foreground
    def stop_flash(self, hwnd: int) -> bool: ...           # silent
    def minimize(self, hwnd: int) -> bool: ...             # changes the layout; does not take focus
    def is_minimized(self, hwnd: int) -> bool: ...


class RealDeskRefused(RuntimeError):
    """A test tried to reach the real Notepad windows."""


class RealDesk:
    def __init__(self) -> None:
        if "pytest" in sys.modules and os.environ.get(ALLOW_ENV) != "1":
            raise RealDeskRefused("tests may not touch the real Notepad windows; use tests/fakes.FakeDesk")
        from ._vendor import notepadlib  # Windows-only imports happen here, not at module import

        self._np = notepadlib

    def windows(self) -> list[Win]:
        # sorted by handle: stable while the windows stay open, unlike the z-order
        found = sorted(self._np.windows(), key=lambda w: w["hwnd"])
        return [Win(w["hwnd"], w["title"]) for w in found]

    def loaded_tabs(self, window: Win) -> list[LoadedTab]:
        return [LoadedTab(window.hwnd, c, self._np.read_text(c)) for c in self._np.text_controls(window.hwnd)]

    def tab_count(self, window: Win) -> int:
        return self._np.tab_count(window.hwnd)

    def is_window(self, hwnd: int) -> bool:
        return self._np.is_window(hwnd)

    def read(self, control: int) -> str:
        return self._np.read_text(control) if self._np.is_window(control) else ""

    def foreground(self) -> int:
        return self._np.foreground()

    def focus(self, hwnd: int) -> bool:
        return self._np.focus(hwnd)

    def load_window(self, window: Win) -> int:
        return self._np.load_window(window.hwnd)

    def stop_flash(self, hwnd: int) -> bool:
        return self._np.stop_flash(hwnd)

    def minimize(self, hwnd: int) -> bool:
        return self._np.minimize(hwnd)

    def is_minimized(self, hwnd: int) -> bool:
        return self._np.is_minimized(hwnd)
