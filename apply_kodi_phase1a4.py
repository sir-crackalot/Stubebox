#!/usr/bin/env python3
"""Kodi-Light Phase 1a.4: Kodi logo actually visible at full size.

Root cause: the logo artwork occupies only the central 64x64 px of the
128x128 canvas (32 px transparent border), so at a 30 mpx box it rendered
only ~15 mpx while the neighbouring stage icons are 23 mpx. Fix: trim the
PNG to its content (64x64 + 4 px padding = 72x72, same file, overwritten
via the writeBytes overwrite flag) and raise the imageRes box 30 -> 32 mpx.
Visible logo is then ~28 mpx.

Run in the App repo (~/stubebox-upload/Stubebox) on branch feature/kodi:
  python3 apply_kodi_phase1a4.py [--check]
Idempotent; aborts without changes if an anchor does not match exactly once.
"""
import base64, json, sys
from pathlib import Path

OPS = json.loads(r'''
[{"op":"replace","file":"app/src/main/java/de/stubebox/tv/ui/stage/StageComponents.kt","old":"Image(painterResource(imageRes), null, Modifier.size(30.mpx)","new":"Image(painterResource(imageRes), null, Modifier.size(32.mpx)"},{"op":"writeBytes","file":"app/src/main/res/drawable-nodpi/kodi_logo.png","contentBase64":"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","overwrite":true}]
''')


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
        if n != 1:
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
