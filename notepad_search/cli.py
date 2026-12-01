"""Command-line entry point for notepad-search (the `notepad-search` command)."""

from __future__ import annotations

import argparse
import json
import sys
import time
from typing import Callable, Optional, TextIO

from . import config, loader, state
from ._version import __app_name__, get_display_version
from .context import ContextSpec, windows as context_windows
from .desk import Desk, RealDesk
from .match import Query, QueryError, find
from .options import HISTORY, LOAD, OUTPUT_PAIRS, SEARCH_PAIRS, add_pair, add_scale, resolve
from .render import (
    Coverage, Hit, coverage_to_data, hit_to_data, render_header_only, render_hit, render_summary,
)
from .verbs import BY_NAME, VERBS

EXIT_MATCH, EXIT_NO_MATCH, EXIT_ERROR = 0, 1, 2


class Fail(Exception):
    """An error to report in one line, exit code 2."""


# ---------------------------------------------------------------- parser

def _epilog() -> str:
    lines = ["commands:"]
    lines += [f"  {v.name:<8} {v.summary}" for v in VERBS]
    lines += ["", "examples:"]
    for v in VERBS:
        lines += [f"  {cmd:<44} {what}".rstrip() for cmd, what in v.examples]
    lines += ["", "A first word that is not a command is a search: `notepad-search plumber tuesday`.",
              "To search for a command's name, say `search`: `notepad-search search list`."]
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=__app_name__,
        description="Search the text of every open Windows 11 Notepad window and tab, and jump to the match.",
        epilog=_epilog(), formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--version", action="version", version=f"{__app_name__} {get_display_version()}")
    sub = parser.add_subparsers(dest="command", metavar="COMMAND")

    def verb(name: str) -> argparse.ArgumentParser:
        p = sub.add_parser(name, help=BY_NAME[name].summary, description=BY_NAME[name].summary)
        for pair in OUTPUT_PAIRS:
            add_pair(p, pair)
        # --yes answers a question the tool asks; it never removes a notice or a countdown,
        # and it is deliberately not a config setting (a standing yes would disarm every question)
        p.add_argument("-y", "--yes", action="store_true", help="answer yes to any question this command asks")
        return p

    s = verb("search")
    s.add_argument("terms", nargs="+", metavar="TERM",
                   help="words that must all occur in a tab; an argument with spaces is a phrase")
    how = s.add_argument_group("matching")
    for pair in SEARCH_PAIRS:
        if pair.name != "go":
            add_pair(how, pair)
    anyall = how.add_mutually_exclusive_group()
    anyall.add_argument("--any", dest="match_any", action="store_true", help="one term is enough")
    anyall.add_argument("--all", dest="match_any", action="store_false", help="every term must occur (default)")
    how.add_argument("--per", choices=("tab", "paragraph", "line"), default="tab",
                     help="where every term must occur together (default: anywhere in the tab)")
    ctx = s.add_argument_group("context (default: the paragraph around each match)")
    ctx.add_argument("-A", type=int, metavar="N", dest="after", help="N lines after each match")
    ctx.add_argument("-B", type=int, metavar="N", dest="before", help="N lines before each match")
    ctx.add_argument("-C", type=int, metavar="N", dest="around", help="N lines before and after each match")
    ctx.add_argument("-P", type=int, metavar="N", dest="paragraphs", help="N more paragraphs either side")
    ctx.add_argument("--words", type=int, metavar="N", help="N words either side of each match")
    ctx.add_argument("-F", "--full", action="store_true", help="the whole tab")
    out = s.add_argument_group("output")
    out.add_argument("--json", action="store_true", help="results as one JSON object")
    out.add_argument("--only", choices=("tabs",), help="only the header line of each matching tab")
    out.add_argument("--limit", type=int, metavar="N", help="show at most N matching tabs")
    add_pair(out, next(p for p in SEARCH_PAIRS if p.name == "go"))
    add_pair(out, HISTORY)
    _add_load_options(s)

    g = verb("go")
    g.add_argument("number", type=int, metavar="N", help="a result number from the last search")
    sh = verb("show")
    sh.add_argument("number", type=int, metavar="N", help="a result number from the last search")
    verb("list")
    verb("status")
    uf = verb("unflash")
    uf.add_argument("numbers", nargs="*", type=int, metavar="N",
                    help="window numbers to clear (default: the windows the last loading pass touched)")
    uf.add_argument("--all", action="store_true", help="every Notepad window (slow: half a second each)")
    uf.add_argument("--hold", type=float, default=loader.HOLD, metavar="S",
                    help=f"seconds each window stays in front (default {loader.HOLD:g})")
    uf.add_argument("--countdown", type=int, metavar="S", help="seconds of warning first (default 3)")
    mn = verb("minimize")
    mn.add_argument("--except", dest="keep", nargs="+", type=int, default=[], metavar="N",
                    help="window numbers (as `list` and search results show them) to leave as they are")
    mn.add_argument("--except-results", action="store_true",
                    help="leave the windows the last search found as they are")
    mn.add_argument("-n", "--dry-run", action="store_true", help="say what would be minimised, change nothing")
    ld = verb("load")
    ld.add_argument("--countdown", type=int, metavar="S", help="seconds of warning first (default 3)")
    verb("forget")
    verb("history")
    c = verb("config")
    c.add_argument("key", nargs="?", help=f"one of: {', '.join(config.KEYS)}")
    c.add_argument("value", nargs="?", help="the value to set")
    return parser


