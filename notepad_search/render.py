"""Turn search results into text for a terminal, or into plain data.

Pure: standard library only. Colour is supplied by the caller as a `paint`
function, so this module never decides whether a terminal supports it.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional

from .context import Window
from .match import Span

Paint = Callable[[str, str], str]  # (text, style) -> text; styles: number, title, meta, match, dim

INDENT = "      "


def plain(text: str, style: str) -> str:
    """The paint function that adds nothing."""
    return text


@dataclass(frozen=True)
class Hit:
    """One matching tab."""

    number: int          # the result number the user types after `go`
    window: int          # 1-based position of the window in this run's listing
    title: str           # the window's title bar
    tab: int             # 1-based position among the window's text controls (not the tab bar order)
    tabs_read: int       # how many of the window's tabs were read
    source: str          # where the text came from: "live"
    text: str
    spans: tuple[Span, ...]
    windows: tuple[Window, ...]
    label: str = ""      # the tab's first non-blank line, shortened


@dataclass(frozen=True)
class Coverage:
    """What a search looked at, and what it could not."""

    windows: int
    tabs_searched: int
    tabs_total: Optional[int] = None   # None: the total was not counted this run

    @property
    def complete(self) -> bool:
        return self.tabs_total is not None and self.tabs_searched >= self.tabs_total


def _line_of(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def _highlight(text: str, window: Window, spans: tuple[Span, ...], paint: Paint) -> str:
    """The window's text with every match painted. Overlapping matches paint once."""
    ranges: list[list[int]] = []
    for s in sorted(spans, key=lambda s: (s.start, s.end)):
        lo, hi = max(s.start, window.start), min(s.end, window.end)
        if lo >= hi:
            continue
        if ranges and lo <= ranges[-1][1]:
            ranges[-1][1] = max(ranges[-1][1], hi)
        else:
            ranges.append([lo, hi])
    out, at = [], window.start
    for lo, hi in ranges:
        out.append(text[at:lo])
        # paint line by line so a colour never runs across the indent
        out.append("\n".join(paint(part, "match") if part else part for part in text[lo:hi].split("\n")))
        at = hi
    out.append(text[at:window.end])
    return "".join(out)


def render_hit(hit: Hit, paint: Paint = plain) -> str:
    """The header line and the context windows of one matching tab."""
    tabs = "tab" if hit.tabs_read == 1 else "tabs"
    parts = [
        paint(f"[{hit.number}]", "number"),
        paint(f"window {hit.window}", "meta"),
        paint(f'"{hit.title}"', "title"),
    ]
    if hit.label:
        parts.append(paint(f'-- tab starting "{hit.label}"', "meta"))
    parts.append(paint(f"({len(hit.text):,} chars; {hit.tabs_read} {tabs} read in this window) [{hit.source}]",
                       "meta"))
    header = " ".join(parts)
    blocks = []
    for window in hit.windows:
        body = _highlight(hit.text, window, hit.spans, paint)
        if window.cut_left:
            body = paint("...", "dim") + body
        if window.cut_right:
            body = body + paint("...", "dim")
        label = paint(f"L{_line_of(hit.text, window.start)}", "dim")
        lines = body.split("\n")
        blocks.append("\n".join([f"  {label}"] + [INDENT + line for line in lines]))
    return "\n".join([header] + blocks)


def render_header_only(hit: Hit, paint: Paint = plain) -> str:
    return render_hit(Hit(**{**hit.__dict__, "windows": ()}), paint)


def render_summary(matched: int, coverage: Coverage) -> str:
    """The closing line: how many tabs matched, and what was and was not searched."""
    tabs = "tab" if matched == 1 else "tabs"
    head = f"{matched} {tabs} matched." if matched else "No tab matched."
    wins = "window" if coverage.windows == 1 else "windows"
    if coverage.complete:
        return f"{head} Searched all {coverage.tabs_searched} tabs in {coverage.windows} {wins}."
    if coverage.tabs_total is not None:
        missing = coverage.tabs_total - coverage.tabs_searched
        return (
            f"{head} Searched {coverage.tabs_searched} of {coverage.tabs_total} tabs in "
            f"{coverage.windows} {wins}; {missing} not loaded by Notepad were NOT searched "
            f"(search with --load to include them)."
        )
    return (
        f"{head} Searched {coverage.tabs_searched} loaded tabs in {coverage.windows} {wins}; "
        f"tabs Notepad has not loaded were NOT searched "
        f"(`notepad-search status` counts them; --load includes them)."
    )


def hit_to_data(hit: Hit) -> dict:
    """One matching tab as plain data, for --json."""
    return {
        "number": hit.number,
        "window": hit.window,
        "title": hit.title,
        "tab": hit.tab,
        "tabs_read": hit.tabs_read,
        "label": hit.label,
        "source": hit.source,
        "chars": len(hit.text),
        "matches": [
            {"start": s.start, "end": s.end, "term": s.term, "line": _line_of(hit.text, s.start),
             "text": hit.text[s.start:s.end]}
            for s in hit.spans
        ],
        "context": [
            {"start": w.start, "end": w.end, "line": _line_of(hit.text, w.start),
             "cut_left": w.cut_left, "cut_right": w.cut_right, "text": hit.text[w.start:w.end]}
            for w in hit.windows
        ],
    }


def coverage_to_data(matched: int, coverage: Coverage) -> dict:
    return {
        "matched": matched,
        "windows": coverage.windows,
        "tabs_searched": coverage.tabs_searched,
        "tabs_total": coverage.tabs_total,
        "complete": coverage.complete,
    }
