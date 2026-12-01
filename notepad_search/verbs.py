"""The declared verbs. The parser and the help read this table.

`takes_focus` marks the verbs that may bring a window forward. Every other verb
is silent by construction, and a test holds them to it.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Verb:
    name: str
    summary: str
    takes_focus: bool = False
    examples: tuple[tuple[str, str], ...] = field(default_factory=tuple)


VERBS = (
    Verb("search", "find tabs whose text matches (the default verb)", takes_focus=True, examples=(
        ("notepad-search raining cats dogs", "tabs holding all three words"),
        ('notepad-search "cats and dogs"', "tabs holding the phrase"),
        ("notepad-search -E 'inv-\\d{4}'", "a regular expression"),
        ("notepad-search -C 2 plumber", "two lines either side of each match"),
    )),
    Verb("go", "bring the window of result N to the front", takes_focus=True, examples=(
        ("notepad-search go 2", "jump to result 2 of the last search"),
    )),
    Verb("show", "print the whole text of result N", examples=(
        ("notepad-search show 2", "the full tab behind result 2"),
    )),
    Verb("list", "the open Notepad windows and their loaded tabs", examples=(
        ("notepad-search list", ""),
    )),
    Verb("status", "count every tab, loaded or not (slow: about ten seconds)", examples=(
        ("notepad-search status", ""),
    )),
    Verb("load", "load the tabs Notepad has not loaded, after a notice and a countdown", takes_focus=True,
         examples=(("notepad-search load", ""),)),
    Verb("unflash", "clear red Notepad taskbar buttons (announced: each window comes forward for a moment)",
         takes_focus=True, examples=(
             ("notepad-search unflash", "the windows the last loading pass touched"),
             ("notepad-search unflash 21 23", "windows 21 and 23"),
         )),
    Verb("minimize", "minimise every Notepad window, or all but the ones named", examples=(
        ("notepad-search minimize", "minimise every Notepad window"),
        ("notepad-search minimize --except 3 12", "keep windows 3 and 12 (numbers from `list`)"),
        ("notepad-search minimize --except-results", "keep the windows the last search found"),
    )),
    Verb("forget", "delete everything notepad-search saved between runs (asks first)", examples=(
        ("notepad-search forget", "asks [Y/n], then deletes"),
        ("notepad-search forget --yes", "without asking"),
    )),
    Verb("history", "the words of past searches, only if you turned history on", examples=(
        ("notepad-search history", ""),
    )),
    Verb("config", "show the settings, or set one", examples=(
        ("notepad-search config", "show every setting"),
        ("notepad-search config load always", "load unloaded tabs on every search"),
    )),
)

BY_NAME = {v.name: v for v in VERBS}