def _add_load_options(p: argparse.ArgumentParser) -> None:
    group = p.add_argument_group("tabs Notepad has not loaded")
    add_scale(group, LOAD)
    group.add_argument("--countdown", type=int, metavar="S", help="seconds of warning before loading (default 3)")


# flags every verb accepts, so they may come before the verb's name
_LEADING = ("-y", "--yes", "--color", "--no-color")


def _normalise(argv: list[str]) -> list[str]:
    """Insert `search` when the first word is not a command; a command may follow the global flags."""
    lead = 0
    while lead < len(argv) and argv[lead] in _LEADING:
        lead += 1
    rest = argv[lead:]
    if rest and rest[0] in BY_NAME:
        return [rest[0]] + argv[:lead] + rest[1:]
    if argv and argv[0] not in ("-h", "--help", "--version"):
        return ["search"] + argv
    return argv


# ---------------------------------------------------------------- helpers

def _painter(enabled: bool) -> Callable[[str, str], str]:
    if not enabled:
        return lambda text, style: text
    from ._vendor import colors as c

    styles = {"number": c.BOLD + c.CYAN, "title": c.BOLD, "meta": c.DIM, "match": c.BOLD + c.GREEN, "dim": c.DIM}
    return lambda text, style: c.colorize(text, styles[style]) if text else text


def _use_color(choice: Optional[bool], stream: TextIO) -> bool:
    if choice is not None:
        return choice
    from ._vendor.colors import should_use_color

    return should_use_color(stream)


def _label(text: str, width: int = 50) -> str:
    line = next((ln.strip() for ln in text.split("\n") if ln.strip()), "")
    return line if len(line) <= width else line[: width - 3] + "..."


def _spec(args) -> ContextSpec:
    if args.full:
        return ContextSpec(mode="full")
    if args.words is not None:
        return ContextSpec(mode="words", words=args.words)
    if args.around is not None or args.after is not None or args.before is not None:
        around = args.around or 0
        return ContextSpec(mode="line", before=args.before if args.before is not None else around,
                           after=args.after if args.after is not None else around)
    return ContextSpec(mode="paragraph", paragraphs=args.paragraphs or 0)


