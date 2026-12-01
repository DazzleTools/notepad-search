"""Read Windows 11 Notepad: windows, text controls, text, foreground, tabs.

Provenance and charter: _VENDORED.md beside this file. This package must not
import anything from the program that vendors it.

Windows 11 Notepad creates a tab's text control (class RichEditD2DPT) only once
the tab has been shown. Reading a control (WM_GETTEXT) is silent. Counting tabs
and loading unloaded ones go through UI Automation (pywinauto); loading selects
tabs, which brings the window forward and takes the keyboard focus.
"""

from __future__ import annotations

import ctypes
import time

import psutil
import win32con
import win32gui
import win32process

TEXT_CLASS = "RichEditD2DPT"
_user32 = ctypes.windll.user32


def windows() -> list[dict]:
    """Visible Notepad top-level windows: {hwnd, title, pid, class_name}."""
    found: list[dict] = []

    def callback(hwnd, out):
        if not win32gui.IsWindowVisible(hwnd):
            return True
        try:
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            if "notepad" not in psutil.Process(pid).name().lower():
                return True
            out.append({
                "hwnd": hwnd,
                "title": win32gui.GetWindowText(hwnd),
                "pid": pid,
                "class_name": win32gui.GetClassName(hwnd),
            })
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
        return True

    win32gui.EnumWindows(callback, found)
    return found


def is_window(hwnd: int) -> bool:
    return bool(win32gui.IsWindow(hwnd))


def text_controls(hwnd: int) -> list[int]:
    """The window's text controls, one per loaded tab, in child-window order.

    The order is not known to match the order of the tab bar.
    """
    controls: list[int] = []

    def callback(child, out):
        if win32gui.GetClassName(child) == TEXT_CLASS:
            out.append(child)
        return True

    try:
        win32gui.EnumChildWindows(hwnd, callback, controls)
    except win32gui.error:
        return []
    return controls


def read_text(control: int) -> str:
    """A text control's full text, line endings normalised to "\\n"."""
    length = _user32.SendMessageW(control, win32con.WM_GETTEXTLENGTH, 0, 0)
    if length <= 0:
        return ""
    buf = ctypes.create_unicode_buffer(length + 1)
    _user32.SendMessageW(control, win32con.WM_GETTEXT, length + 1, buf)
    return buf.value.replace("\r\n", "\n").replace("\r", "\n")


def is_visible(control: int) -> bool:
    return bool(win32gui.IsWindowVisible(control))


def foreground() -> int:
    return int(_user32.GetForegroundWindow() or 0)


def focus(hwnd: int) -> bool:
    """Bring a window to the front; True if it is then the foreground window.

    Windows only lets a process take the foreground under conditions (the
    foreground lock). When the plain call is refused -- measured 2026-12-01:
    after a Notepad window was raised, raising the console back was refused --
    the input queues of this thread and the current foreground window's thread
    are joined for the moment of the call, which Windows honours.
    """
    if not hwnd or not win32gui.IsWindow(hwnd):
        return False
    try:
        if win32gui.IsIconic(hwnd):
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
        _user32.SetForegroundWindow(hwnd)
        if foreground() == hwnd:
            return True
        current = foreground()
        theirs = _user32.GetWindowThreadProcessId(current, None) if current else 0
        ours = ctypes.windll.kernel32.GetCurrentThreadId()
        attached = bool(theirs) and theirs != ours and _user32.AttachThreadInput(ours, theirs, True)
        try:
            _user32.BringWindowToTop(hwnd)
            _user32.SetForegroundWindow(hwnd)
        finally:
            if attached:
                _user32.AttachThreadInput(ours, theirs, False)
    except Exception:  # noqa: BLE001 -- Windows may still refuse; the read-back says so
        pass
    return foreground() == hwnd


def minimize(hwnd: int) -> bool:
    """Minimise a window without activating another (SW_SHOWMINNOACTIVE).

    Does not take the foreground. Returns whether the window is then minimised.
    """
    if not hwnd or not win32gui.IsWindow(hwnd):
        return False
    if not win32gui.IsIconic(hwnd):
        win32gui.ShowWindow(hwnd, win32con.SW_SHOWMINNOACTIVE)
    return bool(win32gui.IsIconic(hwnd))


def is_minimized(hwnd: int) -> bool:
    return bool(win32gui.IsIconic(hwnd))


class _FLASHWINFO(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_uint), ("hwnd", ctypes.c_void_p), ("dwFlags", ctypes.c_uint),
                ("uCount", ctypes.c_uint), ("dwTimeout", ctypes.c_uint)]


FLASHW_STOP = 0


def stop_flash(hwnd: int) -> bool:
    """Ask Windows to stop flashing a window's taskbar button. Silent.

    Measured 2026-12-01: this does NOT clear the red attention highlight that
    Windows sets when a window's request for the foreground is refused; only
    activating the window does (see `focus`). Kept because it stops an active
    flash cycle.
    """
    if not hwnd or not win32gui.IsWindow(hwnd):
        return False
    info = _FLASHWINFO(ctypes.sizeof(_FLASHWINFO), hwnd, FLASHW_STOP, 0, 0)
    _user32.FlashWindowEx(ctypes.byref(info))
    return True


def _tab_items(hwnd: int):
    from pywinauto import Application  # slow import, needed only here

    app = Application(backend="uia").connect(handle=hwnd)
    # window(handle=) and not top_window(): all Notepad windows share a process
    return app.window(handle=hwnd).descendants(control_type="TabItem")


def tab_count(hwnd: int) -> int:
    """How many tabs the window has, loaded or not (UI Automation; slow)."""
    try:
        return max(len(_tab_items(hwnd)), 1)
    except Exception:  # noqa: BLE001
        return max(len(text_controls(hwnd)), 1)


def load_window(hwnd: int, settle: float = 0.15) -> int:
    """Select each tab so Notepad creates its text control; restore the active tab.

    TAKES THE FOREGROUND and selects text in the window while it runs. Callers
    must have warned the person first. Returns how many controls appeared.
    """
    items = _tab_items(hwnd)
    if not items:
        return 0
    # Raise the window ourselves first. Selecting a tab of a background window
    # makes Notepad ask for the foreground; when Windows refuses, it marks the
    # window's taskbar button for attention (seen 2026-12-01: the red Notepad
    # button after a loading pass), and only activating the window clears that.
    focus(hwnd)
    active = None
    for i, item in enumerate(items):
        try:
            if item.is_selected():
                active = i
                break
        except Exception:  # noqa: BLE001
            pass
    before = set(text_controls(hwnd))
    for item in items:
        try:
            item.select()
            time.sleep(settle)
        except Exception:  # noqa: BLE001
            continue
    if active is not None:
        try:
            items[active].select()
        except Exception:  # noqa: BLE001
            pass
    return len(set(text_controls(hwnd)) - before)
