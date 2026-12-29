#!/usr/bin/env python3
"""Kodi-Light Phase 1b.15-Fix: make the 1b.15 error-line code compile.

CI run 50634726960 failed (not a cancel): compileStandardDebugKotlin
error in KodiRunner.kt - 'takeLast' is unresolved on Sequence<String>
(lineSequence().filter{} stays a Sequence; takeLast only exists on
List/Array/CharSequence). Insert .toList() before .takeLast(3).
No new string literal (same separator, safe_literals count unchanged).
verifyI18nLiterals already passed in CI, so no i18n change needed.

Run in the App repo (~/stubebox-upload/Stubebox) on branch feature/kodi:
  python3 apply_kodi_phase1b15_fix.py [--check]
Idempotent. Verify the SHA-256 from the download step before running.
"""
import base64, json, sys
from pathlib import Path

OPS = json.loads(base64.b64decode("W3sib3AiOiJyZXBsYWNlIiwiZmlsZSI6ImFwcC9zcmMvbWFpbi9qYXZhL2RlL3N0dWJlYm94L3R2L2ZlYXR1cmVzL2tvZGkvS29kaVJ1bm5lci5rdCIsIm9sZCI6IiAgICBwcml2YXRlIGZ1biBsYXN0Tm9uQmxhbmtMaW5lKHRleHQ6IFN0cmluZyk6IFN0cmluZz8gPVxuICAgICAgICB0ZXh0LmxpbmVTZXF1ZW5jZSgpLmZpbHRlciB7IGl0LmlzTm90QmxhbmsoKSB9LnRha2VMYXN0KDMpLmpvaW5Ub1N0cmluZyhcIiDCtyBcIikgeyBpdC50cmltKCkgfS5pZkJsYW5rIHsgbnVsbCB9IiwibmV3IjoiICAgIHByaXZhdGUgZnVuIGxhc3ROb25CbGFua0xpbmUodGV4dDogU3RyaW5nKTogU3RyaW5nPyA9XG4gICAgICAgIHRleHQubGluZVNlcXVlbmNlKCkuZmlsdGVyIHsgaXQuaXNOb3RCbGFuaygpIH0udG9MaXN0KCkudGFrZUxhc3QoMykuam9pblRvU3RyaW5nKFwiIMK3IFwiKSB7IGl0LnRyaW0oKSB9LmlmQmxhbmsgeyBudWxsIH0ifV0="))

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
