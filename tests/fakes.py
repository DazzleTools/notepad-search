"""FakeDesk: the only desk a test may use. It records every call."""

from __future__ import annotations

from dataclasses import dataclass, field

from notepad_search.desk import LoadedTab, Win


@dataclass
class FakeWindow:
    hwnd: int
    title: str
    loaded: list[str]                      # texts of loaded tabs
    unloaded: list[str] = field(default_factory=list)


class FakeDesk:
    FOCUS_CALLS = ("focus", "load_window")

    def __init__(self, windows: list[FakeWindow], foreground: int = 999, refuse_focus: bool = False):
        self._windows = windows
        self._foreground = foreground
        self.refuse_focus = refuse_focus
        self.calls: list[tuple] = []
        self.events: list[str] = []        # shared timeline with the test's output stream, if given

    def _by_hwnd(self, hwnd):
        return next(w for w in self._windows if w.hwnd == hwnd)

    def _control(self, hwnd, i):
        return hwnd * 100 + i

    def windows(self):
        self.calls.append(("windows",))
        return [Win(w.hwnd, w.title) for w in sorted(self._windows, key=lambda w: w.hwnd)]

    def loaded_tabs(self, window):
        self.calls.append(("loaded_tabs", window.hwnd))
        w = self._by_hwnd(window.hwnd)
        return [LoadedTab(w.hwnd, self._control(w.hwnd, i), t) for i, t in enumerate(w.loaded)]

    def tab_count(self, window):
        self.calls.append(("tab_count", window.hwnd))
        w = self._by_hwnd(window.hwnd)
        return len(w.loaded) + len(w.unloaded)

    def is_window(self, hwnd):
        return any(w.hwnd == hwnd for w in self._windows)

    def read(self, control):
        hwnd, i = divmod(control, 100)
        try:
            return self._by_hwnd(hwnd).loaded[i]
        except (StopIteration, IndexError):
            return ""

    def foreground(self):
        self.calls.append(("foreground",))
        return self._foreground

    def focus(self, hwnd):
        self.calls.append(("focus", hwnd))
        self.events.append(f"focus {hwnd}")
        if self.refuse_focus or not self.is_window(hwnd) and hwnd != 999:
            return False
        self._foreground = hwnd
        return True

    def load_window(self, window):
        self.calls.append(("load_window", window.hwnd))
        self.events.append(f"load {window.hwnd}")
        w = self._by_hwnd(window.hwnd)
        n = len(w.unloaded)
        w.loaded.extend(w.unloaded)
        w.unloaded = []
        self._foreground = w.hwnd
        return n

    minimized: set = None

    def minimize(self, hwnd):
        self.calls.append(("minimize", hwnd))
        if self.minimized is None:
            self.minimized = set()
        self.minimized.add(hwnd)
        return True

    def is_minimized(self, hwnd):
        return hwnd in (self.minimized or set())

    def stop_flash(self, hwnd):
        self.calls.append(("stop_flash", hwnd))
        return self.is_window(hwnd)

    def focus_calls(self):
        return [c for c in self.calls if c[0] in self.FOCUS_CALLS]
