#!/usr/bin/env python3
"""Kodi-Light Phase 1b.5.1: i18n empty-literal count + orEmpty type fix.

CI run 50488202477 failed in the Lint step with "BUILD FAILED in 4s".
Root cause: verifyI18nLiterals (now on preBuild) found KodiStore.kt
one "" literal short: 1b.5's moduleLibraryDir() added
`var library = ""`, but the safe-literals "empty" count for
KodiStore.kt stayed at 18 (actual: 19). The GradleException stack
trace in the tail of the log matches this fast preBuild failure.
Fix 1: empty count 18 -> 19 for KodiStore.kt.

Also in this patch (same file, defensive): repoIndex() returned
`index.orEmpty()` where the declared return type is List<...>.
List?.orEmpty() resolves to the Collection overload in Kotlin, so
this would have been the next compile error once the i18n gate
passed. Replaced with `index ?: emptyList()`.

Run in the App repo (~/stubebox-upload/Stubebox) on branch feature/kodi:
  python3 apply_kodi_phase1b51.py [--check]
Idempotent; aborts without changes if an anchor does not match exactly once.
"""
import base64, json, sys
from pathlib import Path

OPS = json.loads(r'''
[{"op":"replace","file":"tools/i18n/safe_literals.txt","old":"18\tempty\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\t\\0","new":"19\tempty\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\t\\0"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt","old":"            return index.orEmpty()","new":"            return index ?: emptyList()"}]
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
