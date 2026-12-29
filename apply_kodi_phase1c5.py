#!/usr/bin/env python3
"""Kodi-Light Phase 1c.5: sarbes-family file robustness + missing-api visibility.

- xbmcvfs.File: write modes create missing parent directories
  (addons write cache/token files under their profile dir), and a
  missing file opened for reading yields an empty handle instead
  of raising (libmediathek4 f_open('token') expects '' on first
  run, then fetches and stores a fresh token).
- xbmcvfs.mkdir: creates nested paths and returns True/False like
  Kodi instead of raising FileExistsError/FileNotFoundError.
- kodi_runner: creates userdata/addon_data/<addon-id> before every
  run (Kodi invariant), and sorts "missing api:" notifications
  last in the result JSON so the status line shows them instead
  of an arbitrary later log line.

Run in the App repo (~/stubebox-upload/Stubebox) on branch feature/kodi:
  python3 apply_kodi_phase1c5.py [--check]
Idempotent. Verify SHA-256 before running.
"""
import base64, json, sys
from pathlib import Path

OPS = json.loads(base64.b64decode("W3sib3AiOiJyZXBsYWNlIiwiZmlsZSI6ImFwcC9zcmMvbWFpbi9weXRob24veGJtY3Zmcy5weSIsIm9sZCI6ImRlZiBta2RpcihwYXRoKTpcbiAgICBvcy5ta2Rpcihfc3RhdGUudHJhbnNsYXRlX3NwZWNpYWwocGF0aCkpXG4iLCJuZXciOiJkZWYgbWtkaXIocGF0aCk6XG4gICAgdHJ5OlxuICAgICAgICBvcy5tYWtlZGlycyhfc3RhdGUudHJhbnNsYXRlX3NwZWNpYWwocGF0aCksIGV4aXN0X29rPVRydWUpXG4gICAgICAgIHJldHVybiBUcnVlXG4gICAgZXhjZXB0IEV4Y2VwdGlvbjpcbiAgICAgICAgcmV0dXJuIEZhbHNlXG4ifSx7Im9wIjoicmVwbGFjZSIsImZpbGUiOiJhcHAvc3JjL21haW4vcHl0aG9uL3hibWN2ZnMucHkiLCJvbGQiOiIgICAgICAgIHRhcmdldCA9IHBhdGhuYW1lIGlmIGlzaW5zdGFuY2UocGF0aG5hbWUsIHN0cikgZWxzZSBvcy5mc3BhdGgocGF0aG5hbWUpXG4gICAgICAgIHNlbGYuX2hhbmRsZSA9IG9wZW4oX3N0YXRlLnRyYW5zbGF0ZV9zcGVjaWFsKHRhcmdldCksIG1vZGUpXG4iLCJuZXciOiIgICAgICAgIHRhcmdldCA9IHBhdGhuYW1lIGlmIGlzaW5zdGFuY2UocGF0aG5hbWUsIHN0cikgZWxzZSBvcy5mc3BhdGgocGF0aG5hbWUpXG4gICAgICAgIHRhcmdldCA9IF9zdGF0ZS50cmFuc2xhdGVfc3BlY2lhbCh0YXJnZXQpXG4gICAgICAgIGlmIGFueShjIGluIG1vZGUgZm9yIGMgaW4gXCJ3YXgrXCIpIGFuZCBpc2luc3RhbmNlKHRhcmdldCwgc3RyKSBhbmQgdGFyZ2V0OlxuICAgICAgICAgICAgcGFyZW50ID0gb3MucGF0aC5kaXJuYW1lKHRhcmdldClcbiAgICAgICAgICAgIGlmIHBhcmVudDpcbiAgICAgICAgICAgICAgICB0cnk6XG4gICAgICAgICAgICAgICAgICAgIG9zLm1ha2VkaXJzKHBhcmVudCwgZXhpc3Rfb2s9VHJ1ZSlcbiAgICAgICAgICAgICAgICBleGNlcHQgRXhjZXB0aW9uOlxuICAgICAgICAgICAgICAgICAgICBwYXNzXG4gICAgICAgIHRyeTpcbiAgICAgICAgICAgIHNlbGYuX2hhbmRsZSA9IG9wZW4odGFyZ2V0LCBtb2RlKVxuICAgICAgICBleGNlcHQgRmlsZU5vdEZvdW5kRXJyb3I6XG4gICAgICAgICAgICBpZiBpc2luc3RhbmNlKG1vZGUsIHN0cikgYW5kIG1vZGUuc3RhcnRzd2l0aChcInJcIikgYW5kIFwiK1wiIG5vdCBpbiBtb2RlOlxuICAgICAgICAgICAgICAgIHNlbGYuX2hhbmRsZSA9IG9wZW4ob3MuZGV2bnVsbCwgbW9kZSlcbiAgICAgICAgICAgIGVsc2U6XG4gICAgICAgICAgICAgICAgcmFpc2VcbiJ9LHsib3AiOiJyZXBsYWNlIiwiZmlsZSI6ImFwcC9zcmMvbWFpbi9weXRob24va29kaV9ydW5uZXIucHkiLCJvbGQiOiIgICAgX3N0YXRlLkNPTkZJR1tcImN1cnJlbnRfYWRkb25faWRcIl0gPSBvcy5wYXRoLmJhc2VuYW1lKGFkZG9uX2FicylcbiAgICBfc3RhdGUuQ09ORklHW1wiYWRkb25fcGF0aFwiXSA9IGFkZG9uX2Fic1xuIiwibmV3IjoiICAgIF9zdGF0ZS5DT05GSUdbXCJjdXJyZW50X2FkZG9uX2lkXCJdID0gb3MucGF0aC5iYXNlbmFtZShhZGRvbl9hYnMpXG4gICAgX3N0YXRlLkNPTkZJR1tcImFkZG9uX3BhdGhcIl0gPSBhZGRvbl9hYnNcbiAgICB0cnk6XG4gICAgICAgIG9zLm1ha2VkaXJzKG9zLnBhdGguam9pbihfc3RhdGUuQ09ORklHLmdldChcInVzZXJkYXRhX2RpclwiLCBcIlwiKSwgXCJhZGRvbl9kYXRhXCIsIF9zdGF0ZS5DT05GSUdbXCJjdXJyZW50X2FkZG9uX2lkXCJdKSwgZXhpc3Rfb2s9VHJ1ZSlcbiAgICBleGNlcHQgRXhjZXB0aW9uOlxuICAgICAgICBwYXNzXG4ifSx7Im9wIjoicmVwbGFjZSIsImZpbGUiOiJhcHAvc3JjL21haW4vcHl0aG9uL2tvZGlfcnVubmVyLnB5Iiwib2xkIjoiICAgICAgICBcIm5vdGlmaWNhdGlvbnNcIjogc3RhdGUuZ2V0KFwibm90aWZpY2F0aW9uc1wiLCBbXSksXG4iLCJuZXciOiIgICAgICAgIFwibm90aWZpY2F0aW9uc1wiOiAoW24gZm9yIG4gaW4gc3RhdGUuZ2V0KFwibm90aWZpY2F0aW9uc1wiLCBbXSkgaWYgbm90IHN0cihuKS5zdGFydHN3aXRoKFwibWlzc2luZyBhcGk6XCIpXSArIFtuIGZvciBuIGluIHN0YXRlLmdldChcIm5vdGlmaWNhdGlvbnNcIiwgW10pIGlmIHN0cihuKS5zdGFydHN3aXRoKFwibWlzc2luZyBhcGk6XCIpXSlbLTUwOl0sXG4ifSx7Im9wIjoicmVwbGFjZSIsImZpbGUiOiJhcHAvc3JjL21haW4vcHl0aG9uL3hibWN2ZnMucHkiLCJvbGQiOiIgICAgICAgIHRyeTpcbiAgICAgICAgICAgIHNlbGYuX2hhbmRsZSA9IG9wZW4odGFyZ2V0LCBtb2RlKVxuIiwibmV3IjoiICAgICAgICBzZWxmLl9tb2RlID0gbW9kZVxuICAgICAgICB0cnk6XG4gICAgICAgICAgICBzZWxmLl9oYW5kbGUgPSBvcGVuKHRhcmdldCwgbW9kZSlcbiJ9LHsib3AiOiJyZXBsYWNlIiwiZmlsZSI6ImFwcC9zcmMvbWFpbi9weXRob24veGJtY3Zmcy5weSIsIm9sZCI6IiAgICBkZWYgd3JpdGUoc2VsZiwgZGF0YSk6XG4gICAgICAgIGlmIGlzaW5zdGFuY2UoZGF0YSwgc3RyKTpcbiAgICAgICAgICAgIGRhdGEgPSBkYXRhLmVuY29kZShcInV0Zi04XCIpXG4gICAgICAgIHJldHVybiBzZWxmLl9oYW5kbGUud3JpdGUoZGF0YSlcbiIsIm5ldyI6IiAgICBkZWYgd3JpdGUoc2VsZiwgZGF0YSk6XG4gICAgICAgIG1vZGUgPSBnZXRhdHRyKHNlbGYsIFwiX21vZGVcIiwgXCJyXCIpXG4gICAgICAgIGlmIGlzaW5zdGFuY2UoZGF0YSwgc3RyKSBhbmQgXCJiXCIgaW4gbW9kZTpcbiAgICAgICAgICAgIGRhdGEgPSBkYXRhLmVuY29kZShcInV0Zi04XCIpXG4gICAgICAgIGVsaWYgaXNpbnN0YW5jZShkYXRhLCAoYnl0ZXMsIGJ5dGVhcnJheSkpIGFuZCBcImJcIiBub3QgaW4gbW9kZTpcbiAgICAgICAgICAgIGRhdGEgPSBieXRlcyhkYXRhKS5kZWNvZGUoXCJ1dGYtOFwiLCBcInJlcGxhY2VcIilcbiAgICAgICAgcmV0dXJuIHNlbGYuX2hhbmRsZS53cml0ZShkYXRhKVxuIn1d"))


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
