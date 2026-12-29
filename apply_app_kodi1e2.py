#!/usr/bin/env python3
"""
App: Kodi dialog readability + return navigation + deeper trace (1e.2).
1) KodiSelectDialog used StageColors.ControlFill (6% alpha) as its
   panel background - practically transparent over the scrim. Now
   the solid GlassOff panel colour.
2) Browse UI is disposed while fullscreen plays, so the Kodi page
   lost its directory stack (and More its page) on every film: the
   user landed back at the More root. The stack/settings addon now
   live in a KodiNavState holder remembered by the Shell (and the
   More page choice is mirrored to the Shell), so Stopp/Back from
   a Kodi film returns to the exact directory list.
3) Diagnostics: the network trace now resets its dedup set per run
   and also traces failed imports (builtins.__import__), pkgutil
   walk_packages yields, and legacy-loader availability - xShip
   scrapers produced zero network traffic (empty source list),
   which points at scraper module loading, not at the sites.
Run inside the Stubebox repo (feature/kodi):
  cd ~/stubebox-upload/Stubebox
  python3 apply_app_kodi1e2.py [--check]
Idempotent. Verify SHA-256 before running.
"""
import base64, json, sys
from pathlib import Path

OPS = [
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt",
  "old": "@Composable\nfun KodiPage(entry: FocusRequester, modifier: Modifier = Modifier, onPlayKodiUrl: (KodiPlayTarget) -> Unit = {}) {",
  "new": "class KodiNavState {\n    var dirStack: List<KodiDirFrame> = emptyList()\n    var settingsAddon: KodiInstalledAddon? = null\n}\n\n@Composable\nfun KodiPage(entry: FocusRequester, modifier: Modifier = Modifier, onPlayKodiUrl: (KodiPlayTarget) -> Unit = {}, navState: KodiNavState? = null) {",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt",
  "old": "    var dirStack by remember { mutableStateOf<List<KodiDirFrame>>(emptyList()) }",
  "new": "    var dirStack by remember { mutableStateOf(navState?.dirStack ?: emptyList()) }",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt",
  "old": "    var settingsAddon by remember { mutableStateOf<KodiInstalledAddon?>(null) }",
  "new": "    var settingsAddon by remember { mutableStateOf(navState?.settingsAddon) }",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt",
  "old": "    var editingSetting by remember { mutableStateOf<KodiSettingEntry?>(null) }",
  "new": "    var editingSetting by remember { mutableStateOf<KodiSettingEntry?>(null) }\n    LaunchedEffect(dirStack, settingsAddon) {\n        navState?.let { holder ->\n            holder.dirStack = dirStack\n            holder.settingsAddon = settingsAddon\n        }\n    }",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt",
  "old": "Modifier.widthIn(min = 520.mpx, max = 760.mpx).clip(RoundedCornerShape(18.mpx)).background(StageColors.ControlFill).padding(20.mpx),",
  "new": "Modifier.widthIn(min = 520.mpx, max = 760.mpx).clip(RoundedCornerShape(18.mpx)).background(StageColors.GlassOff).padding(20.mpx),",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/more/MoreScreen.kt",
  "old": "import de.stubebox.tv.features.kodi.KodiPage",
  "new": "import de.stubebox.tv.features.kodi.KodiNavState\nimport de.stubebox.tv.features.kodi.KodiPage",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/more/MoreScreen.kt",
  "old": "    onPlayKodiUrl: (KodiPlayTarget) -> Unit = {},",
  "new": "    onPlayKodiUrl: (KodiPlayTarget) -> Unit = {},\n    kodiNavState: KodiNavState? = null,\n    initialChosen: MoreItem? = null,\n    onChosenChange: (MoreItem) -> Unit = {},",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/more/MoreScreen.kt",
  "old": "    var chosen by rememberSaveable { mutableStateOf(MoreItem.SETTINGS) }",
  "new": "    var chosen by rememberSaveable { mutableStateOf(initialChosen ?: MoreItem.SETTINGS) }",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/more/MoreScreen.kt",
  "old": "    val selected by rememberUpdatedState(if (pinShut(chosen)) MoreItem.SETTINGS else chosen)",
  "new": "    val selected by rememberUpdatedState(if (pinShut(chosen)) MoreItem.SETTINGS else chosen)\n    LaunchedEffect(chosen) { onChosenChange(chosen) }",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/more/MoreScreen.kt",
  "old": "MoreItem.KODI -> KodiPage(entry = pageTarget, modifier = Modifier.fillMaxSize(), onPlayKodiUrl = onPlayKodiUrl)",
  "new": "MoreItem.KODI -> KodiPage(entry = pageTarget, modifier = Modifier.fillMaxSize(), onPlayKodiUrl = onPlayKodiUrl, navState = kodiNavState)",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/shell/StubeboxShell.kt",
  "old": "    var zapSource by shellVm.zapSource",
  "new": "    var zapSource by shellVm.zapSource\n    val kodiNavState = remember { de.stubebox.tv.features.kodi.KodiNavState() }\n    var moreChosenItem by remember { mutableStateOf<de.stubebox.tv.features.more.MoreItem?>(null) }",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/shell/StubeboxShell.kt",
  "old": "onPlayKodiUrl = { target -> stopVodPreview(); player.play(target.url, title = target.title, userAgent = target.userAgent, httpHeaders = target.httpHeaders, manifestType = target.manifestType); openFullscreen(MainSection.MORE) },",
  "new": "onPlayKodiUrl = { target -> stopVodPreview(); player.play(target.url, title = target.title, userAgent = target.userAgent, httpHeaders = target.httpHeaders, manifestType = target.manifestType); openFullscreen(MainSection.MORE) },\n                            kodiNavState = kodiNavState,\n                            initialChosen = moreChosenItem,\n                            onChosenChange = { moreChosenItem = it },",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/python/kodi_runner.py",
  "old": "    _install_net_trace()",
  "new": "    _install_net_trace()\n    _NET_TRACE[\"seen\"].clear()",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/python/kodi_runner.py",
  "old": "        _rq.sessions.Session.request = _traced_request\n    except Exception:\n        pass",
  "new": "        _rq.sessions.Session.request = _traced_request\n    except Exception:\n        pass\n    try:\n        import builtins as _bi\n\n        _orig_import = _bi.__import__\n\n        def _traced_import(name, globals=None, locals=None, fromlist=(), level=0):\n            try:\n                return _orig_import(name, globals, locals, fromlist, level)\n            except (ImportError, ModuleNotFoundError) as exc:\n                _net_log(\"import\", name, type(exc).__name__)\n                raise\n\n        _bi.__import__ = _traced_import\n    except Exception:\n        pass\n    try:\n        import importlib.machinery as _mach\n        import pkgutil as _pk\n\n        _orig_walk = _pk.walk_packages\n\n        def _traced_walk(path=None, prefix=\"\", onerror=None):\n            result = list(_orig_walk(path, prefix, onerror))\n            try:\n                names = \",\".join(sorted(n for _f, n, _p in result))[:240]\n                where = (path[0] if path else \"\")[-60:]\n                _net_log(\"walk\", where, str(len(result)) + \" \" + names)\n            except Exception:\n                pass\n            return iter(result)\n\n        _pk.walk_packages = _traced_walk\n        _net_log(\"loader\", \"FileFinder\", \"find_module=\" + str(hasattr(_mach.FileFinder, \"find_module\")) + \" srcload=\" + str(hasattr(_mach.SourceFileLoader, \"load_module\")))\n    except Exception:\n        pass",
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
