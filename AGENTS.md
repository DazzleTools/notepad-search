# AGENTS.md

Guidance for AI coding agents working in this repository. Read [CONTRIBUTING.md](CONTRIBUTING.md) as well: everything there applies to you.

## What this project is

`notepad-search` (package `notepad_search`) searches the text of every open Windows 11 Notepad window and tab, and brings the matching window to the front. People run it against dozens of windows that hold their unsaved notes. A mistake here can lose text that exists nowhere else, or type into a window while the user is working.

## Commands

```bash
python -m pytest -q                   # the full suite; it must pass before you finish
python -m notepad_search --version    # the CLI without installing
pip install -e ".[dev]"               # an editable install with the test tools
```

## Where things are

- `notepad_search/match.py`, `context.py`, `render.py`: the search, the context around matches, the output. Standard library only.
- `notepad_search/options.py`, `verbs.py`, `config.py`: the declared switches and commands; the parser and help are built from them.
- `notepad_search/desk.py`: the only module that touches Notepad. `_vendor/notepadlib/` holds the Windows code, with its provenance in `_VENDORED.md`.
- `notepad_search/loader.py`: loading unloaded tabs and clearing taskbar highlights; both always announce first.
- `notepad_search/state.py`: what is kept between runs.
- `tests/fakes.py`: `FakeDesk`, the only desk a test may use. `tests/conftest.py` redirects state and config files and makes the real focus-taking calls raise.

## Rules you must follow

1. **Never change a Notepad tab.** Read only: no typing, saving, closing or pasting into it.
2. **Never take the keyboard focus without the notice and countdown** (`loader.py`), except a single jump the user asked for by name (`go`, `--go`). Never add a way to switch the notice off.
3. **Never let a test reach the real desktop.** Use `FakeDesk`. Do not set `NOTEPAD_SEARCH_ALLOW_REAL_DESK`. Do not run `go`, `load`, `unflash` or `minimize` on the user's machine without their go for that run.
4. **Keep the user's notes private.** Do not store search words, tab text, titles or hashes of the text on disk unless the user turned that on (`history`). Do not print tab text into logs or reports you create.
5. **Every result states what was not searched.** Do not remove or weaken the coverage line.
6. **No AI in searching, listing or jumping; no network access, no telemetry, no code that runs at import, no new dependencies** without an issue first.
7. **Every on/off switch has both forms** (`--x` and `--no-x`), declared in `options.py`; `tests/test_options.py` checks it.
8. **Tests must be able to fail.** Each new test must fail when the change is reverted. Revert the behaviour, never the API, and say which tests failed and which passed either way.

## When you open a pull request

The human you work for must write the summary in their own words, and fill in the template's AI-tools and vetting sections truthfully. Do not write those sections for them; you may help them edit if they ask, and if you do, say so (the human is responsible for what is written, and the maintainer wants to know what they are trying to do in their own words). List what you changed and what you ran, so they can check it.
