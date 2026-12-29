#!/usr/bin/env python3
"""More page: sheet flush with the preview window; Settings page narrower and level.

Screenshot alignment fixes on the More screen:
- The sheet (profile panel) started at reserve+24 while the preview window above it
  starts at reserve+64. The sheet now starts at 64 too, so both left edges line up.
  The page box moves 520 -> 560 to keep the same 56 gap after the 440-wide sheet.
- The Settings page field is capped at 1140 wide (was the full 1336 page width), so
  the search field and the three cards per row shrink together.
- The Settings page is offset up 64, putting its "Settings" title level with the
  profile name ("Master") in the sheet. Offset only: layout heights do not move.

Run in the App repo (~/stubebox-upload/Stubebox):
  python3 apply_more_settings_align.py [--check]
Idempotent; aborts without changes if an anchor does not match exactly once.
"""
import json, sys
from pathlib import Path

OPS = json.loads(r'''[{"file":"app/src/main/java/de/stubebox/tv/features/more/MoreScreen.kt","old":"        // --- The sheet (`.gsheet`, 440 wide at 24 / 24 / 24): the full height.\n        Column(\n            Modifier\n                .padding(start = 24.mpx, top = 24.mpx, bottom = 24.mpx)\n","new":"        // --- The sheet (`.gsheet`, 440 wide at 64 / 24 / 24): the full height. Its left edge\n        // aligns with the preview window's left edge (strip start = reserve + 64, sheet = reserve + 64).\n        Column(\n            Modifier\n                .padding(start = 64.mpx, top = 24.mpx, bottom = 24.mpx)\n"},{"file":"app/src/main/java/de/stubebox/tv/features/more/MoreScreen.kt","old":"                .padding(start = 520.mpx, top = 128.mpx, end = 64.mpx)\n","new":"                .padding(start = 560.mpx, top = 128.mpx, end = 64.mpx)\n"},{"file":"app/src/main/java/de/stubebox/tv/features/more/MorePages.kt","old":"import androidx.compose.foundation.layout.heightIn\nimport androidx.compose.foundation.layout.padding\n","new":"import androidx.compose.foundation.layout.heightIn\nimport androidx.compose.foundation.layout.offset\nimport androidx.compose.foundation.layout.padding\n"},{"file":"app/src/main/java/de/stubebox/tv/features/more/MorePages.kt","old":"    Column(Modifier.fillMaxSize().focusGroup()) {\n        PageHead(stringResource(R.string.common_nav_settings)) {\n","new":"    // Narrower field than the page box (title, search and the 3-up cards shrink together) and\n    // lifted so the title sits level with the profile name in the sheet (\"Master\").\n    Column(Modifier.offset(y = (-64).mpx).widthIn(max = 1140.mpx).fillMaxSize().focusGroup()) {\n        PageHead(stringResource(R.string.common_nav_settings)) {\n"}]''')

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
