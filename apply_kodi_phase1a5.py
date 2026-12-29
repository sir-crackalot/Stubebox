#!/usr/bin/env python3
"""Kodi-Light Phase 1a.5: first repository install failed before any ZIP install.

Root cause: KodiInstaller.install() downloads the addon zip to
File(rootDir(context), id + ".zip"), but rootDir (filesDir/kodi) does not
exist on a fresh install, so outputStream() threw FileNotFoundException.
Installing from a local ZIP first created the directory tree as a side
effect (unzip mkdirs), which is why repo installs only worked afterwards.
Fix: rootDir(context).mkdirs() before downloading in install(), and
target.mkdirs() at the start of unzip(). No new string literals.

Run in the App repo (~/stubebox-upload/Stubebox) on branch feature/kodi:
  python3 apply_kodi_phase1a5.py [--check]
Idempotent; aborts without changes if an anchor does not match exactly once.
"""
import base64, json, sys
from pathlib import Path

OPS = json.loads(r'''
[{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt","old":"        val tmp = File(KodiStore.rootDir(context), addon.id + \".zip\")\n","new":"        KodiStore.rootDir(context).mkdirs()\n        val tmp = File(KodiStore.rootDir(context), addon.id + \".zip\")\n"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt","old":"    private fun unzip(zipFile: File, target: File) {\n        val zip = ZipFile(zipFile)\n","new":"    private fun unzip(zipFile: File, target: File) {\n        target.mkdirs()\n        val zip = ZipFile(zipFile)\n"}]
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
