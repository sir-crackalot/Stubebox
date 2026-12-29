#!/usr/bin/env python3
"""
App: Kodi interactive Dialog.select, bridge v2 (1d.2). The Chaquopy
Java-object handler from 1d.1 arrived in Python as a generic proxy
without the Kotlin method ('qg1' object has no attribute 'showSelect'),
so the bridge is inverted: xbmcgui.Dialog.select publishes the request
into the runner STATE and polls for the answer, while a Kotlin watcher
thread in KodiRunner takes each request, shows the Compose dialog via
KodiDialogBridge, and writes the choice back. No Java object crosses
into Python. Run inside the Stubebox repo (feature/kodi):
  cd ~/stubebox-upload/Stubebox
  python3 apply_app_kodi1d2.py [--check]
Idempotent. Verify SHA-256 before running.
"""
import base64, json, sys
from pathlib import Path

OPS = json.loads(base64.b64decode("WwogIHsKICAgICJvcCI6ICJyZXBsYWNlIiwKICAgICJmaWxlIjogImFwcC9zcmMvbWFpbi9qYXZhL2RlL3N0dWJlYm94L3R2L2ZlYXR1cmVzL2tvZGkvS29kaVJ1bm5lci5rdCIsCiAgICAib2xkIjogIiAgICAgICAgcnVuQ2F0Y2hpbmcgeyBtb2R1bGUuY2FsbEF0dHIoXCJzZXRfc2VsZWN0X2hhbmRsZXJcIiwgS29kaURpYWxvZ0JyaWRnZS5oYW5kbGVyKSB9IiwKICAgICJuZXciOiAiICAgICAgICB2YWwgc3RvcFNlbGVjdFdhdGNoZXIgPSBqYXZhLnV0aWwuY29uY3VycmVudC5hdG9taWMuQXRvbWljQm9vbGVhbihmYWxzZSlcbiAgICAgICAgdmFsIHNlbGVjdFdhdGNoZXIgPSBUaHJlYWQge1xuICAgICAgICAgICAgd2hpbGUgKCFzdG9wU2VsZWN0V2F0Y2hlci5nZXQoKSkge1xuICAgICAgICAgICAgICAgIHZhbCB0YWtlbiA9IHJ1bkNhdGNoaW5nIHsgbW9kdWxlLmNhbGxBdHRyKFwidGFrZV9wZW5kaW5nX3NlbGVjdFwiKS50b1N0cmluZygpIH0uZ2V0T3JEZWZhdWx0KFN0cmluZygpKVxuICAgICAgICAgICAgICAgIGlmICh0YWtlbi5pc05vdEJsYW5rKCkpIHtcbiAgICAgICAgICAgICAgICAgICAgdmFsIGNob3NlbiA9IHJ1bkNhdGNoaW5nIHtcbiAgICAgICAgICAgICAgICAgICAgICAgIHZhbCByZXEgPSBKU09OT2JqZWN0KHRha2VuKVxuICAgICAgICAgICAgICAgICAgICAgICAgdmFsIG9wdGlvbnNBcnJheSA9IHJlcS5vcHRKU09OQXJyYXkoXCJvcHRpb25zXCIpID86IEpTT05BcnJheSgpXG4gICAgICAgICAgICAgICAgICAgICAgICB2YWwgb3B0aW9ucyA9IExpc3Qob3B0aW9uc0FycmF5Lmxlbmd0aCgpKSB7IGluZGV4IC0+IG9wdGlvbnNBcnJheS5vcHRTdHJpbmcoaW5kZXgpIH1cbiAgICAgICAgICAgICAgICAgICAgICAgIEtvZGlEaWFsb2dCcmlkZ2Uuc2hvd1NlbGVjdChyZXEub3B0U3RyaW5nKFwiaGVhZGluZ1wiKSwgb3B0aW9ucywgcmVxLm9wdEludChcInByZXNlbGVjdFwiLCAtMSkpXG4gICAgICAgICAgICAgICAgICAgIH0uZ2V0T3JEZWZhdWx0KC0xKVxuICAgICAgICAgICAgICAgICAgICBydW5DYXRjaGluZyB7IG1vZHVsZS5jYWxsQXR0cihcImdpdmVfc2VsZWN0X2Fuc3dlclwiLCBjaG9zZW4pIH1cbiAgICAgICAgICAgICAgICB9IGVsc2Uge1xuICAgICAgICAgICAgICAgICAgICBUaHJlYWQuc2xlZXAoMTUwKVxuICAgICAgICAgICAgICAgIH1cbiAgICAgICAgICAgIH1cbiAgICAgICAgfVxuICAgICAgICBzZWxlY3RXYXRjaGVyLmlzRGFlbW9uID0gdHJ1ZVxuICAgICAgICBzZWxlY3RXYXRjaGVyLnN0YXJ0KCkiCiAgfSwKICB7CiAgICAib3AiOiAicmVwbGFjZSIsCiAgICAiZmlsZSI6ICJhcHAvc3JjL21haW4vamF2YS9kZS9zdHViZWJveC90di9mZWF0dXJlcy9rb2RpL0tvZGlSdW5uZXIua3QiLAogICAgIm9sZCI6ICIgICAgICAgIH0gZmluYWxseSB7XG4gICAgICAgICAgICBleGVjdXRvci5zaHV0ZG93bk5vdygpXG4gICAgICAgIH0iLAogICAgIm5ldyI6ICIgICAgICAgIH0gZmluYWxseSB7XG4gICAgICAgICAgICBzdG9wU2VsZWN0V2F0Y2hlci5zZXQodHJ1ZSlcbiAgICAgICAgICAgIGV4ZWN1dG9yLnNodXRkb3duTm93KClcbiAgICAgICAgfSIKICB9LAogIHsKICAgICJvcCI6ICJyZXBsYWNlIiwKICAgICJmaWxlIjogImFwcC9zcmMvbWFpbi9qYXZhL2RlL3N0dWJlYm94L3R2L2ZlYXR1cmVzL2tvZGkvS29kaURpYWxvZ0JyaWRnZS5rdCIsCiAgICAib2xkIjogIiAgICB2YWwgaGFuZGxlciA9IEtvZGlTZWxlY3RIYW5kbGVyKClcbiIsCiAgICAibmV3IjogIiIKICB9LAogIHsKICAgICJvcCI6ICJyZXBsYWNlIiwKICAgICJmaWxlIjogImFwcC9zcmMvbWFpbi9qYXZhL2RlL3N0dWJlYm94L3R2L2ZlYXR1cmVzL2tvZGkvS29kaURpYWxvZ0JyaWRnZS5rdCIsCiAgICAib2xkIjogImltcG9ydCBvcmcuanNvbi5KU09OQXJyYXlcbiIsCiAgICAibmV3IjogIiIKICB9LAogIHsKICAgICJvcCI6ICJyZXBsYWNlIiwKICAgICJmaWxlIjogImFwcC9zcmMvbWFpbi9qYXZhL2RlL3N0dWJlYm94L3R2L2ZlYXR1cmVzL2tvZGkvS29kaURpYWxvZ0JyaWRnZS5rdCIsCiAgICAib2xkIjogIlxuLyoqIEphdmEgaGFuZGxlIGhhbmRlZCB0byB0aGUgUHl0aG9uIHNoaW07IGNhbGxlZCBmcm9tIHRoZSBydW5uZXIgdGhyZWFkLiAqL1xuY2xhc3MgS29kaVNlbGVjdEhhbmRsZXIge1xuXG4gICAgZnVuIHNob3dTZWxlY3QoaGVhZGluZzogU3RyaW5nLCBvcHRpb25zSnNvbjogU3RyaW5nLCBwcmVzZWxlY3Q6IEludCk6IEludCB7XG4gICAgICAgIHZhbCBvcHRpb25zID0gcnVuQ2F0Y2hpbmcge1xuICAgICAgICAgICAgdmFsIGFycmF5ID0gSlNPTkFycmF5KG9wdGlvbnNKc29uKVxuICAgICAgICAgICAgTGlzdChhcnJheS5sZW5ndGgoKSkgeyBpbmRleCAtPiBhcnJheS5vcHRTdHJpbmcoaW5kZXgpIH1cbiAgICAgICAgfS5nZXRPckRlZmF1bHQoZW1wdHlMaXN0KCkpXG4gICAgICAgIGlmIChvcHRpb25zLmlzRW1wdHkoKSkgcmV0dXJuIC0xXG4gICAgICAgIHJldHVybiBLb2RpRGlhbG9nQnJpZGdlLnNob3dTZWxlY3QoaGVhZGluZywgb3B0aW9ucywgcHJlc2VsZWN0KVxuICAgIH1cbn0iLAogICAgIm5ldyI6ICIiCiAgfSwKICB7CiAgICAib3AiOiAicmVwbGFjZSIsCiAgICAiZmlsZSI6ICJ0b29scy9pMThuL3NhZmVfbGl0ZXJhbHMudHh0IiwKICAgICJvbGQiOiAiMVx0dGVjaG5pY2FsXHRhcHAvc3JjL21haW4vamF2YS9kZS9zdHViZWJveC90di9mZWF0dXJlcy9rb2RpL0tvZGlSdW5uZXIua3RcdHNldF9zZWxlY3RfaGFuZGxlclxuIiwKICAgICJuZXciOiAiIgogIH0sCiAgewogICAgIm9wIjogImFwcGVuZCIsCiAgICAiZmlsZSI6ICJ0b29scy9pMThuL3NhZmVfbGl0ZXJhbHMudHh0IiwKICAgICJjb250ZW50IjogIjFcdHRlY2huaWNhbFx0YXBwL3NyYy9tYWluL2phdmEvZGUvc3R1YmVib3gvdHYvZmVhdHVyZXMva29kaS9Lb2RpUnVubmVyLmt0XHR0YWtlX3BlbmRpbmdfc2VsZWN0XG4xXHRqc29uXHRhcHAvc3JjL21haW4vamF2YS9kZS9zdHViZWJveC90di9mZWF0dXJlcy9rb2RpL0tvZGlSdW5uZXIua3RcdG9wdGlvbnNcbjFcdGpzb25cdGFwcC9zcmMvbWFpbi9qYXZhL2RlL3N0dWJlYm94L3R2L2ZlYXR1cmVzL2tvZGkvS29kaVJ1bm5lci5rdFx0aGVhZGluZ1xuMVx0anNvblx0YXBwL3NyYy9tYWluL2phdmEvZGUvc3R1YmVib3gvdHYvZmVhdHVyZXMva29kaS9Lb2RpUnVubmVyLmt0XHRwcmVzZWxlY3RcbjFcdHRlY2huaWNhbFx0YXBwL3NyYy9tYWluL2phdmEvZGUvc3R1YmVib3gvdHYvZmVhdHVyZXMva29kaS9Lb2RpUnVubmVyLmt0XHRnaXZlX3NlbGVjdF9hbnN3ZXJcbiIKICB9LAogIHsKICAgICJvcCI6ICJyZXBsYWNlIiwKICAgICJmaWxlIjogImFwcC9zcmMvbWFpbi9weXRob24va29kaV9ydW5uZXIucHkiLAogICAgIm9sZCI6ICJkZWYgc2V0X3NlbGVjdF9oYW5kbGVyKGhhbmRsZXIpOlxuICAgIF9zdGF0ZS5DT05GSUdbXCJzZWxlY3RfaGFuZGxlclwiXSA9IGhhbmRsZXJcbiAgICByZXR1cm4gXCJva1wiIiwKICAgICJuZXciOiAiZGVmIHRha2VfcGVuZGluZ19zZWxlY3QoKTpcbiAgICByZXF1ZXN0ID0gX3N0YXRlLlNUQVRFLnBvcChcInBlbmRpbmdfc2VsZWN0XCIsIE5vbmUpXG4gICAgaWYgbm90IHJlcXVlc3Q6XG4gICAgICAgIHJldHVybiBcIlwiXG4gICAgcmV0dXJuIGpzb24uZHVtcHMocmVxdWVzdClcblxuXG5kZWYgZ2l2ZV9zZWxlY3RfYW5zd2VyKHZhbHVlKTpcbiAgICBfc3RhdGUuU1RBVEVbXCJzZWxlY3RfYW5zd2VyXCJdID0gaW50KHZhbHVlKVxuICAgIHJldHVybiBcIm9rXCIiCiAgfSwKICB7CiAgICAib3AiOiAicmVwbGFjZSIsCiAgICAiZmlsZSI6ICJhcHAvc3JjL21haW4vcHl0aG9uL3hibWNndWkucHkiLAogICAgIm9sZCI6ICIgICAgICAgIGhhbmRsZXIgPSBfc3RhdGUuQ09ORklHLmdldChcInNlbGVjdF9oYW5kbGVyXCIpXG4gICAgICAgIGlmIGhhbmRsZXIgaXMgTm9uZSBvciBub3QgbGFiZWxzOlxuICAgICAgICAgICAgX3N0YXRlLmxvZ19saW5lKFwiRGlhbG9nLnNlbGVjdDogXCIgKyBoZWFkaW5nICsgXCIgfCBcIiArIFwiIDs7IFwiLmpvaW4obGFiZWxzWzoyMF0pICsgXCIgLT4gLTEgKG5vIFVJIHlldClcIilcbiAgICAgICAgICAgIHJldHVybiAtMVxuICAgICAgICB0cnk6XG4gICAgICAgICAgICBpbXBvcnQganNvbiBhcyBfanNvblxuICAgICAgICAgICAgY2hvc2VuID0gaW50KGhhbmRsZXIuc2hvd1NlbGVjdChoZWFkaW5nLCBfanNvbi5kdW1wcyhsYWJlbHMpLCBwcmVzZWxlY3QpKVxuICAgICAgICBleGNlcHQgRXhjZXB0aW9uIGFzIGV4YzpcbiAgICAgICAgICAgIF9zdGF0ZS5sb2dfbGluZShcIkRpYWxvZy5zZWxlY3QgaGFuZGxlciBmYWlsZWQ6IFwiICsgc3RyKGV4YykpXG4gICAgICAgICAgICByZXR1cm4gLTFcbiAgICAgICAgX3N0YXRlLmxvZ19saW5lKFwiRGlhbG9nLnNlbGVjdDogXCIgKyBoZWFkaW5nICsgXCIgfCBcIiArIFwiIDs7IFwiLmpvaW4obGFiZWxzWzoyMF0pICsgXCIgLT4gXCIgKyBzdHIoY2hvc2VuKSlcbiAgICAgICAgcmV0dXJuIGNob3NlbiIsCiAgICAibmV3IjogIiAgICAgICAgaWYgbm90IGxhYmVsczpcbiAgICAgICAgICAgIF9zdGF0ZS5sb2dfbGluZShcIkRpYWxvZy5zZWxlY3Q6IFwiICsgaGVhZGluZyArIFwiIHwgIC0+IC0xIChubyBvcHRpb25zKVwiKVxuICAgICAgICAgICAgcmV0dXJuIC0xXG4gICAgICAgIGltcG9ydCB0aW1lXG4gICAgICAgIF9zdGF0ZS5TVEFURS5wb3AoXCJzZWxlY3RfYW5zd2VyXCIsIE5vbmUpXG4gICAgICAgIF9zdGF0ZS5TVEFURVtcInBlbmRpbmdfc2VsZWN0XCJdID0ge1wiaGVhZGluZ1wiOiBoZWFkaW5nLCBcIm9wdGlvbnNcIjogbGFiZWxzLCBcInByZXNlbGVjdFwiOiBwcmVzZWxlY3R9XG4gICAgICAgIGRlYWRsaW5lID0gdGltZS50aW1lKCkgKyAxMTBcbiAgICAgICAgY2hvc2VuID0gLTFcbiAgICAgICAgd2hpbGUgdGltZS50aW1lKCkgPCBkZWFkbGluZTpcbiAgICAgICAgICAgIGlmIF9zdGF0ZS5TVEFURS5nZXQoXCJhYm9ydFwiKTpcbiAgICAgICAgICAgICAgICBicmVha1xuICAgICAgICAgICAgaWYgXCJzZWxlY3RfYW5zd2VyXCIgaW4gX3N0YXRlLlNUQVRFOlxuICAgICAgICAgICAgICAgIGNob3NlbiA9IGludChfc3RhdGUuU1RBVEUucG9wKFwic2VsZWN0X2Fuc3dlclwiKSlcbiAgICAgICAgICAgICAgICBicmVha1xuICAgICAgICAgICAgdGltZS5zbGVlcCgwLjE1KVxuICAgICAgICBfc3RhdGUuU1RBVEUucG9wKFwicGVuZGluZ19zZWxlY3RcIiwgTm9uZSlcbiAgICAgICAgX3N0YXRlLmxvZ19saW5lKFwiRGlhbG9nLnNlbGVjdDogXCIgKyBoZWFkaW5nICsgXCIgfCBcIiArIFwiIDs7IFwiLmpvaW4obGFiZWxzWzoyMF0pICsgXCIgLT4gXCIgKyBzdHIoY2hvc2VuKSlcbiAgICAgICAgcmV0dXJuIGNob3NlbiIKICB9Cl0="))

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
