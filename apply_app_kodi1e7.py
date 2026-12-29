#!/usr/bin/env python3
"""
App: Movies-style fixed header slot in the Kodi section (1e.7).
With a stream docked, the shell strip sat in the layout flow above
the page AND the page added its own 412 mpx top padding, pushing
the banner grid / directory lists far down. Like the Movies window:
the shell strip is suppressed for KODI (inlineVodActive + live dock
+ live-strip gate) and KodiPage receives inlinePreview, rendering
it in a fixed 454 mpx header slot (preview at the lettering spot:
offset -64 column + 184 top = absolute 120, height 270). The 412
paddings drop back to 22; content position is identical with and
without a stream. Run inside the Stubebox repo (feature/kodi):
  cd ~/stubebox-upload/Stubebox
  python3 apply_app_kodi1e7.py [--check]
Idempotent. Verify SHA-256 before running.
"""
import base64, json, sys
from pathlib import Path

KS = "app/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt"
SH = "app/src/main/java/de/stubebox/tv/features/shell/StubeboxShell.kt"

OPS = [
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/shell/StubeboxShell.kt",
  "old": "val inlineVodActive = selectedSection == MainSection.MOVIES || selectedSection == MainSection.SERIES",
  "new": "val inlineVodActive = selectedSection == MainSection.MOVIES || selectedSection == MainSection.SERIES || selectedSection == MainSection.KODI",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/shell/StubeboxShell.kt",
  "old": "                    (selectedSection == MainSection.MOVIES || selectedSection == MainSection.SERIES)\n                val inlineVodPreview",
  "new": "                    (selectedSection == MainSection.MOVIES || selectedSection == MainSection.SERIES || selectedSection == MainSection.KODI)\n                val inlineVodPreview",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/shell/StubeboxShell.kt",
  "old": "                if (showLivePreview && selectedSection != MainSection.LIVE_TV &&\n                    selectedSection != MainSection.MOVIES && selectedSection != MainSection.SERIES &&\n                    selectedSection != MainSection.EPG) {",
  "new": "                if (showLivePreview && selectedSection != MainSection.LIVE_TV &&\n                    selectedSection != MainSection.MOVIES && selectedSection != MainSection.SERIES &&\n                    selectedSection != MainSection.KODI && selectedSection != MainSection.EPG) {",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/shell/StubeboxShell.kt",
  "old": "                            showLettering = !kodiDocked && playerMode == PlayerMode.NONE,\n                            navState = kodiNavState,\n                            bannersOnly = true,\n                        )",
  "new": "                            showLettering = !kodiDocked && playerMode == PlayerMode.NONE,\n                            navState = kodiNavState,\n                            bannersOnly = true,\n                            inlinePreview = inlineVodPreview,\n                        )",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt",
  "old": "fun KodiPage(entry: FocusRequester, modifier: Modifier = Modifier, onPlayKodiUrl: (KodiPlayTarget) -> Unit = {}, navState: KodiNavState? = null, bannersOnly: Boolean = false, showLettering: Boolean = false) {",
  "new": "fun KodiPage(entry: FocusRequester, modifier: Modifier = Modifier, onPlayKodiUrl: (KodiPlayTarget) -> Unit = {}, navState: KodiNavState? = null, bannersOnly: Boolean = false, showLettering: Boolean = false, inlinePreview: (@Composable () -> Unit)? = null) {",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt",
  "old": "        if (!bannersOnly) {\n            Text(stringResource(R.string.kodi_title), style = stageText(34, 800), color = StageColors.Text, maxLines = 1, overflow = TextOverflow.Ellipsis)\n        }\n        if (bannersOnly && status.isNotBlank()) {",
  "new": "        if (!bannersOnly) {\n            Text(stringResource(R.string.kodi_title), style = stageText(34, 800), color = StageColors.Text, maxLines = 1, overflow = TextOverflow.Ellipsis)\n        }\n        if (bannersOnly) {\n            // Header slot like in the Movies window: the docked stream sits here, the\n            // lettering overlay takes the same spot when idle, content below never moves.\n            Box(Modifier.fillMaxWidth().height(454.mpx).padding(start = 64.mpx, top = 184.mpx)) {\n                val slotPreview = inlinePreview\n                if (slotPreview != null) slotPreview()\n            }\n        }\n        if (bannersOnly && status.isNotBlank()) {",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt",
  "old": "            Modifier.padding(start = if (bannersOnly) 64.mpx else 0.mpx, top = if (bannersOnly) 412.mpx else 22.mpx).weight(1f).fillMaxWidth(),",
  "new": "            Modifier.padding(start = if (bannersOnly) 64.mpx else 0.mpx, top = 22.mpx).weight(1f).fillMaxWidth(),",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt",
  "old": "    Column(Modifier.padding(start = if (shifted) 64.mpx else 0.mpx, top = if (shifted) 412.mpx else 22.mpx).fillMaxSize()) {",
  "new": "    Column(Modifier.padding(start = if (shifted) 64.mpx else 0.mpx, top = 22.mpx).fillMaxSize()) {",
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
