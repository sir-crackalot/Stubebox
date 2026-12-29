#!/usr/bin/env python3
"""
App: Kodi window layout + play flow (1e.5).
Layout (screenshots 27.12.):
- In the Kodi section both titles (page "Kodi" and "Installed addons")
  are gone; the banner grid starts below the preview zone (spacer)
  and indented 64 mpx so its left edge aligns with the preview
  video/lettering left edge, in both states (with and without video).
- Grey Kodi logo behind the lettering wordmark in the placeholder.
- 5 banners per row in the Kodi section (3 elsewhere).
Play flow (user wish):
- A stream started in the Kodi section plays fullscreen FIRST
  (dock flag set at play time); Back from fullscreen docks it into
  the preview strip and it keeps playing there.
- Playing no longer clears the directory stack: Back/Stop from a
  Kodi stream returns into the last addon menu instead of the
  banner root (both in the section and in More > Kodi).
Run inside the Stubebox repo (feature/kodi):
  cd ~/stubebox-upload/Stubebox
  python3 apply_app_kodi1e5.py [--check]
Idempotent. Verify SHA-256 before running.
"""
import base64, json, sys
from pathlib import Path

KS = "app/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt"
SH = "app/src/main/java/de/stubebox/tv/features/shell/StubeboxShell.kt"

OPS = [
 {
  "op": "replace",
  "file": KS,
  "old": "        Text(stringResource(R.string.kodi_title), style = stageText(34, 800), color = StageColors.Text, maxLines = 1, overflow = TextOverflow.Ellipsis)\n        if (bannersOnly && status.isNotBlank()) {",
  "new": "        if (!bannersOnly) {\n            Text(stringResource(R.string.kodi_title), style = stageText(34, 800), color = StageColors.Text, maxLines = 1, overflow = TextOverflow.Ellipsis)\n        }\n        if (bannersOnly && status.isNotBlank()) {",
  "expect": 1
 },
 {
  "op": "replace",
  "file": KS,
  "old": "            if (target != null) {\n                dirStack = emptyList()\n                onPlayKodiUrl(target)",
  "new": "            if (target != null) {\n                onPlayKodiUrl(target)",
  "expect": 1
 },
 {
  "op": "replace",
  "file": KS,
  "old": "            Modifier.padding(top = 22.mpx).weight(1f).fillMaxWidth(),",
  "new": "            Modifier.padding(start = if (bannersOnly) 64.mpx else 0.mpx, top = 22.mpx).weight(1f).fillMaxWidth(),",
  "expect": 1
 },
 {
  "op": "replace",
  "file": KS,
  "old": "        ) {\n            if (!bannersOnly) {\n            item {\n                StageSurface(\n                    onClick = {\n                        enabled = !enabled",
  "new": "        ) {\n            if (bannersOnly) {\n                item { Spacer(Modifier.height(400.mpx)) }\n            }\n            if (!bannersOnly) {\n            item {\n                StageSurface(\n                    onClick = {\n                        enabled = !enabled",
  "expect": 1
 },
 {
  "op": "replace",
  "file": KS,
  "old": "            item { KodiSectionTitle(stringResource(R.string.kodi_installed_title)) }",
  "new": "            if (!bannersOnly) {\n                item { KodiSectionTitle(stringResource(R.string.kodi_installed_title)) }\n            }",
  "expect": 1
 },
 {
  "op": "replace",
  "file": KS,
  "old": "                items(shownInstalled.chunked(3)) { row ->",
  "new": "                items(shownInstalled.chunked(if (bannersOnly) 5 else 3)) { row ->",
  "expect": 1
 },
 {
  "op": "replace",
  "file": KS,
  "old": "                        repeat(3 - row.size) { Spacer(Modifier.weight(1f)) }",
  "new": "                        repeat((if (bannersOnly) 5 else 3) - row.size) { Spacer(Modifier.weight(1f)) }",
  "expect": 1
 },
 {
  "op": "replace",
  "file": KS,
  "old": "    if (showLettering) {",
  "new": "    if (showLettering && dirStack.isEmpty() && settingsAddon == null) {",
  "expect": 1
 },
 {
  "op": "replace",
  "file": KS,
  "old": "            Text(stringResource(R.string.kodi_title), style = stageText(54, 800), color = StageColors.Text, maxLines = 1)",
  "new": "            androidx.compose.foundation.Image(painter = androidx.compose.ui.res.painterResource(R.drawable.kodi_logo), contentDescription = null, modifier = Modifier.size(210.mpx), colorFilter = androidx.compose.ui.graphics.ColorFilter.tint(StageColors.Muted))\n            Text(stringResource(R.string.kodi_title), style = stageText(54, 800), color = StageColors.Text, maxLines = 1)",
  "expect": 1
 },
 {
  "op": "replace",
  "file": SH,
  "old": "zapSource = MainSection.KODI; kodiDocked = true; previewPlayer() },",
  "new": "zapSource = MainSection.KODI; kodiDocked = true; openFullscreen(MainSection.KODI) },",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt",
  "old": "            isAvPlugin = isPluginSource && !id.startsWith(\"inputstream.\") && (provides.isBlank() || provides.contains(\"video\") || provides.contains(\"audio\")),",
  "new": "            isAvPlugin = isPluginSource && !id.startsWith(\"inputstream.\") && !id.startsWith(\"script.module.\") && (provides.isBlank() || provides.contains(\"video\") || provides.contains(\"audio\")),",
  "expect": 1
 },
 {
  "op": "append",
  "file": "tools/i18n/safe_literals.txt",
  "content": "1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\tscript.module."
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
