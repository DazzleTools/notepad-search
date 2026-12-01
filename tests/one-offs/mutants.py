"""Hand-picked mutants, each run against the suite in a scratch copy of the project.

The live source is never modified: the package and tests are copied to a
temporary folder, one replacement is applied there, and pytest runs there.
Only pure modules (match, context, render, options) belong in MUTANTS; nothing
here may name a module that touches Notepad.

Usage: python tests/one-offs/mutants.py [module-name ...]
Prints one line per mutant: CAUGHT (n failed) or SURVIVED.
"""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# module -> [(label, exact old text, new text)]
MUTANTS = {
    "match": [
        ("any is always on", "need = 1 if query.match_any else len(patterns)", "need = 1"),
        ("all is always on", "need = 1 if query.match_any else len(patterns)", "need = len(patterns)"),
        ("case never folded", "flags = 0 if query.case_sensitive else re.IGNORECASE", "flags = 0"),
        ("case always folded", "flags = 0 if query.case_sensitive else re.IGNORECASE", "flags = re.IGNORECASE"),
        ("plain terms treated as patterns", "source = term if query.regex else re.escape(term)", "source = term"),
        ("word boundary dropped", "if query.word:", "if False:"),
        ("word wrap without the group", "(?<!\\w)(?:{source})(?!\\w)", "(?<!\\w){source}(?!\\w)"),
        ("zero-length matches kept", "if m.end() > m.start()", "if True"),
        ("per ignored", "for lo, hi in units(text, query.per):", "for lo, hi in units(text, 'tab'):"),
        ("spans unsorted", "spans.sort(key=lambda s: (s.start, s.end, s.term))", "pass"),
        ("empty term allowed", "if not self.terms or any(not t for t in self.terms):", "if not self.terms:"),
        ("scope unchecked", "if self.per not in SCOPES:", "if False:"),
        ("pattern not checked early", "        _compile(self)  # a bad pattern", "        pass  # a bad pattern"),
    ],
    "context": [
        ("touching windows not merged", "if merged and w.start <= merged[-1].end + 1:", "if False:"),
        ("merge reaches too far", "w.start <= merged[-1].end + 1:", "w.start <= merged[-1].end + 2:"),
        ("merge keeps the shorter end", "if w.end > last.end:", "if False:"),
        ("before ignored", "lo = ranges[max(first - before, 0)][0]", "lo = ranges[first][0]"),
        ("after ignored", "hi = ranges[min(last + after, len(ranges) - 1)][1]", "hi = ranges[last][1]"),
        ("multi-line match shows first line only", "hi = ranges[min(last + after, len(ranges) - 1)][1]",
         "hi = ranges[min(first + after, len(ranges) - 1)][1]"),
        ("word count off by one", "[-count:] if count else []", "[-(count + 1):] if count else []"),
        ("partly matched word not widened", "if ws < span.start < we:", "if False:"),
        ("cuts never marked", "left = w.start > 0 and text[w.start - 1] != \"\\n\"", "left = False"),
        ("long paragraphs never narrowed", "if window.end - window.start > spec.max_chars:", "if False:"),
        ("short paragraphs narrowed too", "if window.end - window.start > spec.max_chars:", "if True:"),
        ("narrowing cuts words", "while lo > window.start and not text[lo - 1].isspace():", "while False:"),
        ("full mode ignored", "if spec.mode == \"full\":", "if False:"),
        ("negative sizes accepted",
         "if min(self.before, self.after, self.paragraphs, self.words) < 0 or self.max_chars < 1:", "if False:"),
    ],
    # loader: only against FakeDesk (tests/fakes.py); the conftest guard makes the real desk unreachable
    "loader": [
        ("no announcement", "    announce(p, countdown, out, sleep)\n", "    pass\n"),
        ("runs with nothing to load", "    if not p.todo:\n        return 0", "    if False:\n        return 0"),
        ("window not put back", "    restored = restore(desk, original, sleep)", "    restored = False"),
    ],
    # state: files go to tmp_path (conftest), so a mutant cannot touch the real state folder
    "state": [
        ("saves whatever it is given", "[{k: r[k] for k in allowed} for r in results]", "results"),
        ("temporaries not forgotten", "return main + [f.with_name(f.name + \".tmp\") for f in main]", "return main"),
        ("history kept when off", "    if keep <= 0:\n        return\n", "    if keep < 0:\n        return\n"),
    ],
    "render": [
        ("matches not painted", "paint(part, \"match\") if part else part", "part"),
        ("overlaps painted twice", "if ranges and lo <= ranges[-1][1]:", "if False:"),
        ("match outside window painted", "if lo >= hi:", "if False:"),
        ("left cut not marked", "if window.cut_left:", "if False:"),
        ("right cut not marked", "if window.cut_right:", "if False:"),
        ("line number off by one", "return text.count(\"\\n\", 0, offset) + 1", "return text.count(\"\\n\", 0, offset)"),
        ("complete without a total", "return self.tabs_total is not None and self.tabs_searched >= self.tabs_total",
         "return True"),
        ("missing count wrong", "missing = coverage.tabs_total - coverage.tabs_searched",
         "missing = coverage.tabs_total"),
    ],
}


def run(module: str) -> int:
    survived = 0
    for label, old, new in MUTANTS[module]:
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp) / "proj"
            shutil.copytree(ROOT / "notepad_search", work / "notepad_search",
                            ignore=shutil.ignore_patterns("__pycache__"))
            shutil.copytree(ROOT / "tests", work / "tests",
                            ignore=shutil.ignore_patterns("__pycache__", "one-offs", "checklists"))
            shutil.copy2(ROOT / "pyproject.toml", work / "pyproject.toml")
            target = work / "notepad_search" / f"{module}.py"
            source = target.read_text(encoding="utf-8")
            if source.count(old) != 1:
                print(f"{module}: {label}: ANCHOR NOT UNIQUE ({source.count(old)} hits)")
                survived += 1
                continue
            target.write_text(source.replace(old, new), encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, "-m", "pytest", "tests", "-q", "-x", "-p", "no:cacheprovider"],
                cwd=work, capture_output=True, text=True, timeout=120,
            )
            if proc.returncode == 0:
                survived += 1
                print(f"{module}: {label}: SURVIVED")
            else:
                tail = re.findall(r"(\d+) failed", proc.stdout)
                print(f"{module}: {label}: CAUGHT ({tail[-1] if tail else '?'} failed)")
    return survived


if __name__ == "__main__":
    names = sys.argv[1:] or list(MUTANTS)
    sys.exit(1 if sum(run(n) for n in names) else 0)
