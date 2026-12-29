#!/usr/bin/env python3
"""
App: own Kodi section window (1e.3, needs Core 1.3.14 published first).
- New rail destination KODI (between Series and Downloads) renders the
  Kodi page in bannersOnly mode: only installed executable (plugin)
  addons as banners, no switch/settings/repository blocks. Banner tap
  opens the addon directory in the same window; Play goes to the
  player and fullscreen exit returns to the exact directory (the
  Shell-held KodiNavState from 1e.2 is shared).
- KodiPage gains bannersOnly: filters shownInstalled to plugins,
  hides the management blocks, shows the run status line on top, and
  gives the first banner the entry focus.
- Shell: KODI content branch, kodiEntry focus requester for the rail,
  KODI stops leftover live previews like Home/More.
- Rail order + GRID icon in StageRail and the navigation settings
  popup; kodi_section_empty string (EN+DE); pin Core 1.3.14.
Run inside the Stubebox repo (feature/kodi), AFTER Core 1.3.14 is
published to Maven:
  cd ~/stubebox-upload/Stubebox
  python3 apply_app_kodi1e3.py [--check]
Idempotent. Verify SHA-256 before running.
"""
import base64, json, sys
from pathlib import Path

KS = "app/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt"
SH = "app/src/main/java/de/stubebox/tv/features/shell/StubeboxShell.kt"
SR = "app/src/main/java/de/stubebox/tv/features/shell/components/StageRail.kt"
NS = "app/src/main/java/de/stubebox/tv/features/settings/NavigationSettingsPopup.kt"

