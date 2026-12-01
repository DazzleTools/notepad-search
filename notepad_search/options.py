"""The declared on/off and multi-position options.

Every on/off option exists in both forms, `--x` and `--no-x` (git style), so a
default set in the config can always be overridden for one run. Options with
more than two positions are continua with a meaningful middle. The parser, the
help and the config all read these tables; nothing declares a flag elsewhere.

Standard library plus dazzle-lib (pure, standard library only itself).
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from typing import Optional

from dazzle_lib.continuum import Continuum
from dazzle_lib.groupable import Groupable


@dataclass(frozen=True)
class Pair:
    """An on/off option: `--<name>` sets True, `--no-<name>` sets False, absent is None."""

    name: str
    help_on: str
    help_off: str
    short: Optional[str] = None      # a short flag for the positive form, e.g. "-E"
    config: bool = False             # may the config file set its default?

    @property
    def dest(self) -> str:
        return self.name.replace("-", "_")

    @property
    def poles(self) -> Groupable:
        return Groupable(minus=f"no-{self.name}", plus=self.name, meaning=self.help_on)


@dataclass(frozen=True)
class Scale:
    """A multi-position option, declared as a continuum.

    `flags` maps each command-line flag to the position it selects for one run.
    """

    name: str
    continuum: Continuum
    flags: dict
    help: dict                       # position -> what it means
    config: bool = True

    @property
    def dest(self) -> str:
        return self.name.replace("-", "_")

    @property
    def positions(self) -> tuple[str, ...]:
        ranks = self.continuum.ranks
        return tuple(sorted(ranks, key=lambda level: ranks[level]))

    @property
    def default(self) -> str:
        return self.continuum.neutral()


LOAD = Scale(
    name="load",
    continuum=Continuum(name="load", ranks={"never": -1, "ask": 0, "always": 1}, subtype="full",
                        invariant="how far a search may go to read tabs Notepad has not loaded"),
    flags={"--load": "always", "--no-load": "never"},
    help={
        "never": "search only tabs Notepad has already loaded; never take the keyboard focus",
        "ask": "when some tabs are not loaded, say so and ask before loading them",
        "always": "load every unloaded tab first (after a notice and a countdown), then search",
    },
)

SEARCH_PAIRS = (
    Pair("regex", "each term is a Python regular expression", "terms are plain text (default)", short="-E"),
    Pair("word", "match whole words only", "match inside words too (default)", short="-w"),
    Pair("case-sensitive", "match case exactly", "ignore case (default)", short="-s"),
    Pair("go", "after printing the results, bring the window forward if exactly one tab matched",
         "never jump from a search (default)", config=True),
)

OUTPUT_PAIRS = (
    Pair("color", "colour the output", "plain output (default when not a terminal)", config=True),
)

HISTORY = Pair("history", "record this search's words, when the config's history is above 0",
               "do not record this search's words, whatever the config says")

SCALES = (LOAD,)
PAIRS = SEARCH_PAIRS + OUTPUT_PAIRS + (HISTORY,)


def add_pair(parser: argparse.ArgumentParser | argparse._ArgumentGroup, pair: Pair) -> None:
    group = parser.add_mutually_exclusive_group()
    positive = [pair.short, f"--{pair.name}"] if pair.short else [f"--{pair.name}"]
    group.add_argument(*positive, dest=pair.dest, action="store_const", const=True, default=None,
                       help=pair.help_on)
    group.add_argument(f"--no-{pair.name}", dest=pair.dest, action="store_const", const=False,
                       help=pair.help_off)


def add_scale(parser: argparse.ArgumentParser | argparse._ArgumentGroup, scale: Scale) -> None:
    group = parser.add_mutually_exclusive_group()
    for flag, position in scale.flags.items():
        group.add_argument(flag, dest=scale.dest, action="store_const", const=position, default=None,
                           help=f"{scale.help[position]} ({scale.name} = {position} for this run)")


def resolve(cli_value, config_value, default):
    """A one-run flag wins over the config, which wins over the built-in default."""
    if cli_value is not None:
        return cli_value
    if config_value is not None:
        return config_value
    return default
