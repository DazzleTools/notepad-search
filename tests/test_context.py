"""context.py: which windows of a text are shown around its matches."""

import pytest

from notepad_search.context import ContextSpec, Window, windows
from notepad_search.match import Query, find

NOTE = (
    "shopping list\n"
    "milk, eggs\n"
    "\n"
    "call the plumber about the leak\n"
    "he said tuesday\n"
    "\n"
    "ideas for the garden\n"
    "tomatoes by the wall"
)


def shown(text, terms, spec=ContextSpec(), **query):
    spans = find(Query(tuple(terms), **query), text)
    return [text[w.start:w.end] for w in windows(text, spans, spec)]


def test_default_is_the_paragraph_holding_the_match():
    assert shown(NOTE, ["plumber"]) == ["call the plumber about the leak\nhe said tuesday"]


def test_matches_in_two_paragraphs_give_two_windows_in_text_order():
    assert shown(NOTE, ["tomatoes", "milk"]) == [
        "shopping list\nmilk, eggs",
        "ideas for the garden\ntomatoes by the wall",
    ]


def test_two_matches_in_one_paragraph_give_one_window():
    assert shown(NOTE, ["plumber", "tuesday"]) == ["call the plumber about the leak\nhe said tuesday"]


def test_extra_paragraphs_either_side_merge_into_one_window():
    assert shown(NOTE, ["plumber"], ContextSpec(paragraphs=1)) == [NOTE]


def test_line_mode_shows_only_the_matching_line():
    assert shown(NOTE, ["plumber"], ContextSpec(mode="line")) == ["call the plumber about the leak"]


def test_line_mode_after_and_before():
    assert shown(NOTE, ["plumber"], ContextSpec(mode="line", after=1)) == [
        "call the plumber about the leak\nhe said tuesday"
    ]
    assert shown(NOTE, ["tuesday"], ContextSpec(mode="line", before=1)) == [
        "call the plumber about the leak\nhe said tuesday"
    ]


def test_line_context_stops_at_the_ends_of_the_text():
    assert shown(NOTE, ["shopping"], ContextSpec(mode="line", before=5)) == ["shopping list"]
    assert shown(NOTE, ["tomatoes"], ContextSpec(mode="line", after=5)) == ["tomatoes by the wall"]


def test_adjacent_line_windows_merge():
    assert shown(NOTE, ["milk", "shopping"], ContextSpec(mode="line")) == ["shopping list\nmilk, eggs"]


def test_a_match_spanning_two_lines_shows_both():
    assert shown("one two\nthree four", [r"two\nthree"], ContextSpec(mode="line"), regex=True) == [
        "one two\nthree four"
    ]


def test_words_mode_counts_words_either_side_and_marks_the_cuts():
    text = "a b c d TARGET e f g h"
    spans = find(Query(("target",)), text)
    (w,) = windows(text, spans, ContextSpec(mode="words", words=2))
    assert text[w.start:w.end] == "c d TARGET e f"
    assert (w.cut_left, w.cut_right) == (True, True)


def test_words_mode_at_the_edges_is_not_marked_cut():
    text = "TARGET e f"
    (w,) = windows(text, find(Query(("target",)), text), ContextSpec(mode="words", words=5))
    assert (w.start, w.end, w.cut_left, w.cut_right) == (0, len(text), False, False)


def test_words_mode_shows_a_partly_matched_word_whole():
    text = "see the plumbers today"
    assert shown(text, ["lumber"], ContextSpec(mode="words", words=0)) == ["plumbers"]


def test_full_mode_is_the_whole_text():
    assert shown(NOTE, ["plumber"], ContextSpec(mode="full")) == [NOTE]


def test_no_spans_no_windows():
    assert windows(NOTE, [], ContextSpec()) == []


def test_an_over_long_paragraph_is_narrowed_around_the_match_without_cutting_words():
    text = ("word " * 400) + "NEEDLE " + ("word " * 400)
    spans = find(Query(("needle",)), text)
    (w,) = windows(text, spans, ContextSpec(max_chars=200))
    piece = text[w.start:w.end]
    assert "NEEDLE" in piece
    assert 150 <= len(piece) <= 260
    assert piece.split()[0] == "word" and piece.split()[-1] == "word"
    assert (w.cut_left, w.cut_right) == (True, True)


def test_neighbouring_paragraphs_stay_separate_windows():
    assert shown(NOTE, ["milk", "plumber"]) == [
        "shopping list\nmilk, eggs",
        "call the plumber about the leak\nhe said tuesday",
    ]


def test_narrowing_never_cuts_a_word_whatever_the_word_lengths():
    filler = " ".join(f"w{'x' * (i % 7)}" for i in range(300))
    text = f"{filler} NEEDLE {filler}"
    (w,) = windows(text, find(Query(("needle",)), text), ContextSpec(max_chars=200))
    assert (w.start == 0 or text[w.start - 1] == " ") and text[w.start] != " "
    assert (w.end == len(text) or text[w.end] == " ") and text[w.end - 1] != " "


def test_a_long_paragraph_under_the_limit_is_shown_whole():
    text = ("word " * 30) + "NEEDLE " + ("word " * 30)
    (w,) = windows(text, find(Query(("needle",)), text), ContextSpec(max_chars=1200))
    assert (w.start, w.end, w.cut_left, w.cut_right) == (0, len(text), False, False)


def test_a_paragraph_under_the_limit_with_matches_far_apart_is_one_window():
    text = "FIRST " + ("word " * 180) + "SECOND"
    spans = find(Query(("first", "second")), text)
    assert windows(text, spans, ContextSpec(max_chars=1200)) == [Window(0, len(text))]


def test_a_paragraph_within_the_limit_is_not_narrowed():
    (w,) = windows(NOTE, find(Query(("plumber",)), NOTE), ContextSpec(max_chars=60))
    assert w == Window(26, 73)


def test_bad_specs_are_refused():
    with pytest.raises(ValueError):
        ContextSpec(mode="page")
    with pytest.raises(ValueError):
        ContextSpec(before=-1)
