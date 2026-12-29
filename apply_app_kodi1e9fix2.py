#!/usr/bin/env python3
"""
App 1e.9.2: fix startup VerifyError in StubeboxShell (follow-up to 1e.9.1).
AGP 9 rejects getDefaultProguardFile("proguard-android.txt"), so keep the
default optimize ruleset file but disable R8 code optimization via
-dontoptimize in proguard-rules.pro. Shrinking/obfuscation stay enabled.
Run inside the Stubebox repo (feature/kodi):
  cd ~/stubebox-upload/Stubebox
  python3 apply_app_kodi1e9fix2.py [--check]
Idempotent. Verify SHA-256 before running.
"""
import base64, json, sys
from pathlib import Path

OPS = [
 {
  "op": "replace",
  "file": "app/build.gradle.kts",
  "old": "                getDefaultProguardFile(\"proguard-android.txt\"),",
  "new": "                getDefaultProguardFile(\"proguard-android-optimize.txt\"),",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/build.gradle.kts",
  "old": "            // Stable AGP release optimization API. Keep code and resource shrinking enabled,\n            // but do NOT use the optimize ruleset: R8 optimization miscompiles the huge\n            // StubeboxShell composable (VerifyError at startup, fixed in 1e.9.1). The plain\n            // default rules are extended by Stubebox's project-specific keep rules.",
  "new": "            // Stable AGP release optimization API. Keep code and resource shrinking enabled.\n            // Code optimization is disabled in proguard-rules.pro (-dontoptimize): the R8\n            // optimizer miscompiles the huge StubeboxShell composable (ART VerifyError at\n            // startup). AGP 9 no longer offers the plain proguard-android.txt ruleset.",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/proguard-rules.pro",
  "old": "-keep class com.chaquo.python.** { *; }",
  "new": "-keep class com.chaquo.python.** { *; }\n\n# --- R8 optimization OFF (VerifyError fix, 1e.9.1): the optimizer miscompiles the\n#     huge StubeboxShell composable (ART VerifyError at startup). Shrinking and\n#     obfuscation stay enabled; only code optimization is disabled. AGP 9 dropped\n#     the plain proguard-android.txt ruleset, so this goes in the project rules. ---\n-dontoptimize",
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
