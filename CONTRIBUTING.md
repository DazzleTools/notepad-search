# Contributing to notepad-search

Thank you for helping. notepad-search reads the windows people keep open as their working memory, so every contribution is held to one standard: it must never put what is in those windows at risk, and it must not do anything a user would not expect.

## The promises every change keeps

- **The text in Notepad is never changed.** notepad-search reads tabs; it never types into them, saves them or closes them.
- **Nothing takes the keyboard focus unannounced.** Only commands the user typed by name bring windows forward, and anything that brings more than the one window they asked for prints a notice and counts down first. That notice cannot be configured away.
- **Every result says what was not searched.** A "no match" over a partial read is the failure this tool exists to avoid.
- **Private by default.** Nothing stored between runs reveals what was searched for or what a tab contains, unless the user turned that on.
- **Deterministic.** The same words on the same tabs give the same answer. No AI is used or needed in searching, listing or jumping.

## Reporting a bug

Please include:
- the version (`notepad-search --version`) and your Windows version;
- roughly how many Notepad windows and tabs were open (`notepad-search status` prints both);
- what you expected and what happened, with the exact command and its output. **Check the output for anything private before you paste it**: results show the text of your tabs.

## Pull requests

AI-assisted contributions are welcome. The bar is the same for everyone, and so are the questions the [pull request template](.github/pull_request_template.md) asks. **A pull request that does not answer them will be closed unread.**

### Your change's licence

A pull request is offered under the project's licence, the GNU General Public License v3.0 or later ([LICENSE](LICENSE)).

### Explain it in your own words

Write, yourself, what the change does and why. Do not paste a model's summary. If you cannot explain a line, do not submit it.

### Say which AI tools you used, and for what

Name each tool or model, and what it did: wrote code, wrote tests, suggested a design, reviewed, or nothing. "None" is a fine answer.

### Say how you vetted it

At the least:
- you read every changed line;
- the full test suite passes (`python -m pytest -q`);
- every new test fails without your change, and passes with it. Show it once, by reverting the behaviour (not the function signature) and running the test.

For a change to anything that touches Notepad windows (`desk.py`, `loader.py`, `_vendor/notepadlib/`), also:
- try it on your own desktop with Notepad open, using throwaway tabs, never your only copy of anything;
- say what you ran and what you saw.

### What will be refused

To keep users' windows and notes safe, a pull request is refused if it:
- reaches the network, or adds telemetry;
- writes to, saves, closes or otherwise changes a Notepad tab;
- takes the keyboard focus without the notice and countdown, or adds a setting that removes them;
- stores search words, tab text, titles or anything derived from them on disk by default;
- puts an AI model in the path of searching, listing or jumping (an optional, separate command is a design discussion first);
- lets a test reach real Notepad windows: tests use `tests/fakes.FakeDesk`, and the real desk refuses to start under pytest;
- runs code when a module is imported, or adds obfuscated or encoded code, or a binary;
- adds a dependency, or changes the CI workflows or the release process, without discussing it in an issue first.

### Before you start

For anything larger than a small fix, open an issue first. Say what you want to change and how you will test it. The pure parts (`match.py`, `context.py`, `render.py`) import only the standard library and are tested anywhere; everything that touches Notepad goes through `desk.py`. Each change also updates the [CHANGELOG](CHANGELOG.md) in plain language a user can follow.

## Development setup

You need Windows 11, Python 3.11 or newer, and Git.

```bash
git clone https://github.com/DazzleTools/notepad-search.git
cd notepad-search
python -m venv .venv
.venv\Scripts\activate             # POSIX shells: source .venv/bin/activate
pip install -e ".[dev]"
bash scripts/repokit-common/install-hooks.sh
python -m pytest -q
```

The version lives in `notepad_search/_version.py`; `python scripts/repokit-common/sync-versions.py --bump patch` raises it and keeps every copy in step. Hand-run checklists for each release are in `tests/checklists/`; quick probes and measurements go in `tests/one-offs/`.

## Working with an AI agent

[AGENTS.md](AGENTS.md) is written for AI coding agents working in this repository. Point your agent at it.

## Code of Conduct

Be kind, and assume good faith. Maintainers may close pull requests that ignore the questions above, or that cannot be verified.