class Session:
    """What one command run has to hand: the desk, the streams, the settings."""

    def __init__(self, desk: Optional[Desk], out: TextIO, err: TextIO, interactive: bool,
                 sleep: Callable[[float], None]):
        self._desk = desk
        self.out, self.err, self.interactive, self.sleep = out, err, interactive, sleep
        self.settings = config.load()

    @property
    def desk(self) -> Desk:
        if self._desk is None:
            self._desk = RealDesk()
        return self._desk

    def setting(self, cli_value, name):
        return resolve(cli_value, self.settings.get(name), config.KEYS[name].default)


# ---------------------------------------------------------------- loading

def _maybe_load(s: Session, args, wins) -> Optional[loader.LoadPlan]:
    """Apply the load setting. Returns the count taken, or None when none was."""
    mode = s.setting(args.load, "load")
    if mode == "never":
        return None
    s.err.write(f"Counting tabs in {len(wins)} windows (Notepad loads tabs lazily; this takes a few seconds)...\n")
    s.err.flush()
    p = loader.plan(s.desk, wins)
    if not p.todo:
        return p
    if mode == "ask" and not args.yes:
        if not s.interactive:
            s.err.write(f"{p.missing} tabs in {len(p.todo)} windows are not loaded by Notepad and will NOT be "
                        "searched. Add --load (or --yes) to load them first, --no-load to skip this count, "
                        "or set `notepad-search config load always`.\n")
            return p
        s.err.write(f"{p.missing} tabs in {len(p.todo)} windows are not loaded by Notepad. Loading them brings "
                    "each window to the front for a moment.\nLoad them now? [y/N] ")
        s.err.flush()
        if input().strip().lower() not in ("y", "yes"):
            s.err.write("Not loading; those tabs will not be searched.\n")
            return p
    countdown = s.setting(args.countdown, "countdown")
    _load(s, p, countdown)
    return loader.plan(s.desk, wins) if p.todo else p


def _load(s: Session, p: loader.LoadPlan, countdown: int) -> None:
    loader.run(s.desk, p, countdown, s.err, s.sleep)
    state.save_touched([w.hwnd for w, _ in p.todo])
    s.err.write("If any Notepad taskbar buttons are left red, `notepad-search unflash` clears them.\n")


# ---------------------------------------------------------------- verbs

def cmd_search(s: Session, args) -> int:
    try:
        query = Query(tuple(args.terms), regex=bool(args.regex), match_any=args.match_any, word=bool(args.word),
                      case_sensitive=bool(args.case_sensitive), per=args.per)
        spec = _spec(args)
    except (QueryError, ValueError) as exc:
        raise Fail(str(exc)) from None
    started = time.perf_counter()
    wins = s.desk.windows()
    counted = _maybe_load(s, args, wins)

    hits: list[Hit] = []
    searched = 0
    for wnum, w in enumerate(wins, 1):
        tabs = s.desk.loaded_tabs(w)
        searched += len(tabs)
        for tnum, tab in enumerate(tabs, 1):
            spans = find(query, tab.text)
            if spans:
                hits.append(Hit(len(hits) + 1, wnum, w.title, tnum, len(tabs), "live", tab.text,
                                tuple(spans), tuple(context_windows(tab.text, spans, spec)), _label(tab.text)))
    coverage = Coverage(len(wins), searched, counted.total if counted else None)
    state.save([
        {"number": h.number, "hwnd": wins[h.window - 1].hwnd,
         "control": s.desk.loaded_tabs(wins[h.window - 1])[h.tab - 1].control, "length": len(h.text)}
        for h in hits
    ])
    if args.history is not False:  # history = 0 (the default) keeps nothing either way
        state.record_history(list(args.terms), s.setting(None, "history"))
    shown = hits[: args.limit] if args.limit else hits

    if args.json:
        s.out.write(json.dumps({"results": [hit_to_data(h) for h in shown],
                                "coverage": coverage_to_data(len(hits), coverage)}, ensure_ascii=False) + "\n")
    else:
        paint = _painter(_use_color(s.setting(args.color, "color"), s.out))
        for h in shown:
            s.out.write((render_header_only(h, paint) if args.only == "tabs" else render_hit(h, paint)) + "\n\n")
        if len(shown) < len(hits):
            s.out.write(f"({len(hits) - len(shown)} more not shown; raise --limit)\n")
        s.out.write(render_summary(len(hits), coverage) + f" ({time.perf_counter() - started:.2f} s)\n")
        if hits and not s.setting(args.go, "go"):
            s.out.write(f"Jump with `notepad-search go N`{' or add --go' if len(hits) == 1 else ''}.\n")

    if s.setting(args.go, "go"):
        if len(hits) == 1:
            _jump(s, hits[0].window, wins[hits[0].window - 1].hwnd, hits[0].title)
        elif len(hits) > 1:
            s.out.write(f"{len(hits)} tabs matched; --go jumps only when exactly one tab matches. "
                        "Use `notepad-search go N`.\n")
    return EXIT_MATCH if hits else EXIT_NO_MATCH


