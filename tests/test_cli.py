"""The command line against a fake desk: what it prints, and when it may take focus."""

import io
import sys
from pathlib import Path

from fakes import FakeDesk, FakeWindow
from notepad_search import cli


class Out(io.StringIO):
    """An output stream that also records each write on the desk's timeline."""

    def __init__(self, desk):
        super().__init__()
        self.desk = desk

    def write(self, text):
        self.desk.events.append(f"write {text}")
        return super().write(text)


def desk(unloaded=False):
    return FakeDesk([
        FakeWindow(10, "notes - Notepad", ["shopping list\nmilk, eggs", "call the plumber\nhe said tuesday"],
                   ["the old plumber invoice"] if unloaded else []),
        FakeWindow(20, "ideas - Notepad", ["garden: tomatoes by the wall"]),
    ])


def run(d, *argv, interactive=False):
    out, err = Out(d), Out(d)
    code = cli.main(list(argv), desk=d, out=out, err=err, interactive=interactive, sleep=lambda s: None)
    return code, out.getvalue(), err.getvalue()


def test_search_finds_and_numbers_the_tab_and_states_coverage():
    d = desk()
    code, out, _ = run(d, "--no-load", "plumber", "tuesday")
    assert code == 0
    assert out.startswith('[1] window 1 "notes - Notepad" -- tab starting "call the plumber"')
    assert "Searched 3 loaded tabs in 2 windows" in out and "NOT searched" in out


def test_no_match_exits_1_and_a_bad_regex_exits_2():
    assert run(desk(), "--no-load", "wolves")[0] == 1
    code, _, err = run(desk(), "--no-load", "-E", "(")
    assert code == 2 and "bad regular expression" in err


def test_silent_commands_never_take_focus():
    d = desk(unloaded=True)
    run(d, "--no-load", "plumber")
    run(d, "show", "1")
    run(d, "list")
    run(d, "status")
    run(d, "--no-load", "-E", "p.umber", "--json")
    assert d.focus_calls() == []


def test_never_does_not_even_count_tabs():
    d = desk(unloaded=True)
    run(d, "--no-load", "plumber")
    assert not any(c[0] == "tab_count" for c in d.calls)


def test_ask_without_a_terminal_declines_says_why_and_takes_no_focus():
    d = desk(unloaded=True)
    code, out, err = run(d, "plumber")
    assert "1 tabs in 1 windows are not loaded" in err and "--load" in err
    assert "Searched 3 of 4 tabs" in out
    assert d.focus_calls() == []


def test_load_announces_before_any_focus_and_then_searches_everything():
    d = desk(unloaded=True)
    code, out, err = run(d, "--load", "invoice")
    first_focus = next(i for i, e in enumerate(d.events) if e.startswith(("load", "focus")))
    announced = next(i for i, e in enumerate(d.events) if "HANDS OFF" in e)
    assert announced < first_focus
    assert "starting in 1" in err and "You can use the keyboard again" in err
    assert ("focus", 999) in d.calls                       # the person's window put back
    assert code == 0 and "Searched all 4 tabs in 2 windows" in out


def test_load_clears_the_taskbar_highlight_of_every_window_it_touched():
    d = desk(unloaded=True)
    run(d, "load")
    assert ("stop_flash", 10) in d.calls and ("stop_flash", 20) not in d.calls


def test_unflash_follows_the_last_load_announces_first_holds_and_reminimises():
    d = desk(unloaded=True)
    d.minimized = {10}
    run(d, "load")
    d.calls.clear(); d.events.clear()
    code, out, err = run(d, "unflash")
    announced = next(i for i, e in enumerate(d.events) if "HANDS OFF" in e)
    first_focus = next(i for i, e in enumerate(d.events) if e.startswith("focus"))
    assert announced < first_focus
    assert [c for c in d.calls if c[0] in ("focus", "minimize")] == [("focus", 10), ("minimize", 10), ("focus", 999)]
    assert code == 0 and "Cleared 1 of 1" in out


