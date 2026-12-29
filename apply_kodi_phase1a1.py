#!/usr/bin/env python3
"""Kodi-Light Phase 1a.1: fix repository zip URL + install from zip.

The official Kodi repository serves each addon zip directly in the addon folder
(<base>/<id>/<id>-<version>.zip) - the version subfolder in the Phase 1a URL
returned 404. This patch builds the correct URL and adds the missing
"Install from zip" option: a document picker (OpenDocument, zip mime) whose
chosen file is copied, unpacked into staging and moved into the addon store
under the id from its addon.xml. Safe-literal counts are adjusted (.zip 2->3,
new incoming/staging segments, screen empty literals 3->4).

Run in the App repo (~/stubebox-upload/Stubebox) on branch feature/kodi:
  python3 apply_kodi_phase1a1.py [--check]
Idempotent; aborts without changes if an anchor does not match exactly once.
"""
import json, sys
from pathlib import Path

OPS = json.loads(r'''
[{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt","old":"            baseUrl.trimEnd(SLASH) + SLASH + addon.id + SLASH + addon.version + SLASH + addon.id + \"-\" + addon.version + \".zip\",","new":"            baseUrl.trimEnd(SLASH) + SLASH + addon.id + \"-\" + addon.version + \".zip\","},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt","old":"import android.content.Context\n","new":"import android.content.Context\nimport android.net.Uri\n"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt","old":"    private fun parseInstalled(folder: File): KodiInstalledAddon? {","new":"    fun parseInstalled(folder: File): KodiInstalledAddon? {"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt","old":"    private fun unzip(zipFile: File, target: File) {","new":"    fun installLocal(context: Context, uri: Uri): String {\n        val staging = File(KodiStore.rootDir(context), \"staging\")\n        staging.deleteRecursively()\n        val tmp = File(context.cacheDir, \"incoming\" + \".zip\")\n        try {\n            val input = context.contentResolver.openInputStream(uri) ?: throw IllegalArgumentException()\n            input.use { stream -> tmp.outputStream().use { output -> stream.copyTo(output) } }\n            unzip(tmp, staging)\n            val addon = KodiStore.parseInstalled(staging) ?: throw IllegalArgumentException()\n            val target = File(KodiStore.addonsDir(context), addon.id)\n            target.deleteRecursively()\n            if (!staging.renameTo(target)) {\n                staging.copyRecursively(target, overwrite = true)\n                staging.deleteRecursively()\n            }\n            return addon.id\n        } finally {\n            tmp.delete()\n            staging.deleteRecursively()\n        }\n    }\n\n    private fun unzip(zipFile: File, target: File) {"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt","old":"import coil3.compose.AsyncImage\n","new":"import coil3.compose.AsyncImage\nimport androidx.activity.compose.rememberLauncherForActivityResult\nimport androidx.activity.result.contract.ActivityResultContracts\n"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt","old":"    val separator = stringResource(R.string.content_epg_bits_separator)\n","new":"    val separator = stringResource(R.string.content_epg_bits_separator)\n    val zipMime = stringResource(R.string.kodi_zip_mime)\n"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt","old":"    LaunchedEffect(Unit) {","new":"    val zipLauncher = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->\n        if (uri != null) {\n            busy = true\n            status = installingText\n            scope.launch {\n                try {\n                    withContext(Dispatchers.IO) { KodiInstaller.installLocal(context, uri) }\n                    installed = withContext(Dispatchers.IO) { KodiStore.installed(context) }\n                    status = doneText\n                } catch (e: Exception) {\n                    status = failedText + separator + (e.message ?: \"\")\n                } finally {\n                    busy = false\n                }\n            }\n        }\n    }\n\n    LaunchedEffect(Unit) {"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt","old":"            item { KodiSectionTitle(stringResource(R.string.kodi_repo_title)) }","new":"            item {\n                StageSurface(\n                    onClick = { if (!busy) zipLauncher.launch(arrayOf(zipMime)) },\n                    radius = 18.mpx,\n                    modifier = Modifier.fillMaxWidth(),\n                    focusStyle = StageFocus.FX,\n                    idle = Modifier.background(StageColors.ControlFill, RoundedCornerShape(18.mpx)),\n                    enabled = !busy,\n                ) { focused ->\n                    Row(Modifier.fillMaxWidth().height(64.mpx).padding(horizontal = 20.mpx), verticalAlignment = Alignment.CenterVertically) {\n                        Text(stringResource(R.string.kodi_install_from_zip), style = stageText(19, 600), color = if (focused) StageColors.Text else StageColors.Muted, maxLines = 1, overflow = TextOverflow.Ellipsis)\n                    }\n                }\n            }\n            item { KodiSectionTitle(stringResource(R.string.kodi_repo_title)) }"},{"op":"replace","file":"app/src/main/res/values/strings.xml","old":"</resources>","new":"    <string name=\"kodi_install_from_zip\">Install from zip</string>\n    <string name=\"kodi_zip_mime\" translatable=\"false\">application/zip</string>\n</resources>"},{"op":"replace","file":"app/src/main/res/values-de/strings.xml","old":"</resources>","new":"    <string name=\"kodi_install_from_zip\">Aus ZIP installieren</string>\n</resources>"},{"op":"replace","file":"tools/i18n/safe_literals.txt","old":"2\tfile-path\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\t.zip","new":"3\tfile-path\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\t.zip"},{"op":"replace","file":"tools/i18n/safe_literals.txt","old":"3\tempty\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt\t\\0","new":"4\tempty\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt\t\\0"},{"op":"append","file":"tools/i18n/safe_literals.txt","content":"1\tfile-path\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\tincoming\n1\tfile-path\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\tstaging\n"}]
''')


def main():
    check = "--check" in sys.argv
    root = Path(".")
    pending = {}
    for op in OPS:
        p = root / op["file"]
        s = pending.get(str(p))
        if op["op"] == "write":
            if s is not None:
                if s == op["content"]:
                    continue
                print(f"EXISTS DIFFERENT {p}")
                return 1
            if p.is_file():
                if p.read_text(encoding="utf-8") == op["content"]:
                    continue
                print(f"EXISTS DIFFERENT {p}")
                return 1
            pending[str(p)] = op["content"]
            continue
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
        if n != 1:
            print(f"ANCHOR MISMATCH ({n}x) in {p}:\n{op['old'][:120]}")
            return 1
        pending[str(p)] = s.replace(op["old"], op["new"])
    for path, s in pending.items():
        print(("CHECK OK " if check else "PATCHED ") + path)
        if not check:
            out = Path(path)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(s, encoding="utf-8")
    if not pending:
        print("already applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
