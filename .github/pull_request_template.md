## In your own words

<!-- What does this change do, and why? Write it yourself; do not paste an AI summary. If you cannot explain a line, do not submit it. -->

## AI tools used

<!-- Name each tool or model and what it did (wrote code, wrote tests, suggested a design, reviewed). "None" is a fine answer. -->

## How you vetted it

- [ ] I read every changed line
- [ ] `python -m pytest -q` passes (paste the last line):
- [ ] Each new test fails without the change and passes with it (say how you checked):
- [ ] For a change to anything that touches Notepad windows: I tried it on my own desktop with throwaway tabs (say what I ran and saw):

## Type of change

- [ ] Bug fix
- [ ] New or changed command or option
- [ ] Documentation
- [ ] Other (say what):

## Checklist

- [ ] No network access, telemetry, code run at import, obfuscated code or binaries
- [ ] No Notepad tab is written to, saved or closed
- [ ] Nothing takes the keyboard focus without the notice and countdown (except a jump the user asked for)
- [ ] Nothing private (search words, tab text, titles, hashes of text) is stored by default
- [ ] Tests use `FakeDesk`; none can reach real Notepad windows
- [ ] New on/off options have both `--x` and `--no-x`
- [ ] `CHANGELOG.md` updated in plain language, if users will see the change
