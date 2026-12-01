"""Read-only probe of the live Notepad population (no focus changes, no tab selects).

Prediction (written before running): 30+ windows, 100+ tabs; roughly half the
tabs have a RichEditD2DPT child (silently searchable); TabState *.bin files
exist under the Notepad package LocalState and number >= tab count.

Control: every count is printed with what it counts; the UIA tab count is taken
per-window (scoped by handle) and compared with the Win32 child count.
"""
import ctypes
import os
import sys
import time
from pathlib import Path

# Needs notepad-cleanup installed (pip install notepad-cleanup); this probe
# predates notepad-search's own Notepad-reading code.
from notepad_cleanup.discovery import (  # noqa: E402
    find_notepad_windows, get_richedit_children, read_richedit_text,
)

t0 = time.perf_counter()
wins = find_notepad_windows()
t_enum = time.perf_counter() - t0

t0 = time.perf_counter()
loaded = 0
chars = 0
per_win = []
for w in wins:
    kids = get_richedit_children(w["hwnd"])
    n = 0
    for k in kids:
        n += len(read_richedit_text(k))
    loaded += len(kids)
    chars += n
    per_win.append((w["hwnd"], len(kids)))
t_read = time.perf_counter() - t0

print(f"notepad top-level windows: {len(wins)}  (enum {t_enum:.3f}s)")
print(f"classes: {sorted(set(w['class_name'] for w in wins))}")
print(f"pids: {sorted(set(w['pid'] for w in wins))}")
print(f"loaded RichEditD2DPT children: {loaded}; chars read: {chars}  (read all {t_read:.3f}s)")

# UIA tab count on a sample of windows only (UIA is slow); time it.
do_uia = "--uia" in sys.argv
if do_uia:
    from pywinauto import Application
    t0 = time.perf_counter()
    total_tabs = 0
    rows = []
    for hwnd, nk in per_win:
        try:
            win = Application(backend="uia").connect(handle=hwnd).window(handle=hwnd)
            items = win.descendants(control_type="TabItem")
            names = [i.element_info.name for i in items]
        except Exception as e:  # noqa: BLE001
            names = [f"<err {type(e).__name__}>"]
        total_tabs += len(names)
        rows.append((hwnd, nk, len(names)))
    t_uia = time.perf_counter() - t0
    print(f"UIA TabItems total: {total_tabs}  ({t_uia:.2f}s for {len(per_win)} windows)")
    print(f"windows where loaded < tabs: {sum(1 for _, a, b in rows if a < b)}")
    print(f"windows where loaded > tabs: {sum(1 for _, a, b in rows if a > b)}")
    print(f"unloaded tabs (sum of positive gaps): {sum(max(b - a, 0) for _, a, b in rows)}")

# TabState files: count and sizes only; contents are not printed.
base = Path(os.environ["LOCALAPPDATA"]) / "Packages"
for pkg in base.glob("Microsoft.WindowsNotepad_*"):
    ts = pkg / "LocalState" / "TabState"
    ws = pkg / "LocalState" / "WindowState"
    for d in (ts, ws):
        if d.is_dir():
            files = [f for f in d.iterdir() if f.is_file()]
            main = [f for f in files if f.suffix == ".bin" and not f.stem.endswith((".0", ".1"))]
            print(f"{d}: {len(files)} files, {len(main)} primary .bin, "
                  f"{sum(f.stat().st_size for f in files)} bytes")
