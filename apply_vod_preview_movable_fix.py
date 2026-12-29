#!/usr/bin/env python3
"""Fix the Lint RememberInComposition error from the VOD preview move.

movableContentOf is itself @RememberInComposition (and not @Composable):
the returned MovableContent must be remembered, otherwise every
recomposition creates a new instance and the strip would be disposed
and recreated instead of moved. Wrap it in remember{} and route the
expand/close lambdas through rememberUpdatedState so the remembered
content never invokes stale captures (e.g. an old selectedSection).

Run in the App repo (~/stubebox-upload/Stubebox):
  python3 apply_vod_preview_movable_fix.py [--check]
Idempotent. Verify SHA-256 before running.
"""
import base64, json, sys
from pathlib import Path

OPS = json.loads(base64.b64decode("WwogIHsKICAgICJvcCI6ICJyZXBsYWNlIiwKICAgICJmaWxlIjogImFwcC9zcmMvbWFpbi9qYXZhL2RlL3N0dWJlYm94L3R2L2ZlYXR1cmVzL3NoZWxsL1N0dWJlYm94U2hlbGwua3QiLAogICAgIm9sZCI6ICIgICAgICAgICAgICAgICAgLy8gT25lIG1vdmFibGUgVk9EIHByZXZpZXcgc3RyaXA6IENvbXBvc2UgbW92ZXMgdGhlIHNhbWUgbm9kZXMgKHRoZSBzdXJmYWNlIHZpZXdcbiAgICAgICAgICAgICAgICAvLyBpbmNsdWRlZCkgYmV0d2VlbiB0aGUgdG9wIHN0cmlwIGFuZCB0aGUgTW92aWVzL1Nlcmllcy9kZXRhaWxzIHNsb3RzIGluc3RlYWQgb2ZcbiAgICAgICAgICAgICAgICAvLyBkaXNwb3Npbmcgb25lIG1vdW50IGFuZCBjcmVhdGluZyB0aGUgbmV4dCwgd2hpY2ggdG9yZSBtcHYncyBzdXJmYWNlIGRvd24gYW5kXG4gICAgICAgICAgICAgICAgLy8gYmFjayB1cCBvbiBldmVyeSB3aW5kb3cgY2hhbmdlLlxuICAgICAgICAgICAgICAgIHZhbCB2b2RQcmV2aWV3U3RyaXAgPSBhbmRyb2lkeC5jb21wb3NlLnJ1bnRpbWUubW92YWJsZUNvbnRlbnRPZiB7IHN0cmlwTW9kaWZpZXI6IE1vZGlmaWVyIC0+XG4gICAgICAgICAgICAgICAgICAgIGRlLnN0dWJlYm94LnR2LmZlYXR1cmVzLmxpdmUuVm9kUHJldmlld1N0cmlwKFxuICAgICAgICAgICAgICAgICAgICAgICAgcGxheWVyID0gcGxheWVyLFxuICAgICAgICAgICAgICAgICAgICAgICAgZW5naW5lID0gbXB2RW5naW5lLFxuICAgICAgICAgICAgICAgICAgICAgICAgb25FeHBhbmQgPSBleHBhbmRQbGF5ZXIsXG4gICAgICAgICAgICAgICAgICAgICAgICBvbkNsb3NlID0gZXhpdFBsYXllcixcbiAgICAgICAgICAgICAgICAgICAgICAgIGVudHJ5Rm9jdXNSZXF1ZXN0ZXIgPSBwcmV2aWV3RW50cnlGb2N1cyxcbiAgICAgICAgICAgICAgICAgICAgICAgIG9uQmFjayA9IHsgcnVuQ2F0Y2hpbmcgeyBzaGVsbENvbnRlbnRGb2N1cy5yZXF1ZXN0Rm9jdXMoKSB9IH0sXG4gICAgICAgICAgICAgICAgICAgICAgICBtb2RpZmllciA9IHN0cmlwTW9kaWZpZXIsXG4gICAgICAgICAgICAgICAgICAgIClcbiAgICAgICAgICAgICAgICB9IiwKICAgICJuZXciOiAiICAgICAgICAgICAgICAgIC8vIE9uZSBtb3ZhYmxlIFZPRCBwcmV2aWV3IHN0cmlwOiBDb21wb3NlIG1vdmVzIHRoZSBzYW1lIG5vZGVzICh0aGUgc3VyZmFjZSB2aWV3XG4gICAgICAgICAgICAgICAgLy8gaW5jbHVkZWQpIGJldHdlZW4gdGhlIHRvcCBzdHJpcCBhbmQgdGhlIE1vdmllcy9TZXJpZXMvZGV0YWlscyBzbG90cyBpbnN0ZWFkIG9mXG4gICAgICAgICAgICAgICAgLy8gZGlzcG9zaW5nIG9uZSBtb3VudCBhbmQgY3JlYXRpbmcgdGhlIG5leHQsIHdoaWNoIHRvcmUgbXB2J3Mgc3VyZmFjZSBkb3duIGFuZFxuICAgICAgICAgICAgICAgIC8vIGJhY2sgdXAgb24gZXZlcnkgd2luZG93IGNoYW5nZS4gbW92YWJsZUNvbnRlbnRPZiBpcyBAUmVtZW1iZXJJbkNvbXBvc2l0aW9uOlxuICAgICAgICAgICAgICAgIC8vIHRoZSBNb3ZhYmxlQ29udGVudCBpbnN0YW5jZSBtdXN0IGJlIHJlbWVtYmVyZWQgb3IgZXZlcnkgcmVjb21wb3NpdGlvbiB3b3VsZFxuICAgICAgICAgICAgICAgIC8vIGNyZWF0ZSBhIG5ldyBvbmUgYW5kIG5vdGhpbmcgd291bGQgbW92ZS4gRXhwYW5kL2Nsb3NlIGdvIHRocm91Z2hcbiAgICAgICAgICAgICAgICAvLyByZW1lbWJlclVwZGF0ZWRTdGF0ZSBzbyB0aGUgcmVtZW1iZXJlZCBjb250ZW50IG5ldmVyIGNhbGxzIHN0YWxlIGxhbWJkYXMuXG4gICAgICAgICAgICAgICAgdmFsIGN1cnJlbnRFeHBhbmRQbGF5ZXIgYnkgYW5kcm9pZHguY29tcG9zZS5ydW50aW1lLnJlbWVtYmVyVXBkYXRlZFN0YXRlKGV4cGFuZFBsYXllcilcbiAgICAgICAgICAgICAgICB2YWwgY3VycmVudEV4aXRQbGF5ZXIgYnkgYW5kcm9pZHguY29tcG9zZS5ydW50aW1lLnJlbWVtYmVyVXBkYXRlZFN0YXRlKGV4aXRQbGF5ZXIpXG4gICAgICAgICAgICAgICAgdmFsIHZvZFByZXZpZXdTdHJpcCA9IHJlbWVtYmVyIHtcbiAgICAgICAgICAgICAgICAgICAgYW5kcm9pZHguY29tcG9zZS5ydW50aW1lLm1vdmFibGVDb250ZW50T2YgeyBzdHJpcE1vZGlmaWVyOiBNb2RpZmllciAtPlxuICAgICAgICAgICAgICAgICAgICAgICAgZGUuc3R1YmVib3gudHYuZmVhdHVyZXMubGl2ZS5Wb2RQcmV2aWV3U3RyaXAoXG4gICAgICAgICAgICAgICAgICAgICAgICAgICAgcGxheWVyID0gcGxheWVyLFxuICAgICAgICAgICAgICAgICAgICAgICAgICAgIGVuZ2luZSA9IG1wdkVuZ2luZSxcbiAgICAgICAgICAgICAgICAgICAgICAgICAgICBvbkV4cGFuZCA9IGN1cnJlbnRFeHBhbmRQbGF5ZXIsXG4gICAgICAgICAgICAgICAgICAgICAgICAgICAgb25DbG9zZSA9IGN1cnJlbnRFeGl0UGxheWVyLFxuICAgICAgICAgICAgICAgICAgICAgICAgICAgIGVudHJ5Rm9jdXNSZXF1ZXN0ZXIgPSBwcmV2aWV3RW50cnlGb2N1cyxcbiAgICAgICAgICAgICAgICAgICAgICAgICAgICBvbkJhY2sgPSB7IHJ1bkNhdGNoaW5nIHsgc2hlbGxDb250ZW50Rm9jdXMucmVxdWVzdEZvY3VzKCkgfSB9LFxuICAgICAgICAgICAgICAgICAgICAgICAgICAgIG1vZGlmaWVyID0gc3RyaXBNb2RpZmllcixcbiAgICAgICAgICAgICAgICAgICAgICAgIClcbiAgICAgICAgICAgICAgICAgICAgfVxuICAgICAgICAgICAgICAgIH0iCiAgfQpd"))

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
