"""render.py: results as terminal text and as plain data."""

from notepad_search.context import ContextSpec, Window, windows
from notepad_search.match import Query, Span, find
from notepad_search.render import (
    Coverage, Hit, coverage_to_data, hit_to_data, render_header_only, render_hit, render_summary,
)

NOTE = "shopping list\nmilk, eggs\n\ncall the plumber about the leak\nhe said tuesday"


def tags(text, style):
    return f"<{style}>{text}</{style}>"


def hit_for(text, terms, spec=ContextSpec(), **kw):
    spans = find(Query(tuple(terms)), text)
    base = dict(number=3, window=12, title="notes - Notepad", tab=2, tabs_read=3, source="live",
                text=text, spans=tuple(spans), windows=tuple(windows(text, spans, spec)))
    base.update(kw)
    return Hit(**base)


def test_plain_output_shape():
    assert render_hit(hit_for(NOTE, ["plumber"], label="shopping list")) == (
        '[3] window 12 "notes - Notepad" -- tab starting "shopping list" (73 chars; 3 tabs read in this window) [live]\n'
        "  L4\n"
        "      call the plumber about the leak\n"
        "      he said tuesday"
    )


def test_singular_tab():
    assert "1 tab read in this window" in render_hit(hit_for(NOTE, ["plumber"], tab=1, tabs_read=1))


def test_matches_are_painted_and_nothing_else_in_the_body_is():
    out = render_hit(hit_for(NOTE, ["plumber", "tuesday"]), tags)
    assert "call the <match>plumber</match> about the leak" in out
    assert "he said <match>tuesday</match>" in out
    assert out.count("<match>") == 2


def test_each_window_carries_its_line_number():
    out = render_hit(hit_for(NOTE, ["milk", "tuesday"], ContextSpec(mode="line")))
    assert "  L2\n      milk, eggs\n  L5\n      he said tuesday" in out


def test_cut_windows_are_marked():
    text = "a b c d TARGET e f g h"
    out = render_hit(hit_for(text, ["target"], ContextSpec(mode="words", words=1)))
    assert out.endswith("      ...d TARGET e...")


def test_overlapping_matches_paint_once():
    text = "abcdef"
    h = Hit(1, 1, "t", 1, 1, "live", text, (Span(0, 4, 0), Span(2, 6, 1)), (Window(0, 6),))
    assert render_hit(h, tags).endswith("      <match>abcdef</match>")


def test_a_match_across_lines_is_painted_per_line_never_across_the_indent():
    text = "one two\nthree four"
    h = Hit(1, 1, "t", 1, 1, "live", text, (Span(4, 13, 0),), (Window(0, len(text)),))
    assert render_hit(h, tags).endswith("      one <match>two</match>\n      <match>three</match> four")


def test_a_match_partly_outside_its_window_paints_only_the_part_inside():
    text = "abcdef"
    h = Hit(1, 1, "t", 1, 1, "live", text, (Span(0, 4, 0),), (Window(2, 6),))
    assert render_hit(h, tags).endswith("<match>cd</match>ef")


def test_header_only():
    assert render_header_only(hit_for(NOTE, ["plumber"])) == (
        '[3] window 12 "notes - Notepad" (73 chars; 3 tabs read in this window) [live]'
    )


def test_summary_states_what_was_not_searched_when_the_total_is_unknown():
    line = render_summary(2, Coverage(windows=95, tabs_searched=103))
    assert line.startswith("2 tabs matched. Searched 103 loaded tabs in 95 windows;")
    assert "NOT searched" in line and "--load" in line


def test_summary_with_a_known_total_names_the_missing_count():
    line = render_summary(1, Coverage(windows=95, tabs_searched=103, tabs_total=179))
    assert line.startswith("1 tab matched. Searched 103 of 179 tabs in 95 windows; 76 not loaded")
    assert "NOT searched" in line


def test_summary_when_everything_was_searched_says_all():
    assert render_summary(0, Coverage(windows=1, tabs_searched=4, tabs_total=4)) == (
        "No tab matched. Searched all 4 tabs in 1 window."
    )


def test_coverage_complete_only_with_a_known_total():
    assert not Coverage(1, 4).complete
    assert not Coverage(1, 3, 4).complete
    assert Coverage(1, 4, 4).complete


def test_data_form():
    data = hit_to_data(hit_for(NOTE, ["plumber"]))
    assert data["number"] == 3 and data["window"] == 12 and data["chars"] == 73
    assert data["matches"] == [{"start": 35, "end": 42, "term": 0, "line": 4, "text": "plumber"}]
    assert data["context"][0]["line"] == 4
    assert data["context"][0]["text"].startswith("call the plumber")
    assert coverage_to_data(1, Coverage(95, 103, 179)) == {
        "matched": 1, "windows": 95, "tabs_searched": 103, "tabs_total": 179, "complete": False,
    }
