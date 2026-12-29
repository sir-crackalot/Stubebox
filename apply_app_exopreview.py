#!/usr/bin/env python3
"""
App: the preview pane/guide mounts the surface of the engine that is actually previewing. liveOnExo only means "a full-screen tune is on Exo" (always false while browsing), so the pane mounted the idle mpv surface while Exo previewed without a surface - black preview until the first full-screen promotion flipped the flag. exoPreview (liveOnExo or engine LOADING/PLAYING) drives the mount instead; the mpv docked case (Exo idle) keeps its mpv surface. Builds on the mitmounten patch. No new string literals. Run inside the Stubebox repo (feature/kodi):
  cd ~/stubebox-upload/Stubebox
  python3 apply_app_exopreview.py [--check]
Idempotent. Verify SHA-256 before running.
"""
import base64, json, sys
from pathlib import Path

OPS = json.loads(base64.b64decode("WwogIHsKICAgICJvcCI6ICJyZXBsYWNlIiwKICAgICJmaWxlIjogImFwcC9zcmMvbWFpbi9qYXZhL2RlL3N0dWJlYm94L3R2L2ZlYXR1cmVzL2xpdmUvTGl2ZVN0YWdlLmt0IiwKICAgICJvbGQiOiAiICAgICAgICBwcmV2aWV3U3RhdGUgIT0gZGUuc3R1YmVib3gudHYucGxheWVyLkxpdmVQcmV2aWV3RW5naW5lLlN0YXRlLklETEUpIHx8IHZvZEFjdGl2ZSIsCiAgICAibmV3IjogIiAgICAgICAgcHJldmlld1N0YXRlICE9IGRlLnN0dWJlYm94LnR2LnBsYXllci5MaXZlUHJldmlld0VuZ2luZS5TdGF0ZS5JRExFKSB8fCB2b2RBY3RpdmVcbiAgICAvLyBsaXZlT25FeG8gaGVpc3N0IG51cjogZGVyIFZPTExCSUxELVR1bmUgbGFldWZ0IGF1ZiBFeG8gKGluIGRlciBWb3JzY2hhdSBpbW1lciBmYWxzZSkuXG4gICAgLy8gRGllIFZvcnNjaGF1IHNlbGJzdCBsYWV1ZnQgaW1tZXIgYXVmIEV4byAtIGRpZSBTdXJmYWNlIGZvbGd0IGFsc28gZGVtIEVuZ2luZS1adXN0YW5kLFxuICAgIC8vIHNvbnN0IG1vdW50ZXQgZGllIFBhbmUgZGllIGlkbGUgbXB2LVN1cmZhY2UgdW5kIEV4byBzcGllbHQgb2huZSBTdXJmYWNlIChzY2h3YXJ6KS5cbiAgICB2YWwgZXhvUHJldmlldyA9IGxpdmVPbkV4byB8fCAocHJldmlld1N0YXRlICE9IGRlLnN0dWJlYm94LnR2LnBsYXllci5MaXZlUHJldmlld0VuZ2luZS5TdGF0ZS5JRExFICYmIHByZXZpZXdTdGF0ZSAhPSBkZS5zdHViZWJveC50di5wbGF5ZXIuTGl2ZVByZXZpZXdFbmdpbmUuU3RhdGUuRVJST1IpIgogIH0sCiAgewogICAgIm9wIjogInJlcGxhY2UiLAogICAgImZpbGUiOiAiYXBwL3NyYy9tYWluL2phdmEvZGUvc3R1YmVib3gvdHYvZmVhdHVyZXMvbGl2ZS9MaXZlU3RhZ2Uua3QiLAogICAgIm9sZCI6ICIgICAgICAgICAgICAgICAgaWYgKGxpdmVPbkV4bykgZGUuc3R1YmVib3gudHYucGxheWVyLkV4b1ByZXZpZXdTdXJmYWNlKGVuZ2luZSA9IHByZXZpZXdFbmdpbmUsIG1vZGlmaWVyID0gTW9kaWZpZXIuZmlsbE1heFNpemUoKSlcbiAgICAgICAgICAgICAgICBpZiAoc2hvd1ZpZGVvICYmICFsaXZlT25FeG8gJiYgbXB2UGxheWVyICE9IG51bGwpIGRlLnN0dWJlYm94LnR2LnBsYXllci5NcHZWaWRlb1N1cmZhY2UocGxheWVyID0gbXB2UGxheWVyLCBtb2RpZmllciA9IE1vZGlmaWVyLmZpbGxNYXhTaXplKCkpIiwKICAgICJuZXciOiAiICAgICAgICAgICAgICAgIGlmIChleG9QcmV2aWV3KSBkZS5zdHViZWJveC50di5wbGF5ZXIuRXhvUHJldmlld1N1cmZhY2UoZW5naW5lID0gcHJldmlld0VuZ2luZSwgbW9kaWZpZXIgPSBNb2RpZmllci5maWxsTWF4U2l6ZSgpKVxuICAgICAgICAgICAgICAgIGlmIChzaG93VmlkZW8gJiYgIWV4b1ByZXZpZXcgJiYgbXB2UGxheWVyICE9IG51bGwpIGRlLnN0dWJlYm94LnR2LnBsYXllci5NcHZWaWRlb1N1cmZhY2UocGxheWVyID0gbXB2UGxheWVyLCBtb2RpZmllciA9IE1vZGlmaWVyLmZpbGxNYXhTaXplKCkpIgogIH0sCiAgewogICAgIm9wIjogInJlcGxhY2UiLAogICAgImZpbGUiOiAiYXBwL3NyYy9tYWluL2phdmEvZGUvc3R1YmVib3gvdHYvZmVhdHVyZXMvZXBnL0d1aWRlU3RhZ2Uua3QiLAogICAgIm9sZCI6ICIgICAgICAgIHByZXZpZXdTdGF0ZSAhPSBkZS5zdHViZWJveC50di5wbGF5ZXIuTGl2ZVByZXZpZXdFbmdpbmUuU3RhdGUuSURMRSkgfHwgdm9kQWN0aXZlIiwKICAgICJuZXciOiAiICAgICAgICBwcmV2aWV3U3RhdGUgIT0gZGUuc3R1YmVib3gudHYucGxheWVyLkxpdmVQcmV2aWV3RW5naW5lLlN0YXRlLklETEUpIHx8IHZvZEFjdGl2ZVxuICAgIC8vIFdpZSBpbiBkZXIgTGl2ZVN0YWdlUGFuZTogbGl2ZU9uRXhvIGlzdCBpbiBkZXIgVm9yc2NoYXUgaW1tZXIgZmFsc2UsIGRpZSBTdXJmYWNlIGZvbGd0IGRlbSBFbmdpbmUtWnVzdGFuZC5cbiAgICB2YWwgZXhvUHJldmlldyA9IGxpdmVPbkV4byB8fCAocHJldmlld1N0YXRlICE9IGRlLnN0dWJlYm94LnR2LnBsYXllci5MaXZlUHJldmlld0VuZ2luZS5TdGF0ZS5JRExFICYmIHByZXZpZXdTdGF0ZSAhPSBkZS5zdHViZWJveC50di5wbGF5ZXIuTGl2ZVByZXZpZXdFbmdpbmUuU3RhdGUuRVJST1IpIgogIH0sCiAgewogICAgIm9wIjogInJlcGxhY2UiLAogICAgImZpbGUiOiAiYXBwL3NyYy9tYWluL2phdmEvZGUvc3R1YmVib3gvdHYvZmVhdHVyZXMvZXBnL0d1aWRlU3RhZ2Uua3QiLAogICAgIm9sZCI6ICIgICAgICAgICAgICBpZiAobGl2ZU9uRXhvKSBkZS5zdHViZWJveC50di5wbGF5ZXIuRXhvUHJldmlld1N1cmZhY2UoZW5naW5lID0gcHJldmlld0VuZ2luZSwgbW9kaWZpZXIgPSBNb2RpZmllci5maWxsTWF4U2l6ZSgpKVxuICAgICAgICAgICAgaWYgKHNob3dWaWRlbyAmJiAhbGl2ZU9uRXhvICYmIG1wdlBsYXllciAhPSBudWxsKSBkZS5zdHViZWJveC50di5wbGF5ZXIuTXB2VmlkZW9TdXJmYWNlKHBsYXllciA9IG1wdlBsYXllciwgbW9kaWZpZXIgPSBNb2RpZmllci5maWxsTWF4U2l6ZSgpKSIsCiAgICAibmV3IjogIiAgICAgICAgICAgIGlmIChleG9QcmV2aWV3KSBkZS5zdHViZWJveC50di5wbGF5ZXIuRXhvUHJldmlld1N1cmZhY2UoZW5naW5lID0gcHJldmlld0VuZ2luZSwgbW9kaWZpZXIgPSBNb2RpZmllci5maWxsTWF4U2l6ZSgpKVxuICAgICAgICAgICAgaWYgKHNob3dWaWRlbyAmJiAhZXhvUHJldmlldyAmJiBtcHZQbGF5ZXIgIT0gbnVsbCkgZGUuc3R1YmVib3gudHYucGxheWVyLk1wdlZpZGVvU3VyZmFjZShwbGF5ZXIgPSBtcHZQbGF5ZXIsIG1vZGlmaWVyID0gTW9kaWZpZXIuZmlsbE1heFNpemUoKSkiCiAgfQpd"))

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
