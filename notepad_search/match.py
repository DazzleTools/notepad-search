"""Deterministic text matching: which parts of a text satisfy a query.

Pure: standard library only, no Windows imports, no I/O. A text either
matches a query or it does not, and the same inputs always give the same
spans.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache

SCOPES = ("tab", "paragraph", "line")

_PARAGRAPH_BREAK = re.compile(r"\n[ \t]*\n(?:[ \t]*\n)*")


class QueryError(ValueError):
    """The query itself is unusable (no terms, a bad pattern, a bad scope)."""


@dataclass(frozen=True)
class Span:
    """A half-open character range [start, end) matched by term number `term`."""

    start: int
    end: int
    term: int


@dataclass(frozen=True)
class Query:
    """What to look for.

    terms          -- one entry per command-line argument. An entry with spaces
                      is a phrase: it must occur as written.
    regex          -- each term is a Python regular expression.
    match_any      -- one term is enough (default: every term must occur).
    word           -- a term matches only as a whole word.
    case_sensitive -- default is case-insensitive.
    per            -- where "every term" must hold: the whole tab, one
                      paragraph, or one line.
    """

    terms: tuple[str, ...]
    regex: bool = False
    match_any: bool = False
    word: bool = False
    case_sensitive: bool = False
    per: str = "tab"

    def __post_init__(self) -> None:
        if not self.terms or any(not t for t in self.terms):
            raise QueryError("nothing to search for")
        if self.per not in SCOPES:
            raise QueryError(f"--per must be one of {', '.join(SCOPES)} (got {self.per!r})")
        _compile(self)  # a bad pattern fails here, not in the middle of a search


@lru_cache(maxsize=64)
def _compile(query: Query) -> tuple[re.Pattern[str], ...]:
    flags = 0 if query.case_sensitive else re.IGNORECASE
    patterns = []
    for term in query.terms:
        source = term if query.regex else re.escape(term)
        if query.word:
            source = rf"(?<!\w)(?:{source})(?!\w)"
        try:
            patterns.append(re.compile(source, flags))
        except re.error as exc:
            raise QueryError(f"bad regular expression {term!r}: {exc}") from None
    return tuple(patterns)


def units(text: str, per: str) -> list[tuple[int, int]]:
    """The tab, paragraph or line ranges of a text, as (start, end) pairs."""
    if per == "tab":
        return [(0, len(text))]
    if per == "line":
        ranges, start = [], 0
        for line in text.split("\n"):
            ranges.append((start, start + len(line)))
            start += len(line) + 1
        return ranges
    ranges, start = [], 0
    for brk in _PARAGRAPH_BREAK.finditer(text):
        ranges.append((start, brk.start()))
        start = brk.end()
    ranges.append((start, len(text)))
    return ranges


def find(query: Query, text: str) -> list[Span]:
    """Every span that belongs to a satisfied unit, in text order.

    An empty list means the text does not match. A match of zero length
    (possible with patterns such as ``a*``) is not a match.
    """
    patterns = _compile(query)
    need = 1 if query.match_any else len(patterns)
    spans: list[Span] = []
    for lo, hi in units(text, query.per):
        found: list[Span] = []
        terms_hit = 0
        for number, pattern in enumerate(patterns):
            hits = [
                Span(m.start(), m.end(), number)
                for m in pattern.finditer(text, lo, hi)
                if m.end() > m.start()
            ]
            if hits:
                terms_hit += 1
                found.extend(hits)
        if terms_hit >= need:
            spans.extend(found)
    spans.sort(key=lambda s: (s.start, s.end, s.term))
    return spans
