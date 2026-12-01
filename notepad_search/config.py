"""The small user config: defaults the person chooses once.

Location: %APPDATA%\\notepad-search\\config.toml on Windows (XDG elsewhere), or
the file named by NOTEPAD_SEARCH_CONFIG. Read with tomllib; written atomically.
"""

from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

from dazzle_filekit.operations import atomic_write_text

from .options import LOAD, PAIRS

ENV_VAR = "NOTEPAD_SEARCH_CONFIG"


class ConfigError(ValueError):
    """A config value is not one the tool accepts."""


@dataclass(frozen=True)
class Key:
    name: str
    kind: str                     # "position", "bool" or "int"
    allowed: tuple = ()           # for "position"
    help: str = ""
    default: Any = None


KEYS = {
    LOAD.name: Key(LOAD.name, "position", LOAD.positions,
                   "how far a search may go for tabs Notepad has not loaded", LOAD.default),
    "countdown": Key("countdown", "int", (), "seconds of warning before the keyboard focus is taken", 3),
    "history": Key("history", "int", (), "how many past searches' words to keep (0, the default, keeps none)", 0),
    **{p.name: Key(p.name, "bool", (), p.help_on, None) for p in PAIRS if p.config},
}


def path() -> Path:
    override = os.environ.get(ENV_VAR)
    if override:
        return Path(override)
    if os.name == "nt":
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return base / "notepad-search" / "config.toml"


def parse_value(key: Key, raw: Any) -> Any:
    if key.kind == "position":
        if raw not in key.allowed:
            raise ConfigError(f"{key.name} must be one of {', '.join(key.allowed)} (got {raw!r})")
        return raw
    if key.kind == "bool":
        if isinstance(raw, bool):
            return raw
        text = str(raw).strip().lower()
        if text in ("true", "yes", "on", "1"):
            return True
        if text in ("false", "no", "off", "0"):
            return False
        raise ConfigError(f"{key.name} must be true or false (got {raw!r})")
    try:
        value = int(raw)
    except (TypeError, ValueError):
        raise ConfigError(f"{key.name} must be a whole number (got {raw!r})") from None
    if value < 0:
        raise ConfigError(f"{key.name} cannot be negative")
    return value


def load(file: Optional[Path] = None) -> dict:
    """The config's values, each checked; a missing file is an empty config."""
    file = file or path()
    try:
        data = tomllib.loads(file.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except tomllib.TOMLDecodeError as exc:
        raise ConfigError(f"{file}: not valid TOML: {exc}") from None
    values = {}
    for name, raw in data.items():
        if name not in KEYS:
            raise ConfigError(f"{file}: unknown setting {name!r} (known: {', '.join(KEYS)})")
        values[name] = parse_value(KEYS[name], raw)
    return values


def _toml(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    return '"' + str(value).replace("\\", "\\\\").replace('"', '\\"') + '"'


def save(values: dict, file: Optional[Path] = None) -> Path:
    file = file or path()
    lines = ["# notepad-search settings; `notepad-search config` shows and sets them."]
    lines += [f"{name} = {_toml(values[name])}" for name in KEYS if name in values]
    atomic_write_text(file, "\n".join(lines) + "\n")
    return file


def set_value(name: str, raw: str, file: Optional[Path] = None) -> tuple[Path, Any]:
    if name not in KEYS:
        raise ConfigError(f"unknown setting {name!r} (known: {', '.join(KEYS)})")
    values = load(file)
    values[name] = parse_value(KEYS[name], raw)
    return save(values, file), values[name]


def effective(values: dict) -> dict:
    """Every key with the value in force: the config's, or the built-in default."""
    return {name: values.get(name, key.default) for name, key in KEYS.items()}
