"""Does the loader put the person's window back after clicking through tabs? TAKES FOCUS.

Run on the maintainer's go (2026-12-01 ~04:05). Clicks through the tabs of ONE
Notepad window with more than one tab (all already loaded, so nothing new is
created; its active tab is restored), then restores the original foreground
twice: immediately (the first build's behaviour) and with the loader's settle
and retries.

Prediction (written before running): the immediate restore fails at least
sometimes (that is what the 46.8 s run showed); the settled restore succeeds.

Prints handles and booleans only.
"""
from notepad_search._vendor import notepadlib as np
from notepad_search.desk import Win
from notepad_search.loader import LoadPlan, run
import io
import time


class OneWindowDesk:
    def __init__(self, hwnd):
        self.hwnd = hwnd

    def foreground(self):
        return np.foreground()

    def focus(self, hwnd):
        return np.focus(hwnd)

    def load_window(self, window):
        return np.load_window(window.hwnd)


orig = np.foreground()
multi = [w["hwnd"] for w in sorted(np.windows(), key=lambda w: w["hwnd"]) if len(np.text_controls(w["hwnd"])) > 1]
target = multi[0]
print(f"original {orig}; target {target} with {len(np.text_controls(target))} loaded tabs")

np.load_window(target)
print(f"immediate restore: {np.focus(orig)}; fg {np.foreground()} (original? {np.foreground() == orig})")
time.sleep(1.5)
print(f"after 1.5 s, fg is original? {np.foreground() == orig}")
np.focus(orig)
time.sleep(1.0)

out = io.StringIO()
run(OneWindowDesk(target), LoadPlan(1, 2, 1, ((Win(target, ""), 1),)), 1, out)
print("loader:", out.getvalue().strip().splitlines()[-1][:90])
time.sleep(1.5)
print(f"after 1.5 s, fg is original? {np.foreground() == orig}")
