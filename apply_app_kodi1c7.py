#!/usr/bin/env python3
"""
App: Kodi shim 1c.7 - DEBUG tracing for the dialogs/conditions the shim
answers silently today: Dialog.select/input/multiselect/yesno/browse now
log heading+options, xbmc.getCondVisibility logs "<expr> -> <result>"
(deduped per run), and DialogProgress gains iscanceled()/isCancelled()
(returning False) which Vavoo/xShip call. Purpose: see in the playback
report export whether Vavoo's play_vod ever reaches a source-selection
dialog, and which conds (e.g. System.HasAddon(inputstream.adaptive))
gate it. Run inside the Stubebox repo (feature/kodi):
  cd ~/stubebox-upload/Stubebox
  python3 apply_app_kodi1c7.py [--check]
Idempotent. Verify SHA-256 before running.
"""
import base64, json, sys
from pathlib import Path

OPS = json.loads(base64.b64decode("WwogIHsKICAgICJvcCI6ICJyZXBsYWNlIiwKICAgICJmaWxlIjogImFwcC9zcmMvbWFpbi9weXRob24veGJtYy5weSIsCiAgICAib2xkIjogImRlZiBnZXRDb25kVmlzaWJpbGl0eShjb25kaXRpb24pOlxuICAgIHRyeTpcbiAgICAgICAgdGV4dCA9IHN0cihjb25kaXRpb24pXG4gICAgZXhjZXB0IEV4Y2VwdGlvbjpcbiAgICAgICAgcmV0dXJuIEZhbHNlXG4gICAgbWF0Y2ggPSByZS5zZWFyY2goclwiU3lzdGVtXFwuSGFzQWRkb25cXCgoW14pXSspXFwpXCIsIHRleHQsIHJlLklHTk9SRUNBU0UpXG4gICAgaWYgbWF0Y2g6XG4gICAgICAgIHJldHVybiBfaGFzX2FkZG9uX2ZvbGRlcihtYXRjaC5ncm91cCgxKS5zdHJpcCgpLnN0cmlwKFwiJ1xcXCJcIikpXG4gICAgcmV0dXJuIEZhbHNlIiwKICAgICJuZXciOiAiZGVmIGdldENvbmRWaXNpYmlsaXR5KGNvbmRpdGlvbik6XG4gICAgdHJ5OlxuICAgICAgICB0ZXh0ID0gc3RyKGNvbmRpdGlvbilcbiAgICBleGNlcHQgRXhjZXB0aW9uOlxuICAgICAgICByZXR1cm4gRmFsc2VcbiAgICByZXN1bHQgPSBGYWxzZVxuICAgIG1hdGNoID0gcmUuc2VhcmNoKHJcIlN5c3RlbVxcLkhhc0FkZG9uXFwoKFteKV0rKVxcKVwiLCB0ZXh0LCByZS5JR05PUkVDQVNFKVxuICAgIGlmIG1hdGNoOlxuICAgICAgICByZXN1bHQgPSBfaGFzX2FkZG9uX2ZvbGRlcihtYXRjaC5ncm91cCgxKS5zdHJpcCgpLnN0cmlwKFwiJ1xcXCJcIikpXG4gICAgc2VlbiA9IF9zdGF0ZS5TVEFURS5zZXRkZWZhdWx0KFwiY29uZF9zZWVuXCIsIFtdKVxuICAgIG1hcmtlciA9IHRleHQgKyBcIiAtPiBcIiArIHN0cihyZXN1bHQpXG4gICAgaWYgbWFya2VyIG5vdCBpbiBzZWVuOlxuICAgICAgICBzZWVuLmFwcGVuZChtYXJrZXIpXG4gICAgICAgIF9zdGF0ZS5sb2dfbGluZShcImNvbmQ6IFwiICsgbWFya2VyKVxuICAgIHJldHVybiByZXN1bHQiCiAgfSwKICB7CiAgICAib3AiOiAicmVwbGFjZSIsCiAgICAiZmlsZSI6ICJhcHAvc3JjL21haW4vcHl0aG9uL3hibWNndWkucHkiLAogICAgIm9sZCI6ICIgICAgZGVmIHllc25vKHNlbGYsICphcmdzLCAqKmt3YXJncyk6XG4gICAgICAgICMgVW5hdHRlbmRlZCBkaXJlY3RvcnkgcnVucyBtdXN0IG5ldmVyIGF1dG8tY29uZmlybTogXCJOb1wiIGlzIHRoZVxuICAgICAgICAjIHNhZmUgZGVmYXVsdCBmb3IgdXBkYXRlL3JlcGFpci9kZWxldGUgcHJvbXB0cy5cbiAgICAgICAgcmV0dXJuIEZhbHNlIiwKICAgICJuZXciOiAiICAgIGRlZiB5ZXNubyhzZWxmLCAqYXJncywgKiprd2FyZ3MpOlxuICAgICAgICAjIFVuYXR0ZW5kZWQgZGlyZWN0b3J5IHJ1bnMgbXVzdCBuZXZlciBhdXRvLWNvbmZpcm06IFwiTm9cIiBpcyB0aGVcbiAgICAgICAgIyBzYWZlIGRlZmF1bHQgZm9yIHVwZGF0ZS9yZXBhaXIvZGVsZXRlIHByb21wdHMuXG4gICAgICAgIF9zdGF0ZS5sb2dfbGluZShcIkRpYWxvZy55ZXNubzogXCIgKyBcIiB8IFwiLmpvaW4oc3RyKGEpWzoxNjBdIGZvciBhIGluIGFyZ3MpKVxuICAgICAgICByZXR1cm4gRmFsc2UiCiAgfSwKICB7CiAgICAib3AiOiAicmVwbGFjZSIsCiAgICAiZmlsZSI6ICJhcHAvc3JjL21haW4vcHl0aG9uL3hibWNndWkucHkiLAogICAgIm9sZCI6ICIgICAgZGVmIHNlbGVjdChzZWxmLCAqYXJncywgKiprd2FyZ3MpOlxuICAgICAgICByZXR1cm4gLTEiLAogICAgIm5ldyI6ICIgICAgZGVmIHNlbGVjdChzZWxmLCAqYXJncywgKiprd2FyZ3MpOlxuICAgICAgICBoZWFkaW5nID0gc3RyKGFyZ3NbMF0pIGlmIGFyZ3MgZWxzZSBzdHIoa3dhcmdzLmdldChcImhlYWRpbmdcIiwgXCJcIikpXG4gICAgICAgIG9wdGlvbnMgPSBbXVxuICAgICAgICBpZiBsZW4oYXJncykgPiAxOlxuICAgICAgICAgICAgb3B0aW9ucyA9IGFyZ3NbMV1cbiAgICAgICAgZWxpZiBcImxpc3RcIiBpbiBrd2FyZ3M6XG4gICAgICAgICAgICBvcHRpb25zID0ga3dhcmdzW1wibGlzdFwiXVxuICAgICAgICBlbGlmIFwib3B0aW9uc1wiIGluIGt3YXJnczpcbiAgICAgICAgICAgIG9wdGlvbnMgPSBrd2FyZ3NbXCJvcHRpb25zXCJdXG4gICAgICAgIGxhYmVscyA9IFtdXG4gICAgICAgIHRyeTpcbiAgICAgICAgICAgIGZvciBlbnRyeSBpbiBsaXN0KG9wdGlvbnMgb3IgW10pWzoyMF06XG4gICAgICAgICAgICAgICAgbGFiZWwgPSBcIlwiXG4gICAgICAgICAgICAgICAgdHJ5OlxuICAgICAgICAgICAgICAgICAgICBpZiBoYXNhdHRyKGVudHJ5LCBcImdldExhYmVsXCIpOlxuICAgICAgICAgICAgICAgICAgICAgICAgbGFiZWwgPSBzdHIoZW50cnkuZ2V0TGFiZWwoKSlcbiAgICAgICAgICAgICAgICAgICAgZWxzZTpcbiAgICAgICAgICAgICAgICAgICAgICAgIGxhYmVsID0gc3RyKGVudHJ5KVxuICAgICAgICAgICAgICAgIGV4Y2VwdCBFeGNlcHRpb246XG4gICAgICAgICAgICAgICAgICAgIGxhYmVsID0gc3RyKGVudHJ5KVxuICAgICAgICAgICAgICAgIGxhYmVscy5hcHBlbmQobGFiZWxbOjEyMF0pXG4gICAgICAgIGV4Y2VwdCBFeGNlcHRpb246XG4gICAgICAgICAgICBsYWJlbHMgPSBbXVxuICAgICAgICBfc3RhdGUubG9nX2xpbmUoXCJEaWFsb2cuc2VsZWN0OiBcIiArIGhlYWRpbmcgKyBcIiB8IFwiICsgXCIgOzsgXCIuam9pbihsYWJlbHMpICsgXCIgLT4gLTEgKG5vIFVJIHlldClcIilcbiAgICAgICAgcmV0dXJuIC0xIgogIH0sCiAgewogICAgIm9wIjogInJlcGxhY2UiLAogICAgImZpbGUiOiAiYXBwL3NyYy9tYWluL3B5dGhvbi94Ym1jZ3VpLnB5IiwKICAgICJvbGQiOiAiICAgIGRlZiBpbnB1dChzZWxmLCAqYXJncywgKiprd2FyZ3MpOlxuICAgICAgICByZXR1cm4gXCJcIiIsCiAgICAibmV3IjogIiAgICBkZWYgaW5wdXQoc2VsZiwgKmFyZ3MsICoqa3dhcmdzKTpcbiAgICAgICAgX3N0YXRlLmxvZ19saW5lKFwiRGlhbG9nLmlucHV0OiBcIiArIFwiIHwgXCIuam9pbihzdHIoYSlbOjEyMF0gZm9yIGEgaW4gYXJncykpXG4gICAgICAgIHJldHVybiBcIlwiIgogIH0sCiAgewogICAgIm9wIjogInJlcGxhY2UiLAogICAgImZpbGUiOiAiYXBwL3NyYy9tYWluL3B5dGhvbi94Ym1jZ3VpLnB5IiwKICAgICJvbGQiOiAiICAgIGRlZiBtdWx0aXNlbGVjdChzZWxmLCAqYXJncywgKiprd2FyZ3MpOlxuICAgICAgICBvcHRpb25zID0gW10iLAogICAgIm5ldyI6ICIgICAgZGVmIG11bHRpc2VsZWN0KHNlbGYsICphcmdzLCAqKmt3YXJncyk6XG4gICAgICAgIF9zdGF0ZS5sb2dfbGluZShcIkRpYWxvZy5tdWx0aXNlbGVjdDogXCIgKyAoc3RyKGFyZ3NbMF0pIGlmIGFyZ3MgZWxzZSBcIlwiKSlcbiAgICAgICAgb3B0aW9ucyA9IFtdIgogIH0sCiAgewogICAgIm9wIjogInJlcGxhY2UiLAogICAgImZpbGUiOiAiYXBwL3NyYy9tYWluL3B5dGhvbi94Ym1jZ3VpLnB5IiwKICAgICJvbGQiOiAiICAgIGRlZiBicm93c2Uoc2VsZiwgKmFyZ3MsICoqa3dhcmdzKTpcbiAgICAgICAgcmV0dXJuIFwiXCIiLAogICAgIm5ldyI6ICIgICAgZGVmIGJyb3dzZShzZWxmLCAqYXJncywgKiprd2FyZ3MpOlxuICAgICAgICBfc3RhdGUubG9nX2xpbmUoXCJEaWFsb2cuYnJvd3NlOiBcIiArIFwiIHwgXCIuam9pbihzdHIoYSlbOjEyMF0gZm9yIGEgaW4gYXJncykpXG4gICAgICAgIHJldHVybiBcIlwiIgogIH0sCiAgewogICAgIm9wIjogInJlcGxhY2UiLAogICAgImZpbGUiOiAiYXBwL3NyYy9tYWluL3B5dGhvbi94Ym1jZ3VpLnB5IiwKICAgICJvbGQiOiAiICAgIGRlZiBpc0FjdGl2ZShzZWxmLCAqYXJncywgKiprd2FyZ3MpOlxuICAgICAgICByZXR1cm4gRmFsc2UiLAogICAgIm5ldyI6ICIgICAgZGVmIGlzQWN0aXZlKHNlbGYsICphcmdzLCAqKmt3YXJncyk6XG4gICAgICAgIHJldHVybiBGYWxzZVxuXG4gICAgZGVmIGlzY2FuY2VsZWQoc2VsZiwgKmFyZ3MsICoqa3dhcmdzKTpcbiAgICAgICAgcmV0dXJuIEZhbHNlXG5cbiAgICBkZWYgaXNDYW5jZWxsZWQoc2VsZiwgKmFyZ3MsICoqa3dhcmdzKTpcbiAgICAgICAgcmV0dXJuIEZhbHNlIgogIH0KXQ=="))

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
