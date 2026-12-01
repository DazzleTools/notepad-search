# notepadlib -- provenance and charter

**What it is.** The part of reading Windows 11 Notepad that more than one tool needs: find the Notepad windows, find a window's text controls, read a control's text, read and set the foreground window, count a window's tabs, and load a window's unloaded tabs. Nothing else: no searching, no saving, no command line.

**Where it came from.** notepad-cleanup at `4c25c76` (v0.2.6):

- `notepad_cleanup/discovery.py` (sha256 `dc66f4a9a40e200cc987dc9c77a308ade2d8971800fff8de7df29b60c2c71514`): `find_notepad_windows`, `get_richedit_children`, `read_richedit_text`, `get_tab_count`, `get_foreground_hwnd`, `set_foreground`.
- `notepad_cleanup/extractor.py` (sha256 `8f4281155b4a7dd2f814b46c5e4dc9d5c5c2cee8c1c0b34387ff716c857414ac`): the loop in `extract_phase2` that selects each tab and detects the text control that appears.

**Changes made here** (2026-12-01, notepad-search):

1. Function names shortened (`windows`, `text_controls`, `read_text`, `tab_count`, `foreground`, `focus`, `load_window`).
2. `focus` restores a minimised window before raising it, and returns whether the window really became the foreground, instead of ignoring failure.
3. `load_window` keeps only the selection mechanics of `extract_phase2`: it selects each tab, waits for its text control, restores the tab that was active, and returns how many controls appeared. It does not read text or deduplicate; the caller reads afterwards.
4. `is_visible` added.
5. pywinauto is imported inside the two functions that need it, so reading loaded tabs does not pay for it.

**Charter** (held by `tests/test_vendor_charter.py`): this package names nothing from notepad-search, so it can move into a shared DazzleLib library unchanged. Only notepad-search's `desk.py` imports it.

**When it graduates.** When a second consumer appears (notepad-cleanup adopting it would be that consumer), it becomes its own library and this copy is replaced by a dependency.
