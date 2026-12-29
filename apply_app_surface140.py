#!/usr/bin/env python3
"""
App rollback: remove the reattach-on-resize experiment from MpvVideoSurface (keeps the liveAgain detach guard). Run inside the Stubebox repo (feature/kodi):
  cd ~/stubebox-upload/Stubebox
  python3 apply_app_surface140.py [--check]
Idempotent. Verify SHA-256 before running.
"""
import base64, json, sys
from pathlib import Path

OPS = json.loads(base64.b64decode("WwogIHsKICAgICJvcCI6ICJyZXBsYWNlIiwKICAgICJmaWxlIjogImFwcC9zcmMvbWFpbi9qYXZhL2RlL3N0dWJlYm94L3R2L3BsYXllci9NcHZWaWRlb1N1cmZhY2Uua3QiLAogICAgIm9sZCI6ICIgICAgcHJpdmF0ZSB2YXIgb3duU3VyZmFjZTogU3VyZmFjZT8gPSBudWxsXG5cbiAgICAvKiogU2l6ZSBoYW5kbGluZyBmb3Igc3VyZmFjZUNoYW5nZWQ6IHRoZSBmaXJzdCBzaXplIHJlcG9ydCBvZiBhIHN1cmZhY2UgaW5jYXJuYXRpb24gYmVsb25nc1xuICAgICAqICB0byB0aGUgc3VyZmFjZUNyZWF0ZWQgYXR0YWNoOyBsYXRlciBzaXplIGNoYW5nZXMgKHdpbmRvdyBtb3ZlLCB6b29tKSByZS1hc3NlcnQgaXQuICovXG4gICAgcHJpdmF0ZSB2YXIgc2l6ZVNlZW5Gb3JTdXJmYWNlID0gZmFsc2VcbiAgICBwcml2YXRlIHZhciBsYXN0Q2hhbmdlZFcgPSAwXG4gICAgcHJpdmF0ZSB2YXIgbGFzdENoYW5nZWRIID0gMFxuICAgIHByaXZhdGUgdmFsIHJlYXR0YWNoSGFuZGxlciA9IGFuZHJvaWQub3MuSGFuZGxlcihhbmRyb2lkLm9zLkxvb3Blci5nZXRNYWluTG9vcGVyKCkpXG4gICAgcHJpdmF0ZSB2YWwgcmVhdHRhY2hSdW5uYWJsZSA9IFJ1bm5hYmxlIHtcbiAgICAgICAgaWYgKGlzQXR0YWNoZWRUb1dpbmRvdyAmJiBydW5DYXRjaGluZyB7IGhvbGRlci5zdXJmYWNlLmlzVmFsaWQgfS5nZXRPckRlZmF1bHQoZmFsc2UpKSB7XG4gICAgICAgICAgICBwbGF5ZXIuYXR0YWNoU3VyZmFjZShob2xkZXIuc3VyZmFjZSlcbiAgICAgICAgfVxuICAgIH1cbiIsCiAgICAibmV3IjogIiAgICBwcml2YXRlIHZhciBvd25TdXJmYWNlOiBTdXJmYWNlPyA9IG51bGxcbiIKICB9LAogIHsKICAgICJvcCI6ICJyZXBsYWNlIiwKICAgICJmaWxlIjogImFwcC9zcmMvbWFpbi9qYXZhL2RlL3N0dWJlYm94L3R2L3BsYXllci9NcHZWaWRlb1N1cmZhY2Uua3QiLAogICAgIm9sZCI6ICIgICAgICAgIGNhbmNlbFBlbmRpbmdEZXRhY2goKVxuICAgICAgICByZWF0dGFjaEhhbmRsZXIucmVtb3ZlQ2FsbGJhY2tzKHJlYXR0YWNoUnVubmFibGUpXG4gICAgICAgIHNpemVTZWVuRm9yU3VyZmFjZSA9IGZhbHNlXG4gICAgICAgIGxhc3RDaGFuZ2VkVyA9IDBcbiAgICAgICAgbGFzdENoYW5nZWRIID0gMFxuICAgICAgICBvd25TdXJmYWNlID0gaG9sZGVyLnN1cmZhY2UiLAogICAgIm5ldyI6ICIgICAgICAgIGNhbmNlbFBlbmRpbmdEZXRhY2goKVxuICAgICAgICBvd25TdXJmYWNlID0gaG9sZGVyLnN1cmZhY2UiCiAgfSwKICB7CiAgICAib3AiOiAicmVwbGFjZSIsCiAgICAiZmlsZSI6ICJhcHAvc3JjL21haW4vamF2YS9kZS9zdHViZWJveC90di9wbGF5ZXIvTXB2VmlkZW9TdXJmYWNlLmt0IiwKICAgICJvbGQiOiAiICAgIG92ZXJyaWRlIGZ1biBzdXJmYWNlQ2hhbmdlZChob2xkZXI6IFN1cmZhY2VIb2xkZXIsIGZvcm1hdDogSW50LCB3aWR0aDogSW50LCBoZWlnaHQ6IEludCkge1xuICAgICAgICBwbGF5ZXIuc2V0U3VyZmFjZVNpemUod2lkdGgsIGhlaWdodClcbiAgICAgICAgdmFsIGZpcnN0Rm9yU3VyZmFjZSA9ICFzaXplU2VlbkZvclN1cmZhY2VcbiAgICAgICAgc2l6ZVNlZW5Gb3JTdXJmYWNlID0gdHJ1ZVxuICAgICAgICBpZiAod2lkdGggPiAwICYmIGhlaWdodCA+IDAgJiYgIWZpcnN0Rm9yU3VyZmFjZSAmJiAod2lkdGggIT0gbGFzdENoYW5nZWRXIHx8IGhlaWdodCAhPSBsYXN0Q2hhbmdlZEgpKSB7XG4gICAgICAgICAgICAvLyBUaGUgc2l6ZSBjaGFuZ2VkIGFmdGVyIHRoaXMgc3VyZmFjZSB3YXMgYWxyZWFkeSBhdHRhY2hlZCAod2luZG93IG1vdmUgaW50byBhXG4gICAgICAgICAgICAvLyBkaWZmZXJlbnRseSBzaXplZCBzbG90LCBvciB6b29tKTogbXB2J3MgdmlkZW8gb3V0cHV0IGNhbiBzdGF5IGJvdW5kIHRvIHRoZSBvbGRcbiAgICAgICAgICAgIC8vIHN1cmZhY2Uvc2l6ZSDigJQgcGljdHVyZSBnb25lLCBzb3VuZCBmaW5lIOKAlCB1bnRpbCB0aGUgbmV4dCBsb2FkLiBSZS1hc3NlcnQgdGhlXG4gICAgICAgICAgICAvLyBhdHRhY2htZW50IHNvIHRoZSB2byByZWluaXRpYWxpc2VzIG9uIHRoaXMgc3VyZmFjZSBhdCB0aGlzIHNpemUsIGRlYm91bmNlZCBzbyBhXG4gICAgICAgICAgICAvLyBidXJzdCBvZiBzaXplIHJlcG9ydHMgKHpvb20gc3RlcHBpbmcpIHJlaW5pdGlhbGlzZXMgb25jZS5cbiAgICAgICAgICAgIHJlYXR0YWNoSGFuZGxlci5yZW1vdmVDYWxsYmFja3MocmVhdHRhY2hSdW5uYWJsZSlcbiAgICAgICAgICAgIHJlYXR0YWNoSGFuZGxlci5wb3N0RGVsYXllZChyZWF0dGFjaFJ1bm5hYmxlLCAzMDBMKVxuICAgICAgICB9XG4gICAgICAgIGxhc3RDaGFuZ2VkVyA9IHdpZHRoXG4gICAgICAgIGxhc3RDaGFuZ2VkSCA9IGhlaWdodFxuICAgIH0iLAogICAgIm5ldyI6ICIgICAgb3ZlcnJpZGUgZnVuIHN1cmZhY2VDaGFuZ2VkKGhvbGRlcjogU3VyZmFjZUhvbGRlciwgZm9ybWF0OiBJbnQsIHdpZHRoOiBJbnQsIGhlaWdodDogSW50KSB7XG4gICAgICAgIHBsYXllci5zZXRTdXJmYWNlU2l6ZSh3aWR0aCwgaGVpZ2h0KVxuICAgIH0iCiAgfSwKICB7CiAgICAib3AiOiAicmVwbGFjZSIsCiAgICAiZmlsZSI6ICJhcHAvc3JjL21haW4vamF2YS9kZS9zdHViZWJveC90di9wbGF5ZXIvTXB2VmlkZW9TdXJmYWNlLmt0IiwKICAgICJvbGQiOiAiICAgICAgICByZWF0dGFjaEhhbmRsZXIucmVtb3ZlQ2FsbGJhY2tzKHJlYXR0YWNoUnVubmFibGUpXG4gICAgICAgIHNjaGVkdWxlRGV0YWNoKHBsYXllciwgb3duU3VyZmFjZSwgdGhpcykiLAogICAgIm5ldyI6ICIgICAgICAgIHNjaGVkdWxlRGV0YWNoKHBsYXllciwgb3duU3VyZmFjZSwgdGhpcykiCiAgfQpd"))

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
