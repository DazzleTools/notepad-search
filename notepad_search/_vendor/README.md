# Vendored code

Each piece names where it came from, the commit, and the sha256 of the file it was copied from, so it can be compared with its source later.

| Piece | Source | Commit | sha256 of the source file | Changes here |
|---|---|---|---|---|
| `colors.py` | dazzlecmd-lib, `dazzlecmd_lib/colors.py` | `b7b5004` | `829e230e8a319349026b2dfd22d6dc54e424f28260c4546c28f473a77a818b6a` | none: copied byte for byte (2026-12-01). Its docstrings still name dazzlecmd-lib and `DZ_COLOR`; `NO_COLOR`, `FORCE_COLOR` and `DZ_COLOR` all work here. |
| `notepadlib/` | notepad-cleanup, `notepad_cleanup/discovery.py` and the tab-selection loop of `notepad_cleanup/extractor.py` | `4c25c76` (v0.2.6) | `discovery.py` `dc66f4a9a40e200cc987dc9c77a308ade2d8971800fff8de7df29b60c2c71514`; `extractor.py` `8f4281155b4a7dd2f814b46c5e4dc9d5c5c2cee8c1c0b34387ff716c857414ac` | rewritten, not copied; see `notepadlib/_VENDORED.md` |
