"""Read-only probe: does Notepad's TabState folder hold the text of tabs?

Prediction (written before running): every primary TabState .bin starts with
b"NP"; each is either a saved-file tab (flag 1, carries a UTF-16 path) or an
unsaved buffer (flag 0, carries the text as UTF-16LE). Known-answer control:
for the tabs we CAN read live (loaded RichEdit children), >= 90% are locatable
in TabState, either by their text appearing in a .bin (unsaved) or by a .bin
path whose file on disk holds the same text (saved, unmodified).
If the control fails, TabState is not a usable source and the claim is dropped.

Prints counts only; no tab content, no paths.
"""
import os
import sys
from pathlib import Path

# Needs notepad-cleanup installed (pip install notepad-cleanup); this probe
# predates notepad-search's own Notepad-reading code.
from notepad_cleanup.discovery import (  # noqa: E402
    find_notepad_windows, get_richedit_children, read_richedit_text,
)


def uleb(buf, i):
    val = shift = 0
    while True:
        b = buf[i]
        i += 1
        val |= (b & 0x7F) << shift
        if not b & 0x80:
            return val, i
        shift += 7


pkg = next((Path(os.environ["LOCALAPPDATA"]) / "Packages").glob("Microsoft.WindowsNotepad_*"))
ts = pkg / "LocalState" / "TabState"
prim = [f for f in ts.glob("*.bin") if not f.stem.endswith((".0", ".1"))]
blobs = {f: f.read_bytes() for f in prim}

magic_ok = sum(1 for b in blobs.values() if b[:2] == b"NP")
saved, unsaved, odd = {}, [], 0
for f, b in blobs.items():
    try:
        _seq, i = uleb(b, 2)
        flag = b[i]
        if flag == 1:
            n, j = uleb(b, i + 1)
            path = b[j:j + 2 * n].decode("utf-16-le")
            saved[f] = path
        elif flag == 0:
            unsaved.append(f)
        else:
            odd += 1
    except Exception:  # noqa: BLE001
        odd += 1
print(f"primary bins: {len(prim)}; magic NP: {magic_ok}; saved-file: {len(saved)}; "
      f"unsaved-buffer: {len(unsaved)}; unparsed: {odd}")
exists = sum(1 for p in saved.values() if os.path.isfile(p))
print(f"saved-file bins whose path exists on disk: {exists}/{len(saved)}")

# Known-answer control against live loaded tabs.
texts = []
for w in find_notepad_windows():
    for k in get_richedit_children(w["hwnd"]):
        t = read_richedit_text(k)
        texts.append(t)
nonempty = [t for t in texts if t.strip()]
print(f"live loaded tabs: {len(texts)}; non-empty: {len(nonempty)}")


def norm(s):
    return s.replace("\r\n", "\n").replace("\r", "\n")


disk_cache = {}
for f, p in saved.items():
    try:
        raw = Path(p).read_bytes()
        for enc in ("utf-8-sig", "utf-16", "cp1252"):
            try:
                disk_cache[f] = norm(raw.decode(enc))
                break
            except Exception:  # noqa: BLE001
                continue
    except OSError:
        pass

in_bin = on_disk = neither = 0
matched_bins = set()
for t in nonempty:
    # needle: first line-free run of up to 40 chars (bins store \r, live text is \n)
    seg = max(t.split("\n"), key=len)[:40]
    needle = seg.encode("utf-16-le")
    hit = next((f for f, b in blobs.items() if needle in b), None)
    if hit:
        in_bin += 1
        matched_bins.add(hit)
        continue
    hit = next((f for f, d in disk_cache.items() if seg in d), None)
    if hit:
        on_disk += 1
        matched_bins.add(hit)
    else:
        neither += 1
print(f"control -- live tabs found: in a .bin {in_bin}; via saved path on disk {on_disk}; "
      f"neither {neither}  ({(in_bin + on_disk) / max(len(nonempty), 1):.0%} locatable)")
print(f"bins NOT matched to any live loaded tab (candidates for unloaded tabs): "
      f"{len(prim) - len(matched_bins)}  (measured unloaded tabs earlier: 76)")
