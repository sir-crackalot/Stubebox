#!/usr/bin/env python3
"""App side of core-1.3.6: mpv picture after leaving full screen, no focus autoplay.

- MpvVideoSurface: the 500 ms delayed detach now carries the identity of the
  surface being destroyed and only detaches while that surface is still the
  attached one. Leaving full screen attaches the preview surface before the
  full-screen surface is destroyed, so the pending detach tore down the NEW
  surface 500 ms later: preview audio kept playing, picture gone, and never
  coming back (movable views are moved, not re-created). A surface that truly
  goes away still detaches.
- EpgScreen: entering a programme cell no longer previews its channel. Row
  focus already does not (OK previews first is the default); OK on the row
  still previews it, OK again watches full screen.
- Settings/LiveViewModel initial values for livePreviewOnOk follow the new
  core default (true).
- Bumps stubeboxCore pin 1.3.5 -> 1.3.6. Apply ONLY after core-1.3.6 has been
  published to Maven.

Run in the App repo (~/stubebox-upload/Stubebox):
  python3 apply_app_136.py [--check]
Idempotent. Verify SHA-256 before running.
"""
import base64, json, sys
from pathlib import Path

OPS = json.loads(base64.b64decode("WwogIHsKICAgICJvcCI6ICJyZXBsYWNlIiwKICAgICJmaWxlIjogImFwcC9zcmMvbWFpbi9qYXZhL2RlL3N0dWJlYm94L3R2L3BsYXllci9NcHZWaWRlb1N1cmZhY2Uua3QiLAogICAgIm9sZCI6ICIgICAgcHJpdmF0ZSB2YXIgcGVuZGluZ0ZwcyA9IDBmIiwKICAgICJuZXciOiAiICAgIHByaXZhdGUgdmFyIHBlbmRpbmdGcHMgPSAwZlxuXG4gICAgLyoqIFRoaXMgdmlldydzIHN1cmZhY2UsIHJlbWVtYmVyZWQgc28gaXRzIGRlc3Ryb3kgY2FuIHRlbGwgd2hldGhlciBhIG5ld2VyIHN1cmZhY2UgaGFzXG4gICAgICogIGFscmVhZHkgdGFrZW4gb3ZlciAoc2VlIHRoZSBjb21wYW5pb24ncyBkZXRhY2ggZ3VhcmQpLiAqL1xuICAgIHByaXZhdGUgdmFyIG93blN1cmZhY2U6IFN1cmZhY2U/ID0gbnVsbCIKICB9LAogIHsKICAgICJvcCI6ICJyZXBsYWNlIiwKICAgICJmaWxlIjogImFwcC9zcmMvbWFpbi9qYXZhL2RlL3N0dWJlYm94L3R2L3BsYXllci9NcHZWaWRlb1N1cmZhY2Uua3QiLAogICAgIm9sZCI6ICIgICAgb3ZlcnJpZGUgZnVuIHN1cmZhY2VDcmVhdGVkKGhvbGRlcjogU3VyZmFjZUhvbGRlcikge1xuICAgICAgICBjYW5jZWxQZW5kaW5nRGV0YWNoKClcbiAgICAgICAgcGxheWVyLmF0dGFjaFN1cmZhY2UoaG9sZGVyLnN1cmZhY2UpIiwKICAgICJuZXciOiAiICAgIG92ZXJyaWRlIGZ1biBzdXJmYWNlQ3JlYXRlZChob2xkZXI6IFN1cmZhY2VIb2xkZXIpIHtcbiAgICAgICAgY2FuY2VsUGVuZGluZ0RldGFjaCgpXG4gICAgICAgIG93blN1cmZhY2UgPSBob2xkZXIuc3VyZmFjZVxuICAgICAgICBhdHRhY2hlZFN1cmZhY2UgPSBob2xkZXIuc3VyZmFjZVxuICAgICAgICBwbGF5ZXIuYXR0YWNoU3VyZmFjZShob2xkZXIuc3VyZmFjZSkiCiAgfSwKICB7CiAgICAib3AiOiAicmVwbGFjZSIsCiAgICAiZmlsZSI6ICJhcHAvc3JjL21haW4vamF2YS9kZS9zdHViZWJveC90di9wbGF5ZXIvTXB2VmlkZW9TdXJmYWNlLmt0IiwKICAgICJvbGQiOiAiICAgICAgICBzY2hlZHVsZURldGFjaChwbGF5ZXIpIiwKICAgICJuZXciOiAiICAgICAgICBzY2hlZHVsZURldGFjaChwbGF5ZXIsIG93blN1cmZhY2UpIgogIH0sCiAgewogICAgIm9wIjogInJlcGxhY2UiLAogICAgImZpbGUiOiAiYXBwL3NyYy9tYWluL2phdmEvZGUvc3R1YmVib3gvdHYvcGxheWVyL01wdlZpZGVvU3VyZmFjZS5rdCIsCiAgICAib2xkIjogIiAgICAgICAgcHJpdmF0ZSBmdW4gc2NoZWR1bGVEZXRhY2gocGxheWVyOiBTdHViZWJveFBsYXllcikge1xuICAgICAgICAgICAgcGVuZGluZ0RldGFjaD8ubGV0IHsgREVUQUNIX0hBTkRMRVIucmVtb3ZlQ2FsbGJhY2tzKGl0KSB9XG4gICAgICAgICAgICB2YWwgZGV0YWNoID0gUnVubmFibGUge1xuICAgICAgICAgICAgICAgIHBlbmRpbmdEZXRhY2ggPSBudWxsXG4gICAgICAgICAgICAgICAgcGxheWVyLmRldGFjaFN1cmZhY2UoKVxuICAgICAgICAgICAgfVxuICAgICAgICAgICAgcGVuZGluZ0RldGFjaCA9IGRldGFjaFxuICAgICAgICAgICAgREVUQUNIX0hBTkRMRVIucG9zdERlbGF5ZWQoZGV0YWNoLCBERVRBQ0hfREVMQVlfTVMpXG4gICAgICAgIH0iLAogICAgIm5ldyI6ICIgICAgICAgIC8qKiBUaGUgc3VyZmFjZSBtcHYgY3VycmVudGx5IHJlbmRlcnMgdG8sIGlmIGFueS4gQSBkZWxheWVkIGRldGFjaCBvbmx5IHJ1bnMgd2hpbGUgaXRzXG4gICAgICAgICAqICBkZXN0cm95ZWQgc3VyZmFjZSBpcyBzdGlsbCB0aGlzIG9uZTogd2hlbiBsZWF2aW5nIGZ1bGwgc2NyZWVuLCB0aGUgcHJldmlldyBzdXJmYWNlIGNhblxuICAgICAgICAgKiAgYmUgY3JlYXRlZCBhbmQgYXR0YWNoZWQgQkVGT1JFIHRoZSBmdWxsLXNjcmVlbiBzdXJmYWNlIGlzIGRlc3Ryb3llZCwgc28gdGhlIHBlbmRpbmdcbiAgICAgICAgICogIGRldGFjaCBtdXN0IG5vdCB0ZWFyIGRvd24gdGhlIG5ldyBzdXJmYWNlIDUwMCBtcyBsYXRlciAodGhhdCBsZWZ0IHByZXZpZXcgYXVkaW8gcGxheWluZ1xuICAgICAgICAgKiAgd2l0aCBubyBwaWN0dXJlIGV2ZXIgYWdhaW4gLSBtb3ZhYmxlIHZpZXdzIGFyZSBtb3ZlZCwgbmV2ZXIgcmUtY3JlYXRlZCkuICovXG4gICAgICAgIHByaXZhdGUgdmFyIGF0dGFjaGVkU3VyZmFjZTogU3VyZmFjZT8gPSBudWxsXG5cbiAgICAgICAgcHJpdmF0ZSBmdW4gc2NoZWR1bGVEZXRhY2gocGxheWVyOiBTdHViZWJveFBsYXllciwgZGVzdHJveWVkU3VyZmFjZTogU3VyZmFjZT8pIHtcbiAgICAgICAgICAgIHBlbmRpbmdEZXRhY2g/LmxldCB7IERFVEFDSF9IQU5ETEVSLnJlbW92ZUNhbGxiYWNrcyhpdCkgfVxuICAgICAgICAgICAgdmFsIGRldGFjaCA9IFJ1bm5hYmxlIHtcbiAgICAgICAgICAgICAgICBwZW5kaW5nRGV0YWNoID0gbnVsbFxuICAgICAgICAgICAgICAgIGlmIChhdHRhY2hlZFN1cmZhY2UgPT09IGRlc3Ryb3llZFN1cmZhY2UpIHtcbiAgICAgICAgICAgICAgICAgICAgYXR0YWNoZWRTdXJmYWNlID0gbnVsbFxuICAgICAgICAgICAgICAgICAgICBwbGF5ZXIuZGV0YWNoU3VyZmFjZSgpXG4gICAgICAgICAgICAgICAgfVxuICAgICAgICAgICAgfVxuICAgICAgICAgICAgcGVuZGluZ0RldGFjaCA9IGRldGFjaFxuICAgICAgICAgICAgREVUQUNIX0hBTkRMRVIucG9zdERlbGF5ZWQoZGV0YWNoLCBERVRBQ0hfREVMQVlfTVMpXG4gICAgICAgIH0iCiAgfSwKICB7CiAgICAib3AiOiAicmVwbGFjZSIsCiAgICAiZmlsZSI6ICJhcHAvc3JjL21haW4vamF2YS9kZS9zdHViZWJveC90di9mZWF0dXJlcy9lcGcvRXBnU2NyZWVuLmt0IiwKICAgICJvbGQiOiAib25FbnRlckNlbGwgPSB7XG4gICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgY3Vyc29yVGltZSA9IFN5c3RlbS5jdXJyZW50VGltZU1pbGxpcygpXG4gICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgaW5DZWxsTW9kZSA9IHRydWVcbiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBpZiAob2tQcmV2aWV3cyhjaGFubmVsKSkgbGl2ZVZtLm9uQ2hhbm5lbEZvY3VzZWQoY2hhbm5lbClcbiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIH0sIiwKICAgICJuZXciOiAib25FbnRlckNlbGwgPSB7XG4gICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgY3Vyc29yVGltZSA9IFN5c3RlbS5jdXJyZW50VGltZU1pbGxpcygpXG4gICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgaW5DZWxsTW9kZSA9IHRydWVcbiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIH0sIgogIH0sCiAgewogICAgIm9wIjogInJlcGxhY2UiLAogICAgImZpbGUiOiAiYXBwL3NyYy9tYWluL2phdmEvZGUvc3R1YmVib3gvdHYvZmVhdHVyZXMvc2V0dGluZ3MvU2V0dGluZ3NWaWV3TW9kZWwua3QiLAogICAgIm9sZCI6ICIgICAgdmFsIGxpdmVQcmV2aWV3T25PazogU3RhdGVGbG93PEJvb2xlYW4+ID0gc2V0dGluZ3MubGl2ZVByZXZpZXdPbk9rXG4gICAgICAgIC5zdGF0ZUluKHZpZXdNb2RlbFNjb3BlLCBTaGFyaW5nU3RhcnRlZC5FYWdlcmx5LCBmYWxzZSkiLAogICAgIm5ldyI6ICIgICAgdmFsIGxpdmVQcmV2aWV3T25PazogU3RhdGVGbG93PEJvb2xlYW4+ID0gc2V0dGluZ3MubGl2ZVByZXZpZXdPbk9rXG4gICAgICAgIC5zdGF0ZUluKHZpZXdNb2RlbFNjb3BlLCBTaGFyaW5nU3RhcnRlZC5FYWdlcmx5LCB0cnVlKSIKICB9LAogIHsKICAgICJvcCI6ICJyZXBsYWNlIiwKICAgICJmaWxlIjogImFwcC9zcmMvbWFpbi9qYXZhL2RlL3N0dWJlYm94L3R2L2ZlYXR1cmVzL2xpdmUvTGl2ZVZpZXdNb2RlbC5rdCIsCiAgICAib2xkIjogIiAgICB2YWwgbGl2ZVByZXZpZXdPbk9rOiBTdGF0ZUZsb3c8Qm9vbGVhbj4gPSBzZXR0aW5ncy5saXZlUHJldmlld09uT2tcbiAgICAgICAgLnN0YXRlSW4odmlld01vZGVsU2NvcGUsIFNoYXJpbmdTdGFydGVkLkVhZ2VybHksIGZhbHNlKSIsCiAgICAibmV3IjogIiAgICB2YWwgbGl2ZVByZXZpZXdPbk9rOiBTdGF0ZUZsb3c8Qm9vbGVhbj4gPSBzZXR0aW5ncy5saXZlUHJldmlld09uT2tcbiAgICAgICAgLnN0YXRlSW4odmlld01vZGVsU2NvcGUsIFNoYXJpbmdTdGFydGVkLkVhZ2VybHksIHRydWUpIgogIH0sCiAgewogICAgIm9wIjogInJlcGxhY2UiLAogICAgImZpbGUiOiAiZ3JhZGxlL2xpYnMudmVyc2lvbnMudG9tbCIsCiAgICAib2xkIjogInN0dWJlYm94Q29yZSA9IFwiMS4zLjVcIiIsCiAgICAibmV3IjogInN0dWJlYm94Q29yZSA9IFwiMS4zLjZcIiIKICB9Cl0="))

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
