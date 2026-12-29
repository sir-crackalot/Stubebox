#!/usr/bin/env python3
"""
App: replace tv-material3 CircularProgressIndicator (does not exist
in this version) with a self-drawn rotating arc spinner in the Kodi
loading dialog (1e.4b). Run inside the Stubebox repo (feature/kodi):
  cd ~/stubebox-upload/Stubebox
  python3 apply_app_kodi1e4b.py [--check]
Idempotent. Verify SHA-256 before running.
"""
import base64, json, sys
from pathlib import Path

OPS = [
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt",
  "old": "                androidx.tv.material3.CircularProgressIndicator(modifier = Modifier.size(30.mpx), color = stageAccent.accent)",
  "new": "                var angle by remember { mutableStateOf(0f) }\n                LaunchedEffect(Unit) {\n                    while (true) {\n                        kotlinx.coroutines.delay(50)\n                        angle = (angle + 18f) % 360f\n                    }\n                }\n                androidx.compose.foundation.Canvas(Modifier.size(30.mpx)) {\n                    drawArc(color = stageAccent.accent, startAngle = angle, sweepAngle = 270f, useCenter = false, style = androidx.compose.ui.graphics.drawscope.Stroke(width = 4.mpx.toPx(), cap = androidx.compose.ui.graphics.StrokeCap.Round))\n                }",
  "expect": 1
 }
]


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
