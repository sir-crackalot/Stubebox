#!/usr/bin/env python3
"""Remove the live archive timeline bar from the bottom dock.

The bar (full-width line at the LIVE badge's height on catch-up live
channels) read as a stray stripe under the new Now/Next strip, which
already shows the programme progress. The LIVE/behind badge stays.
Scrubbing remains available via the rewind transport button, the
catch-up/archive button, and Left/Right while controls are hidden.

Run in the App repo (~/stubebox-upload/Stubebox):
  python3 apply_live_osd_no_timeline.py [--check]
Idempotent. Verify SHA-256 before running.
"""
import base64, json, sys
from pathlib import Path

OPS = json.loads(base64.b64decode("WwogewogICJvcCI6ICJyZXBsYWNlIiwKICAiZmlsZSI6ICJhcHAvc3JjL21haW4vamF2YS9kZS9zdHViZWJveC90di9wbGF5ZXIvUGxheWVySHVkQ2hyb21lLmt0IiwKICAib2xkIjogIiAgICAgICAgICAgIG9uU2NydWJMaXZlICE9IG51bGwgLT4ge1xuICAgICAgICAgICAgICAgIFJvdyhNb2RpZmllci5maWxsTWF4V2lkdGgoKSwgdmVydGljYWxBbGlnbm1lbnQgPSBBbGlnbm1lbnQuQ2VudGVyVmVydGljYWxseSkge1xuICAgICAgICAgICAgICAgICAgICBCb3goTW9kaWZpZXIud2VpZ2h0KDFmKSkge1xuICAgICAgICAgICAgICAgICAgICAgICAgLy8gVGhlIGxpdmUgZWRnZSBpcyBub3c7IHRoZSBvZmZzZXQgc2F5cyBob3cgZmFyIGJlaGluZCBpdCB0aGUgcGljdHVyZSBpcy5cbiAgICAgICAgICAgICAgICAgICAgICAgIExpdmVUaW1lbGluZUJhcihcbiAgICAgICAgICAgICAgICAgICAgICAgICAgICBvZmZzZXRTZWMgPSB0aW1lc2hpZnRPZmZzZXRTZWMgPzogMCxcbiAgICAgICAgICAgICAgICAgICAgICAgICAgICBwcm9ncmFtbWVzID0gbGl2ZVByb2dyYW1tZXMsXG4gICAgICAgICAgICAgICAgICAgICAgICAgICAgbGl2ZUVkZ2VNcyA9IFN5c3RlbS5jdXJyZW50VGltZU1pbGxpcygpLFxuICAgICAgICAgICAgICAgICAgICAgICAgICAgIG9uU2NydWIgPSBvblNjcnViTGl2ZSxcbiAgICAgICAgICAgICAgICAgICAgICAgICAgICBmb2N1c1JlcXVlc3RlciA9IHNlZWtGb2N1cyxcbiAgICAgICAgICAgICAgICAgICAgICAgICAgICBnYXBzID0gbGl2ZUdhcHMsXG4gICAgICAgICAgICAgICAgICAgICAgICApXG4gICAgICAgICAgICAgICAgICAgIH1cbiAgICAgICAgICAgICAgICAgICAgU3BhY2VyKE1vZGlmaWVyLndpZHRoKDEyLmRwKSlcbiAgICAgICAgICAgICAgICAgICAgTGl2ZVN0YXRlQmFkZ2UodGltZXNoaWZ0T2Zmc2V0U2VjKVxuICAgICAgICAgICAgICAgIH1cbiAgICAgICAgICAgICAgICBTcGFjZXIoTW9kaWZpZXIuaGVpZ2h0KDEwLmRwKSlcbiAgICAgICAgICAgIH1cbiIsCiAgIm5ldyI6ICIgICAgICAgICAgICBvblNjcnViTGl2ZSAhPSBudWxsIC0+IHtcbiAgICAgICAgICAgICAgICAvLyBObyB0aW1lbGluZSBiYXIgb24gbGl2ZSBhbnkgbW9yZTogdGhlIE5vdy9OZXh0IHN0cmlwIG92ZXIgdGhlIGRvY2sgYWxyZWFkeVxuICAgICAgICAgICAgICAgIC8vIHNob3dzIHRoZSBwcm9ncmFtbWUgcHJvZ3Jlc3MsIGFuZCB0aGUgYmFyIHJlYWQgYXMgYSBzdHJheSBsaW5lIGF0IHRoZSBMSVZFXG4gICAgICAgICAgICAgICAgLy8gYmFkZ2UncyBoZWlnaHQuIFNjcnViYmluZyBzdGF5cyBhdmFpbGFibGUgdmlhIHJld2luZC9jYXRjaC11cCBhbmQgTGVmdC9SaWdodFxuICAgICAgICAgICAgICAgIC8vIHdoaWxlIHRoZSBjb250cm9scyBhcmUgaGlkZGVuLlxuICAgICAgICAgICAgICAgIFJvdyhNb2RpZmllci5maWxsTWF4V2lkdGgoKSwgaG9yaXpvbnRhbEFycmFuZ2VtZW50ID0gQXJyYW5nZW1lbnQuRW5kKSB7IExpdmVTdGF0ZUJhZGdlKHRpbWVzaGlmdE9mZnNldFNlYykgfVxuICAgICAgICAgICAgICAgIFNwYWNlcihNb2RpZmllci5oZWlnaHQoMTAuZHApKVxuICAgICAgICAgICAgfVxuIgogfQpd"))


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
