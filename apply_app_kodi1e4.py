#!/usr/bin/env python3
"""
App: Kodi window polish (1e.4).
1) Banners only for real audio/video addons: KodiStore parses the
   <provides> element of xbmc.python.pluginsource and flags
   isAvPlugin (pluginsource + provides video/audio or blank, never
   inputstream.*). The Kodi section filters on it, so inputstream,
   modules, repos, services and script/context-only addons are out.
2) Docked preview like Movies/Series: a stream started in the Kodi
   section now docks into the shared preview strip (PREVIEW mode,
   kodiDocked) instead of going fullscreen; expand goes fullscreen,
   Back from fullscreen docks again, the strip close / HUD stop
   stops. While nothing plays, the Kodi page shows the "Kodi"
   lettering box exactly where the preview video sits (480x270 at
   content +64/+120). A watchdog undocks when playback ends.
3) Center loading dialog: while a directory loads, a small dialog
   (spinner + loading text) appears in the middle of the window
   instead of only the small status line at the top.
Run inside the Stubebox repo (feature/kodi):
  cd ~/stubebox-upload/Stubebox
  python3 apply_app_kodi1e4.py [--check]
Idempotent. Verify SHA-256 before running.
"""
import base64, json, sys
from pathlib import Path

KS = "app/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt"
SH = "app/src/main/java/de/stubebox/tv/features/shell/StubeboxShell.kt"
ST = "app/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt"

