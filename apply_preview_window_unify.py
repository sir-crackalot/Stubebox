#!/usr/bin/env python3
"""Movies/Series preview window: same size and position as the other windows.

In Movies/Series the docked preview video was 320 wide (and vertically centred in the
270-high header slot); everywhere else (Home, Search, Sports, ...) the shell top strip
shows it 480 wide with its top edge at 120. This patch removes the 320 override (the
strip then uses the shared 480 default) and offsets the preview slot in the Movies/
Series browse headers by 16.mpx, so its top edge also lands at 120 (56 top padding +
48 search row + 16 offset). The Live TV pane (LiveStagePane) and the episode pane's
right-side spot (top is already 120 there) are untouched.

Run in the App repo (~/stubebox-upload/Stubebox):
  python3 apply_preview_window_unify.py [--check]
Idempotent; aborts without changes if an anchor does not match exactly once.
"""
import json, sys
from pathlib import Path

OPS = json.loads(r'''[{"file":"app/src/main/java/de/stubebox/tv/features/shell/StubeboxShell.kt","old":"                                    videoWidth = 320.mpx,\n","new":""},{"file":"app/src/main/java/de/stubebox/tv/features/shell/StubeboxShell.kt","old":"                // Filme/Serien zeigen den laufenden Stream im Header-Mediaslot (Clearlogo-Position)\n                // statt im breiten Top-Strip: genau ein Mount, Fokus nur ueber den Vorschau-Einstieg.\n","new":"                // Filme/Serien zeigen den laufenden Stream im Header-Mediaslot (Clearlogo-Position)\n                // statt im breiten Top-Strip; Groesse/Position wie die Top-Strips der anderen Fenster\n                // (480 breit, Oberkante 120) - die Slots in Movies/Series ruecken per Offset nach.\n                // Genau ein Mount, Fokus nur ueber den Vorschau-Einstieg.\n"},{"file":"app/src/main/java/de/stubebox/tv/features/movies/MoviesScreen.kt","old":"import androidx.compose.foundation.layout.height\nimport androidx.compose.foundation.layout.padding\n","new":"import androidx.compose.foundation.layout.height\nimport androidx.compose.foundation.layout.offset\nimport androidx.compose.foundation.layout.padding\n"},{"file":"app/src/main/java/de/stubebox/tv/features/movies/MoviesScreen.kt","old":"                    Box(Modifier.weight(1f).fillMaxHeight()) { preview() }\n","new":"                    Box(Modifier.weight(1f).fillMaxHeight().offset(y = 16.mpx)) { preview() }\n"},{"file":"app/src/main/java/de/stubebox/tv/features/series/SeriesScreen.kt","old":"import androidx.compose.foundation.layout.height\nimport androidx.compose.foundation.layout.padding\n","new":"import androidx.compose.foundation.layout.height\nimport androidx.compose.foundation.layout.offset\nimport androidx.compose.foundation.layout.padding\n"},{"file":"app/src/main/java/de/stubebox/tv/features/series/SeriesScreen.kt","old":"                    Box(Modifier.weight(1f).fillMaxHeight()) { preview() }\n","new":"                    Box(Modifier.weight(1f).fillMaxHeight().offset(y = 16.mpx)) { preview() }\n"}]''')

def main():
    check = "--check" in sys.argv
    root = Path(".")
    pending = {}
    for op in OPS:
        p = root / op["file"]
        s = pending.get(str(p))
        if s is None:
            if not p.is_file():
                print(f"MISSING {p}"); return 1
            s = p.read_text(encoding="utf-8")
        if op["new"] in s and op["old"] not in s:
            continue
        n = s.count(op["old"])
        if n != 1:
            print(f"ANCHOR MISMATCH ({n}x) in {p}:\n{op['old'][:120]}")
            return 1
        s = s.replace(op["old"], op["new"])
        pending[str(p)] = s
    for path, s in pending.items():
        print(("CHECK OK " if check else "PATCHED ") + path)
        if not check:
            Path(path).write_text(s, encoding="utf-8")
    if not pending:
        print("already applied")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
