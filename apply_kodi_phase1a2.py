#!/usr/bin/env python3
"""Kodi-Light Phase 1a.2: repo URL id-folder fix, display-name cleanup, icon
fallbacks, warning triangle on Remove-all, and the Kodi logo as sheet icon.

Repository zips live at <base>/<id>/<id>-<version>.zip (id folder plus file).
Display names from addon.xml are stripped of Kodi [B]...[/B] markup, asset
files are only used when they exist, and icon/fanart fall back to the files
in the addon folder. The Remove-all row gains the warning triangle. The More
sheet Kodi item now shows the attached Kodi logo (white silhouette PNG in
drawable-nodpi, tinted like the other sheet icons) via a new imageRes
parameter on StageGroupItem. New file-path literals are declared safe.

Run in the App repo (~/stubebox-upload/Stubebox) on branch feature/kodi:
  python3 apply_kodi_phase1a2.py [--check]
Idempotent; aborts without changes if an anchor does not match exactly once.
"""
import base64, json, sys
from pathlib import Path

OPS = json.loads(r'''
[{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt","old":"            baseUrl.trimEnd(SLASH) + SLASH + addon.id + \"-\" + addon.version + \".zip\",","new":"            baseUrl.trimEnd(SLASH) + SLASH + addon.id + SLASH + addon.id + \"-\" + addon.version + \".zip\","},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt","old":"/** Where installed addons live and how their addon.xml is read. */","new":"private fun cleanMarkup(text: String): String {\n    val out = StringBuilder()\n    var inTag = false\n    for (ch in text) {\n        when {\n            ch == '[' -> inTag = true\n            ch == ']' -> inTag = false\n            else -> if (!inTag) out.append(ch)\n        }\n    }\n    return out.toString()\n}\n\n/** Where installed addons live and how their addon.xml is read. */"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt","old":"            name = name.ifBlank { id },","new":"            name = cleanMarkup(name).ifBlank { id },"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt","old":"result.add(KodiRepoAddon(id, name.ifBlank { id }, version, library, iconUrl, fanartUrl))","new":"result.add(KodiRepoAddon(id, cleanMarkup(name).ifBlank { id }, version, library, iconUrl, fanartUrl))"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt","old":"                            if (key == \"icon\") iconFile = file else if (key == \"fanart\") fanartFile = file","new":"                            if (key == \"icon\" && file.isFile) iconFile = file else if (key == \"fanart\" && file.isFile) fanartFile = file"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt","old":"        if (id.isBlank()) return null\n        return KodiInstalledAddon(","new":"        if (iconFile == null) {\n            iconFile = listOf(File(folder, \"icon.png\"), File(folder, \"icon.jpg\")).firstOrNull { it.isFile }\n        }\n        if (fanartFile == null) {\n            fanartFile = listOf(File(folder, \"fanart.jpg\"), File(folder, \"fanart.png\")).firstOrNull { it.isFile }\n        }\n        if (id.isBlank()) return null\n        return KodiInstalledAddon("},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt","old":"import de.stubebox.tv.ui.theme.StageColors\n","new":"import de.stubebox.tv.ui.theme.StageColors\nimport de.stubebox.tv.ui.theme.stageAccent\n"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt","old":"                        Row(Modifier.fillMaxWidth().height(60.mpx).padding(horizontal = 20.mpx), verticalAlignment = Alignment.CenterVertically) {","new":"                        Row(Modifier.fillMaxWidth().height(60.mpx).padding(horizontal = 20.mpx), verticalAlignment = Alignment.CenterVertically) {\n                            StubeboxIcon(StubeboxIcon.WARNING, stageAccent.accent, Modifier.padding(end = 10.mpx).size(22.mpx))"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/more/MoreScreen.kt","old":"            item(MoreItem.KODI, StubeboxIcon.GRID, stringResource(R.string.kodi_title), kodiCount.toString(), false)","new":"            StageGroupItem(\n                text = stringResource(R.string.kodi_title), icon = StubeboxIcon.GRID,\n                onClick = { choose(MoreItem.KODI) },\n                modifier = Modifier.focusRequester(itemFocus.getValue(MoreItem.KODI)),\n                value = kodiCount.toString(), selected = selected == MoreItem.KODI,\n                imageRes = R.drawable.kodi_logo,\n            )"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/ui/stage/StageComponents.kt","old":"import androidx.compose.foundation.background\n","new":"import androidx.compose.foundation.background\nimport androidx.compose.foundation.Image\n"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/ui/stage/StageComponents.kt","old":"import androidx.compose.ui.input.pointer.pointerInput\n","new":"import androidx.compose.ui.input.pointer.pointerInput\nimport androidx.compose.ui.layout.ContentScale\nimport androidx.compose.ui.res.painterResource\n"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/ui/stage/StageComponents.kt","old":"    value: String? = null,\n    selected: Boolean = false,\n    warn: Boolean = false,\n) {","new":"    value: String? = null,\n    selected: Boolean = false,\n    warn: Boolean = false,\n    imageRes: Int = 0,\n) {"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/ui/stage/StageComponents.kt","old":"            StageIcon(icon, on ?: if (selected) a.accent else StageColors.Muted, 23.mpx)","new":"            val iconTint = on ?: if (selected) a.accent else StageColors.Muted\n            if (imageRes != 0) {\n                Image(painterResource(imageRes), null, Modifier.size(23.mpx), contentScale = ContentScale.Fit, colorFilter = ColorFilter.tint(iconTint))\n            } else {\n                StageIcon(icon, iconTint, 23.mpx)\n            }"},{"op":"append","file":"tools/i18n/safe_literals.txt","content":"1\tfile-path\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\ticon.png\n1\tfile-path\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\ticon.jpg\n1\tfile-path\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\tfanart.jpg\n1\tfile-path\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\tfanart.png\n"},{"op":"writeBytes","file":"app/src/main/res/drawable-nodpi/kodi_logo.png","contentBase64":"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"}]
''')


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
