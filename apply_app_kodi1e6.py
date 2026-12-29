#!/usr/bin/env python3
"""
App: fixed content position in the Kodi section (1e.6).
The 400 mpx spacer item from 1e.5 scrolls away inside the LazyColumn,
so the banner grid slides up under the lettering/preview area. Fix:
drop the spacer item and use a fixed top padding on the LazyColumn
(412 mpx in the section, i.e. below the 120+270 preview zone) plus
the existing 64 mpx start padding aligned with the preview video.
The addon directory list (KodiDirectoryList) gets the same shifted
position in the section (new `shifted` param), so directory content
also stays below/right of the preview zone with and without a
stream. Run inside the Stubebox repo (feature/kodi):
  cd ~/stubebox-upload/Stubebox
  python3 apply_app_kodi1e6.py [--check]
Idempotent. Verify SHA-256 before running.
"""
import base64, json, sys
from pathlib import Path

KS = "app/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt"

OPS = [
 {
  "op": "replace",
  "file": KS,
  "old": "            Modifier.padding(start = if (bannersOnly) 64.mpx else 0.mpx, top = 22.mpx).weight(1f).fillMaxWidth(),",
  "new": "            Modifier.padding(start = if (bannersOnly) 64.mpx else 0.mpx, top = if (bannersOnly) 412.mpx else 22.mpx).weight(1f).fillMaxWidth(),",
  "expect": 1
 },
 {
  "op": "replace",
  "file": KS,
  "old": "            if (bannersOnly) {\n                item { Spacer(Modifier.height(400.mpx)) }\n            }\n",
  "new": "",
  "expect": 1
 },
 {
  "op": "replace",
  "file": KS,
  "old": "    onOpen: (KodiDirItem) -> Unit,\n) {\n    Column(Modifier.padding(top = 22.mpx).fillMaxSize()) {",
  "new": "    onOpen: (KodiDirItem) -> Unit,\n    shifted: Boolean = false,\n) {\n    Column(Modifier.padding(start = if (shifted) 64.mpx else 0.mpx, top = if (shifted) 412.mpx else 22.mpx).fillMaxSize()) {",
  "expect": 1
 },
 {
  "op": "replace",
  "file": KS,
  "old": "                onOpen = { item -> openItem(frame, item) },\n            )",
  "new": "                onOpen = { item -> openItem(frame, item) },\n                shifted = bannersOnly,\n            )",
  "expect": 1
 }
]


def main():
    check = "--check" in sys.argv
    root = Path(".")
    pending = {}
    pending_bytes = {}
    for op in OPS:
        p = root / op["file"]
        if op["op"] == "writeBytes":
            data = base64.b64decode(op["contentBase64"])
            if p.is_file():
                if p.read_bytes() == data:
                    continue
                if not op.get("overwrite"):
                    print(f"EXISTS DIFFERENT {p}")
                    return 1
            pending_bytes[str(p)] = data
            continue
        s = pending.get(str(p))
        if s is None:
            if not p.is_file():
                print(f"MISSING {p}")
                return 1
            s = p.read_text(encoding="utf-8")
        if op["op"] == "append":
            if op["content"] in s:
                continue
            pending[str(p)] = s + ("" if s.endswith("\n") else "\n") + op["content"]
            continue
        if op["new"] and op["new"] in s:
            continue
        if not op["new"] and op["old"] not in s:
            continue
        n = s.count(op["old"])
        expected = op.get("expect", 1)
        if n != expected:
            print(f"ANCHOR MISMATCH ({n}x) in {p}:\n{op['old'][:120]}")
            return 1
        pending[str(p)] = s.replace(op["old"], op["new"])
    for path, s in pending.items():
        print(("CHECK OK " if check else "PATCHED ") + path)
        if not check:
            out = Path(path)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(s, encoding="utf-8")
    for path, data in pending_bytes.items():
        print(("CHECK OK " if check else "PATCHED ") + path)
        if not check:
            out = Path(path)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(data)
    if not pending and not pending_bytes:
        print("already applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