def _jump(s: Session, wnum: int, hwnd: int, title: str) -> bool:
    if s.desk.focus(hwnd):
        s.out.write(f'Brought window {wnum} "{title}" to the front.\n')
        return True
    s.out.write(f'Windows did not let notepad-search bring window {wnum} "{title}" to the front; '
                "it may be flashing in the taskbar.\n")
    return False


def _entry(s: Session, number: int):
    """Result `number`, checked against the windows open now: (entry, window number, window, current tab text).

    Window handles are reused once a window closes, so the stored handle must
    still be a Notepad window and the stored text control must still be one of
    its loaded tabs; otherwise `go` could raise some other program's window.
    """
    entry, why = state.result(number)
    if entry is None:
        raise Fail(why)
    wins = s.desk.windows()
    found = next(((i, w) for i, w in enumerate(wins, 1) if w.hwnd == entry["hwnd"]), None)
    if found is None:
        raise Fail(f"result {number}'s window has been closed since the search; search again")
    wnum, win = found
    tab = next((t for t in s.desk.loaded_tabs(win) if t.control == entry["control"]), None)
    return entry, wnum, win, (tab.text if tab else None)


def cmd_go(s: Session, args) -> int:
    entry, wnum, win, text = _entry(s, args.number)
    if text is None or len(text) != entry["length"]:
        s.err.write("Note: that tab has changed (or was closed) since the search.\n")
    return EXIT_MATCH if _jump(s, wnum, win.hwnd, win.title) else EXIT_NO_MATCH


def cmd_show(s: Session, args) -> int:
    entry, _, _, text = _entry(s, args.number)
    if text is None:
        raise Fail(f"result {args.number}'s tab has been closed since the search; search again")
    if len(text) != entry["length"]:
        s.err.write("Note: that tab has changed since the search.\n")
    s.out.write(text + ("" if text.endswith("\n") else "\n"))
    return EXIT_MATCH


def cmd_forget(s: Session, args) -> int:
    present = state.existing()
    if not present:
        s.out.write("Nothing to forget: notepad-search has no saved searches or windows.\n")
        return EXIT_MATCH
    listing = "\n".join(f"  {f}" for f in present)
    if not args.yes:
        if not s.interactive:
            raise Fail(f"would delete:\n{listing}\nadd --yes to delete without being asked")
        s.err.write(f"This deletes what notepad-search saved between runs:\n{listing}\nDelete them? [Y/n] ")
        s.err.flush()
        try:
            answer = input().strip().lower()
        except EOFError:
            answer = "n"
        if answer not in ("", "y", "yes"):
            s.out.write("Nothing deleted.\n")
            return EXIT_NO_MATCH
    gone = state.forget()
    s.out.write(f"Deleted {len(gone)} file{'s' if len(gone) != 1 else ''}. `go N` and `show N` need a new search, "
                "and `unflash` needs window numbers until the next loading pass. Your settings were kept.\n")
    return EXIT_MATCH


