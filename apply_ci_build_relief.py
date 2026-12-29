#!/usr/bin/env python3
"""CI build relief (20.12.2026): stop the repeated server-side cancels.

Three build-job attempts in a row were cancelled by the server during
the heaviest phase (19m38s at dexBuilder, 11m29s 24s after the javac
tasks started, 10m33s on a job rerun), with billing fine ($10.97 of
$33 included), no cancelled-by actor and no GitHub incident reported.
The cancels cluster right after both ABI flavors compile in parallel.

Relief measures, all reversible via git:
- Release builds assemble the two flavors sequentially instead of in
  one parallel assembleRelease invocation.
- Debug builds (only used when no keystore secret is configured, and
  only the standard flavor APK is published to dev-latest) build just
  assembleStandardDebug instead of both flavors.
- Gradle worker leases are capped at 2 for these invocations, and
  org.gradle.workers.max goes from 4 to 2 in gradle.properties.

Run in the App repo (~/stubebox-upload/Stubebox) on branch feature/kodi:
  python3 apply_ci_build_relief.py [--check]
Idempotent. Always verify the SHA-256 from the download step first.
"""
import base64, json, sys
from pathlib import Path

OPS = json.loads(base64.b64decode("W3sib3AiOiJyZXBsYWNlIiwiZmlsZSI6Ii5naXRodWIvd29ya2Zsb3dzL2FuZHJvaWQueW1sIiwib2xkIjoiICAgICAgICAgICAgLi9ncmFkbGV3IGFzc2VtYmxlUmVsZWFzZSAtLXN0YWNrdHJhY2UiLCJuZXciOiIgICAgICAgICAgICAuL2dyYWRsZXcgYXNzZW1ibGVTdGFuZGFyZFJlbGVhc2UgLS1tYXgtd29ya2Vycz0yIC0tc3RhY2t0cmFjZVxuICAgICAgICAgICAgLi9ncmFkbGV3IGFzc2VtYmxlWDg2XzY0UmVsZWFzZSAtLW1heC13b3JrZXJzPTIgLS1zdGFja3RyYWNlIn0seyJvcCI6InJlcGxhY2UiLCJmaWxlIjoiLmdpdGh1Yi93b3JrZmxvd3MvYW5kcm9pZC55bWwiLCJvbGQiOiIgICAgICAgICAgICAuL2dyYWRsZXcgYXNzZW1ibGVEZWJ1ZyIsIm5ldyI6IiAgICAgICAgICAgIC4vZ3JhZGxldyBhc3NlbWJsZVN0YW5kYXJkRGVidWcgLS1tYXgtd29ya2Vycz0yIC0tc3RhY2t0cmFjZSJ9LHsib3AiOiJyZXBsYWNlIiwiZmlsZSI6ImdyYWRsZS5wcm9wZXJ0aWVzIiwib2xkIjoib3JnLmdyYWRsZS53b3JrZXJzLm1heD00IiwibmV3Ijoib3JnLmdyYWRsZS53b3JrZXJzLm1heD0yIn1d"))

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
