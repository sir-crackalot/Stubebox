#!/usr/bin/env python3
"""App follow-up to core 1.3.7: OK on the playing channel expands from the dock.

While a live channel is docked in the preview strip/pane, OK on a row used to
zap inside the dock (stay docked) — also when the row was the channel already
playing, so a second OK never opened full screen. LiveScreen now reports
whether the OK hit the channel already in the pane (expand), and openFullscreen
honours it; zapping a different channel while docked still stays docked.
Explicit Watch actions in the programme dialogs always expand.
Also pins stubeboxCore to 1.3.7 (mpv vo reinitialise on surface swap).
Run inside the Stubebox repo (feature/kodi), AFTER core 1.3.7 is published:
  cd ~/stubebox-upload/Stubebox
  python3 apply_app_137.py [--check]
Idempotent. Verify SHA-256 before running.
"""
import base64, json, sys
from pathlib import Path

OPS = json.loads(base64.b64decode("WwogIHsKICAgICJvcCI6ICJyZXBsYWNlIiwKICAgICJmaWxlIjogImFwcC9zcmMvbWFpbi9qYXZhL2RlL3N0dWJlYm94L3R2L2ZlYXR1cmVzL2xpdmUvTGl2ZVNjcmVlbi5rdCIsCiAgICAib2xkIjogIiAgICBvbkZ1bGxzY3JlZW46ICgpIC0+IFVuaXQsIiwKICAgICJuZXciOiAiICAgIG9uRnVsbHNjcmVlbjogKGZvcmNlRnVsbHNjcmVlbjogQm9vbGVhbikgLT4gVW5pdCwiCiAgfSwKICB7CiAgICAib3AiOiAicmVwbGFjZSIsCiAgICAiZmlsZSI6ICJhcHAvc3JjL21haW4vamF2YS9kZS9zdHViZWJveC90di9mZWF0dXJlcy9saXZlL0xpdmVTY3JlZW4ua3QiLAogICAgIm9sZCI6ICIgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIE9rQWN0aW9uLldBVENIIC0+IHtcbiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIHZtLndhdGNoRnVsbHNjcmVlbihjaGFubmVsLCBjaGFubmVscy5pdGVtU25hcHNob3RMaXN0Lml0ZW1zLmZpbHRlck5vdE51bGwoKSlcbiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIGlmICghZXh0ZXJuYWxQbGF5ZXJPbikgb25GdWxsc2NyZWVuKClcbiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgfSIsCiAgICAibmV3IjogIiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgT2tBY3Rpb24uV0FUQ0ggLT4ge1xuICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgLy8gT0sgb24gdGhlIGNoYW5uZWwgYWxyZWFkeSBwbGF5aW5nIGluIHRoZSBwYW5lL2RvY2sgZXhwYW5kcyB0byBmdWxsXG4gICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAvLyBzY3JlZW4gZXZlbiB3aGlsZSBkb2NrZWQ7IGEgZGlmZmVyZW50IGNoYW5uZWwgemFwcyBpbnNpZGUgdGhlIGRvY2suXG4gICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICB2YWwgZXhwYW5kID0gcGFuZUNoYW5uZWw/LmlkID09IGNoYW5uZWwuaWRcbiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIHZtLndhdGNoRnVsbHNjcmVlbihjaGFubmVsLCBjaGFubmVscy5pdGVtU25hcHNob3RMaXN0Lml0ZW1zLmZpbHRlck5vdE51bGwoKSlcbiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIGlmICghZXh0ZXJuYWxQbGF5ZXJPbikgb25GdWxsc2NyZWVuKGV4cGFuZClcbiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgfSIKICB9LAogIHsKICAgICJvcCI6ICJyZXBsYWNlIiwKICAgICJmaWxlIjogImFwcC9zcmMvbWFpbi9qYXZhL2RlL3N0dWJlYm94L3R2L2ZlYXR1cmVzL2xpdmUvTGl2ZVNjcmVlbi5rdCIsCiAgICAib2xkIjogIm9uRnVsbHNjcmVlbigpIiwKICAgICJuZXciOiAib25GdWxsc2NyZWVuKHRydWUpIiwKICAgICJleHBlY3QiOiA1CiAgfSwKICB7CiAgICAib3AiOiAicmVwbGFjZSIsCiAgICAiZmlsZSI6ICJhcHAvc3JjL21haW4vamF2YS9kZS9zdHViZWJveC90di9mZWF0dXJlcy9zaGVsbC9TdHViZWJveFNoZWxsLmt0IiwKICAgICJvbGQiOiAiICAgIGZ1biBvcGVuRnVsbHNjcmVlbihzb3VyY2U6IE1haW5TZWN0aW9uID0gc2VsZWN0ZWRTZWN0aW9uKSB7IiwKICAgICJuZXciOiAiICAgIGZ1biBvcGVuRnVsbHNjcmVlbihzb3VyY2U6IE1haW5TZWN0aW9uID0gc2VsZWN0ZWRTZWN0aW9uLCBmb3JjZUZ1bGxzY3JlZW46IEJvb2xlYW4gPSBmYWxzZSkgeyIKICB9LAogIHsKICAgICJvcCI6ICJyZXBsYWNlIiwKICAgICJmaWxlIjogImFwcC9zcmMvbWFpbi9qYXZhL2RlL3N0dWJlYm94L3R2L2ZlYXR1cmVzL3NoZWxsL1N0dWJlYm94U2hlbGwua3QiLAogICAgIm9sZCI6ICIgICAgICAgIGlmICghbGl2ZVphcEluRG9jaykgcGxheWVyTW9kZSA9IFBsYXllck1vZGUuRlVMTFNDUkVFTiIsCiAgICAibmV3IjogIiAgICAgICAgaWYgKCFsaXZlWmFwSW5Eb2NrIHx8IGZvcmNlRnVsbHNjcmVlbikgcGxheWVyTW9kZSA9IFBsYXllck1vZGUuRlVMTFNDUkVFTiIKICB9LAogIHsKICAgICJvcCI6ICJyZXBsYWNlIiwKICAgICJmaWxlIjogImFwcC9zcmMvbWFpbi9qYXZhL2RlL3N0dWJlYm94L3R2L2ZlYXR1cmVzL3NoZWxsL1N0dWJlYm94U2hlbGwua3QiLAogICAgIm9sZCI6ICIgICAgICAgICAgICAgICAgICAgICAgICBzZWxlY3RlZFNlY3Rpb24gPT0gTWFpblNlY3Rpb24uTElWRV9UViAtPiBMaXZlU2NyZWVuKFxuICAgICAgICAgICAgICAgICAgICAgICAgICAgIG9uRnVsbHNjcmVlbiA9IHsgb3BlbkZ1bGxzY3JlZW4oKSB9LCIsCiAgICAibmV3IjogIiAgICAgICAgICAgICAgICAgICAgICAgIHNlbGVjdGVkU2VjdGlvbiA9PSBNYWluU2VjdGlvbi5MSVZFX1RWIC0+IExpdmVTY3JlZW4oXG4gICAgICAgICAgICAgICAgICAgICAgICAgICAgb25GdWxsc2NyZWVuID0geyBleHBhbmQgLT4gb3BlbkZ1bGxzY3JlZW4oZm9yY2VGdWxsc2NyZWVuID0gZXhwYW5kKSB9LCIKICB9LAogIHsKICAgICJvcCI6ICJyZXBsYWNlIiwKICAgICJmaWxlIjogImdyYWRsZS9saWJzLnZlcnNpb25zLnRvbWwiLAogICAgIm9sZCI6ICJzdHViZWJveENvcmUgPSBcIjEuMy42XCIiLAogICAgIm5ldyI6ICJzdHViZWJveENvcmUgPSBcIjEuMy43XCIiCiAgfQpd"))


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
