"""Which parts of a text to show around its matches.

Pure: standard library only. Given a text and the spans a query matched, return
the windows of text to display, merged where they touch and in text order.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .match import Span, units

MODES = ("paragraph", "line", "words", "full")
_WORD = re.compile(r"\S+")


@dataclass(frozen=True)
class ContextSpec:
    """How much to show.

    paragraph -- the paragraph holding each match, plus `paragraphs` either side.
    line      -- the line(s) holding each match, plus `before` / `after` lines.
    words     -- `words` words either side of each match.
    full      -- the whole text.

    A paragraph window longer than `max_chars` is narrowed to roughly that many
    characters around its matches, so one unbroken wall of text cannot flood
    the screen.
    """

    mode: str = "paragraph"
    before: int = 0
    after: int = 0
    paragraphs: int = 0
    words: int = 12
    max_chars: int = 1200

    def __post_init__(self) -> None:
        if self.mode not in MODES:
            raise ValueError(f"unknown context mode {self.mode!r}")
        if min(self.before, self.after, self.paragraphs, self.words) < 0 or self.max_chars < 1:
            raise ValueError("context sizes cannot be negative")


@dataclass(frozen=True)
class Window:
    """A half-open range [start, end) of the text to show.

    cut_left / cut_right say the window begins or ends in the middle of a
    paragraph or line, so the display can mark the cut.
    """

    start: int
    end: int
    cut_left: bool = False
    cut_right: bool = False


def _merge(windows: list[Window]) -> list[Window]:
    merged: list[Window] = []
    for w in sorted(windows, key=lambda w: (w.start, w.end)):
        # touching, or separated by one character (a newline or a space)
        if merged and w.start <= merged[-1].end + 1:
            last = merged[-1]
            if w.end > last.end:
                merged[-1] = Window(last.start, w.end, last.cut_left, w.cut_right)
        else:
            merged.append(w)
    return merged


def _by_unit(text: str, spans: list[Span], per: str, before: int, after: int) -> list[Window]:
    ranges = units(text, per)
    out = []
    for span in spans:
        first = next(i for i, (lo, hi) in enumerate(ranges) if span.start <= hi and lo <= span.start)
        last = next(
            (i for i, (lo, hi) in enumerate(ranges) if lo <= span.end <= hi and i >= first),
            first,
        )
        lo = ranges[max(first - before, 0)][0]
        hi = ranges[min(last + after, len(ranges) - 1)][1]
        out.append(Window(lo, hi))
    return _merge(out)


def _by_words(text: str, spans: list[Span], count: int) -> list[Window]:
    words = [(m.start(), m.end()) for m in _WORD.finditer(text)]
    out = []
    for span in spans:
        left = [w for w in words if w[1] <= span.start][-count:] if count else []
        right = [w for w in words if w[0] >= span.end][:count] if count else []
        # a match may begin or end inside a word: show that word whole
        lo = min([left[0][0]] if left else [], default=span.start)
        hi = max([right[-1][1]] if right else [], default=span.end)
        for ws, we in words:
            if ws < span.start < we:
                lo = min(lo, ws)
            if ws < span.end < we:
                hi = max(hi, we)
        out.append(Window(lo, hi))
    return _mark_cuts(text, _merge(out))


def _mark_cuts(text: str, windows: list[Window]) -> list[Window]:
    """A window is cut where it does not begin or end at a line boundary."""
    marked = []
    for w in windows:
        left = w.start > 0 and text[w.start - 1] != "\n"
        right = w.end < len(text) and text[w.end] != "\n"
        marked.append(Window(w.start, w.end, left, right))
    return marked


def _narrow(text: str, window: Window, spans: list[Span], max_chars: int) -> list[Window]:
    """Replace one over-long window with shorter ones around its matches."""
    inside = [s for s in spans if window.start <= s.start and s.end <= window.end]
    radius = max(max_chars // (2 * max(len(inside), 1)), 40)
    out = []
    for span in inside:
        lo = max(span.start - radius, window.start)
        hi = min(span.end + radius, window.end)
        while lo > window.start and not text[lo - 1].isspace():  # do not cut a word
            lo -= 1
        while hi < window.end and not text[hi].isspace():
            hi += 1
        out.append(Window(lo, hi))
    return _mark_cuts(text, _merge(out))


def windows(text: str, spans: list[Span], spec: ContextSpec = ContextSpec()) -> list[Window]:
    """The windows of `text` to show for `spans`, merged and in text order."""
    if not spans:
        return []
    if spec.mode == "full":
        return [Window(0, len(text))]
    if spec.mode == "words":
        return _by_words(text, spans, spec.words)
    if spec.mode == "line":
        return _by_unit(text, spans, "line", spec.before, spec.after)
    out: list[Window] = []
    for window in _by_unit(text, spans, "paragraph", spec.paragraphs, spec.paragraphs):
        if window.end - window.start > spec.max_chars:
            out.extend(_narrow(text, window, spans, spec.max_chars))
        else:
            out.append(window)
    return out
