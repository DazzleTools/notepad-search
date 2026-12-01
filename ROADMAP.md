# Roadmap

The living roadmap for notepad-search lives in the repository's first issue, kept pinned: https://github.com/DazzleTools/notepad-search/issues/1. Notes and quick ideas go to the second: https://github.com/DazzleTools/notepad-search/issues/2.

This file points there so a reader of the tree finds the plan; the issue holds the detail and its history.

## Now

**v0.2.0 -- search every open Notepad tab and jump to the window.** Released 2026-12-01.

- Search live tab text: all words (the default), a quoted phrase, regular expressions, any-of.
- Show the match in context: the surrounding paragraph by default, or lines before and after (`-A`, `-B`, `-C`), or a number of words.
- Number the results; `go N` brings that window to the front.
- `list`, `show N`, `status`: what is open, the full text of one tab, and how much of the desktop was searched.
- Tabs Notepad has not loaded yet are loaded on request, always after a notice and a countdown, because loading them takes the keyboard focus for a few seconds. `--load`, `--no-load`, or a configured default.
- Every result says how many tabs were searched and how many were not.

## Next

- Jump to the exact tab, not only the window.
- Search earlier [notepad-cleanup](https://github.com/DazzleTools/notepad-cleanup) archives alongside the open tabs.
- Say whether a tab's text already exists on disk and how far it has drifted; open the two in a diff tool such as Beyond Compare.

## Later

- A way to read unloaded tabs without taking focus.
- An optional `ask` command for searching by meaning. The tool itself stays deterministic: nothing in search, list or go uses or needs an AI.
- An interactive picker and a global hotkey.
- Other editors.
