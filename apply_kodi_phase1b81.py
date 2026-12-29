#!/usr/bin/env python3
"""Kodi-Light Phase 1b.8.1: safe-literals entries in trimmed form.

CI's i18n verifier trims Kotlin string literals before comparing
them with safe_literals.txt (code "missing: " is inventoried as
"missing:", " - " as "-", " \u00b7 " as "\u00b7"). The 1b.8 entries
kept their surrounding spaces, so they showed up both as
UNCLASSIFIED (code) and STALE CLASSIFICATION (safe file). This patch
only rewrites those six safe-literals lines to the trimmed text.
No code change.

Run in the App repo (~/stubebox-upload/Stubebox) on branch feature/kodi:
  python3 apply_kodi_phase1b81.py [--check]
Idempotent; aborts without changes if an anchor does not match exactly once.
"""
import base64, json, sys
from pathlib import Path

OPS = json.loads(r'''
[{"op":"replace","file":"tools/i18n/safe_literals.txt","old":"1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\tmissing: \n","new":"1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\tmissing:\n"},{"op":"replace","file":"tools/i18n/safe_literals.txt","old":"1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\tinstall failed: \n","new":"1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\tinstall failed:\n"},{"op":"replace","file":"tools/i18n/safe_literals.txt","old":"1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\trepository index failed: \n","new":"1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\trepository index failed:\n"},{"op":"replace","file":"tools/i18n/safe_literals.txt","old":"1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\tno declared dependencies: \n","new":"1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\tno declared dependencies:\n"},{"op":"replace","file":"tools/i18n/safe_literals.txt","old":"2\ttechnical\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\t - \n","new":"2\ttechnical\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\t-\n"},{"op":"replace","file":"tools/i18n/safe_literals.txt","old":"1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt\t · \n","new":"1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt\t·\n"}]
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
