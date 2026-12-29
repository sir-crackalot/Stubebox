#!/usr/bin/env python3
"""
App: Kodi shim 1c.6 - three gaps seen in the 2026-12-27 diagnostics export:
xbmcgui.ListItem.setIsFolder / addContextMenuItems (+clearContextMenuItems)
and xbmcplugin.setPluginCategory are real now instead of missing-api
notes; the runner pre-creates addon_data/<id>/cookies/ so xShip/xVAULT
cookie jars persist instead of logging a failure per request. Run inside
the Stubebox repo (feature/kodi):
  cd ~/stubebox-upload/Stubebox
  python3 apply_app_kodi1c6.py [--check]
Idempotent. Verify SHA-256 before running.
"""
import base64, json, sys
from pathlib import Path

OPS = json.loads(base64.b64decode("WwogIHsKICAgICJvcCI6ICJyZXBsYWNlIiwKICAgICJmaWxlIjogImFwcC9zcmMvbWFpbi9weXRob24veGJtY2d1aS5weSIsCiAgICAib2xkIjogIiAgICAgICAgICAgIFwic3RyZWFtSW5mb1wiOiB7fSxcbiAgICAgICAgICAgIFwibWltZVR5cGVcIjogXCJcIixcbiAgICAgICAgfSIsCiAgICAibmV3IjogIiAgICAgICAgICAgIFwic3RyZWFtSW5mb1wiOiB7fSxcbiAgICAgICAgICAgIFwibWltZVR5cGVcIjogXCJcIixcbiAgICAgICAgICAgIFwiY29udGV4dE1lbnVJdGVtc1wiOiBbXSxcbiAgICAgICAgfSIKICB9LAogIHsKICAgICJvcCI6ICJyZXBsYWNlIiwKICAgICJmaWxlIjogImFwcC9zcmMvbWFpbi9weXRob24veGJtY2d1aS5weSIsCiAgICAib2xkIjogIiAgICBkZWYgc2V0Q29udGVudExvb2t1cChzZWxmLCBsb29rdXApOiIsCiAgICAibmV3IjogIiAgICBkZWYgc2V0SXNGb2xkZXIoc2VsZiwgaXNGb2xkZXI9VHJ1ZSk6XG4gICAgICAgIHNlbGYuX2RhdGFbXCJwcm9wZXJ0aWVzXCJdW1wiaXNGb2xkZXJcIl0gPSBcIjFcIiBpZiBpc0ZvbGRlciBlbHNlIFwiMFwiXG5cbiAgICBkZWYgYWRkQ29udGV4dE1lbnVJdGVtcyhzZWxmLCBpdGVtcywgcmVwbGFjZT1GYWxzZSk6XG4gICAgICAgIG5vcm0gPSBbXVxuICAgICAgICB0cnk6XG4gICAgICAgICAgICBmb3IgZW50cnkgaW4gaXRlbXMgb3IgW106XG4gICAgICAgICAgICAgICAgbGFiZWwgPSBcIlwiXG4gICAgICAgICAgICAgICAgYWN0aW9uID0gXCJcIlxuICAgICAgICAgICAgICAgIHRyeTpcbiAgICAgICAgICAgICAgICAgICAgbGFiZWwgPSBzdHIoZW50cnlbMF0pXG4gICAgICAgICAgICAgICAgZXhjZXB0IEV4Y2VwdGlvbjpcbiAgICAgICAgICAgICAgICAgICAgbGFiZWwgPSBzdHIoZW50cnkpXG4gICAgICAgICAgICAgICAgdHJ5OlxuICAgICAgICAgICAgICAgICAgICBpZiBsZW4oZW50cnkpID4gMTpcbiAgICAgICAgICAgICAgICAgICAgICAgIGFjdGlvbl9vYmogPSBlbnRyeVsxXVxuICAgICAgICAgICAgICAgICAgICAgICAgZGF0YSA9IGdldGF0dHIoYWN0aW9uX29iaiwgXCJfZGF0YVwiLCBOb25lKVxuICAgICAgICAgICAgICAgICAgICAgICAgaWYgaXNpbnN0YW5jZShkYXRhLCBkaWN0KTpcbiAgICAgICAgICAgICAgICAgICAgICAgICAgICBhY3Rpb24gPSBzdHIoZGF0YS5nZXQoXCJwYXRoXCIsIFwiXCIpKVxuICAgICAgICAgICAgICAgICAgICAgICAgZWxzZTpcbiAgICAgICAgICAgICAgICAgICAgICAgICAgICBhY3Rpb24gPSBzdHIoYWN0aW9uX29iailcbiAgICAgICAgICAgICAgICBleGNlcHQgRXhjZXB0aW9uOlxuICAgICAgICAgICAgICAgICAgICBwYXNzXG4gICAgICAgICAgICAgICAgbm9ybS5hcHBlbmQoW2xhYmVsLCBhY3Rpb25dKVxuICAgICAgICBleGNlcHQgRXhjZXB0aW9uOlxuICAgICAgICAgICAgbm9ybSA9IFtdXG4gICAgICAgIGlmIHJlcGxhY2U6XG4gICAgICAgICAgICBzZWxmLl9kYXRhW1wiY29udGV4dE1lbnVJdGVtc1wiXSA9IG5vcm1cbiAgICAgICAgZWxzZTpcbiAgICAgICAgICAgIGV4aXN0aW5nID0gc2VsZi5fZGF0YS5nZXQoXCJjb250ZXh0TWVudUl0ZW1zXCIpIG9yIFtdXG4gICAgICAgICAgICBzZWxmLl9kYXRhW1wiY29udGV4dE1lbnVJdGVtc1wiXSA9IGxpc3QoZXhpc3RpbmcpICsgbm9ybVxuXG4gICAgZGVmIGNsZWFyQ29udGV4dE1lbnVJdGVtcyhzZWxmKTpcbiAgICAgICAgc2VsZi5fZGF0YVtcImNvbnRleHRNZW51SXRlbXNcIl0gPSBbXVxuXG4gICAgZGVmIHNldENvbnRlbnRMb29rdXAoc2VsZiwgbG9va3VwKToiCiAgfSwKICB7CiAgICAib3AiOiAicmVwbGFjZSIsCiAgICAiZmlsZSI6ICJhcHAvc3JjL21haW4vcHl0aG9uL3hibWNwbHVnaW4ucHkiLAogICAgIm9sZCI6ICJkZWYgc2V0Q29udGVudChoYW5kbGUsIGNvbnRlbnQpOlxuICAgIF9zdGF0ZS5TVEFURVtcImNvbnRlbnRcIl0gPSBzdHIoY29udGVudClcblxuXG5kZWYgYWRkU29ydE1ldGhvZChoYW5kbGUsIHNvcnRNZXRob2QsIGxhYmVsTWFzaz1cIlwiLCAqYXJncywgKiprd2FyZ3MpOiIsCiAgICAibmV3IjogImRlZiBzZXRDb250ZW50KGhhbmRsZSwgY29udGVudCk6XG4gICAgX3N0YXRlLlNUQVRFW1wiY29udGVudFwiXSA9IHN0cihjb250ZW50KVxuXG5cbmRlZiBzZXRQbHVnaW5DYXRlZ29yeShoYW5kbGUsIGNhdGVnb3J5KTpcbiAgICBfc3RhdGUuU1RBVEVbXCJwbHVnaW5DYXRlZ29yeVwiXSA9IHN0cihjYXRlZ29yeSlcbiAgICByZXR1cm4gVHJ1ZVxuXG5cbmRlZiBhZGRTb3J0TWV0aG9kKGhhbmRsZSwgc29ydE1ldGhvZCwgbGFiZWxNYXNrPVwiXCIsICphcmdzLCAqKmt3YXJncyk6IgogIH0sCiAgewogICAgIm9wIjogInJlcGxhY2UiLAogICAgImZpbGUiOiAiYXBwL3NyYy9tYWluL3B5dGhvbi9rb2RpX3J1bm5lci5weSIsCiAgICAib2xkIjogIiAgICB0cnk6XG4gICAgICAgIG9zLm1ha2VkaXJzKG9zLnBhdGguam9pbihfc3RhdGUuQ09ORklHLmdldChcInVzZXJkYXRhX2RpclwiLCBcIlwiKSwgXCJhZGRvbl9kYXRhXCIsIF9zdGF0ZS5DT05GSUdbXCJjdXJyZW50X2FkZG9uX2lkXCJdKSwgZXhpc3Rfb2s9VHJ1ZSlcbiAgICBleGNlcHQgRXhjZXB0aW9uOlxuICAgICAgICBwYXNzIiwKICAgICJuZXciOiAiICAgIHRyeTpcbiAgICAgICAgYWRkb25fZGF0YV9kaXIgPSBvcy5wYXRoLmpvaW4oX3N0YXRlLkNPTkZJRy5nZXQoXCJ1c2VyZGF0YV9kaXJcIiwgXCJcIiksIFwiYWRkb25fZGF0YVwiLCBfc3RhdGUuQ09ORklHW1wiY3VycmVudF9hZGRvbl9pZFwiXSlcbiAgICAgICAgb3MubWFrZWRpcnMoYWRkb25fZGF0YV9kaXIsIGV4aXN0X29rPVRydWUpXG4gICAgICAgICMgeFNoaXAveFZBVUxULWZhbWlseSBhZGRvbnMga2VlcCBhIHBlci1ob3N0IGNvb2tpZSBqYXIgdW5kZXJcbiAgICAgICAgIyBhZGRvbl9kYXRhLzxpZD4vY29va2llcy8gYW5kIGxvZyBhIGZhaWx1cmUgb24gZXZlcnkgcmVxdWVzdFxuICAgICAgICAjIHdoaWxlIHRoZSBmb2xkZXIgaXMgbWlzc2luZyAodGhlaXIgYnVpbHRpbiBvcGVuKCkgd3JpdGVzXG4gICAgICAgICMgY2Fubm90IGNyZWF0ZSBpdCwgc28gY29va2llcyBuZXZlciBwZXJzaXN0KS5cbiAgICAgICAgb3MubWFrZWRpcnMob3MucGF0aC5qb2luKGFkZG9uX2RhdGFfZGlyLCBcImNvb2tpZXNcIiksIGV4aXN0X29rPVRydWUpXG4gICAgZXhjZXB0IEV4Y2VwdGlvbjpcbiAgICAgICAgcGFzcyIKICB9Cl0="))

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
