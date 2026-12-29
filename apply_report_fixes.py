#!/usr/bin/env python3
"""Kodi-Light report fixes: _uuid/skin stub, no refresh dialog loops, no error:null, YouTube main menu.

Run in ~/stubebox-upload/Stubebox:
    python3 apply_report_fixes.py
    git add -A && git commit -m "kodi: report fixes (py2 aliases, refresh loop, error null, YouTube menu)" && git push
    gh workflow run android.yml --ref feature/kodi
"""
import pathlib

ROOT = pathlib.Path.home() / "stubebox-upload" / "Stubebox"
PY = ROOT / "app/src/main/python"
KT = ROOT / "app/src/main/java/de/stubebox/tv/features/kodi"


def replace_once(path, old, new):
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    assert count == 1, f"Expected 1 anchor in {path.name}, found {count}: {old[:80]!r}"
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def insert_if_missing(path, needle, addition):
    text = path.read_text(encoding="utf-8")
    if needle in text:
        print(f"  already present in {path.name}, skipping")
        return
    replace_once(path, addition[0], addition)


def main():
    assert PY.is_dir() and KT.is_dir(), "Run this from the Stubebox repo root"

    # 1. Python 2 C-accelerator aliases (net: import _uuid ModuleNotFoundError).
    compat = PY / "kodi_py2_compat.py"
    if '"_uuid": "uuid"' not in compat.read_text(encoding="utf-8"):
        replace_once(
            compat,
            '    "cPickle": "pickle",\n',
            '    "cPickle": "pickle",\n'
            '    # CPython 2 C-accelerator names; Chaquopy\'s CPython 3.11 omits some.\n'
            '    "_uuid": "uuid",\n'
            '    "_pickle": "pickle",\n'
            '    "_json": "json",\n'
            '    "_hashlib": "hashlib",\n'
            '    "_ssl": "ssl",\n'
            '    "_socket": "socket",\n'
            '    "_cElementTree": "xml.etree.ElementTree",\n',
        )
        print("patched kodi_py2_compat.py (_uuid etc.)")

    # 2. special://skin/ mapping.
    state = PY / "_kodi_state.py"
    if '("skin/",' not in state.read_text(encoding="utf-8"):
        replace_once(
            state,
            '        ("temp", CONFIG.get("temp_dir", "")),\n',
            '        ("temp", CONFIG.get("temp_dir", "")),\n'
            '        ("skin/", os.path.join(CONFIG.get("root_dir", ""), "skin")),\n'
            '        ("skin", os.path.join(CONFIG.get("root_dir", ""), "skin")),\n',
        )
        print("patched _kodi_state.py (special://skin/)")

    # 3. kodi_runner.py
    runner = PY / "kodi_runner.py"
    rtxt = runner.read_text(encoding="utf-8")
    if "def _ensure_skin_stub" not in rtxt:
        replace_once(
            runner,
            "\ndef configure(config_json):\n",
            '''
def _ensure_skin_stub():
    """Minimal special://skin/addon.xml + Font.xml for addons that read skin fonts."""
    try:
        root = _state.CONFIG.get("root_dir", "")
        if not root:
            return
        skin_dir = os.path.join(root, "skin")
        res_dir = os.path.join(skin_dir, "1080p")
        os.makedirs(res_dir, exist_ok=True)
        addon_xml = os.path.join(skin_dir, "addon.xml")
        if not os.path.exists(addon_xml):
            with open(addon_xml, "w", encoding="utf-8") as fh:
                fh.write('<addon id="skin.estuary" version="1.0.0" name="Kodi-Light">\\n'
                         '  <extension point="xbmc.addon.metadata"><platform>android</platform></extension>\\n'
                         '  <resolution width="1920" height="1080" aspect="16:9" default="true" folder="1080p"/>\\n'
                         '</addon>\\n')
        font_xml = os.path.join(res_dir, "Font.xml")
        if not os.path.exists(font_xml):
            lines = ["<fonts>", '  <fontset id="Default">']
            for name, size, bold in (("font10", 24, False), ("font11", 28, False),
                                     ("font12", 30, False), ("font13", 32, False),
                                     ("font14", 36, False), ("font13bold", 32, True)):
                lines.append('    <font><name>%s</name><size>%d</size><filename>%s.ttf</filename></font>'
                             % (name, size, "NotoSans-Bold" if bold else "NotoSans-Regular"))
            lines.extend(["  </fontset>", "</fonts>"])
            with open(font_xml, "w", encoding="utf-8") as fh:
                fh.write("\\n".join(lines) + "\\n")
    except Exception:
        pass


def _translate_play_urls(state):
    """Resolve special:// paths in resolved/playRequest targets before Kotlin sees them."""
    resolved = state.get("resolved")
    if isinstance(resolved, dict):
        item = resolved.get("item")
        if isinstance(item, dict) and isinstance(item.get("path"), str):
            item["path"] = _state.translate_special(item["path"])
    play = state.get("play_request")
    if isinstance(play, dict):
        if isinstance(play.get("url"), str):
            play["url"] = _state.translate_special(play["url"])
        item = play.get("item")
        if isinstance(item, dict) and isinstance(item.get("path"), str):
            item["path"] = _state.translate_special(item["path"])


def configure(config_json):
''',
        )
        replace_once(
            runner,
            '    _ensure_video_db()\n    return "ok"\n',
            '    _ensure_video_db()\n    _ensure_skin_stub()\n    return "ok"\n',
        )
        print("patched kodi_runner.py (skin stub + special:// play URLs)")

    if '"open_tv_on_launch"' not in rtxt:
        replace_once(
            runner,
            '    _state.CONFIG["addon_path"] = addon_abs\n',
            '    _state.CONFIG["addon_path"] = addon_abs\n'
            '    # YouTube\'s TV window needs a full Kodi skin UI; Kodi-Light has none,\n'
            '    # so default launch to the browsable main menu directory.\n'
            '    if _state.CONFIG.get("current_addon_id") == "plugin.video.youtube":\n'
            '        _state.CONFIG.setdefault("settings", {})["open_tv_on_launch"] = "false"\n',
        )
    if "sys.argv = [plugin_base, str(handle), query_text, plugin_url]" in rtxt:
        replace_once(
            runner,
            "    sys.argv = [plugin_base, str(handle), query_text, plugin_url]\n",
            "    sys.argv = [plugin_base, str(handle), query_text, plugin_base + query_text]\n",
        )
    replace_once(
        runner,
        "        refresh_round = 0\n        while True:\n",
        "        refresh_round = 0\n"
        "        seen_refreshes = {plugin_base + query_text}\n"
        "        while True:\n",
    )
    replace_once(
        runner,
        '            refresh_round += 1\n'
        '            refresh_url = str(refresh.get("url") or plugin_url)\n'
        '            _state.log_line("Container.Refresh: re-run " + str(refresh_round) + " " + refresh_url)\n',
        '            refresh_url = str(refresh.get("url") or (plugin_base + query_text))\n'
        '            # Bare Container.Refresh() on a directory that just showed a dialog\n'
        '            # must not re-run the same URL three times and stack dialogs.\n'
        '            if refresh_url in seen_refreshes or refresh_round >= 3:\n'
        '                break\n'
        '            seen_refreshes.add(refresh_url)\n'
        '            refresh_round += 1\n'
        '            _state.log_line("Container.Refresh: re-run " + str(refresh_round) + " " + refresh_url)\n',
    )
    replace_once(
        runner,
        "    state = _state.STATE\n    return json.dumps({\n",
        "    state = _state.STATE\n    _translate_play_urls(state)\n    return json.dumps({\n",
    )
    print("patched kodi_runner.py (YouTube menu + refresh loop guard)")

    # 4. KodiRunner.kt
    kr = KT / "KodiRunner.kt"
    krtxt = kr.read_text(encoding="utf-8")
    if "val baseUrl = pluginUrl.substringBefore" not in krtxt:
        replace_once(
            kr,
            '        val userdataDir = File(root, "userdata").apply { mkdirs() }\n',
            '        val userdataDir = File(root, "userdata").apply { mkdirs() }\n'
            '        val baseUrl = pluginUrl.substringBefore("?")\n'
            '        val effectiveQuery = query.ifBlank { pluginUrl.substringAfter("?", "").let { if (it.isEmpty()) "" else "?" + it } }\n',
        )
        replace_once(
            kr,
            '        KodiDiagnosticsLog.event(addon.id + " start: " + redact(pluginUrl + query))\n',
            '        KodiDiagnosticsLog.event(addon.id + " start: " + redact(baseUrl + effectiveQuery))\n',
        )
        replace_once(
            kr,
            '                    pluginUrl,\n                    handle,\n                    query,\n',
            '                    baseUrl,\n                    handle,\n                    effectiveQuery,\n',
        )
        print("patched KodiRunner.kt (single query in URL/start log)")

    replace_once(
        kr,
        '        val error = rootObj.optString("error").ifBlank { null }\n',
        '        val error = if (rootObj.isNull("error")) null else rootObj.optString("error").ifBlank { null }\n',
    )
    replace_once(
        kr,
        '        val error = obj.optString("error")\n        if (error.isNotBlank()) {\n',
        '        val error = if (obj.isNull("error")) "" else obj.optString("error")\n'
        '        if (error.isNotBlank()) {\n',
    )
    if "SCHEME_RE" not in krtxt:
        replace_once(
            kr,
            '        if (url.isBlank()) return null\n        var cleanUrl = url\n',
            '        if (url.isBlank()) return null\n'
            '        var cleanUrl = url.trim()\n'
            '        // FFmpeg/mpv protocol lookup is case-sensitive: HTTPS:// fails.\n'
            '        SCHEME_RE.find(cleanUrl)?.let { m ->\n'
            '            cleanUrl = m.groupValues[1].lowercase() + cleanUrl.substring(m.range.last + 1)\n'
            '        }\n',
        )
        replace_once(
            kr,
            "        val pipe = url.indexOf('|')\n"
            "        if (pipe > 0) {\n"
            "            val suffix = url.substring(pipe + 1)\n"
            "            if (suffix.contains('=')) {\n"
            "                parseHeaderPairs(suffix, headers)\n"
            "                cleanUrl = url.substring(0, pipe)\n",
            "        val pipe = cleanUrl.indexOf('|')\n"
            "        if (pipe > 0) {\n"
            "            val suffix = cleanUrl.substring(pipe + 1)\n"
            "            if (suffix.contains('=')) {\n"
            "                parseHeaderPairs(suffix, headers)\n"
            "                cleanUrl = cleanUrl.substring(0, pipe)\n",
        )
        replace_once(
            kr,
            '    private const val OPEN_SETTINGS_PREFIX = "Addon.OpenSettings("\n',
            '    private val SCHEME_RE = Regex("^([A-Za-z][A-Za-z0-9+.-]*)://")\n'
            '    private const val OPEN_SETTINGS_PREFIX = "Addon.OpenSettings("\n',
        )
        print("patched KodiRunner.kt (no error:null + scheme normalization)")

    import py_compile
    for f in (compat, state, runner):
        py_compile.compile(str(f), doraise=True)
    print("python syntax OK")


if __name__ == "__main__":
    main()