def cmd_history(s: Session, args) -> int:
    keep = s.setting(None, "history")
    searches = state.load_history()
    if keep <= 0 and not searches:
        s.out.write("Search history is off (the default): no search words are kept. "
                    "`notepad-search config history 20` keeps the last 20.\n")
        return EXIT_MATCH
    for i, terms in enumerate(searches, 1):
        s.out.write(f"{i:>3}  " + " ".join(f'"{t}"' if " " in t else t for t in terms) + "\n")
    s.out.write(f"{len(searches)} kept (history = {keep}). `notepad-search forget` deletes them.\n")
    return EXIT_MATCH


def cmd_list(s: Session, args) -> int:
    wins = s.desk.windows()
    total = 0
    for wnum, w in enumerate(wins, 1):
        tabs = s.desk.loaded_tabs(w)
        total += len(tabs)
        s.out.write(f'window {wnum} "{w.title}"  {len(tabs)} loaded tab{"s" if len(tabs) != 1 else ""}\n')
        for tab in tabs:
            s.out.write(f'      {len(tab.text):>8,} chars  {_label(tab.text, 60) or "(empty)"}\n')
    s.out.write(f"{len(wins)} windows, {total} loaded tabs. `notepad-search status` also counts tabs not loaded.\n")
    return EXIT_MATCH


def cmd_status(s: Session, args) -> int:
    wins = s.desk.windows()
    s.err.write(f"Counting tabs in {len(wins)} windows (a few seconds)...\n")
    p = loader.plan(s.desk, wins)
    s.out.write(f"{p.windows} Notepad windows, {p.total} tabs: {p.loaded} loaded (searchable now), "
                f"{p.missing} not loaded.\n")
    if p.todo:
        number = {w.hwnd: i for i, w in enumerate(wins, 1)}
        for w, n in p.todo:
            s.out.write(f'  window {number[w.hwnd]} "{w.title}": {n} not loaded\n')
        s.out.write("`notepad-search load` loads them (each window comes to the front for a moment).\n")
    return EXIT_MATCH


def cmd_load(s: Session, args) -> int:
    wins = s.desk.windows()
    s.err.write(f"Counting tabs in {len(wins)} windows (a few seconds)...\n")
    p = loader.plan(s.desk, wins)
    if not p.todo:
        s.out.write(f"All {p.total} tabs in {p.windows} windows are loaded; nothing to do.\n")
        return EXIT_MATCH
    _load(s, p, s.setting(args.countdown, "countdown"))
    after = loader.plan(s.desk, wins)
    s.out.write(f"{after.loaded} of {after.total} tabs are now loaded.\n")
    return EXIT_MATCH if not after.todo else EXIT_NO_MATCH


def cmd_unflash(s: Session, args) -> int:
    wins = s.desk.windows()
    numbered = list(enumerate(wins, 1))
    if args.all:
        chosen = numbered
    elif args.numbers:
        for n in args.numbers:
            if not 1 <= n <= len(wins):
                raise Fail(f"there is no window {n}; `notepad-search list` shows windows 1 to {len(wins)}")
        chosen = [(n, wins[n - 1]) for n in dict.fromkeys(args.numbers)]
    else:
        touched = set(state.load_touched())
        chosen = [(n, w) for n, w in numbered if w.hwnd in touched]
        if not chosen:
            raise Fail("no loading pass to follow up; name the red windows (`notepad-search unflash 21 23`) "
                       "or use --all")
    failed = loader.clear_attention(s.desk, [(n, w) for n, w in chosen], s.setting(args.countdown, "countdown"),
                                    s.err, args.hold, s.sleep)
    s.out.write(f"Cleared {len(chosen) - len(failed)} of {len(chosen)} windows. "
                "If a button is still red, run it again for that window with a longer --hold.\n")
    return EXIT_MATCH if not failed else EXIT_NO_MATCH


