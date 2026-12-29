#!/usr/bin/env python3
"""
App: mount the Exo preview surface together with the pane (LiveStagePane + GuideVideo) instead of only when showVideo flips - the first tune then always has its surface (no more black preview until the second click). Same single mount site and movable/fullscreen logic, only earlier; the channel logo now draws over the not-yet-playing surface. No new string literals. Run inside the Stubebox repo (feature/kodi):
  cd ~/stubebox-upload/Stubebox
  python3 apply_app_mitmountexo.py [--check]
Idempotent. Verify SHA-256 before running.
"""
import base64, json, sys
from pathlib import Path

OPS = json.loads(base64.b64decode("WwogIHsKICAgICJvcCI6ICJyZXBsYWNlIiwKICAgICJmaWxlIjogImFwcC9zcmMvbWFpbi9qYXZhL2RlL3N0dWJlYm94L3R2L2ZlYXR1cmVzL2xpdmUvTGl2ZVN0YWdlLmt0IiwKICAgICJvbGQiOiAiICAgICAgICAgICAgaWYgKGNoYW5uZWwgIT0gbnVsbCkge1xuICAgICAgICAgICAgICAgIENoYW5uZWxMb2dvVGlsZShcbiAgICAgICAgICAgICAgICAgICAgbG9nb1VybCA9IGNoYW5uZWwuZGlzcGxheUxvZ29VcmwsXG4gICAgICAgICAgICAgICAgICAgIG1vZGlmaWVyID0gTW9kaWZpZXIuc2l6ZSgyODgubXB4KSxcbiAgICAgICAgICAgICAgICAgICAgZmlsbCA9IENvbG9yLlRyYW5zcGFyZW50LFxuICAgICAgICAgICAgICAgICkgeyBTdHViZWJveEljb24oU3R1YmVib3hJY29uLkxJVkVfVFYsIHRpbnQgPSBTdGFnZUNvbG9ycy5EaW0sIG1vZGlmaWVyID0gTW9kaWZpZXIuc2l6ZSg1Ni5tcHgpKSB9XG4gICAgICAgICAgICB9XG4gICAgICAgICAgICBpZiAodm9kQWN0aXZlICYmIG1wdlBsYXllciAhPSBudWxsKSB7XG4gICAgICAgICAgICAgICAgZGUuc3R1YmVib3gudHYucGxheWVyLk1wdlZpZGVvU3VyZmFjZShwbGF5ZXIgPSBtcHZQbGF5ZXIsIG1vZGlmaWVyID0gTW9kaWZpZXIuZmlsbE1heFNpemUoKSlcbiAgICAgICAgICAgIH0gZWxzZSB7XG4gICAgICAgICAgICAgICAgLy8gU3VyZmFjZSBzdGVodCBzY2hvbiBiZWkgc2hvd1ZpZGVvIChuaWNodCBlcnN0IGJlaSBwbGF5aW5nKTogRGVyIGVyc3RlIFR1bmUgc3RhcnRldCBzb25zdFxuICAgICAgICAgICAgICAgIC8vIG9obmUgU3VyZmFjZSAoU3RhdGUgd2FyIElETEUpIHVuZCBtYW5jaGUgRGVjb2RlciB6ZWlnZW4gbmFjaCBkZW0gc3DDpHRlbiBBdHRhY2gga2VpbiBCaWxkLlxuICAgICAgICAgICAgICAgIGlmIChzaG93VmlkZW8gJiYgbGl2ZU9uRXhvKSBkZS5zdHViZWJveC50di5wbGF5ZXIuRXhvUHJldmlld1N1cmZhY2UoZW5naW5lID0gcHJldmlld0VuZ2luZSwgbW9kaWZpZXIgPSBNb2RpZmllci5maWxsTWF4U2l6ZSgpKVxuICAgICAgICAgICAgICAgIGlmIChzaG93VmlkZW8gJiYgIWxpdmVPbkV4byAmJiBtcHZQbGF5ZXIgIT0gbnVsbCkgZGUuc3R1YmVib3gudHYucGxheWVyLk1wdlZpZGVvU3VyZmFjZShwbGF5ZXIgPSBtcHZQbGF5ZXIsIG1vZGlmaWVyID0gTW9kaWZpZXIuZmlsbE1heFNpemUoKSlcbiAgICAgICAgICAgIH0iLAogICAgIm5ldyI6ICIgICAgICAgICAgICBpZiAodm9kQWN0aXZlICYmIG1wdlBsYXllciAhPSBudWxsKSB7XG4gICAgICAgICAgICAgICAgZGUuc3R1YmVib3gudHYucGxheWVyLk1wdlZpZGVvU3VyZmFjZShwbGF5ZXIgPSBtcHZQbGF5ZXIsIG1vZGlmaWVyID0gTW9kaWZpZXIuZmlsbE1heFNpemUoKSlcbiAgICAgICAgICAgIH0gZWxzZSB7XG4gICAgICAgICAgICAgICAgLy8gTWl0bW91bnRlbjogZGllIEV4by1TdXJmYWNlIHN0ZWh0LCBzb2JhbGQgZGllIFBhbmUga29tcG9uaWVydCBpc3QgLSBuaWNodCBlcnN0IGJlaVxuICAgICAgICAgICAgICAgIC8vIHNob3dWaWRlby4gU29uc3Qgc3RhcnRldCBkZXIgZXJzdGUgVHVuZSBvaG5lIFN1cmZhY2UgKGRlciBEZWNvZGVyIGxhZXVmdCBkYW5uXG4gICAgICAgICAgICAgICAgLy8gYXVmIGVpbmVyIFBsYXR6aGFsdGVyLU9iZXJmbGFlY2hlOiBUb24gZGEsIEJpbGQgc2Nod2FyeiwgYmlzIGVpbiBzcGFldGVyZXJcbiAgICAgICAgICAgICAgICAvLyBLbGljay9Wb2xsYmlsZCBkaWUgU3VyZmFjZSBuYWNobGllZmVydCkuIEdsZWljaGUgZWluZSBNb3VudC1TdGVsbGUgd2llIGJpc2hlcixcbiAgICAgICAgICAgICAgICAvLyBudXIgZnJ1ZWhlcjsgZGllIG1vdmFibGUtL1ZvbGxiaWxkLVVtc2NoYWx0dW5nIGJsZWlidCB1bmFuZ2V0YXN0ZXQuXG4gICAgICAgICAgICAgICAgaWYgKGxpdmVPbkV4bykgZGUuc3R1YmVib3gudHYucGxheWVyLkV4b1ByZXZpZXdTdXJmYWNlKGVuZ2luZSA9IHByZXZpZXdFbmdpbmUsIG1vZGlmaWVyID0gTW9kaWZpZXIuZmlsbE1heFNpemUoKSlcbiAgICAgICAgICAgICAgICBpZiAoc2hvd1ZpZGVvICYmICFsaXZlT25FeG8gJiYgbXB2UGxheWVyICE9IG51bGwpIGRlLnN0dWJlYm94LnR2LnBsYXllci5NcHZWaWRlb1N1cmZhY2UocGxheWVyID0gbXB2UGxheWVyLCBtb2RpZmllciA9IE1vZGlmaWVyLmZpbGxNYXhTaXplKCkpXG4gICAgICAgICAgICB9XG4gICAgICAgICAgICBpZiAoY2hhbm5lbCAhPSBudWxsICYmICFwbGF5aW5nICYmICF2b2RBY3RpdmUpIHtcbiAgICAgICAgICAgICAgICBDaGFubmVsTG9nb1RpbGUoXG4gICAgICAgICAgICAgICAgICAgIGxvZ29VcmwgPSBjaGFubmVsLmRpc3BsYXlMb2dvVXJsLFxuICAgICAgICAgICAgICAgICAgICBtb2RpZmllciA9IE1vZGlmaWVyLnNpemUoMjg4Lm1weCksXG4gICAgICAgICAgICAgICAgICAgIGZpbGwgPSBDb2xvci5UcmFuc3BhcmVudCxcbiAgICAgICAgICAgICAgICApIHsgU3R1YmVib3hJY29uKFN0dWJlYm94SWNvbi5MSVZFX1RWLCB0aW50ID0gU3RhZ2VDb2xvcnMuRGltLCBtb2RpZmllciA9IE1vZGlmaWVyLnNpemUoNTYubXB4KSkgfVxuICAgICAgICAgICAgfSIKICB9LAogIHsKICAgICJvcCI6ICJyZXBsYWNlIiwKICAgICJmaWxlIjogImFwcC9zcmMvbWFpbi9qYXZhL2RlL3N0dWJlYm94L3R2L2ZlYXR1cmVzL2VwZy9HdWlkZVN0YWdlLmt0IiwKICAgICJvbGQiOiAiICAgICAgICBpZiAoY2hhbm5lbCAhPSBudWxsKSB7XG4gICAgICAgICAgICBDaGFubmVsTG9nb1RpbGUobG9nb1VybCA9IGNoYW5uZWwuZGlzcGxheUxvZ29VcmwsIG1vZGlmaWVyID0gTW9kaWZpZXIuc2l6ZSgyMDAubXB4KSwgZmlsbCA9IENvbG9yLlRyYW5zcGFyZW50KSB7XG4gICAgICAgICAgICAgICAgU3R1YmVib3hJY29uKFN0dWJlYm94SWNvbi5MSVZFX1RWLCB0aW50ID0gU3RhZ2VDb2xvcnMuRGltLCBtb2RpZmllciA9IE1vZGlmaWVyLnNpemUoNDgubXB4KSlcbiAgICAgICAgICAgIH1cbiAgICAgICAgfVxuICAgICAgICBpZiAodm9kQWN0aXZlICYmIG1wdlBsYXllciAhPSBudWxsKSB7XG4gICAgICAgICAgICBkZS5zdHViZWJveC50di5wbGF5ZXIuTXB2VmlkZW9TdXJmYWNlKHBsYXllciA9IG1wdlBsYXllciwgbW9kaWZpZXIgPSBNb2RpZmllci5maWxsTWF4U2l6ZSgpKVxuICAgICAgICB9IGVsc2Uge1xuICAgICAgICAgICAgLy8gU3VyZmFjZSBzdGVodCBzY2hvbiBiZWkgc2hvd1ZpZGVvIChuaWNodCBlcnN0IGJlaSBwbGF5aW5nKTogc2llaGUgTGl2ZVN0YWdlUGFuZS5cbiAgICAgICAgICAgIGlmIChzaG93VmlkZW8gJiYgbGl2ZU9uRXhvKSBkZS5zdHViZWJveC50di5wbGF5ZXIuRXhvUHJldmlld1N1cmZhY2UoZW5naW5lID0gcHJldmlld0VuZ2luZSwgbW9kaWZpZXIgPSBNb2RpZmllci5maWxsTWF4U2l6ZSgpKVxuICAgICAgICAgICAgaWYgKHNob3dWaWRlbyAmJiAhbGl2ZU9uRXhvICYmIG1wdlBsYXllciAhPSBudWxsKSBkZS5zdHViZWJveC50di5wbGF5ZXIuTXB2VmlkZW9TdXJmYWNlKHBsYXllciA9IG1wdlBsYXllciwgbW9kaWZpZXIgPSBNb2RpZmllci5maWxsTWF4U2l6ZSgpKVxuICAgICAgICB9IiwKICAgICJuZXciOiAiICAgICAgICBpZiAodm9kQWN0aXZlICYmIG1wdlBsYXllciAhPSBudWxsKSB7XG4gICAgICAgICAgICBkZS5zdHViZWJveC50di5wbGF5ZXIuTXB2VmlkZW9TdXJmYWNlKHBsYXllciA9IG1wdlBsYXllciwgbW9kaWZpZXIgPSBNb2RpZmllci5maWxsTWF4U2l6ZSgpKVxuICAgICAgICB9IGVsc2Uge1xuICAgICAgICAgICAgLy8gTWl0bW91bnRlbiB3aWUgaW4gZGVyIExpdmVTdGFnZVBhbmU6IFN1cmZhY2Ugc3RlaHQgYWIgS29tcG9zaXRpb24sIG5pY2h0IGVyc3QgYmVpIHNob3dWaWRlby5cbiAgICAgICAgICAgIGlmIChsaXZlT25FeG8pIGRlLnN0dWJlYm94LnR2LnBsYXllci5FeG9QcmV2aWV3U3VyZmFjZShlbmdpbmUgPSBwcmV2aWV3RW5naW5lLCBtb2RpZmllciA9IE1vZGlmaWVyLmZpbGxNYXhTaXplKCkpXG4gICAgICAgICAgICBpZiAoc2hvd1ZpZGVvICYmICFsaXZlT25FeG8gJiYgbXB2UGxheWVyICE9IG51bGwpIGRlLnN0dWJlYm94LnR2LnBsYXllci5NcHZWaWRlb1N1cmZhY2UocGxheWVyID0gbXB2UGxheWVyLCBtb2RpZmllciA9IE1vZGlmaWVyLmZpbGxNYXhTaXplKCkpXG4gICAgICAgIH1cbiAgICAgICAgaWYgKGNoYW5uZWwgIT0gbnVsbCAmJiAhcGxheWluZykge1xuICAgICAgICAgICAgQ2hhbm5lbExvZ29UaWxlKGxvZ29VcmwgPSBjaGFubmVsLmRpc3BsYXlMb2dvVXJsLCBtb2RpZmllciA9IE1vZGlmaWVyLnNpemUoMjAwLm1weCksIGZpbGwgPSBDb2xvci5UcmFuc3BhcmVudCkge1xuICAgICAgICAgICAgICAgIFN0dWJlYm94SWNvbihTdHViZWJveEljb24uTElWRV9UViwgdGludCA9IFN0YWdlQ29sb3JzLkRpbSwgbW9kaWZpZXIgPSBNb2RpZmllci5zaXplKDQ4Lm1weCkpXG4gICAgICAgICAgICB9XG4gICAgICAgIH0iCiAgfQpd"))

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
