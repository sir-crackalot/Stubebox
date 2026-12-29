#!/usr/bin/env python3
"""Kodi-Light Phase 1b.2: execution robustness + visible plugin errors.

Findings from reviewing the shipped 1b.1 shim (CI green, installs work,
plugins do not run):
1) xbmc.abortRequested was only provided by the module __getattr__
   fallback as a _noop *function* (truthy!). Plugins polling
   "while not xbmc.abortRequested:" never entered their loop and ended
   with an empty listing. Fix: real bool attribute False.
2) xbmcvfs.VFS (Omega instance API) did not exist. Fix: VFS class
   delegating to the module functions.
3) Dialog notifications and plugin log output were captured by the
   runner but never shown, so a plugin that caught its own exception
   looked like "nothing happens". Fix: Dialog.notification and
   executebuiltin("Notification(...)") now collect notes; the runner
   returns them, Kotlin surfaces the last note in the status line
   when a run ends with an empty listing (new json literals "logs"
   and "notifications" declared in safe_literals.txt).
   Also: xbmc.getRegion() stub and **kwargs tolerance in
   xbmcplugin.addDirectoryItem.

Run in the App repo (~/stubebox-upload/Stubebox) on branch feature/kodi:
  python3 apply_kodi_phase1b2.py [--check]
Idempotent; aborts without changes if an anchor does not match exactly once.
"""
import base64, json, sys
from pathlib import Path

OPS = json.loads(r'''
[{"op":"replace","file":"app/src/main/python/xbmc.py","old":"LOGNONE = 6\n","new":"LOGNONE = 6\n\n# Kodi exposes this as a plain bool attribute; plugins poll it in loops.\nabortRequested = False\n"},{"op":"replace","file":"app/src/main/python/xbmc.py","old":"def getGlobalSetting(key):\n    return \"\"","new":"def getGlobalSetting(key):\n    return \"\"\n\n\ndef getRegion(region):\n    values = {\"date\": \"%d.%m.%Y\", \"time\": \"%H:%M\", \"meridiem\": \"AM/PM\"}\n    return values.get(str(region), \"\")"},{"op":"replace","file":"app/src/main/python/xbmc.py","old":"def executebuiltin(command):\n    _state.log_line(\"executebuiltin: \" + str(command))","new":"def executebuiltin(command):\n    _state.log_line(\"executebuiltin: \" + str(command))\n    text = str(command)\n    if text.startswith(\"Notification(\") and text.endswith(\")\"):\n        parts = [p.strip() for p in text[len(\"Notification(\"):-1].split(\",\")]\n        heading = parts[0] if parts else \"\"\n        message = parts[1] if len(parts) > 1 else \"\"\n        note = (heading + \": \" + message) if message else heading\n        if note:\n            _state.STATE.setdefault(\"notifications\", []).append(note)"},{"op":"replace","file":"app/src/main/python/xbmcgui.py","old":"    def notification(self, *args, **kwargs):\n        _state.log_line(\"Dialog.notification: \" + \" \".join(str(a) for a in args[:2]))","new":"    def notification(self, *args, **kwargs):\n        heading = str(args[0]) if args else str(kwargs.get(\"heading\", \"\"))\n        message = str(args[1]) if len(args) > 1 else str(kwargs.get(\"message\", \"\"))\n        _state.log_line(\"Dialog.notification: \" + heading + \" \" + message)\n        note = (heading + \": \" + message) if message else heading\n        if note.strip():\n            _state.STATE.setdefault(\"notifications\", []).append(note.strip())"},{"op":"append","file":"app/src/main/python/xbmcvfs.py","content":"\nclass VFS:\n    \"\"\"Kodi Omega style instance API delegating to the module functions.\"\"\"\n\n    def translatePath(self, path):\n        return translatePath(path)\n\n    def exists(self, path):\n        return exists(path)\n\n    def mkdir(self, path, recursive=False):\n        try:\n            if recursive:\n                mkdirs(path)\n            else:\n                mkdir(path)\n            return True\n        except Exception:\n            return False\n\n    def mkdirs(self, path):\n        return self.mkdir(path, recursive=True)\n\n    def rmdir(self, path, recursive=False):\n        try:\n            rmdir(path, recursive)\n            return True\n        except Exception:\n            return False\n\n    def delete(self, path):\n        return delete(path)\n\n    def rename(self, source, dest):\n        return rename(source, dest)\n\n    def copy(self, source, dest):\n        return copy(source, dest)\n\n    def listdir(self, path):\n        return listdir(path)\n\n    def stat(self, path):\n        return stat(path)\n"},{"op":"replace","file":"app/src/main/python/xbmcplugin.py","old":"def addDirectoryItem(handle, url, listitem=None, isFolder=False, totalItems=0):","new":"def addDirectoryItem(handle, url, listitem=None, isFolder=False, totalItems=0, **kwargs):"},{"op":"replace","file":"app/src/main/python/kodi_runner.py","old":"        \"logs\": state.get(\"logs\", [])[-80:],\n","new":"        \"logs\": state.get(\"logs\", [])[-80:],\n        \"notifications\": state.get(\"notifications\", []),\n"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt","old":"import org.json.JSONObject","new":"import org.json.JSONArray\nimport org.json.JSONObject"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt","old":"    val endedEmpty: Boolean = false,\n)","new":"    val endedEmpty: Boolean = false,\n    val note: String? = null,\n)"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt","old":"        val items = parseItems(rootObj)","new":"        val note = lastArrayText(rootObj.optJSONArray(\"notifications\")) ?: lastArrayText(rootObj.optJSONArray(\"logs\"))\n        val items = parseItems(rootObj)"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt","old":"return KodiRunOutcome(items = items, endedEmpty = items.isEmpty())","new":"return KodiRunOutcome(items = items, endedEmpty = items.isEmpty(), note = note)"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt","old":"return KodiRunOutcome(errorLine = error?.let { lastNonBlankLine(it) }, endedEmpty = true)","new":"return KodiRunOutcome(errorLine = error?.let { lastNonBlankLine(it) }, endedEmpty = true, note = note)"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt","old":"    private fun lastNonBlankLine(text: String): String? =","new":"    private fun lastArrayText(array: JSONArray?): String? {\n        if (array == null || array.length() == 0) return null\n        return array.optString(array.length() - 1).ifBlank { null }\n    }\n\n    private fun lastNonBlankLine(text: String): String? ="},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt","old":"                dirStack = dirStack + KodiDirFrame(title = frameTitle, addon = addon, items = outcome.items)\n                status = doneText","new":"                dirStack = dirStack + KodiDirFrame(title = frameTitle, addon = addon, items = outcome.items)\n                status = if (outcome.items.isEmpty()) outcome.note ?: doneText else doneText"},{"op":"replace","file":"tools/i18n/safe_literals.txt","old":"1\tjson\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt\tlabel2\n","new":"1\tjson\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt\tlabel2\n1\tjson\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt\tlogs\n1\tjson\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt\tnotifications\n"}]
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
