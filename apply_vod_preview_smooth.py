#!/usr/bin/env python3
"""Stop the VOD preview hitch on every window change.

Cause: the preview surface moves between slots (top strip <-> Movies /
Series header <-> details window) on every window change. Moving meant
disposing the old SurfaceView and creating a new one: surfaceDestroyed
called detachSurface(), which tears down mpv's video output and blocks
the main thread waiting for it (up to 2.5 s) — the audible/visible
restart on each switch. Live (ExoPlayer) just swaps surfaces, which is
why it never hitched.

Fix, two parts:
- The VOD preview strip is now movableContentOf: Compose moves the same
  nodes (surface view included) between slots instead of disposing and
  recreating the mount.
- MpvVideoSurface defers the detach by 500 ms; a replacement surface
  created in the same frame cancels it, so mpv swaps surfaces with audio
  uninterrupted. A surface that truly goes away still detaches.

Run in the App repo (~/stubebox-upload/Stubebox):
  python3 apply_vod_preview_smooth.py [--check]
Idempotent. Verify SHA-256 before running.
"""
import base64, json, sys
from pathlib import Path

OPS = json.loads(base64.b64decode("WwogewogICJvcCI6ICJyZXBsYWNlIiwKICAiZmlsZSI6ICJhcHAvc3JjL21haW4vamF2YS9kZS9zdHViZWJveC90di9wbGF5ZXIvTXB2VmlkZW9TdXJmYWNlLmt0IiwKICAib2xkIjogIiAgICBvdmVycmlkZSBmdW4gc3VyZmFjZUNyZWF0ZWQoaG9sZGVyOiBTdXJmYWNlSG9sZGVyKSB7XG4gICAgICAgIHBsYXllci5hdHRhY2hTdXJmYWNlKGhvbGRlci5zdXJmYWNlKVxuICAgICAgICBpZiAocGVuZGluZ0ZwcyA+IDBmKSBhcHBseVZpZGVvRnJhbWVSYXRlKHBlbmRpbmdGcHMpIC8vIHJlLWFzc2VydCBhZnRlciBhIHN1cmZhY2UgcmVjcmVhdGVcbiAgICB9IiwKICAibmV3IjogIiAgICBvdmVycmlkZSBmdW4gc3VyZmFjZUNyZWF0ZWQoaG9sZGVyOiBTdXJmYWNlSG9sZGVyKSB7XG4gICAgICAgIGNhbmNlbFBlbmRpbmdEZXRhY2goKVxuICAgICAgICBwbGF5ZXIuYXR0YWNoU3VyZmFjZShob2xkZXIuc3VyZmFjZSlcbiAgICAgICAgaWYgKHBlbmRpbmdGcHMgPiAwZikgYXBwbHlWaWRlb0ZyYW1lUmF0ZShwZW5kaW5nRnBzKSAvLyByZS1hc3NlcnQgYWZ0ZXIgYSBzdXJmYWNlIHJlY3JlYXRlXG4gICAgfSIKIH0sCiB7CiAgIm9wIjogInJlcGxhY2UiLAogICJmaWxlIjogImFwcC9zcmMvbWFpbi9qYXZhL2RlL3N0dWJlYm94L3R2L3BsYXllci9NcHZWaWRlb1N1cmZhY2Uua3QiLAogICJvbGQiOiAiICAgIG92ZXJyaWRlIGZ1biBzdXJmYWNlRGVzdHJveWVkKGhvbGRlcjogU3VyZmFjZUhvbGRlcikge1xuICAgICAgICBwbGF5ZXIuZGV0YWNoU3VyZmFjZSgpXG4gICAgfSIsCiAgIm5ldyI6ICIgICAgb3ZlcnJpZGUgZnVuIHN1cmZhY2VEZXN0cm95ZWQoaG9sZGVyOiBTdXJmYWNlSG9sZGVyKSB7XG4gICAgICAgIC8vIFdpbmRvdyBjaGFuZ2VzIG1vdmUgdGhlIHByZXZpZXcgYmV0d2VlbiBzbG90czogdGhlIG9sZCB2aWV3IGlzIGRlc3Ryb3llZCBhbmQgaXRzXG4gICAgICAgIC8vIHJlcGxhY2VtZW50IGNyZWF0ZWQgaW4gdGhlIHNhbWUgZnJhbWUuIERldGFjaGluZyByaWdodCBhd2F5IHRlYXJzIGRvd24gbXB2J3MgdmlkZW9cbiAgICAgICAgLy8gb3V0cHV0IChhbmQgYmxvY2tzIHRoZSBtYWluIHRocmVhZCB3YWl0aW5nIGZvciBpdCkgZm9yIGEgc3VyZmFjZSB0aGF0IGlzIHJlcGxhY2VkXG4gICAgICAgIC8vIGF0IG9uY2Ug4oCUIHRoZSBhdWRpYmxlIGhpdGNoIG9uIGV2ZXJ5IHdpbmRvdyBjaGFuZ2UuIERlZmVyIGl0IGluc3RlYWQ7IHRoZVxuICAgICAgICAvLyByZXBsYWNlbWVudCdzIHN1cmZhY2VDcmVhdGVkIGNhbmNlbHMgdGhlIHBlbmRpbmcgZGV0YWNoIGFuZCBtcHYganVzdCBzd2FwcyBzdXJmYWNlcyxcbiAgICAgICAgLy8gd2l0aCBhdWRpbyBuZXZlciBzdG9wcGluZy4gQSBzdXJmYWNlIHRoYXQgdHJ1bHkgZ29lcyBhd2F5IHN0aWxsIGRldGFjaGVzLCA1MDAgbXMgb24uXG4gICAgICAgIHNjaGVkdWxlRGV0YWNoKHBsYXllcilcbiAgICB9XG5cbiAgICBjb21wYW5pb24gb2JqZWN0IHtcbiAgICAgICAgcHJpdmF0ZSB2YWwgREVUQUNIX0hBTkRMRVIgPSBhbmRyb2lkLm9zLkhhbmRsZXIoYW5kcm9pZC5vcy5Mb29wZXIuZ2V0TWFpbkxvb3BlcigpKVxuICAgICAgICBwcml2YXRlIGNvbnN0IHZhbCBERVRBQ0hfREVMQVlfTVMgPSA1MDBMXG4gICAgICAgIHByaXZhdGUgdmFyIHBlbmRpbmdEZXRhY2g6IFJ1bm5hYmxlPyA9IG51bGxcblxuICAgICAgICBwcml2YXRlIGZ1biBzY2hlZHVsZURldGFjaChwbGF5ZXI6IFN0dWJlYm94UGxheWVyKSB7XG4gICAgICAgICAgICBwZW5kaW5nRGV0YWNoPy5sZXQgeyBERVRBQ0hfSEFORExFUi5yZW1vdmVDYWxsYmFja3MoaXQpIH1cbiAgICAgICAgICAgIHZhbCBkZXRhY2ggPSBSdW5uYWJsZSB7XG4gICAgICAgICAgICAgICAgcGVuZGluZ0RldGFjaCA9IG51bGxcbiAgICAgICAgICAgICAgICBwbGF5ZXIuZGV0YWNoU3VyZmFjZSgpXG4gICAgICAgICAgICB9XG4gICAgICAgICAgICBwZW5kaW5nRGV0YWNoID0gZGV0YWNoXG4gICAgICAgICAgICBERVRBQ0hfSEFORExFUi5wb3N0RGVsYXllZChkZXRhY2gsIERFVEFDSF9ERUxBWV9NUylcbiAgICAgICAgfVxuXG4gICAgICAgIHByaXZhdGUgZnVuIGNhbmNlbFBlbmRpbmdEZXRhY2goKSB7XG4gICAgICAgICAgICBwZW5kaW5nRGV0YWNoPy5sZXQgeyBERVRBQ0hfSEFORExFUi5yZW1vdmVDYWxsYmFja3MoaXQpIH1cbiAgICAgICAgICAgIHBlbmRpbmdEZXRhY2ggPSBudWxsXG4gICAgICAgIH1cbiAgICB9IgogfSwKIHsKICAib3AiOiAicmVwbGFjZSIsCiAgImZpbGUiOiAiYXBwL3NyYy9tYWluL2phdmEvZGUvc3R1YmVib3gvdHYvZmVhdHVyZXMvc2hlbGwvU3R1YmVib3hTaGVsbC5rdCIsCiAgIm9sZCI6ICIgICAgICAgICAgICAgICAgaWYgKHNob3dWb2RQcmV2aWV3ICYmICFpbmxpbmVWb2RBY3RpdmUgJiYgc2VsZWN0ZWRTZWN0aW9uICE9IE1haW5TZWN0aW9uLkxJVkVfVFYgJiYgc2VsZWN0ZWRTZWN0aW9uICE9IE1haW5TZWN0aW9uLkVQRykgeyIsCiAgIm5ldyI6ICIgICAgICAgICAgICAgICAgLy8gT25lIG1vdmFibGUgVk9EIHByZXZpZXcgc3RyaXA6IENvbXBvc2UgbW92ZXMgdGhlIHNhbWUgbm9kZXMgKHRoZSBzdXJmYWNlIHZpZXdcbiAgICAgICAgICAgICAgICAvLyBpbmNsdWRlZCkgYmV0d2VlbiB0aGUgdG9wIHN0cmlwIGFuZCB0aGUgTW92aWVzL1Nlcmllcy9kZXRhaWxzIHNsb3RzIGluc3RlYWQgb2ZcbiAgICAgICAgICAgICAgICAvLyBkaXNwb3Npbmcgb25lIG1vdW50IGFuZCBjcmVhdGluZyB0aGUgbmV4dCwgd2hpY2ggdG9yZSBtcHYncyBzdXJmYWNlIGRvd24gYW5kXG4gICAgICAgICAgICAgICAgLy8gYmFjayB1cCBvbiBldmVyeSB3aW5kb3cgY2hhbmdlLlxuICAgICAgICAgICAgICAgIHZhbCB2b2RQcmV2aWV3U3RyaXAgPSBhbmRyb2lkeC5jb21wb3NlLnJ1bnRpbWUubW92YWJsZUNvbnRlbnRPZiB7IHN0cmlwTW9kaWZpZXI6IE1vZGlmaWVyIC0+XG4gICAgICAgICAgICAgICAgICAgIGRlLnN0dWJlYm94LnR2LmZlYXR1cmVzLmxpdmUuVm9kUHJldmlld1N0cmlwKFxuICAgICAgICAgICAgICAgICAgICAgICAgcGxheWVyID0gcGxheWVyLFxuICAgICAgICAgICAgICAgICAgICAgICAgZW5naW5lID0gbXB2RW5naW5lLFxuICAgICAgICAgICAgICAgICAgICAgICAgb25FeHBhbmQgPSBleHBhbmRQbGF5ZXIsXG4gICAgICAgICAgICAgICAgICAgICAgICBvbkNsb3NlID0gZXhpdFBsYXllcixcbiAgICAgICAgICAgICAgICAgICAgICAgIGVudHJ5Rm9jdXNSZXF1ZXN0ZXIgPSBwcmV2aWV3RW50cnlGb2N1cyxcbiAgICAgICAgICAgICAgICAgICAgICAgIG9uQmFjayA9IHsgcnVuQ2F0Y2hpbmcgeyBzaGVsbENvbnRlbnRGb2N1cy5yZXF1ZXN0Rm9jdXMoKSB9IH0sXG4gICAgICAgICAgICAgICAgICAgICAgICBtb2RpZmllciA9IHN0cmlwTW9kaWZpZXIsXG4gICAgICAgICAgICAgICAgICAgIClcbiAgICAgICAgICAgICAgICB9XG4gICAgICAgICAgICAgICAgaWYgKHNob3dWb2RQcmV2aWV3ICYmICFpbmxpbmVWb2RBY3RpdmUgJiYgc2VsZWN0ZWRTZWN0aW9uICE9IE1haW5TZWN0aW9uLkxJVkVfVFYgJiYgc2VsZWN0ZWRTZWN0aW9uICE9IE1haW5TZWN0aW9uLkVQRykgeyIKIH0sCiB7CiAgIm9wIjogInJlcGxhY2UiLAogICJmaWxlIjogImFwcC9zcmMvbWFpbi9qYXZhL2RlL3N0dWJlYm94L3R2L2ZlYXR1cmVzL3NoZWxsL1N0dWJlYm94U2hlbGwua3QiLAogICJvbGQiOiAiICAgICAgICAgICAgICAgIGlmIChzaG93Vm9kUHJldmlldyAmJiAhaW5saW5lVm9kQWN0aXZlICYmIHNlbGVjdGVkU2VjdGlvbiAhPSBNYWluU2VjdGlvbi5MSVZFX1RWICYmIHNlbGVjdGVkU2VjdGlvbiAhPSBNYWluU2VjdGlvbi5FUEcpIHtcbiAgICAgICAgICAgICAgICAgICAgZGUuc3R1YmVib3gudHYuZmVhdHVyZXMubGl2ZS5Wb2RQcmV2aWV3U3RyaXAoXG4gICAgICAgICAgICAgICAgICAgICAgICBwbGF5ZXIgPSBwbGF5ZXIsXG4gICAgICAgICAgICAgICAgICAgICAgICBlbmdpbmUgPSBtcHZFbmdpbmUsXG4gICAgICAgICAgICAgICAgICAgICAgICBvbkV4cGFuZCA9IGV4cGFuZFBsYXllcixcbiAgICAgICAgICAgICAgICAgICAgICAgIG9uQ2xvc2UgPSBleGl0UGxheWVyLFxuICAgICAgICAgICAgICAgICAgICAgICAgZW50cnlGb2N1c1JlcXVlc3RlciA9IHByZXZpZXdFbnRyeUZvY3VzLFxuICAgICAgICAgICAgICAgICAgICAgICAgb25CYWNrID0geyBydW5DYXRjaGluZyB7IHNoZWxsQ29udGVudEZvY3VzLnJlcXVlc3RGb2N1cygpIH0gfSxcbiAgICAgICAgICAgICAgICAgICAgICAgIG1vZGlmaWVyID0gTW9kaWZpZXIuZmlsbE1heFdpZHRoKCkucGFkZGluZyhcbiAgICAgICAgICAgICAgICAgICAgICAgICAgICBzdGFydCA9IChpZiAobmF2U3R5bGUgPT0gZGUuc3R1YmVib3gudHYuY29yZS5zZXR0aW5ncy5TZXR0aW5nc1JlcG9zaXRvcnkuTmF2U3R5bGUuRE9DS0VEKSBkZS5zdHViZWJveC50di5mZWF0dXJlcy5zaGVsbC5jb21wb25lbnRzLnJhaWxEb2NrZWRSZXNlcnZlKG5hdlNpemUpIGVsc2UgMC5kcCkgKyA2NC5tcHgsXG4gICAgICAgICAgICAgICAgICAgICAgICAgICAgZW5kID0gNjQubXB4LFxuICAgICAgICAgICAgICAgICAgICAgICAgICAgIHRvcCA9IDEyMC5tcHgsXG4gICAgICAgICAgICAgICAgICAgICAgICAgICAgYm90dG9tID0gMTIubXB4LFxuICAgICAgICAgICAgICAgICAgICAgICAgKS5vbkZvY3VzQ2hhbmdlZCB7IHByZXZpZXdIYXNGb2N1cyA9IGl0Lmhhc0ZvY3VzIH0sXG4gICAgICAgICAgICAgICAgICAgIClcbiAgICAgICAgICAgICAgICB9IiwKICAibmV3IjogIiAgICAgICAgICAgICAgICBpZiAoc2hvd1ZvZFByZXZpZXcgJiYgIWlubGluZVZvZEFjdGl2ZSAmJiBzZWxlY3RlZFNlY3Rpb24gIT0gTWFpblNlY3Rpb24uTElWRV9UViAmJiBzZWxlY3RlZFNlY3Rpb24gIT0gTWFpblNlY3Rpb24uRVBHKSB7XG4gICAgICAgICAgICAgICAgICAgIHZvZFByZXZpZXdTdHJpcChcbiAgICAgICAgICAgICAgICAgICAgICAgIE1vZGlmaWVyLmZpbGxNYXhXaWR0aCgpLnBhZGRpbmcoXG4gICAgICAgICAgICAgICAgICAgICAgICAgICAgc3RhcnQgPSAoaWYgKG5hdlN0eWxlID09IGRlLnN0dWJlYm94LnR2LmNvcmUuc2V0dGluZ3MuU2V0dGluZ3NSZXBvc2l0b3J5Lk5hdlN0eWxlLkRPQ0tFRCkgZGUuc3R1YmVib3gudHYuZmVhdHVyZXMuc2hlbGwuY29tcG9uZW50cy5yYWlsRG9ja2VkUmVzZXJ2ZShuYXZTaXplKSBlbHNlIDAuZHApICsgNjQubXB4LFxuICAgICAgICAgICAgICAgICAgICAgICAgICAgIGVuZCA9IDY0Lm1weCxcbiAgICAgICAgICAgICAgICAgICAgICAgICAgICB0b3AgPSAxMjAubXB4LFxuICAgICAgICAgICAgICAgICAgICAgICAgICAgIGJvdHRvbSA9IDEyLm1weCxcbiAgICAgICAgICAgICAgICAgICAgICAgICkub25Gb2N1c0NoYW5nZWQgeyBwcmV2aWV3SGFzRm9jdXMgPSBpdC5oYXNGb2N1cyB9LFxuICAgICAgICAgICAgICAgICAgICApXG4gICAgICAgICAgICAgICAgfSIKIH0sCiB7CiAgIm9wIjogInJlcGxhY2UiLAogICJmaWxlIjogImFwcC9zcmMvbWFpbi9qYXZhL2RlL3N0dWJlYm94L3R2L2ZlYXR1cmVzL3NoZWxsL1N0dWJlYm94U2hlbGwua3QiLAogICJvbGQiOiAiICAgICAgICAgICAgICAgICAgICAgICAgICAgIGlmICh2b2RQcmV2aWV3QWN0aXZlKSB7XG4gICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIGRlLnN0dWJlYm94LnR2LmZlYXR1cmVzLmxpdmUuVm9kUHJldmlld1N0cmlwKFxuICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgcGxheWVyID0gcGxheWVyLFxuICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgZW5naW5lID0gbXB2RW5naW5lLFxuICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgb25FeHBhbmQgPSBleHBhbmRQbGF5ZXIsXG4gICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBvbkNsb3NlID0gZXhpdFBsYXllcixcbiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIGVudHJ5Rm9jdXNSZXF1ZXN0ZXIgPSBwcmV2aWV3RW50cnlGb2N1cyxcbiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIG9uQmFjayA9IHsgcnVuQ2F0Y2hpbmcgeyBzaGVsbENvbnRlbnRGb2N1cy5yZXF1ZXN0Rm9jdXMoKSB9IH0sXG4gICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBtb2RpZmllciA9IE1vZGlmaWVyLmZpbGxNYXhTaXplKCkub25Gb2N1c0NoYW5nZWQgeyBwcmV2aWV3SGFzRm9jdXMgPSBpdC5oYXNGb2N1cyB9LFxuICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICApXG4gICAgICAgICAgICAgICAgICAgICAgICAgICAgfSBlbHNlIGlmIChpbmxpbmVMaXZlRG9jaykgeyIsCiAgIm5ldyI6ICIgICAgICAgICAgICAgICAgICAgICAgICAgICAgaWYgKHZvZFByZXZpZXdBY3RpdmUpIHtcbiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgdm9kUHJldmlld1N0cmlwKE1vZGlmaWVyLmZpbGxNYXhTaXplKCkub25Gb2N1c0NoYW5nZWQgeyBwcmV2aWV3SGFzRm9jdXMgPSBpdC5oYXNGb2N1cyB9KVxuICAgICAgICAgICAgICAgICAgICAgICAgICAgIH0gZWxzZSBpZiAoaW5saW5lTGl2ZURvY2spIHsiCiB9Cl0="))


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
