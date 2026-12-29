#!/usr/bin/env python3
"""Media details windows: clearlogo/video slot at the standard top (120), 480x270.

The slot now heads the page at top=120 (was top=300 beside the poster): 270 high across
the page width, the running picture 480 wide at its left with its info to the right -
the same slot as in the Movies/Series windows. Without playback the clearlogo sits
bottom-aligned in the same 480-wide place (text title fallback across the slot).
Poster, subtitle eyebrow, meta line and genre tags move to a row below the slot;
plot/cast below that are unchanged. The slot scrolls with the page.

Run in the App repo (~/stubebox-upload/Stubebox):
  python3 apply_details_slot_top120.py [--check]
Idempotent; aborts without changes if an anchor does not match exactly once.
"""
import json, sys
from pathlib import Path

OPS = json.loads(r'''[{"file":"app/src/main/java/de/stubebox/tv/features/shell/components/MediaDetailsScreen.kt","old":"            Column(\n                Modifier.fillMaxSize().focusRequester(focus).onKeyEvent(onKey).focusable().verticalScroll(scroll)\n                    .padding(start = 120.mpx, end = 120.mpx, top = 300.mpx, bottom = 80.mpx),\n            ) {\n                Row(horizontalArrangement = Arrangement.spacedBy(36.mpx), verticalAlignment = Alignment.Bottom) {\n                    if (!details.posterUrl.isNullOrBlank()) {\n                        AsyncImage(\n                            model = details.posterUrl, contentDescription = null, contentScale = ContentScale.Crop,\n                            modifier = Modifier.width(220.mpx).aspectRatio(2f / 3f).clip(RoundedCornerShape(20.mpx)),\n                        )\n                    }\n                    Column(Modifier.weight(1f)) {\n                        if (!details.subtitle.isNullOrBlank()) {\n                            Text(details.subtitle, style = stageText(18, 800, 0.08.em), color = stageAccent.accent, maxLines = 1, overflow = TextOverflow.Ellipsis)\n                        }\n                        if (inlinePreview != null) {\n                            // Running picture in the title's place, as in the Movies/Series headers: the\n                            // strip shows 480 wide with its info to the right. Back while the strip's\n                            // video has focus closes this window (registered after the strip's handler).\n                            Box(Modifier.fillMaxWidth().height(270.mpx).onFocusChanged { previewFocused = it.hasFocus }) {\n                                inlinePreview()\n                                BackHandler(enabled = previewFocused) { onExit() }\n                            }\n                        } else {\n                            val logoUrl = details.logoUrl\n                            if (!logoUrl.isNullOrBlank() && !logoFailed) {\n                                StageTitleArt(\n                                    url = logoUrl, contentDescription = details.title,\n                                    alignment = Alignment.BottomStart, onFailed = { logoFailed = true },\n                                    modifier = Modifier.fillMaxWidth(0.6f).height(140.mpx).padding(top = 6.mpx),\n                                )\n                            } else {\n                                Text(details.title, style = stageText(64, 800, (-1.5).mpxSp), color = StageColors.Text, maxLines = 2, overflow = TextOverflow.Ellipsis, modifier = Modifier.padding(top = 6.mpx))\n                            }\n                        }\n                        if (details.metaLine.isNotBlank()) {\n                            Text(details.metaLine, style = stageText(22, 600), color = StageColors.ItemText, modifier = Modifier.padding(top = 12.mpx))\n                        }\n                        if (details.genres.isNotEmpty()) {\n                            FlowRow(Modifier.padding(top = 16.mpx), horizontalArrangement = Arrangement.spacedBy(10.mpx), verticalArrangement = Arrangement.spacedBy(10.mpx)) {\n                                details.genres.forEach { de.stubebox.tv.ui.stage.StageTag(it) }\n                            }\n                        }\n                    }\n                }\n","new":"            Column(\n                Modifier.fillMaxSize().focusRequester(focus).onKeyEvent(onKey).focusable().verticalScroll(scroll)\n                    .padding(start = 120.mpx, end = 120.mpx, top = 120.mpx, bottom = 80.mpx),\n            ) {\n                // Media slot at the standard top (120), as in the Movies/Series windows: 270 high,\n                // the running picture 480 wide at its left with its info to the right, otherwise the\n                // clearlogo bottom-aligned in the same 480-wide place (text title as fallback).\n                Box(Modifier.fillMaxWidth().height(270.mpx).onFocusChanged { previewFocused = it.hasFocus }) {\n                    if (inlinePreview != null) {\n                        inlinePreview()\n                        BackHandler(enabled = previewFocused) { onExit() }\n                    } else {\n                        val logoUrl = details.logoUrl\n                        if (!logoUrl.isNullOrBlank() && !logoFailed) {\n                            Box(Modifier.width(480.mpx).fillMaxSize(), contentAlignment = Alignment.BottomStart) {\n                                StageTitleArt(\n                                    url = logoUrl, contentDescription = details.title,\n                                    alignment = Alignment.BottomStart, onFailed = { logoFailed = true },\n                                    modifier = Modifier.fillMaxSize(),\n                                )\n                            }\n                        } else {\n                            Box(Modifier.fillMaxSize(), contentAlignment = Alignment.BottomStart) {\n                                Text(details.title, style = stageText(64, 800, (-1.5).mpxSp), color = StageColors.Text, maxLines = 2, overflow = TextOverflow.Ellipsis)\n                            }\n                        }\n                    }\n                }\n                Row(Modifier.padding(top = 36.mpx), horizontalArrangement = Arrangement.spacedBy(36.mpx), verticalAlignment = Alignment.Top) {\n                    if (!details.posterUrl.isNullOrBlank()) {\n                        AsyncImage(\n                            model = details.posterUrl, contentDescription = null, contentScale = ContentScale.Crop,\n                            modifier = Modifier.width(220.mpx).aspectRatio(2f / 3f).clip(RoundedCornerShape(20.mpx)),\n                        )\n                    }\n                    Column(Modifier.weight(1f)) {\n                        if (!details.subtitle.isNullOrBlank()) {\n                            Text(details.subtitle, style = stageText(18, 800, 0.08.em), color = stageAccent.accent, maxLines = 1, overflow = TextOverflow.Ellipsis)\n                        }\n                        if (details.metaLine.isNotBlank()) {\n                            Text(details.metaLine, style = stageText(22, 600), color = StageColors.ItemText, modifier = Modifier.padding(top = 12.mpx))\n                        }\n                        if (details.genres.isNotEmpty()) {\n                            FlowRow(Modifier.padding(top = 16.mpx), horizontalArrangement = Arrangement.spacedBy(10.mpx), verticalArrangement = Arrangement.spacedBy(10.mpx)) {\n                                details.genres.forEach { de.stubebox.tv.ui.stage.StageTag(it) }\n                            }\n                        }\n                    }\n                }\n"}]''')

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
