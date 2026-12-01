# Platform support

What notepad-search is tested on, what it is expected to run on, and what it would take to reach further.

notepad-search reads the text of open Notepad windows through Windows' own window messages and UI Automation, so it is Windows-only by nature: the thing it searches exists only there.

| Platform | Status | Notes |
|---|---|---|
| Windows 11, the new Notepad (with tabs) | tested | the development platform; measured on one desktop with 95 windows and 179 tabs |
| Windows 11, Notepad with tabs turned off | expected | each window is one tab; nothing different is known to break |
| Windows 10, Windows 11 with the classic `notepad.exe` | unsupported | see "The classic Notepad" below |
| Windows 7 and 8 | unsupported | notepad-search needs Python 3.11 or newer, which does not run on them; and their Notepad is the classic one |
| macOS, Linux | unsupported | no Notepad. The parts that do not touch Notepad (matching, context, output) run anywhere, which is how their tests run |

Status words: **tested** means it was run there by hand and the suite runs there on every push; **expected** means nothing platform-specific is known to break but nobody has tried it; **unsupported** means a known gap, explained below.

## How it reads Notepad

The new Notepad (Windows 11, from the Microsoft Store) keeps each loaded tab's text in a control of class `RichEditD2DPT`. notepad-search finds every visible window belonging to a `notepad` process, asks each of those controls for its text (`WM_GETTEXT`), and never needs the window to be in front. Two things follow from how the new Notepad works:

- **Tabs Notepad has not shown yet have no text control.** Until a tab has been displayed once, its text is not in memory where another program can read it. `notepad-search load` displays each such tab for a moment, which brings its window to the front; that is why it always gives a notice first. Once shown, a tab stays loaded until Notepad restarts.
- **Counting tabs uses UI Automation** (the accessibility interface), which is slower: several seconds for about a hundred windows.

## The classic Notepad

Windows 10's Notepad, and the classic `notepad.exe` some people restore on Windows 11, has no tabs and keeps its text in a standard `Edit` control. notepad-search looks for the new Notepad's control class, so it finds the classic windows but reads no text from them, and its coverage line will say no tabs were searched. Supporting it would mean reading `Edit` controls as well, which is the easier case (every window is one tab, always loaded). It has not been built because the one known user runs the new Notepad; say so in an issue if you need it.

## Other editors

The code that touches Notepad is kept in one place on purpose: everything else (matching, context, output, the commands) talks to a small "desk" interface that lists windows, reads their tabs and brings one to the front. Another editor would be another desk behind the same interface. None is built; what each would take, as far as is known:

- **Notepad++** keeps text in Scintilla controls, which answer their own messages (`SCI_GETTEXT`) from another process; only the visible tab of each window has its text in a control, so it has the same lazy-tab question as Notepad. Its `session.xml` lists the open files.
- **Sublime Text** exposes no text through window messages; its session file (`Session.sublime_session`) holds the unsaved buffers. The sibling tool [notepad-cleanup](https://github.com/DazzleTools/notepad-cleanup) has worked on reading it.
- **VS Code** and other Electron editors draw their own text and expose little through UI Automation; their workspace storage would be the route, not their windows.

Whether these belong in notepad-search or in a shared library that both it and notepad-cleanup use is an open question; see the roadmap.

## Requirements

- Windows 11 with the new Notepad
- Python 3.11 or newer
- Installed with it: pywin32, pywinauto, psutil, dazzle-lib, dazzle-filekit
