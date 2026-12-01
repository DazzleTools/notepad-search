"""Shared test fixtures for notepad-search.

Two guards keep every test away from the real Notepad windows and the real
user files, whatever the code under test does:

- the config and state files are redirected into a temporary folder;
- the vendored notepadlib's two functions that take the foreground are
  replaced with ones that raise, so even a test that somehow built a real
  desk could not move a window.
"""

import pytest


@pytest.fixture(autouse=True)
def hermetic_files(tmp_path, monkeypatch):
    monkeypatch.setenv("NOTEPAD_SEARCH_CONFIG", str(tmp_path / "config.toml"))
    monkeypatch.setenv("NOTEPAD_SEARCH_STATE", str(tmp_path / "last-search.json"))
    monkeypatch.delenv("NOTEPAD_SEARCH_ALLOW_REAL_DESK", raising=False)


@pytest.fixture(autouse=True)
def no_real_focus(monkeypatch):
    try:
        from notepad_search._vendor import notepadlib
    except ImportError:  # not on Windows: nothing real to guard
        return

    def refuse(*args, **kwargs):
        raise AssertionError("a test reached the real Notepad windows")

    monkeypatch.setattr(notepadlib, "focus", refuse)
    monkeypatch.setattr(notepadlib, "load_window", refuse)
    monkeypatch.setattr(notepadlib, "_tab_items", refuse)


@pytest.fixture
def tmp_project(tmp_path):
    """A temporary project directory for a test to work in."""
    project_dir = tmp_path / "test_project"
    project_dir.mkdir()
    return project_dir
