"""match.py: which texts satisfy a query, and where."""

import pytest

from notepad_search.match import Query, QueryError, Span, find

RAIN = "It was raining all week.\nThe cats stayed in.\n\nThe dogs did not mind."


def texts(query, text):
    return [text[s.start:s.end] for s in find(query, text)]


def test_all_words_match_across_lines_and_paragraphs():
    assert texts(Query(("raining", "cats", "dogs")), RAIN) == ["raining", "cats", "dogs"]


def test_two_of_three_words_is_not_a_match():
    assert find(Query(("raining", "cats", "wolves")), RAIN) == []


def test_any_needs_only_one_term():
    assert texts(Query(("wolves", "cats"), match_any=True), RAIN) == ["cats"]


def test_a_term_with_spaces_is_a_phrase():
    assert texts(Query(("cats stayed",)), RAIN) == ["cats stayed"]
    assert find(Query(("stayed cats",)), RAIN) == []


def test_default_is_case_insensitive_and_case_sensitive_is_not():
    assert texts(Query(("THE",)), RAIN) == ["The", "The"]
    assert find(Query(("THE",), case_sensitive=True), RAIN) == []


def test_plain_terms_are_literal_not_patterns():
    assert texts(Query(("a.c",)), "abc a.c") == ["a.c"]


def test_regex_terms():
    assert texts(Query((r"c[a-z]ts", r"d\w+s"), regex=True), RAIN) == ["cats", "dogs"]


def test_whole_word():
    assert texts(Query(("cat",)), "cat concat cats") == ["cat", "cat", "cat"]
    assert texts(Query(("cat",), word=True), "cat concat cats") == ["cat"]


def test_whole_word_wraps_a_regex_alternation_as_one_unit():
    assert texts(Query(("cat|dog",), regex=True, word=True), "cats dog") == ["dog"]


def test_per_line_requires_every_term_on_one_line():
    assert find(Query(("raining", "cats"), per="line"), RAIN) == []
    assert texts(Query(("cats", "stayed"), per="line"), RAIN) == ["cats", "stayed"]


def test_per_paragraph_requires_every_term_in_one_paragraph():
    assert texts(Query(("raining", "cats"), per="paragraph"), RAIN) == ["raining", "cats"]
    assert find(Query(("cats", "dogs"), per="paragraph"), RAIN) == []


def test_per_unit_returns_only_spans_from_satisfied_units():
    text = "the cats\n\nthe cats and dogs"
    spans = find(Query(("cats", "dogs"), per="paragraph"), text)
    assert all(s.start >= len("the cats\n\n") for s in spans)
    assert [text[s.start:s.end] for s in spans] == ["cats", "dogs"]


def test_spans_carry_the_term_number_and_are_in_text_order():
    assert find(Query(("b", "a")), "a b") == [Span(0, 1, 1), Span(2, 3, 0)]


def test_a_zero_length_regex_match_is_not_a_match():
    assert find(Query(("x*",), regex=True), "abc") == []


def test_no_terms_is_an_error():
    with pytest.raises(QueryError):
        Query(())
    with pytest.raises(QueryError):
        Query(("",))


def test_a_bad_pattern_is_an_error_when_the_query_is_made():
    with pytest.raises(QueryError, match="bad regular expression"):
        Query(("(",), regex=True)


def test_a_bad_scope_is_an_error():
    with pytest.raises(QueryError, match="--per"):
        Query(("a",), per="page")
