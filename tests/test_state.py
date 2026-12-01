"""What notepad-search keeps between runs, and `forget` / `history`."""

import io
import json

from fakes import FakeDesk, FakeWindow
from notepad_search import cli, state

SECRET = "hunter2-passphrase"


def desk():
    return FakeDesk([
        FakeWindow(10, "notes - Notepad", [f"wifi password {SECRET}", "call the plumber"]),
        FakeWindow(20, "ideas - Notepad", ["tomatoes by the wall"]),
    ])


def run(d, *argv, interactive=False, stdin=None, monkeypatch=None):
    out, err = io.StringIO(), io.StringIO()
    if stdin is not None:
        monkeypatch.setattr("builtins.input", lambda: stdin)
    code = cli.main(list(argv), desk=d, out=out, err=err, interactive=interactive, sleep=lambda s: None)
    return code, out.getvalue(), err.getvalue()


def test_the_saved_results_hold_no_search_words_titles_or_text():
    run(desk(), "--no-load", SECRET)
    raw = state.path().read_text(encoding="utf-8")
    for leak in (SECRET, "wifi", "password", "notes - Notepad"):
        assert leak not in raw
    entry = json.loads(raw)["results"][0]
    assert set(entry) == {"number", "hwnd", "control", "length"}


def test_save_drops_anything_but_handles_and_length_even_if_a_caller_passes_more():
    state.save([{"number": 1, "hwnd": 10, "control": 1000, "length": 5, "title": SECRET, "terms": [SECRET]}])
    assert SECRET not in state.path().read_text(encoding="utf-8")


def test_history_is_off_by_default():
    run(desk(), "--no-load", SECRET)
    assert not state.history_path().exists()
    code, out, _ = run(desk(), "history")
    assert "history is off" in out


def test_history_keeps_the_last_n_and_no_history_skips_one():
    d = desk()
    run(d, "config", "history", "2")
    for word in ("plumber", "tomatoes", "wall"):
        run(d, "--no-load", word)
    run(d, "--no-load", "--no-history", SECRET)
    assert state.load_history() == [["tomatoes"], ["wall"]]


def test_forget_without_a_terminal_and_without_yes_deletes_nothing():
    run(desk(), "--no-load", "plumber")
    code, _, err = run(desk(), "forget")
    assert code == 2 and "--yes" in err and state.path().exists()


def test_forget_yes_deletes_every_state_file_including_leftover_temporaries():
    d = desk()
    run(d, "config", "history", "5")
    run(d, "--no-load", "plumber")
    state.save_touched([10])
    tmp = state.path().with_name(state.path().name + ".tmp")
    tmp.write_text("left over", encoding="utf-8")
    code, out, _ = run(d, "forget", "--yes")
    assert code == 0 and "Deleted 4 files" in out
    assert state.existing() == []
    assert state.path().parent.exists()  # the folder is left; config is a different file


def test_yes_before_the_verb_is_still_forget_not_a_search():
    run(desk(), "--no-load", "plumber")
    code, out, _ = run(desk(), "--yes", "forget")
    assert code == 0 and "Deleted" in out


def test_forget_asks_and_enter_means_yes(monkeypatch):
    run(desk(), "--no-load", "plumber")
    code, out, err = run(desk(), "forget", interactive=True, stdin="", monkeypatch=monkeypatch)
    assert "[Y/n]" in err and code == 0 and state.existing() == []


def test_forget_n_keeps_everything(monkeypatch):
    run(desk(), "--no-load", "plumber")
    code, out, _ = run(desk(), "forget", interactive=True, stdin="n", monkeypatch=monkeypatch)
    assert code == 1 and state.path().exists()


def test_forget_with_nothing_saved_says_so():
    assert "Nothing to forget" in run(desk(), "forget")[1]


def test_go_refuses_when_the_window_is_no_longer_a_notepad_window():
    d = desk()
    run(d, "--no-load", "tomatoes")
    d._windows = [w for w in d._windows if w.hwnd != 20]
    code, _, err = run(d, "go", "1")
    assert code == 2 and "closed since the search" in err and d.focus_calls() == []


def test_a_damaged_state_file_is_ignored_not_a_crash():
    state.path().parent.mkdir(parents=True, exist_ok=True)
    state.path().write_text("[1, 2, 3]", encoding="utf-8")
    code, _, err = run(desk(), "go", "1")
    assert code == 2 and "no earlier search" in err
