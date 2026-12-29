#!/usr/bin/env python3
"""Kodi-Light Phase 1c.4: missing-api telemetry for the xbmc shim.

Unknown API surface used to fall through to silent noop functions
returning None, which made remaining addon failures undiagnosable
from the status line. Every shim fallback (module and instance
__getattr__ in xbmc, xbmcgui, xbmcplugin, xbmcvfs, xbmcaddon) now
reports "missing api: <module>.<name>" once per distinct call per
run (deduped in _kodi_state.note_missing, appended to logs and
notifications so it surfaces in the on-screen status line).
Behaviour is otherwise unchanged: the fallback still returns None.
Dunder probes now raise AttributeError like regular Python objects.

Run in the App repo (~/stubebox-upload/Stubebox) on branch feature/kodi:
  python3 apply_kodi_phase1c4.py [--check]
Idempotent. Verify SHA-256 before running.
"""
import base64, json, sys
from pathlib import Path

OPS = json.loads(base64.b64decode("W3sib3AiOiJyZXBsYWNlIiwiZmlsZSI6ImFwcC9zcmMvbWFpbi9weXRob24vX2tvZGlfc3RhdGUucHkiLCJvbGQiOiJkZWYgbG9nX2xpbmUobWVzc2FnZSk6XG4gICAgbG9ncyA9IFNUQVRFLnNldGRlZmF1bHQoXCJsb2dzXCIsIFtdKVxuICAgIHRleHQgPSBzdHIobWVzc2FnZSlcbiAgICBmb3IgbGluZSBpbiB0ZXh0LnNwbGl0bGluZXMoKSBvciBbXCJcIl06XG4gICAgICAgIGxvZ3MuYXBwZW5kKGxpbmUpXG4gICAgaWYgbGVuKGxvZ3MpID4gMzAwOlxuICAgICAgICBkZWwgbG9nc1s6LTMwMF1cbiIsIm5ldyI6ImRlZiBsb2dfbGluZShtZXNzYWdlKTpcbiAgICBsb2dzID0gU1RBVEUuc2V0ZGVmYXVsdChcImxvZ3NcIiwgW10pXG4gICAgdGV4dCA9IHN0cihtZXNzYWdlKVxuICAgIGZvciBsaW5lIGluIHRleHQuc3BsaXRsaW5lcygpIG9yIFtcIlwiXTpcbiAgICAgICAgbG9ncy5hcHBlbmQobGluZSlcbiAgICBpZiBsZW4obG9ncykgPiAzMDA6XG4gICAgICAgIGRlbCBsb2dzWzotMzAwXVxuXG5kZWYgbm90ZV9taXNzaW5nKGxhYmVsKTpcbiAgICBzZWVuID0gU1RBVEUuc2V0ZGVmYXVsdChcIm1pc3NpbmdfYXBpXCIsIHNldCgpKVxuICAgIGlmIGxhYmVsIGluIHNlZW46XG4gICAgICAgIHJldHVyblxuICAgIHNlZW4uYWRkKGxhYmVsKVxuICAgIHRleHQgPSBcIm1pc3NpbmcgYXBpOiBcIiArIGxhYmVsXG4gICAgbG9nX2xpbmUodGV4dClcbiAgICBTVEFURS5zZXRkZWZhdWx0KFwibm90aWZpY2F0aW9uc1wiLCBbXSkuYXBwZW5kKHRleHQpXG4ifSx7Im9wIjoicmVwbGFjZSIsImZpbGUiOiJhcHAvc3JjL21haW4vcHl0aG9uL3hibWMucHkiLCJvbGQiOiIgICAgZGVmIF9fZ2V0YXR0cl9fKHNlbGYsIG5hbWUpOlxuICAgICAgICBkZWYgX25vb3AoKmFyZ3MsICoqa3dhcmdzKTpcbiAgICAgICAgICAgIHJldHVybiBOb25lXG4gICAgICAgIHJldHVybiBfbm9vcFxuIiwibmV3IjoiICAgIGRlZiBfX2dldGF0dHJfXyhzZWxmLCBuYW1lKTpcbiAgICAgICAgaWYgbmFtZS5zdGFydHN3aXRoKFwiX19cIikgYW5kIG5hbWUuZW5kc3dpdGgoXCJfX1wiKTpcbiAgICAgICAgICAgIHJhaXNlIEF0dHJpYnV0ZUVycm9yKG5hbWUpXG4gICAgICAgIGRlZiBfbm9vcCgqYXJncywgKiprd2FyZ3MpOlxuICAgICAgICAgICAgX3N0YXRlLm5vdGVfbWlzc2luZyhcInhibWMuXCIgKyB0eXBlKHNlbGYpLl9fbmFtZV9fICsgXCIuXCIgKyBuYW1lKVxuICAgICAgICAgICAgcmV0dXJuIE5vbmVcbiAgICAgICAgcmV0dXJuIF9ub29wXG4iLCJleHBlY3QiOjN9LHsib3AiOiJyZXBsYWNlIiwiZmlsZSI6ImFwcC9zcmMvbWFpbi9weXRob24veGJtYy5weSIsIm9sZCI6IiAgICBpZiBuYW1lID09IFwiYWJvcnRSZXF1ZXN0ZWRcIjpcbiAgICAgICAgcmV0dXJuIGJvb2woX3N0YXRlLlNUQVRFLmdldChcImFib3J0XCIsIEZhbHNlKSlcbiAgICBkZWYgX25vb3AoKmFyZ3MsICoqa3dhcmdzKTpcbiAgICAgICAgcmV0dXJuIE5vbmVcbiAgICByZXR1cm4gX25vb3BcbiIsIm5ldyI6IiAgICBpZiBuYW1lID09IFwiYWJvcnRSZXF1ZXN0ZWRcIjpcbiAgICAgICAgcmV0dXJuIGJvb2woX3N0YXRlLlNUQVRFLmdldChcImFib3J0XCIsIEZhbHNlKSlcbiAgICBkZWYgX25vb3AoKmFyZ3MsICoqa3dhcmdzKTpcbiAgICAgICAgX3N0YXRlLm5vdGVfbWlzc2luZyhcInhibWMuXCIgKyBuYW1lKVxuICAgICAgICByZXR1cm4gTm9uZVxuICAgIHJldHVybiBfbm9vcFxuIn0seyJvcCI6InJlcGxhY2UiLCJmaWxlIjoiYXBwL3NyYy9tYWluL3B5dGhvbi94Ym1jZ3VpLnB5Iiwib2xkIjoiICAgIGRlZiBfX2dldGF0dHJfXyhzZWxmLCBuYW1lKTpcbiAgICAgICAgcmV0dXJuIF9ub29wXG4iLCJuZXciOiIgICAgZGVmIF9fZ2V0YXR0cl9fKHNlbGYsIG5hbWUpOlxuICAgICAgICBpZiBuYW1lLnN0YXJ0c3dpdGgoXCJfX1wiKSBhbmQgbmFtZS5lbmRzd2l0aChcIl9fXCIpOlxuICAgICAgICAgICAgcmFpc2UgQXR0cmlidXRlRXJyb3IobmFtZSlcbiAgICAgICAgZGVmIF9taXNzaW5nKCphcmdzLCAqKmt3YXJncyk6XG4gICAgICAgICAgICBfc3RhdGUubm90ZV9taXNzaW5nKFwieGJtY2d1aS5cIiArIHR5cGUoc2VsZikuX19uYW1lX18gKyBcIi5cIiArIG5hbWUpXG4gICAgICAgICAgICByZXR1cm4gTm9uZVxuICAgICAgICByZXR1cm4gX21pc3NpbmdcbiIsImV4cGVjdCI6M30seyJvcCI6InJlcGxhY2UiLCJmaWxlIjoiYXBwL3NyYy9tYWluL3B5dGhvbi94Ym1jZ3VpLnB5Iiwib2xkIjoiZGVmIF9fZ2V0YXR0cl9fKG5hbWUpOlxuICAgIGlmIG5hbWUuc3RhcnRzd2l0aChcIl9fXCIpIGFuZCBuYW1lLmVuZHN3aXRoKFwiX19cIik6XG4gICAgICAgIHJhaXNlIEF0dHJpYnV0ZUVycm9yKG5hbWUpXG4gICAgcmV0dXJuIF9ub29wXG4iLCJuZXciOiJkZWYgX19nZXRhdHRyX18obmFtZSk6XG4gICAgaWYgbmFtZS5zdGFydHN3aXRoKFwiX19cIikgYW5kIG5hbWUuZW5kc3dpdGgoXCJfX1wiKTpcbiAgICAgICAgcmFpc2UgQXR0cmlidXRlRXJyb3IobmFtZSlcbiAgICBkZWYgX21pc3NpbmcoKmFyZ3MsICoqa3dhcmdzKTpcbiAgICAgICAgX3N0YXRlLm5vdGVfbWlzc2luZyhcInhibWNndWkuXCIgKyBuYW1lKVxuICAgICAgICByZXR1cm4gTm9uZVxuICAgIHJldHVybiBfbWlzc2luZ1xuIn0seyJvcCI6InJlcGxhY2UiLCJmaWxlIjoiYXBwL3NyYy9tYWluL3B5dGhvbi94Ym1jcGx1Z2luLnB5Iiwib2xkIjoiZGVmIF9fZ2V0YXR0cl9fKG5hbWUpOlxuICAgIGlmIG5hbWUuc3RhcnRzd2l0aChcIl9fXCIpIGFuZCBuYW1lLmVuZHN3aXRoKFwiX19cIik6XG4gICAgICAgIHJhaXNlIEF0dHJpYnV0ZUVycm9yKG5hbWUpXG4gICAgcmV0dXJuIF9ub29wIiwibmV3IjoiZGVmIF9fZ2V0YXR0cl9fKG5hbWUpOlxuICAgIGlmIG5hbWUuc3RhcnRzd2l0aChcIl9fXCIpIGFuZCBuYW1lLmVuZHN3aXRoKFwiX19cIik6XG4gICAgICAgIHJhaXNlIEF0dHJpYnV0ZUVycm9yKG5hbWUpXG4gICAgZGVmIF9taXNzaW5nKCphcmdzLCAqKmt3YXJncyk6XG4gICAgICAgIF9zdGF0ZS5ub3RlX21pc3NpbmcoXCJ4Ym1jcGx1Z2luLlwiICsgbmFtZSlcbiAgICAgICAgcmV0dXJuIE5vbmVcbiAgICByZXR1cm4gX21pc3NpbmcifSx7Im9wIjoicmVwbGFjZSIsImZpbGUiOiJhcHAvc3JjL21haW4vcHl0aG9uL3hibWN2ZnMucHkiLCJvbGQiOiIgICAgZGVmIF9fZ2V0YXR0cl9fKHNlbGYsIG5hbWUpOlxuICAgICAgICByZXR1cm4gX25vb3BcbiIsIm5ldyI6IiAgICBkZWYgX19nZXRhdHRyX18oc2VsZiwgbmFtZSk6XG4gICAgICAgIGlmIG5hbWUuc3RhcnRzd2l0aChcIl9fXCIpIGFuZCBuYW1lLmVuZHN3aXRoKFwiX19cIik6XG4gICAgICAgICAgICByYWlzZSBBdHRyaWJ1dGVFcnJvcihuYW1lKVxuICAgICAgICBkZWYgX21pc3NpbmcoKmFyZ3MsICoqa3dhcmdzKTpcbiAgICAgICAgICAgIF9zdGF0ZS5ub3RlX21pc3NpbmcoXCJ4Ym1jdmZzLlwiICsgdHlwZShzZWxmKS5fX25hbWVfXyArIFwiLlwiICsgbmFtZSlcbiAgICAgICAgICAgIHJldHVybiBOb25lXG4gICAgICAgIHJldHVybiBfbWlzc2luZ1xuIn0seyJvcCI6InJlcGxhY2UiLCJmaWxlIjoiYXBwL3NyYy9tYWluL3B5dGhvbi94Ym1jdmZzLnB5Iiwib2xkIjoiZGVmIF9fZ2V0YXR0cl9fKG5hbWUpOlxuICAgIGlmIG5hbWUuc3RhcnRzd2l0aChcIl9fXCIpIGFuZCBuYW1lLmVuZHN3aXRoKFwiX19cIik6XG4gICAgICAgIHJhaXNlIEF0dHJpYnV0ZUVycm9yKG5hbWUpXG4gICAgcmV0dXJuIF9ub29wIiwibmV3IjoiZGVmIF9fZ2V0YXR0cl9fKG5hbWUpOlxuICAgIGlmIG5hbWUuc3RhcnRzd2l0aChcIl9fXCIpIGFuZCBuYW1lLmVuZHN3aXRoKFwiX19cIik6XG4gICAgICAgIHJhaXNlIEF0dHJpYnV0ZUVycm9yKG5hbWUpXG4gICAgZGVmIF9taXNzaW5nKCphcmdzLCAqKmt3YXJncyk6XG4gICAgICAgIF9zdGF0ZS5ub3RlX21pc3NpbmcoXCJ4Ym1jdmZzLlwiICsgbmFtZSlcbiAgICAgICAgcmV0dXJuIE5vbmVcbiAgICByZXR1cm4gX21pc3NpbmcifSx7Im9wIjoicmVwbGFjZSIsImZpbGUiOiJhcHAvc3JjL21haW4vcHl0aG9uL3hibWNhZGRvbi5weSIsIm9sZCI6IiAgICBkZWYgX19nZXRhdHRyX18oc2VsZiwgbmFtZSk6XG4gICAgICAgIHJldHVybiBfbm9vcFxuIiwibmV3IjoiICAgIGRlZiBfX2dldGF0dHJfXyhzZWxmLCBuYW1lKTpcbiAgICAgICAgaWYgbmFtZS5zdGFydHN3aXRoKFwiX19cIikgYW5kIG5hbWUuZW5kc3dpdGgoXCJfX1wiKTpcbiAgICAgICAgICAgIHJhaXNlIEF0dHJpYnV0ZUVycm9yKG5hbWUpXG4gICAgICAgIGRlZiBfbWlzc2luZygqYXJncywgKiprd2FyZ3MpOlxuICAgICAgICAgICAgX3N0YXRlLm5vdGVfbWlzc2luZyhcInhibWNhZGRvbi5cIiArIHR5cGUoc2VsZikuX19uYW1lX18gKyBcIi5cIiArIG5hbWUpXG4gICAgICAgICAgICByZXR1cm4gTm9uZVxuICAgICAgICByZXR1cm4gX21pc3NpbmdcbiJ9XQ=="))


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