OPS = [
 {
  "op": "replace",
  "file": KS,
  "old": "fun KodiPage(entry: FocusRequester, modifier: Modifier = Modifier, onPlayKodiUrl: (KodiPlayTarget) -> Unit = {}, navState: KodiNavState? = null) {",
  "new": "fun KodiPage(entry: FocusRequester, modifier: Modifier = Modifier, onPlayKodiUrl: (KodiPlayTarget) -> Unit = {}, navState: KodiNavState? = null, bannersOnly: Boolean = false) {",
  "expect": 1
 },
 {
  "op": "replace",
  "file": KS,
  "old": "    val zipLauncher = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->",
  "new": "    val shownInstalled = installed.filter { addon -> !bannersOnly || addon.isPlugin }\n    val zipLauncher = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->",
  "expect": 1
 },
 {
  "op": "replace",
  "file": KS,
  "old": "        Text(stringResource(R.string.kodi_title), style = stageText(34, 800), color = StageColors.Text, maxLines = 1, overflow = TextOverflow.Ellipsis)",
  "new": "        Text(stringResource(R.string.kodi_title), style = stageText(34, 800), color = StageColors.Text, maxLines = 1, overflow = TextOverflow.Ellipsis)\n        if (bannersOnly && status.isNotBlank()) {\n            Text(status, style = stageText(16, 500), color = StageColors.Dim, maxLines = 1, overflow = TextOverflow.Ellipsis, modifier = Modifier.padding(top = 6.mpx))\n        }",
  "expect": 1
 },
 {
  "op": "replace",
  "file": KS,
  "old": "            item {\n                StageSurface(\n                    onClick = {\n                        enabled = !enabled",
  "new": "            if (!bannersOnly) {\n            item {\n                StageSurface(\n                    onClick = {\n                        enabled = !enabled",
  "expect": 1
 },
 {
  "op": "replace",
  "file": KS,
  "old": "            item {\n                Text(\n                    pythonStatus, style = stageText(16, 500), color = StageColors.Dim,\n                    maxLines = 1, overflow = TextOverflow.Ellipsis, modifier = Modifier.padding(horizontal = 4.mpx),\n                )\n            }\n            item { KodiSectionTitle(stringResource(R.string.kodi_installed_title)) }",
  "new": "            item {\n                Text(\n                    pythonStatus, style = stageText(16, 500), color = StageColors.Dim,\n                    maxLines = 1, overflow = TextOverflow.Ellipsis, modifier = Modifier.padding(horizontal = 4.mpx),\n                )\n            }\n            }\n            item { KodiSectionTitle(stringResource(R.string.kodi_installed_title)) }",
  "expect": 1
 },
 {
  "op": "replace",
  "file": KS,
  "old": "            if (installed.isNotEmpty()) {",
  "new": "            if (shownInstalled.isNotEmpty()) {",
  "expect": 1
 },
 {
  "op": "replace",
  "file": KS,
  "old": "            if (installed.isEmpty()) {",
  "new": "            if (shownInstalled.isEmpty()) {",
  "expect": 1
 },
 {
  "op": "replace",
  "file": KS,
  "old": "                        stringResource(R.string.kodi_installed_empty), style = stageText(17, 500), color = StageColors.Muted,",
  "new": "                        stringResource(if (bannersOnly) R.string.kodi_section_empty else R.string.kodi_installed_empty), style = stageText(17, 500), color = StageColors.Muted,",
  "expect": 1
 },
 {
  "op": "replace",
  "file": KS,
  "old": "                items(installed.chunked(3)) { row ->",
  "new": "                items(shownInstalled.chunked(3)) { row ->",
  "expect": 1
 },
 {
  "op": "replace",
  "file": KS,
  "old": "                        row.forEach { addon -> KodiBannerCard(addon, Modifier.weight(1f), onOpen = { launchAddon(addon) }, onSettings = { openSettingsPage(addon) }) }",
  "new": "                        row.forEach { addon -> KodiBannerCard(addon, Modifier.weight(1f), onOpen = { launchAddon(addon) }, onSettings = { openSettingsPage(addon) }, entry = if (bannersOnly && shownInstalled.firstOrNull()?.id == addon.id) entry else null) }",
  "expect": 1
 },
 {
  "op": "replace",
  "file": KS,
  "old": "                item {\n                    StageSurface(\n                        onClick = {\n                            scope.launch {\n                                withContext(Dispatchers.IO) { KodiStore.clearInstalled(context) }",
  "new": "            if (!bannersOnly) {\n                item {\n                    StageSurface(\n                        onClick = {\n                            scope.launch {\n                                withContext(Dispatchers.IO) { KodiStore.clearInstalled(context) }",
  "expect": 1
 },
 {
  "op": "replace",
  "file": KS,
  "old": "            item {\n                StageSurface(\n                    onClick = { if (!busy) zipLauncher.launch(arrayOf(zipMime)) },",
  "new": "            }\n            if (!bannersOnly) {\n            item {\n                StageSurface(\n                    onClick = { if (!busy) zipLauncher.launch(arrayOf(zipMime)) },",
  "expect": 1
 },
 {
  "op": "replace",
  "file": KS,
  "old": "                }\n            }\n        }\n    }\n}\n}\n\n\npublic data class KodiDirFrame(val title: String, val addon: KodiInstalledAddon, val items: List<KodiDirItem>)",
  "new": "                }\n            }\n            }\n        }\n    }\n}\n}\n\n\npublic data class KodiDirFrame(val title: String, val addon: KodiInstalledAddon, val items: List<KodiDirItem>)",
  "expect": 1
 },
 {
  "op": "replace",
  "file": KS,
  "old": "private fun KodiBannerCard(addon: KodiInstalledAddon, modifier: Modifier = Modifier, onOpen: () -> Unit = {}, onSettings: () -> Unit = {}) {",
  "new": "private fun KodiBannerCard(addon: KodiInstalledAddon, modifier: Modifier = Modifier, onOpen: () -> Unit = {}, onSettings: () -> Unit = {}, entry: FocusRequester? = null) {",
  "expect": 1
 },
 {
  "op": "replace",
  "file": KS,
  "old": "        modifier = modifier,\n        focusStyle = StageFocus.POSTER,",
  "new": "        modifier = if (entry != null) modifier.focusRequester(entry) else modifier,\n        focusStyle = StageFocus.POSTER,",
  "expect": 1
 },
 {
  "op": "replace",
  "file": SH,
  "old": "    var moreChosenItem by remember { mutableStateOf<de.stubebox.tv.features.more.MoreItem?>(null) }",
  "new": "    var moreChosenItem by remember { mutableStateOf<de.stubebox.tv.features.more.MoreItem?>(null) }\n    val kodiEntry = remember { FocusRequester() }",
  "expect": 1
 },
 {
  "op": "replace",
  "file": SH,
  "old": "        if ((selectedSection == MainSection.HOME || selectedSection == MainSection.MORE || selectedSection == MainSection.SETTINGS) && playerMode == PlayerMode.NONE) liveVm.stopPreview()",
  "new": "        if ((selectedSection == MainSection.HOME || selectedSection == MainSection.MORE || selectedSection == MainSection.KODI || selectedSection == MainSection.SETTINGS) && playerMode == PlayerMode.NONE) liveVm.stopPreview()",
  "expect": 1
 },
 {
  "op": "replace",
  "file": SH,
  "old": "                        selectedSection == MainSection.SERIES -> SeriesScreen(\n                            onFullscreen = { openFullscreen() },\n                            onChildFocused = { focusedLayer = ShellLayer.CONTENT },\n                            restoreFocus = restoreFocus,\n                            onRestored = { restoreFocus = false },\n                            onEntryHook = { vodEntry = it },\n                            inlinePreview = inlineVodPreview,\n                            modifier = Modifier.fillMaxSize(),\n                        )",
  "new": "                        selectedSection == MainSection.SERIES -> SeriesScreen(\n                            onFullscreen = { openFullscreen() },\n                            onChildFocused = { focusedLayer = ShellLayer.CONTENT },\n                            restoreFocus = restoreFocus,\n                            onRestored = { restoreFocus = false },\n                            onEntryHook = { vodEntry = it },\n                            inlinePreview = inlineVodPreview,\n                            modifier = Modifier.fillMaxSize(),\n                        )\n\n                        selectedSection == MainSection.KODI -> de.stubebox.tv.features.kodi.KodiPage(\n                            entry = kodiEntry,\n                            modifier = Modifier.fillMaxSize(),\n                            onPlayKodiUrl = { target -> stopVodPreview(); player.play(target.url, title = target.title, userAgent = target.userAgent, httpHeaders = target.httpHeaders, manifestType = target.manifestType); openFullscreen(MainSection.KODI) },\n                            navState = kodiNavState,\n                            bannersOnly = true,\n                        )",
  "expect": 1
 },
 {
  "op": "replace",
  "file": SH,
  "old": "                    MainSection.MORE -> moreEntry",
  "new": "                    MainSection.MORE -> moreEntry\n                    MainSection.KODI -> ({ runCatching { kodiEntry.requestFocus() }.isSuccess })",
  "expect": 1
 },
 {
  "op": "replace",
  "file": SR,
  "old": "    MainSection.MOVIES, MainSection.SERIES, MainSection.DOWNLOADS,",
  "new": "    MainSection.MOVIES, MainSection.SERIES, MainSection.KODI, MainSection.DOWNLOADS,",
  "expect": 1
 },
 {
  "op": "replace",
  "file": SR,
  "old": "        MainSection.SERIES -> StubeboxIcon.SERIES",
  "new": "        MainSection.SERIES -> StubeboxIcon.SERIES\n        MainSection.KODI -> StubeboxIcon.GRID",
  "expect": 1
 },
 {
  "op": "replace",
  "file": NS,
  "old": "    MainSection.SERIES to StubeboxIcon.SERIES,",
  "new": "    MainSection.SERIES to StubeboxIcon.SERIES,\n    MainSection.KODI to StubeboxIcon.GRID,",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/res/values/strings.xml",
  "old": "    <string name=\"kodi_installed_empty\">No addons installed yet. Load the repository below and install one.</string>",
  "new": "    <string name=\"kodi_installed_empty\">No addons installed yet. Load the repository below and install one.</string>\n    <string name=\"kodi_section_empty\">No executable addons installed yet. Install addons in More, then Kodi.</string>",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/res/values-de/strings.xml",
  "old": "    <string name=\"kodi_installed_empty\">Noch keine Addons installiert. Lade unten das Repository und installiere eines.</string>",
  "new": "    <string name=\"kodi_installed_empty\">Noch keine Addons installiert. Lade unten das Repository und installiere eines.</string>\n    <string name=\"kodi_section_empty\">Noch keine ausführbaren Addons installiert. Installiere Addons unter Mehr, dann Kodi.</string>",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "gradle/libs.versions.toml",
  "old": "stubeboxCore = \"1.3.13\"",
  "new": "stubeboxCore = \"1.3.14\"",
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
