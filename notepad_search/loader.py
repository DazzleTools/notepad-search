"""Loading the tabs Notepad has not loaded yet: always announced, then done.

Loading a tab means selecting it, which brings its window forward and takes
the keyboard focus. Anyone still typing could then change the text, so the
person is always told first and given a countdown. That notice is not
configurable. Nothing here runs when nothing needs loading.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Callable, TextIO

from .desk import Desk, Win

SECONDS_PER_TAB = 0.5    # measured 2026-12-01: 76 tabs in 27 windows took about 37 s
RESTORE_ATTEMPTS = 4
RESTORE_SETTLE = 0.3     # seconds


@dataclass(frozen=True)
class LoadPlan:
    windows: int                       # windows counted
    total: int                         # tabs counted, loaded or not
    loaded: int                        # tabs already loaded
    todo: tuple[tuple[Win, int], ...]  # (window, how many of its tabs are not loaded)

    @property
    def missing(self) -> int:
        return sum(n for _, n in self.todo)


def plan(desk: Desk, wins: list[Win]) -> LoadPlan:
    """Count every window's tabs (slow: UI Automation) against its loaded ones."""
    total = loaded = 0
    todo = []
    for w in wins:
        have = len(desk.loaded_tabs(w))
        count = max(desk.tab_count(w), have)
        total += count
        loaded += have
        if count > have:
            todo.append((w, count - have))
    return LoadPlan(len(wins), total, loaded, tuple(todo))


def announce(p: LoadPlan, countdown: int, out: TextIO, sleep: Callable[[float], None] = time.sleep) -> None:
    seconds = max(1, round(p.missing * SECONDS_PER_TAB))
    wins = len(p.todo)
    out.write(
        f"\nnotepad-search is about to load {p.missing} tab{'s' if p.missing != 1 else ''} "
        f"in {wins} window{'s' if wins != 1 else ''} (about {seconds} s).\n"
        "Each window will come to the front and its tabs will be clicked through.\n"
        "HANDS OFF the keyboard and mouse until it says it is done.\n"
    )
    out.flush()
    for left in range(countdown, 0, -1):
        out.write(f"  starting in {left}...\n")
        out.flush()
        sleep(1)


def restore(desk: Desk, original: int, sleep: Callable[[float], None]) -> bool:
    """Put the person's window back. Retried: Notepad can take the foreground back
    just after a click (measured 2026-12-01: an immediate restore failed in a full
    run and succeeded from a fresh process a moment later)."""
    for _ in range(RESTORE_ATTEMPTS if original else 0):
        sleep(RESTORE_SETTLE)
        if desk.focus(original):
            sleep(RESTORE_SETTLE)
            if desk.foreground() == original:
                return True
    return False


HOLD = 0.5  # seconds in front; measured 2026-12-01: 0.4 s cleared window 21's red button, 0.05 s left 27 red


def clear_attention(desk: Desk, wins: list[tuple[int, Win]], countdown: int, out: TextIO, hold: float = HOLD,
                    sleep: Callable[[float], None] = time.sleep) -> list[int]:
    """Clear red taskbar buttons by holding each window in front for a moment.

    Windows clears a button's attention highlight when its window has been the
    foreground window for a moment; a window that was minimised is minimised
    again afterwards. Announced like loading, because it takes the focus.
    `wins` pairs each window with its number for messages. Returns the numbers
    of windows that could not be brought forward.
    """
    if not wins:
        return []
    seconds = max(1, round(len(wins) * (hold + 0.1)))
    out.write(f"\nnotepad-search is about to bring {len(wins)} Notepad window{'s' if len(wins) != 1 else ''} "
              f"to the front, one at a time for {hold:g} s each (about {seconds} s), to clear red taskbar buttons.\n"
              "HANDS OFF the keyboard and mouse until it says it is done.\n")
    out.flush()
    for left in range(countdown, 0, -1):
        out.write(f"  starting in {left}...\n")
        out.flush()
        sleep(1)
    original = desk.foreground()
    failed = []
    for number, w in wins:
        was_minimized = desk.is_minimized(w.hwnd)
        if desk.focus(w.hwnd):
            sleep(hold)
        else:
            failed.append(number)
        desk.stop_flash(w.hwnd)
        if was_minimized:
            desk.minimize(w.hwnd)
    back = restore(desk, original, sleep)
    if failed:
        out.write("  could not bring forward window " + ", ".join(map(str, failed)) + "\n")
    out.write(f"Done: {len(wins) - len(failed)} of {len(wins)} windows held in front; "
              f"{'your window is back in front' if back else 'could not put your previous window back in front'}. "
              "You can use the keyboard again.\n\n")
    out.flush()
    return failed


def run(desk: Desk, p: LoadPlan, countdown: int, out: TextIO,
        sleep: Callable[[float], None] = time.sleep) -> int:
    """Announce, load every window in the plan, put the person's window back."""
    if not p.todo:
        return 0
    announce(p, countdown, out, sleep)
    original = desk.foreground()
    appeared = 0
    for w, _ in p.todo:
        try:
            appeared += desk.load_window(w)
        except Exception as exc:  # noqa: BLE001 -- one stubborn window does not stop the rest
            out.write(f"  could not load window \"{w.title}\": {exc}\n")
    for w, _ in p.todo:
        desk.stop_flash(w.hwnd)
    restored = restore(desk, original, sleep)
    back = "your window is back in front" if restored else "could not put your previous window back in front"
    out.write(f"Done: {appeared} tab{'s' if appeared != 1 else ''} loaded; {back}. You can use the keyboard again.\n\n")
    out.flush()
    return appeared
