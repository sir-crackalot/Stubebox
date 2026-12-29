#!/usr/bin/env python3
"""Trailer playback must stop a docked stream (Live TV / VOD).

Backing out of the fullscreen player docks the stream into the
preview strip and keeps it playing across window switches. The
in-app trailer (Home hero/menu, Movies, Series) only stopped the
hero preview, so the docked stream kept playing behind the
TrailerPlayerScreen WebView. TrailerPlayerContent now invokes
the shell stop (ShellViewModel.leavePlayback, the same full stop
the sleep timer and profile gate use: progress is saved, the
player and previews stop) as soon as the trailer opens.

Run in the App repo (~/stubebox-upload/Stubebox):
  python3 apply_trailer_stop.py [--check]
Idempotent. Verify SHA-256 before running.
"""
import base64, json, sys
from pathlib import Path

OPS = json.loads(base64.b64decode("W3sib3AiOiJyZXBsYWNlIiwiZmlsZSI6ImFwcC9zcmMvbWFpbi9qYXZhL2RlL3N0dWJlYm94L3R2L3VpL2NvbXBvbmVudHMvVHJhaWxlclBsYXllclNjcmVlbi5rdCIsIm9sZCI6ImltcG9ydCBkZS5zdHViZWJveC50di5CdWlsZENvbmZpZ1xuaW1wb3J0IGRlLnN0dWJlYm94LnR2LlJcbiIsIm5ldyI6ImltcG9ydCBkZS5zdHViZWJveC50di5CdWlsZENvbmZpZ1xuaW1wb3J0IGRlLnN0dWJlYm94LnR2LlJcbmltcG9ydCBkZS5zdHViZWJveC50di5mZWF0dXJlcy5zaGVsbC5TaGVsbFZpZXdNb2RlbFxuaW1wb3J0IG9yZy5rb2luLmFuZHJvaWR4LmNvbXBvc2Uua29pblZpZXdNb2RlbFxuIn0seyJvcCI6InJlcGxhY2UiLCJmaWxlIjoiYXBwL3NyYy9tYWluL2phdmEvZGUvc3R1YmVib3gvdHYvdWkvY29tcG9uZW50cy9UcmFpbGVyUGxheWVyU2NyZWVuLmt0Iiwib2xkIjoicHJpdmF0ZSBmdW4gVHJhaWxlclBsYXllckNvbnRlbnQodmlkZW9LZXk6IFN0cmluZywgdGl0bGU6IFN0cmluZz8sIG9uRXhpdDogKCkgLT4gVW5pdCkge1xuICAgIHZhbCBjb250ZXh0ID0gTG9jYWxDb250ZXh0LmN1cnJlbnRcbiIsIm5ldyI6InByaXZhdGUgZnVuIFRyYWlsZXJQbGF5ZXJDb250ZW50KHZpZGVvS2V5OiBTdHJpbmcsIHRpdGxlOiBTdHJpbmc/LCBvbkV4aXQ6ICgpIC0+IFVuaXQpIHtcbiAgICB2YWwgY29udGV4dCA9IExvY2FsQ29udGV4dC5jdXJyZW50XG4gICAgLy8gQSBkb2NrZWQgc3RyZWFtIChMaXZlIFRWIG9yIFZPRCkga2VlcHMgcGxheWluZyBhY3Jvc3Mgd2luZG93IHN3aXRjaGVzIGJ5IGRlc2lnbiwgc28gaXQgaGFzXG4gICAgLy8gdG8gYmUgc3RvcHBlZCBleHBsaWNpdGx5IG9yIGl0IHBsYXlzIG9uIGJlaGluZCB0aGUgdHJhaWxlci4gVGhlIHNoZWxsIHN0b3AgaXMgdGhlIHNhbWUgZnVsbFxuICAgIC8vIHN0b3AgdGhlIHNsZWVwIHRpbWVyIGFuZCB0aGUgcHJvZmlsZSBnYXRlIHVzZSAocHJvZ3Jlc3Mgc2F2ZWQgZmlyc3QsIHRoZW4gdGhlIHBsYXllciBzdG9wcykuXG4gICAgdmFsIHNoZWxsVm0gPSBrb2luVmlld01vZGVsPFNoZWxsVmlld01vZGVsPigpXG4gICAgTGF1bmNoZWRFZmZlY3QoVW5pdCkgeyBzaGVsbFZtLmxlYXZlUGxheWJhY2s/Lmludm9rZSgpIH1cbiJ9XQ=="))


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
