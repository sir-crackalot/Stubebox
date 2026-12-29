#!/usr/bin/env python3
"""
App: strip Kodi markup in titles/dialogs, Kodi page settings button (1e.9).
- cleanMarkup now also applied to directory item labels/label2/plot, play
  titles, and Dialog select/text/multiselect headings + options.
- Kodi section: gear button in the header slot (reachable from the banner
  grid with Up) opens a settings page listing the AV addons with visibility
  toggles and up/down reorder buttons; prefs kodi_light hidden_addons +
  addon_order, applied to the section banner grid.
Run inside the Stubebox repo (feature/kodi):
  cd ~/stubebox-upload/Stubebox
  python3 apply_app_kodi1e9.py [--check]
Idempotent. Verify SHA-256 before running.
"""
import base64, json, sys
from pathlib import Path

KS = "app/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt"
SH = "app/src/main/java/de/stubebox/tv/features/shell/StubeboxShell.kt"

OPS = [
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt",
  "old": "private const val PREFS_NAME = \"kodi_light\"\nprivate const val PREFS_ENABLED = \"enabled\"\nprivate const val PREFS_REPOS = \"repositories\"",
  "new": "private const val PREFS_NAME = \"kodi_light\"\nprivate const val PREFS_ENABLED = \"enabled\"\nprivate const val PREFS_REPOS = \"repositories\"\nprivate const val PREFS_HIDDEN_ADDONS = \"hidden_addons\"\nprivate const val PREFS_ADDON_ORDER = \"addon_order\"",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt",
  "old": "    fun setRepositories(context: Context, urls: List<String>) {\n        context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE).edit()\n            .putString(PREFS_REPOS, urls.joinToString(NEWLINE.toString())).apply()\n    }\n}",
  "new": "    fun setRepositories(context: Context, urls: List<String>) {\n        context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE).edit()\n            .putString(PREFS_REPOS, urls.joinToString(NEWLINE.toString())).apply()\n    }\n\n    fun hiddenAddons(context: Context): List<String> =\n        context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE).getString(PREFS_HIDDEN_ADDONS, null)\n            ?.split(NEWLINE)?.map { it.trim() }?.filter { it.isNotBlank() }?.distinct() ?: emptyList()\n\n    fun setHiddenAddons(context: Context, ids: List<String>) {\n        context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE).edit()\n            .putString(PREFS_HIDDEN_ADDONS, ids.joinToString(NEWLINE.toString())).apply()\n    }\n\n    fun addonOrder(context: Context): List<String> =\n        context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE).getString(PREFS_ADDON_ORDER, null)\n            ?.split(NEWLINE)?.map { it.trim() }?.filter { it.isNotBlank() }?.distinct() ?: emptyList()\n\n    fun setAddonOrder(context: Context, ids: List<String>) {\n        context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE).edit()\n            .putString(PREFS_ADDON_ORDER, ids.joinToString(NEWLINE.toString())).apply()\n    }\n}",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt",
  "old": "                    label = firstNonBlank(info?.optString(\"title\"), item?.optString(\"label\"), url),",
  "new": "                    label = cleanMarkup(firstNonBlank(info?.optString(\"title\"), item?.optString(\"label\"), url)),",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt",
  "old": "                    label2 = item?.optString(\"label2\").orEmpty(),",
  "new": "                    label2 = cleanMarkup(item?.optString(\"label2\").orEmpty()),",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt",
  "old": "                    plot = info?.optString(\"plot\")?.ifBlank { null },",
  "new": "                    plot = info?.optString(\"plot\")?.ifBlank { null }?.let { cleanMarkup(it) },",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt",
  "old": "        val title = item?.optJSONObject(\"info\")?.optString(\"title\")?.ifBlank { null }\n            ?: item?.optString(\"label\")?.ifBlank { null }\n            ?: fallbackTitle",
  "new": "        val title = item?.optJSONObject(\"info\")?.optString(\"title\")?.ifBlank { null }\n            ?: item?.optString(\"label\")?.ifBlank { null }\n            ?: fallbackTitle\n        val cleanTitle = title?.let { cleanMarkup(it) }",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt",
  "old": "        return KodiPlayTarget(\n            url = cleanUrl,\n            title = title,",
  "new": "        return KodiPlayTarget(\n            url = cleanUrl,\n            title = cleanTitle,",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt",
  "old": "KodiDialogBridge.showSelect(req.optString(\"heading\"), options, req.optInt(\"preselect\", -1))",
  "new": "KodiDialogBridge.showSelect(cleanMarkup(req.optString(\"heading\")), options.map { cleanMarkup(it) }, req.optInt(\"preselect\", -1))",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt",
  "old": "KodiDialogBridge.showText(req.optString(\"heading\"), req.optString(\"default\"))",
  "new": "KodiDialogBridge.showText(cleanMarkup(req.optString(\"heading\")), cleanMarkup(req.optString(\"default\")))",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt",
  "old": "KodiDialogBridge.showMultiSelect(req.optString(\"heading\"), options, preselect)",
  "new": "KodiDialogBridge.showMultiSelect(cleanMarkup(req.optString(\"heading\")), options.map { cleanMarkup(it) }, preselect)",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt",
  "old": "class KodiNavState {\n    var dirStack: List<KodiDirFrame> = emptyList()\n    var settingsAddon: KodiInstalledAddon? = null\n}",
  "new": "class KodiNavState {\n    var dirStack: List<KodiDirFrame> = emptyList()\n    var settingsAddon: KodiInstalledAddon? = null\n    var sectionSettings: Boolean = false\n}",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt",
  "old": "    var settingsAddon by remember { mutableStateOf(navState?.settingsAddon) }",
  "new": "    var settingsAddon by remember { mutableStateOf(navState?.settingsAddon) }\n    var sectionSettings by remember { mutableStateOf(navState?.sectionSettings ?: false) }\n    var hiddenIds by remember { mutableStateOf(KodiPrefs.hiddenAddons(context).toSet()) }\n    var orderIds by remember { mutableStateOf(KodiPrefs.addonOrder(context)) }",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt",
  "old": "    LaunchedEffect(dirStack, settingsAddon) {\n        navState?.let { holder ->\n            holder.dirStack = dirStack\n            holder.settingsAddon = settingsAddon\n        }\n    }",
  "new": "    LaunchedEffect(dirStack, settingsAddon, sectionSettings) {\n        navState?.let { holder ->\n            holder.dirStack = dirStack\n            holder.settingsAddon = settingsAddon\n            holder.sectionSettings = sectionSettings\n        }\n    }",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt",
  "old": "    val shownInstalled = installed.filter { addon -> !bannersOnly || addon.isAvPlugin }",
  "new": "    val avInstalled = installed.filter { addon -> addon.isAvPlugin }\n    val orderedAvInstalled = if (orderIds.isEmpty()) avInstalled else avInstalled.sortedBy { addon -> orderIds.indexOf(addon.id).takeIf { it >= 0 } ?: orderIds.size }\n    val shownInstalled = if (!bannersOnly) installed else orderedAvInstalled.filter { addon -> addon.id !in hiddenIds }",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt",
  "old": "    BackHandler(enabled = dirStack.isNotEmpty() || settingsAddon != null) {\n        if (settingsAddon != null) settingsAddon = null else dirStack = dirStack.dropLast(1)\n    }",
  "new": "    BackHandler(enabled = dirStack.isNotEmpty() || settingsAddon != null || sectionSettings) {\n        if (settingsAddon != null) settingsAddon = null else if (sectionSettings) sectionSettings = false else dirStack = dirStack.dropLast(1)\n    }",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt",
  "old": "    LaunchedEffect(dirStack, settingsAddon) {\n        if (dirStack.isNotEmpty() || settingsAddon != null) {\n            runCatching { dirEntry.requestFocus() }\n        }\n    }",
  "new": "    LaunchedEffect(dirStack, settingsAddon, sectionSettings) {\n        if (dirStack.isNotEmpty() || settingsAddon != null || sectionSettings) {\n            runCatching { dirEntry.requestFocus() }\n        }\n    }",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt",
  "old": "                val slotPreview = inlinePreview\n                if (slotPreview != null) slotPreview()",
  "new": "                val slotPreview = inlinePreview\n                if (slotPreview != null) slotPreview()\n                if (dirStack.isEmpty() && settingsAddon == null && !sectionSettings) {\n                    StageSurface(\n                        onClick = { sectionSettings = true },\n                        radius = 16.mpx,\n                        modifier = Modifier.align(Alignment.TopEnd),\n                        focusStyle = StageFocus.FX,\n                        idle = Modifier.background(StageColors.ControlFill, RoundedCornerShape(16.mpx)),\n                    ) { focused ->\n                        Row(Modifier.height(56.mpx).padding(horizontal = 18.mpx), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.mpx)) {\n                            StubeboxIcon(StubeboxIcon.SETTINGS, if (focused) StageColors.Text else StageColors.Muted, Modifier.size(26.mpx))\n                            Text(stringResource(R.string.kodi_page_settings_title), style = stageText(17, 600), color = if (focused) StageColors.Text else StageColors.Muted, maxLines = 1, overflow = TextOverflow.Ellipsis)\n                        }\n                    }\n                }",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt",
  "old": "        } else if (frame != null) {",
  "new": "        } else if (bannersOnly && sectionSettings) {\n            KodiSectionSettingsList(\n                addons = orderedAvInstalled,\n                hiddenIds = hiddenIds,\n                entry = dirEntry,\n                emptyText = stringResource(R.string.kodi_section_empty),\n                onToggle = { addon ->\n                    hiddenIds = if (addon.id in hiddenIds) hiddenIds - addon.id else hiddenIds + addon.id\n                    KodiPrefs.setHiddenAddons(context, hiddenIds.toList())\n                },\n                onMove = { addon, delta ->\n                    val order = orderedAvInstalled.map { it.id }.toMutableList()\n                    val from = order.indexOf(addon.id)\n                    if (from >= 0) {\n                        val to = (from + delta).coerceIn(0, order.lastIndex)\n                        if (to != from) {\n                            order.removeAt(from)\n                            order.add(to, addon.id)\n                            orderIds = order\n                            KodiPrefs.setAddonOrder(context, orderIds)\n                        }\n                    }\n                },\n            )\n        } else if (frame != null) {",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt",
  "old": "    if (showLettering && dirStack.isEmpty() && settingsAddon == null) {",
  "new": "    if (showLettering && dirStack.isEmpty() && settingsAddon == null && !sectionSettings) {",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt",
  "old": "}\n\n@Composable\nprivate fun KodiAddonSettingsList(",
  "new": "}\n\n@Composable\nprivate fun KodiSectionSettingsList(\n    addons: List<KodiInstalledAddon>,\n    hiddenIds: Set<String>,\n    entry: FocusRequester,\n    emptyText: String,\n    onToggle: (KodiInstalledAddon) -> Unit,\n    onMove: (KodiInstalledAddon, Int) -> Unit,\n) {\n    Column(Modifier.padding(top = 22.mpx).fillMaxSize()) {\n        Text(stringResource(R.string.kodi_page_settings_title), style = stageText(22, 800), color = StageColors.Text, maxLines = 1, overflow = TextOverflow.Ellipsis, modifier = Modifier.padding(bottom = 12.mpx))\n        LazyColumn(\n            Modifier.weight(1f).fillMaxWidth(),\n            contentPadding = PaddingValues(bottom = 40.mpx),\n            verticalArrangement = Arrangement.spacedBy(12.mpx),\n        ) {\n            if (addons.isEmpty()) {\n                item {\n                    Text(emptyText, style = stageText(17, 500), color = StageColors.Muted, modifier = Modifier.padding(horizontal = 4.mpx))\n                }\n            }\n            itemsIndexed(addons) { index, addon ->\n                val visible = addon.id !in hiddenIds\n                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(12.mpx), verticalAlignment = Alignment.CenterVertically) {\n                    StageSurface(\n                        onClick = { onToggle(addon) },\n                        radius = 14.mpx,\n                        modifier = Modifier.weight(1f).then(if (index == 0) Modifier.focusRequester(entry) else Modifier),\n                        focusStyle = StageFocus.FX,\n                        idle = Modifier.background(StageColors.ControlFill, RoundedCornerShape(14.mpx)),\n                    ) { focused ->\n                        Row(Modifier.fillMaxWidth().height(64.mpx).padding(horizontal = 16.mpx), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(14.mpx)) {\n                            Box(Modifier.size(26.mpx).clip(RoundedCornerShape(6.mpx)).background(if (visible) stageAccent.accent else StageColors.ControlFill))\n                            Column(Modifier.weight(1f)) {\n                                Text(addon.name, style = stageText(19, 600), color = if (focused) StageColors.Text else StageColors.Muted, maxLines = 1, overflow = TextOverflow.Ellipsis)\n                                Text(addon.version, style = stageText(15, 500), color = StageColors.Dim, maxLines = 1, overflow = TextOverflow.Ellipsis)\n                            }\n                        }\n                    }\n                    StageSurface(\n                        onClick = { onMove(addon, -1) },\n                        radius = 14.mpx,\n                        modifier = Modifier.size(56.mpx),\n                        focusStyle = StageFocus.FX,\n                        idle = Modifier.background(StageColors.ControlFill, RoundedCornerShape(14.mpx)),\n                    ) { focused ->\n                        Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {\n                            StubeboxIcon(StubeboxIcon.CHEVRON_UP, if (focused) StageColors.Text else StageColors.Muted, Modifier.size(26.mpx))\n                        }\n                    }\n                    StageSurface(\n                        onClick = { onMove(addon, 1) },\n                        radius = 14.mpx,\n                        modifier = Modifier.size(56.mpx),\n                        focusStyle = StageFocus.FX,\n                        idle = Modifier.background(StageColors.ControlFill, RoundedCornerShape(14.mpx)),\n                    ) { focused ->\n                        Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {\n                            StubeboxIcon(StubeboxIcon.CHEVRON_DOWN, if (focused) StageColors.Text else StageColors.Muted, Modifier.size(26.mpx))\n                        }\n                    }\n                }\n            }\n        }\n    }\n}\n\n@Composable\nprivate fun KodiAddonSettingsList(",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/res/values/strings.xml",
  "old": "    <string name=\"kodi_title\">Kodi</string>",
  "new": "    <string name=\"kodi_title\">Kodi</string>\n    <string name=\"kodi_page_settings_title\">Kodi page settings</string>",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/res/values-de/strings.xml",
  "old": "    <string name=\"kodi_title\">Kodi</string>",
  "new": "    <string name=\"kodi_title\">Kodi</string>\n    <string name=\"kodi_page_settings_title\">Kodi-Seite Einstellungen</string>",
  "expect": 1
 },
 {
  "op": "append",
  "file": "tools/i18n/safe_literals.txt",
  "content": "1\tpreference-key\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\thidden_addons\n1\tpreference-key\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\taddon_order\n"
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
