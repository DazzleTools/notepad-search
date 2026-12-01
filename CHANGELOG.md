# Changelog

All notable changes to notepad-search are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.2.0] - 2026-12-01

The first working release.

### Added
- Search the text of every open Windows 11 Notepad tab: every word must occur (the default), a quoted phrase, regular expressions (`-E`), any of the terms (`--any`), whole words (`-w`), case-sensitive (`-s`), and `--per line|paragraph` to require the words together.
- Context around each match: the surrounding paragraph by default; `-A`, `-B`, `-C` lines; `-P` extra paragraphs; `--words N`; `-F` for the whole tab. Matches are highlighted; long paragraphs are trimmed around the match.
- Numbered results grouped by window, with the tab's first line; `--json`, `--only tabs`, `--limit`.
- Every result says how many tabs were searched and how many were not.
- `go N` brings a result's window to the front; `--go` jumps after printing when exactly one tab matched.
- `show N`, `list`, `status` (counts tabs Notepad has not loaded).
- Loading tabs Notepad has not loaded yet: `load`, or `--load` on a search, always after a notice and a countdown; `load = never|ask|always` in the config, overridable per run.
- `unflash`: clears red Notepad taskbar buttons left after loading.
- `minimize`: minimises every Notepad window, or all but the ones named (`--except`) or found by the last search (`--except-results`), without moving the keyboard focus.
- `config`: shows and sets defaults (`load`, `countdown`, `go`, `color`, `history`).
- `forget`: deletes everything notepad-search saved between runs, after a `[Y/n]` question (`--yes` skips it).
- `history`: past search words, kept only when the `history` setting is above 0 (off by default); `--no-history` leaves one search out.
- `--yes` on every command, before or after the command's name; it answers questions and never removes the notice before windows move.
- Between runs, notepad-search saves only window and tab handles and each matching tab's length: no search words, titles, text or hashes of the text. `go` and `show` check the window is still a Notepad window first.
- Every on/off option exists in both forms, `--x` and `--no-x`.
- A hand-run test checklist for this release in `tests/checklists/`, and read-only measurement scripts in `tests/one-offs/`.
- A roadmap in `ROADMAP.md`.

### Changed
- The project targets Windows 11 and Python 3.11 or newer; continuous integration runs on Windows only.

### Known issues
- After a loading pass, an auto-hiding taskbar may stay visible with no button highlighted; restarting Explorer clears it.
- The default `load = ask` counts every window's tabs on each search, which takes several seconds on a large desktop; `--no-load` skips it.

## [0.1.0] - 2026-12-01

### Added
- The project's structure, from git-repokit.

[Unreleased]: https://github.com/DazzleTools/notepad-search/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/DazzleTools/notepad-search/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/DazzleTools/notepad-search/releases/tag/v0.1.0
