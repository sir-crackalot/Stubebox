#!/usr/bin/env python3
"""
App: focus frame in the chosen accent colour around the preview video in VodPreviewStrip and LivePreviewStrip (all windows except LiveTV pane and TV Guide, which are untouched). Shown while the strip video has remote focus (OK = full screen). No new string literals. Run inside the Stubebox repo (feature/kodi):
  cd ~/stubebox-upload/Stubebox
  python3 apply_app_focusborder.py [--check]
Idempotent. Verify SHA-256 before running.
"""
import base64, json, sys
from pathlib import Path

OPS = json.loads(base64.b64decode("WwogIHsKICAgICJvcCI6ICJyZXBsYWNlIiwKICAgICJmaWxlIjogImFwcC9zcmMvbWFpbi9qYXZhL2RlL3N0dWJlYm94L3R2L2ZlYXR1cmVzL2xpdmUvTGl2ZVN0YWdlLmt0IiwKICAgICJvbGQiOiAiaW1wb3J0IGFuZHJvaWR4LmNvbXBvc2UuZm91bmRhdGlvbi5iYWNrZ3JvdW5kXG4iLAogICAgIm5ldyI6ICJpbXBvcnQgYW5kcm9pZHguY29tcG9zZS5mb3VuZGF0aW9uLmJhY2tncm91bmRcbmltcG9ydCBhbmRyb2lkeC5jb21wb3NlLmZvdW5kYXRpb24uYm9yZGVyXG4iCiAgfSwKICB7CiAgICAib3AiOiAicmVwbGFjZSIsCiAgICAiZmlsZSI6ICJhcHAvc3JjL21haW4vamF2YS9kZS9zdHViZWJveC90di9mZWF0dXJlcy9saXZlL0xpdmVTdGFnZS5rdCIsCiAgICAib2xkIjogIiAgICAgICAgICAgIE1vZGlmaWVyLndpZHRoKHZpZGVvV2lkdGgpLmFzcGVjdFJhdGlvKDE2ZiAvIDlmKS5jbGlwKFJvdW5kZWRDb3JuZXJTaGFwZSgyOC5tcHgpKS5iYWNrZ3JvdW5kKENvbG9yLkJsYWNrKSIsCiAgICAibmV3IjogIiAgICAgICAgICAgIE1vZGlmaWVyLndpZHRoKHZpZGVvV2lkdGgpLmFzcGVjdFJhdGlvKDE2ZiAvIDlmKS5jbGlwKFJvdW5kZWRDb3JuZXJTaGFwZSgyOC5tcHgpKS5iYWNrZ3JvdW5kKENvbG9yLkJsYWNrKVxuICAgICAgICAgICAgICAgIC8vIEZva3VzLVJhaG1lbiBpbiBkZXIgZ2V3YWVobHRlbiBBa3plbnRmYXJiZSAoT0sgYXVmIGRlbSBWaWRlbyA9IFZvbGxiaWxkKVxuICAgICAgICAgICAgICAgIC50aGVuKGlmIChmb2N1c2VkKSBNb2RpZmllci5ib3JkZXIoMy5tcHgsIHN0YWdlQWNjZW50LmFjY2VudCwgUm91bmRlZENvcm5lclNoYXBlKDI4Lm1weCkpIGVsc2UgTW9kaWZpZXIpIgogIH0sCiAgewogICAgIm9wIjogInJlcGxhY2UiLAogICAgImZpbGUiOiAiYXBwL3NyYy9tYWluL2phdmEvZGUvc3R1YmVib3gvdHYvZmVhdHVyZXMvbGl2ZS9MaXZlU3RhZ2Uua3QiLAogICAgIm9sZCI6ICIgICAgICAgICAgICBNb2RpZmllci53aWR0aCg0ODAubXB4KS5hc3BlY3RSYXRpbygxNmYgLyA5ZikuY2xpcChSb3VuZGVkQ29ybmVyU2hhcGUoMjgubXB4KSkuYmFja2dyb3VuZChDb2xvci5CbGFjaykiLAogICAgIm5ldyI6ICIgICAgICAgICAgICBNb2RpZmllci53aWR0aCg0ODAubXB4KS5hc3BlY3RSYXRpbygxNmYgLyA5ZikuY2xpcChSb3VuZGVkQ29ybmVyU2hhcGUoMjgubXB4KSkuYmFja2dyb3VuZChDb2xvci5CbGFjaylcbiAgICAgICAgICAgICAgICAvLyBGb2t1cy1SYWhtZW4gaW4gZGVyIGdld2FlaGx0ZW4gQWt6ZW50ZmFyYmUgKE9LIGF1ZiBkZW0gVmlkZW8gPSBWb2xsYmlsZClcbiAgICAgICAgICAgICAgICAudGhlbihpZiAoZm9jdXNlZCkgTW9kaWZpZXIuYm9yZGVyKDMubXB4LCBzdGFnZUFjY2VudC5hY2NlbnQsIFJvdW5kZWRDb3JuZXJTaGFwZSgyOC5tcHgpKSBlbHNlIE1vZGlmaWVyKSIKICB9Cl0="))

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