def cmd_minimize(s: Session, args) -> int:
    wins = s.desk.windows()
    keep = set()
    for n in args.keep:
        if not 1 <= n <= len(wins):
            raise Fail(f"there is no window {n}; `notepad-search list` shows windows 1 to {len(wins)}")
        keep.add(wins[n - 1].hwnd)
    if args.except_results:
        data = state.load()
        if data is None:
            raise Fail("no earlier search to take results from; run a search first")
        keep |= {r["hwnd"] for r in data["results"]}
    targets = [(i, w) for i, w in enumerate(wins, 1) if w.hwnd not in keep and not s.desk.is_minimized(w.hwnd)]
    already = sum(1 for w in wins if w.hwnd not in keep and s.desk.is_minimized(w.hwnd))
    if args.dry_run:
        s.out.write(f"Would minimise {len(targets)} windows ({already} already minimised, {len(keep)} kept): "
                    + (", ".join(str(i) for i, _ in targets) or "none") + "\n")
        return EXIT_MATCH
    done = sum(1 for _, w in targets if s.desk.minimize(w.hwnd))
    kept = f"; kept {len(keep)} window{'s' if len(keep) != 1 else ''} as they were" if keep else ""
    s.out.write(f"Minimised {done} Notepad window{'s' if done != 1 else ''} ({already} already minimised){kept}.\n")
    return EXIT_MATCH if done == len(targets) else EXIT_NO_MATCH


def cmd_config(s: Session, args) -> int:
    if args.value is not None:
        try:
            where, value = config.set_value(args.key, args.value)
        except config.ConfigError as exc:
            raise Fail(str(exc)) from None
        s.out.write(f"{args.key} = {value}  (saved to {where})\n")
        return EXIT_MATCH
    values = config.effective(s.settings)
    keys = [args.key] if args.key else list(config.KEYS)
    for key in keys:
        if key not in config.KEYS:
            raise Fail(f"unknown setting {key!r} (known: {', '.join(config.KEYS)})")
        source = "set" if key in s.settings else "default"
        value = values[key]
        shown = "auto" if value is None else str(value).lower()
        s.out.write(f"{key:<10} = {shown:<8} ({source})  {config.KEYS[key].help}\n")
    if not args.key:
        s.out.write(f"File: {config.path()}\n")
    return EXIT_MATCH


COMMANDS = {"search": cmd_search, "go": cmd_go, "show": cmd_show, "list": cmd_list, "status": cmd_status,
            "load": cmd_load, "unflash": cmd_unflash, "minimize": cmd_minimize, "forget": cmd_forget,
            "history": cmd_history, "config": cmd_config}


def main(argv=None, *, desk: Optional[Desk] = None, out: Optional[TextIO] = None, err: Optional[TextIO] = None,
         interactive: Optional[bool] = None, sleep: Callable[[float], None] = time.sleep) -> int:
    if out is None:
        for stream in (sys.stdout, sys.stderr):
            if hasattr(stream, "reconfigure"):
                stream.reconfigure(encoding="utf-8", errors="replace")
    out = out or sys.stdout
    err = err or sys.stderr
    argv = list(sys.argv[1:] if argv is None else argv)
    parser = build_parser()
    if not argv:
        parser.print_help(out)
        return EXIT_ERROR
    args = parser.parse_args(_normalise(argv))
    if interactive is None:
        interactive = sys.stdin.isatty() and err.isatty()
    try:
        session = Session(desk, out, err, interactive, sleep)
        return COMMANDS[args.command](session, args)
    except (Fail, config.ConfigError) as exc:
        err.write(f"{__app_name__}: {exc}\n")
        return EXIT_ERROR
    except KeyboardInterrupt:
        err.write("\nInterrupted.\n")
        return 130
