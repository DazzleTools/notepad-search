"""What notepad-search keeps between runs, and how it is forgotten.

Three small files in %LOCALAPPDATA%\\notepad-search\\ (or beside the file named
by NOTEPAD_SEARCH_STATE):

- last-search.json -- the last search's numbered results, so `go N` and
  `show N` can find them: window handles, text-control handles and each tab's
  length. No search words, no titles, no tab text, no hash of the text.
- last-load.json -- the window handles the last loading pass touched, for
  `unflash`.
- history.json -- past search words, ONLY when the config's `history` is
  above 0 (the default is 0: nothing kept).

`forget` deletes all three, and any temporary file left by an interrupted write.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Optional

from dazzle_filekit.operations import atomic_write_json

ENV_VAR = "NOTEPAD_SEARCH_STATE"
VERSION = 2


def path() -> Path:
    override = os.environ.get(ENV_VAR)
    if override:
        return Path(override)
    base = os.environ.get("LOCALAPPDATA") or os.environ.get("XDG_STATE_HOME") or str(Path.home() / ".local" / "state")
    return Path(base) / "notepad-search" / "last-search.json"


def touched_path() -> Path:
    return path().with_name("last-load.json")


def history_path() -> Path:
    return path().with_name("history.json")


def _read(file: Path) -> Optional[dict]:
    try:
        data = json.loads(file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        return None
    if not isinstance(data, dict) or data.get("version") != VERSION:
        return None
    return data


def save(results: list[dict]) -> None:
    """Each result: number, hwnd, control, length. Nothing else."""
    allowed = ("number", "hwnd", "control", "length")
    atomic_write_json(path(), {"version": VERSION, "results": [{k: r[k] for k in allowed} for r in results]})


def load() -> Optional[dict]:
    return _read(path())


def result(number: int) -> tuple[Optional[dict], str]:
    """Result `number` of the last search, or (None, why not)."""
    data = load()
    if data is None:
        return None, "no earlier search to refer to; run a search first"
    for entry in data["results"]:
        if entry["number"] == number:
            return entry, ""
    count = len(data["results"])
    return None, f"the last search had {count} result{'s' if count != 1 else ''}; there is no result {number}"


def save_touched(hwnds: list[int]) -> None:
    """The windows the last loading pass clicked through (their buttons may be red)."""
    atomic_write_json(touched_path(), {"version": VERSION, "hwnds": hwnds})


def load_touched() -> list[int]:
    data = _read(touched_path())
    return list(data.get("hwnds", [])) if data else []


def record_history(terms: list[str], keep: int) -> None:
    """Add one search's words to the history, keeping the last `keep`. keep <= 0 keeps nothing."""
    if keep <= 0:
        return
    data = _read(history_path()) or {"version": VERSION, "searches": []}
    searches = (list(data.get("searches", [])) + [terms])[-keep:]
    atomic_write_json(history_path(), {"version": VERSION, "searches": searches})


def load_history() -> list[list[str]]:
    data = _read(history_path())
    return list(data.get("searches", [])) if data else []


def files() -> list[Path]:
    """Every file notepad-search may have written, whether or not it exists now."""
    main = [path(), touched_path(), history_path()]
    return main + [f.with_name(f.name + ".tmp") for f in main]


def existing() -> list[Path]:
    return [f for f in files() if f.exists()]


def forget() -> list[Path]:
    """Delete every state file, through dazzle-filekit.

    Not to a recycle bin: a recoverable copy would defeat a privacy clear. If a
    state path is a link (symlink, junction, hard link), only the link is
    removed, never whatever it points at; a path that is a directory is refused.
    """
    from dazzle_filekit.links import detect_link_type, remove_link
    from dazzle_filekit.operations import remove_file

    gone = []
    for f in existing():
        removed = remove_link(f) if detect_link_type(f) else remove_file(f)
        if removed and not f.exists():
            gone.append(f)
    return gone