OPS = [
 {
  "op": "replace",
  "file": ST,
  "old": "    val library: String,\n    val isPlugin: Boolean,\n    val iconFile: File?,",
  "new": "    val library: String,\n    val isPlugin: Boolean,\n    val isAvPlugin: Boolean = false,\n    val iconFile: File?,",
  "expect": 1
 },
 {
  "op": "replace",
  "file": ST,
  "old": "        var library = \"\"\n        var isPlugin = false\n        var iconFile: File? = null",
  "new": "        var library = \"\"\n        var isPlugin = false\n        var isPluginSource = false\n        var inPluginSource = false\n        var provides = \"\"\n        var iconFile: File? = null",
  "expect": 1
 },
 {
  "op": "replace",
  "file": ST,
  "old": "                    } else if (inAddon && tag == \"extension\") {\n                        val point = parser.getAttributeValue(null, \"point\").orEmpty()\n                        if (point == PLUGIN_POINT || point == SCRIPT_POINT || point.startsWith(CONTEXT_PREFIX)) {",
  "new": "                    } else if (inAddon && tag == \"extension\") {\n                        val point = parser.getAttributeValue(null, \"point\").orEmpty()\n                        inPluginSource = point == PLUGIN_POINT\n                        if (point == PLUGIN_POINT) isPluginSource = true\n                        if (point == PLUGIN_POINT || point == SCRIPT_POINT || point.startsWith(CONTEXT_PREFIX)) {",
  "expect": 1
 },
 {
  "op": "replace",
  "file": ST,
  "old": "                    } else if (inAddon && tag == \"asset\") {",
  "new": "                    } else if (inAddon && inPluginSource && tag == \"provides\") {\n                        provides = parser.nextText().orEmpty().trim()\n                    } else if (inAddon && tag == \"asset\") {",
  "expect": 1
 },
 {
  "op": "replace",
  "file": ST,
  "old": "                } else if (event == XmlPullParser.END_TAG && parser.name == \"addon\") {\n                    inAddon = false\n                }",
  "new": "                } else if (event == XmlPullParser.END_TAG && parser.name == \"addon\") {\n                    inAddon = false\n                    inPluginSource = false\n                }",
  "expect": 1
 },
 {
  "op": "replace",
  "file": ST,
  "old": "            isPlugin = isPlugin,",
  "new": "            isPlugin = isPlugin,\n            isAvPlugin = isPluginSource && !id.startsWith(\"inputstream.\") && (provides.isBlank() || provides.contains(\"video\") || provides.contains(\"audio\")),",
  "expect": 1
 },
 {
  "op": "replace",
  "file": KS,
  "old": "navState: KodiNavState? = null, bannersOnly: Boolean = false) {",
  "new": "navState: KodiNavState? = null, bannersOnly: Boolean = false, showLettering: Boolean = false) {",
  "expect": 1
 },
 {
  "op": "replace",
  "file": KS,
  "old": "    val shownInstalled = installed.filter { addon -> !bannersOnly || addon.isPlugin }",
  "new": "    val shownInstalled = installed.filter { addon -> !bannersOnly || addon.isAvPlugin }",
  "expect": 1
 },
 {
  "op": "replace",
  "file": KS,
  "old": "        }\n    }\n}\n}\n\n\npublic data class KodiDirFrame(val title: String, val addon: KodiInstalledAddon, val items: List<KodiDirItem>)",
  "new": "        }\n    }\n}\n    if (showLettering) {\n        Box(Modifier.offset(x = 64.mpx, y = 120.mpx).width(480.mpx).aspectRatio(16f / 9f).clip(RoundedCornerShape(28.mpx)).background(StageColors.GlassOff), contentAlignment = Alignment.Center) {\n            Text(stringResource(R.string.kodi_title), style = stageText(54, 800), color = StageColors.Text, maxLines = 1)\n        }\n    }\n    if (dirLoading) {\n        Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {\n            Row(Modifier.clip(RoundedCornerShape(18.mpx)).background(StageColors.GlassOff).padding(horizontal = 24.mpx, vertical = 18.mpx), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(16.mpx)) {\n                androidx.tv.material3.CircularProgressIndicator(modifier = Modifier.size(30.mpx), color = stageAccent.accent)\n                Text(loadingText, style = stageText(19, 600), color = StageColors.Text, maxLines = 1, overflow = TextOverflow.Ellipsis)\n            }\n        }\n    }\n}\n\n\npublic data class KodiDirFrame(val title: String, val addon: KodiInstalledAddon, val items: List<KodiDirItem>)",
  "expect": 1
 },
 {
  "op": "replace",
  "file": SH,
  "old": "    val kodiEntry = remember { FocusRequester() }",
  "new": "    val kodiEntry = remember { FocusRequester() }\n    var kodiDocked by remember { mutableStateOf(false) }",
  "expect": 1
 },
 {
  "op": "replace",
  "file": SH,
  "old": "    val activePlaying by activeEngine.isPlaying.collectAsStateWithLifecycle()",
  "new": "    val activePlaying by activeEngine.isPlaying.collectAsStateWithLifecycle()\n    LaunchedEffect(kodiDocked, activePlaying) {\n        if (kodiDocked && !activePlaying) {\n            kotlinx.coroutines.delay(15000)\n            if (kodiDocked && !activePlaying && playerMode == PlayerMode.PREVIEW && zapSource == MainSection.KODI) {\n                kodiDocked = false\n                playerMode = PlayerMode.NONE\n            }\n        }\n    }",
  "expect": 1
 },
 {
  "op": "replace",
  "file": SH,
  "old": "        restoreFocus = false\n        zapSource = source",
  "new": "        restoreFocus = false\n        zapSource = source\n        if (source != MainSection.KODI) kodiDocked = false",
  "expect": 1
 },
 {
  "op": "replace",
  "file": SH,
  "old": "        // no-ops unless the player is on that section's item.\n        movieVm.saveProgressNow()",
  "new": "        // no-ops unless the player is on that section's item.\n        kodiDocked = false\n        movieVm.saveProgressNow()",
  "expect": 1
 },
 {
  "op": "replace",
  "file": SH,
  "old": "        if (movieVm.playingCategoryId() != null || seriesVm.playingCategoryId() != null) previewPlayer()\n        else if (zapSource == MainSection.LIVE_TV && previewChannel != null) previewLive()\n        else exitPlayer()",
  "new": "        if (movieVm.playingCategoryId() != null || seriesVm.playingCategoryId() != null) previewPlayer()\n        else if (zapSource == MainSection.LIVE_TV && previewChannel != null) previewLive()\n        else if (zapSource == MainSection.KODI && kodiDocked) previewPlayer()\n        else exitPlayer()",
  "expect": 1
 },
 {
  "op": "replace",
  "file": SH,
  "old": "                val vodPreviewActive = multiview == null && !inPip &&\n                    playerMode == PlayerMode.PREVIEW &&\n                    (movieVm.playingCategoryId() != null || seriesVm.playingCategoryId() != null)",
  "new": "                val vodPreviewActive = multiview == null && !inPip &&\n                    playerMode == PlayerMode.PREVIEW &&\n                    (movieVm.playingCategoryId() != null || seriesVm.playingCategoryId() != null || kodiDocked)",
  "expect": 1
 },
 {
  "op": "replace",
  "file": SH,
  "old": "                            onPlayKodiUrl = { target -> stopVodPreview(); player.play(target.url, title = target.title, userAgent = target.userAgent, httpHeaders = target.httpHeaders, manifestType = target.manifestType); openFullscreen(MainSection.KODI) },",
  "new": "                            onPlayKodiUrl = { target -> stopVodPreview(); player.play(target.url, title = target.title, userAgent = target.userAgent, httpHeaders = target.httpHeaders, manifestType = target.manifestType); zapSource = MainSection.KODI; kodiDocked = true; previewPlayer() },\n                            showLettering = !kodiDocked && playerMode == PlayerMode.NONE,",
  "expect": 1
 },
 {
  "op": "append",
  "file": "tools/i18n/safe_literals.txt",
  "content": "1\tprotocol\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\tprovides\n1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\tvideo\n1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\taudio\n1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\tinputstream.\n1\tempty\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\t"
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
