"""U1 -- can notepad-search bring a Notepad window to the front? TAKES FOCUS.

Run only on the maintainer's go (given 2026-12-01 ~04:05). Brings one Notepad
window forward, minimises it, brings it forward again, then puts the original
foreground window back. Also counts visible text controls per window (silent).

Prediction (written before running): from a console that is itself in the
background (Claude Code's shell), SetForegroundWindow may be refused by the
Windows foreground lock; if refused, the window flashes in the taskbar
instead. Normal and minimised windows behave the same when it is allowed.
Visible text controls: exactly one per window that has any loaded tab.

Prints handles and counts only, never titles or text.
"""
import time
from collections import Counter

from notepad_search._vendor import notepadlib as np

orig = np.foreground()
wins = sorted(np.windows(), key=lambda w: w["hwnd"])
candidates = [w for w in wins if w["hwnd"] != orig and np.text_controls(w["hwnd"])]
target = candidates[len(candidates) // 2]["hwnd"]
print(f"original foreground: {orig} (is Notepad: {any(w['hwnd'] == orig for w in wins)}); target: {target}")

t0 = time.perf_counter()
ok_normal = np.focus(target)
print(f"normal window:    focus -> {ok_normal}  ({time.perf_counter() - t0:.3f} s); fg now {np.foreground()}")
time.sleep(1.0)

import win32con, win32gui  # noqa: E401,E402
win32gui.ShowWindow(target, win32con.SW_MINIMIZE)
time.sleep(0.5)
print(f"minimised: IsIconic={bool(win32gui.IsIconic(target))}")
t0 = time.perf_counter()
ok_min = np.focus(target)
print(f"minimised window: focus -> {ok_min}  ({time.perf_counter() - t0:.3f} s); "
      f"IsIconic after={bool(win32gui.IsIconic(target))}; fg now {np.foreground()}")
time.sleep(1.0)

back = np.focus(orig) if orig else False
print(f"original window put back: {back}; fg now {np.foreground()}")

visible = Counter()
for w in wins:
    controls = np.text_controls(w["hwnd"])
    if controls:
        visible[sum(1 for c in controls if np.is_visible(c))] += 1
print(f"windows with loaded tabs, by number of VISIBLE text controls: {dict(sorted(visible.items()))}")
