#!/usr/bin/env python3
"""Series episodes pane: preview window in the clearlogo's place.

The docked preview used to sit on the backdrop's right side (270-high box from x1064),
squeezing its info column against the right edge. It now sits where the clearlogo is -
top-left at the standard top (120) and 480 wide, like the strips in the other windows -
with its info across the full width to the right. While playing, the column leaves a
270 slot under the window (logo, meta and plot give way to the strip's own info; the
buttons below the slot and the absolutely placed season tabs/episodes do not move).
Without playback the clearlogo/title, meta and plot show exactly as before. The Movies
browse header already replaces its clearlogo this way (previous patch).

Run in the App repo (~/stubebox-upload/Stubebox):
  python3 apply_episode_preview_clearlogo.py [--check]
Idempotent; aborts without changes if an anchor does not match exactly once.
"""
import json, sys
from pathlib import Path

OPS = json.loads(r'''[{"file":"app/src/main/java/de/stubebox/tv/features/series/SeriesScreen.kt","old":"        // Now-playing window over the backdrop's right side (as in the grids): a fixed box,\n        // so a starting/stopping stream never moves anything; focus only via preview entry.\n        val episodePreview = inlinePreview\n        if (episodePreview != null) {\n            Box(\n                Modifier.align(Alignment.TopEnd)\n                    .padding(top = 120.mpx, end = fx(64))\n                    .width(screenW - fx(1064) - fx(64))\n                    .height(270.mpx),\n            ) { episodePreview() }\n        }\n","new":"        // Now-playing window in the clearlogo's place (as in the series grid header): the same\n        // 480-wide window at the standard top (120) as the other windows' strips, with its info\n        // to the right across the full width. The column leaves a 270 slot under it while playing\n        // (logo/meta/plot give way), so the buttons and the tabs/episodes below stay put; without\n        // playback the clearlogo shows there as before.\n        val episodePreview = inlinePreview\n        if (episodePreview != null) {\n            Box(\n                Modifier.align(Alignment.TopStart)\n                    .padding(start = fx(84), top = 104.mpx)\n                    .offset(y = 16.mpx)\n                    .width(screenW - fx(84) - fx(64))\n                    .height(270.mpx),\n            ) { episodePreview() }\n        }\n"},{"file":"app/src/main/java/de/stubebox/tv/features/series/SeriesScreen.kt","old":"            if (logo != null) {\n                de.stubebox.tv.ui.stage.StageTitleArt(\n","new":"            if (episodePreview != null) {\n                // Slot under the preview window in the clearlogo's place (drawn above).\n                Spacer(Modifier.fillMaxWidth().height(270.mpx))\n            } else if (logo != null) {\n                de.stubebox.tv.ui.stage.StageTitleArt(\n"},{"file":"app/src/main/java/de/stubebox/tv/features/series/SeriesScreen.kt","old":"                de.stubebox.tv.features.shell.components.VodHeroTitle(series.name, Modifier.heightIn(max = 170.mpx))\n            }\n            VodMeta(\n","new":"                de.stubebox.tv.features.shell.components.VodHeroTitle(series.name, Modifier.heightIn(max = 170.mpx))\n            }\n            if (episodePreview == null) {\n            VodMeta(\n"},{"file":"app/src/main/java/de/stubebox/tv/features/series/SeriesScreen.kt","old":"                    maxLines = 2, overflow = TextOverflow.Ellipsis, modifier = Modifier.widthIn(max = 860.mpx),\n                )\n            }\n            Row(\n","new":"                    maxLines = 2, overflow = TextOverflow.Ellipsis, modifier = Modifier.widthIn(max = 860.mpx),\n                )\n            }\n            }\n            Row(\n"}]''')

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
