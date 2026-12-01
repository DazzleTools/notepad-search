# tests/one-offs

Probes, measurements and proofs of concept. Each script states its prediction in its docstring before it is run, and prints counts, never tab contents.

These scripts read the real desktop. They are not collected by pytest (`python_files = "test_*.py"`), and none of them selects a tab, takes the foreground or writes outside this folder unless its docstring says so in its first line.

| Script | What it measures | Last run |
|---|---|---|
| `probe_live_notepad.py` | Notepad windows, tabs (with `--uia`), loaded text controls, read time, TabState file counts | 2026-12-01: 95 windows, 179 tabs, 103 loaded, read in 0.214 s |
| `probe_tabstate.py` | Whether Notepad's TabState files hold tab text, with a known-answer control against live tabs | 2026-12-01: 81 of 99 live tabs located (82%); the 90% prediction failed |