def test_unflash_named_windows_and_nothing_to_follow_up():
    d = desk()
    run(d, "unflash", "2")
    assert [c for c in d.calls if c[0] == "focus"] == [("focus", 20), ("focus", 999)]
    code, _, err = run(desk(), "unflash")
    assert code == 2 and "no loading pass" in err


def test_minimize_all_takes_no_focus():
    d = desk()
    code, out, _ = run(d, "minimize")
    assert {c for c in d.calls if c[0] == "minimize"} == {("minimize", 10), ("minimize", 20)}
    assert d.focus_calls() == [] and "Minimised 2" in out


def test_minimize_except_window_numbers_and_except_results():
    d = desk()
    run(d, "minimize", "--except", "2")
    assert [c for c in d.calls if c[0] == "minimize"] == [("minimize", 10)]
    d = desk()
    run(d, "--no-load", "tomatoes")
    run(d, "minimize", "--except-results")
    assert [c for c in d.calls if c[0] == "minimize"] == [("minimize", 10)]


def test_minimize_dry_run_changes_nothing_and_a_bad_number_is_refused():
    d = desk()
    code, out, _ = run(d, "minimize", "--dry-run", "--except", "1")
    assert "Would minimise 1 windows" in out and not any(c[0] == "minimize" for c in d.calls)
    assert run(desk(), "minimize", "--except", "7")[0] == 2


def test_load_with_nothing_to_load_announces_nothing_and_takes_no_focus():
    d = desk()
    code, out, err = run(d, "--load", "plumber")
    assert "HANDS OFF" not in err and d.focus_calls() == []
    assert "Searched all 3 tabs" in out


def test_the_loader_itself_does_nothing_when_nothing_needs_loading():
    from notepad_search import loader

    d, out = desk(), io.StringIO()
    assert loader.run(d, loader.LoadPlan(2, 3, 3, ()), 3, out, sleep=lambda s: None) == 0
    assert out.getvalue() == "" and d.calls == []


def test_config_always_loads_and_no_load_overrides_it():
    d = desk(unloaded=True)
    run(d, "config", "load", "always")
    run(d, "--no-load", "plumber")
    assert d.focus_calls() == []
    run(d, "plumber")
    assert d.focus_calls()


def test_go_flag_jumps_after_printing_when_exactly_one_tab_matches():
    d = desk()
    code, out, _ = run(d, "--no-load", "--go", "tomatoes")
    assert d.focus_calls() == [("focus", 20)]
    assert out.index("1 tab matched") < out.index("Brought window 2")


def test_go_flag_with_several_matches_does_not_guess():
    d = desk()
    code, out, _ = run(d, "--no-load", "--go", "the")
    assert d.focus_calls() == []
    assert "--go jumps only when exactly one tab matches" in out


def test_go_n_uses_the_last_search():
    d = desk()
    run(d, "--no-load", "the")
    code, out, _ = run(d, "go", "2")
    assert code == 0 and d.focus_calls() == [("focus", 20)]
    assert run(d, "go", "9")[0] == 2


def test_go_reports_honestly_when_windows_refuses():
    d = desk()
    run(d, "--no-load", "tomatoes")
    d.refuse_focus = True
    code, out, _ = run(d, "go", "1")
    assert code == 1 and "did not let" in out


def test_show_prints_the_whole_tab():
    d = desk()
    run(d, "--no-load", "tuesday")
    assert run(d, "show", "1")[1] == "call the plumber\nhe said tuesday\n"


def test_a_first_word_that_is_not_a_command_is_a_search_and_search_finds_command_names():
    d = desk()
    assert run(d, "--no-load", "milk")[0] == 0
    assert run(d, "search", "--no-load", "list")[0] == 0


def test_no_ai_module_is_ever_imported():
    for name in list(sys.modules):
        assert "ailib" not in name and not name.startswith(("anthropic", "openai"))


def test_vendored_notepadlib_names_nothing_from_its_host():
    root = Path(cli.__file__).parent / "_vendor" / "notepadlib"
    for f in root.glob("*.py"):
        assert "notepad_search" not in f.read_text(encoding="utf-8"), f
