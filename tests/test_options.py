"""options.py and config.py: every switch has both forms; flags beat the config."""

import argparse

import pytest

from notepad_search import config
from notepad_search.options import LOAD, PAIRS, SCALES, add_pair, add_scale, resolve


def parser():
    p = argparse.ArgumentParser()
    for pair in PAIRS:
        add_pair(p, pair)
    for scale in SCALES:
        add_scale(p, scale)
    return p


def test_every_pair_has_its_positive_and_negative_and_absent_is_none():
    for pair in PAIRS:
        assert getattr(parser().parse_args([]), pair.dest) is None
        assert getattr(parser().parse_args([f"--{pair.name}"]), pair.dest) is True
        assert getattr(parser().parse_args([f"--no-{pair.name}"]), pair.dest) is False


def test_short_flags_set_the_positive():
    shorts = {p.short: p.dest for p in PAIRS if p.short}
    assert set(shorts) == {"-E", "-w", "-s"}
    for short, dest in shorts.items():
        assert getattr(parser().parse_args([short]), dest) is True


def test_both_forms_together_is_refused():
    with pytest.raises(SystemExit):
        parser().parse_args(["--regex", "--no-regex"])


def test_load_is_a_three_position_continuum_with_ask_in_the_middle():
    assert LOAD.positions == ("never", "ask", "always")
    assert LOAD.default == "ask"
    assert parser().parse_args([]).load is None
    assert parser().parse_args(["--load"]).load == "always"
    assert parser().parse_args(["--no-load"]).load == "never"


def test_every_config_setting_can_be_overridden_for_one_run():
    one_run = {p.name for p in PAIRS} | {s.name for s in SCALES} | {"countdown"}
    for name in config.KEYS:
        assert name in one_run, f"config key {name!r} has no command-line override"


def test_resolve_order():
    assert resolve(None, None, "ask") == "ask"
    assert resolve(None, "always", "ask") == "always"
    assert resolve("never", "always", "ask") == "never"
    assert resolve(False, True, None) is False


def test_config_round_trip(tmp_path):
    f = tmp_path / "c.toml"
    assert config.load(f) == {}
    config.set_value("load", "always", f)
    config.set_value("countdown", "5", f)
    config.set_value("color", "off", f)
    assert config.load(f) == {"load": "always", "countdown": 5, "color": False}
    assert config.effective(config.load(f))["load"] == "always"
    assert config.effective({})["load"] == "ask"


def test_config_refuses_bad_values_and_unknown_keys(tmp_path):
    f = tmp_path / "c.toml"
    with pytest.raises(config.ConfigError):
        config.set_value("load", "sometimes", f)
    with pytest.raises(config.ConfigError):
        config.set_value("countdown", "-1", f)
    with pytest.raises(config.ConfigError):
        config.set_value("colour", "on", f)
    f.write_text('mystery = 1\n', encoding="utf-8")
    with pytest.raises(config.ConfigError, match="unknown setting"):
        config.load(f)
    f.write_text('load = \n', encoding="utf-8")
    with pytest.raises(config.ConfigError, match="TOML"):
        config.load(f)


def test_config_path_follows_the_environment_variable(monkeypatch, tmp_path):
    monkeypatch.setenv(config.ENV_VAR, str(tmp_path / "x.toml"))
    assert config.path() == tmp_path / "x.toml"
