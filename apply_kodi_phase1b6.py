#!/usr/bin/env python3
"""Kodi-Light Phase 1b.6: run watchdog + runnable script/context addons.

User report: starting an addon hangs forever on "Wird gestartet..."
(loading), and "download-m3u8" was rejected with "Only plugins can
be started".

Fix 1 - watchdog: KodiRunner now submits the Python call to a daemon
executor with a 120 s future timeout. On timeout it calls
kodi_runner.request_abort() (sets the shared abort flag), waits 15 s
grace for cooperative plugins, then returns the new kodi_timeout
outcome (status line shows timeout + last plugin note/log). The
Python runner also sets a 60 s default socket timeout during the run
(restored afterwards) so plugins waiting on the network with plain
requests/urllib get an exception instead of hanging forever. The
shim's xbmc.abortRequested is now a real bool served from shared
state via module __getattr__ (previously a plain False constant);
Monitor.abortRequested()/waitForAbort() read the same flag.

Fix 2 - runnable addons: parseInstalled() now also treats
xbmc.python.script and xbmc.context.* extension points as startable
(library taken from that extension), not only
xbmc.python.pluginsource. Module-library addons (xbmc.python.module)
stay non-startable. The literal "point" count in KodiStore drops
5 -> 4 (one shared val), new point constants declared in
safe_literals; KodiRunner logs/notifications counts 1 -> 2
(late-note parsing), request_abort declared.

Run in the App repo (~/stubebox-upload/Stubebox) on branch feature/kodi:
  python3 apply_kodi_phase1b6.py [--check]
Idempotent; aborts without changes if an anchor does not match exactly once.
"""
import base64, json, sys
from pathlib import Path

OPS = json.loads(r'''
[{"op":"replace","file":"app/src/main/python/_kodi_state.py","old":"        \"current_handle\": 0,","new":"        \"abort\": False,\n        \"current_handle\": 0,"},{"op":"replace","file":"app/src/main/python/xbmc.py","old":"# Kodi exposes this as a plain bool attribute; plugins poll it in loops.\nabortRequested = False","new":"# Kodi exposes abortRequested as a plain bool attribute; plugins poll it\n# in loops. It is served by the module __getattr__ below from the shared\n# state, so the runner watchdog can flip it during a run."},{"op":"replace","file":"app/src/main/python/xbmc.py","old":"    def abortRequested(self):\n        return False\n\n    def waitForAbort(self, timeout=1):\n        try:\n            seconds = float(timeout)\n        except Exception:\n            seconds = 1.0\n        if seconds > 0:\n            time.sleep(min(seconds, 0.25))\n        return False","new":"    def abortRequested(self):\n        return bool(_state.STATE.get(\"abort\", False))\n\n    def waitForAbort(self, timeout=1):\n        try:\n            seconds = float(timeout)\n        except Exception:\n            seconds = 1.0\n        deadline = time.monotonic() + max(0.0, seconds)\n        while not _state.STATE.get(\"abort\", False):\n            remaining = deadline - time.monotonic()\n            if remaining <= 0:\n                break\n            time.sleep(min(0.1, remaining))\n        return bool(_state.STATE.get(\"abort\", False))"},{"op":"replace","file":"app/src/main/python/xbmc.py","old":"def __getattr__(name):\n    def _noop(*args, **kwargs):\n        return None\n    return _noop","new":"def __getattr__(name):\n    if name == \"abortRequested\":\n        return bool(_state.STATE.get(\"abort\", False))\n    def _noop(*args, **kwargs):\n        return None\n    return _noop"},{"op":"replace","file":"app/src/main/python/kodi_runner.py","old":"import runpy\nimport sys\nimport traceback","new":"import runpy\nimport socket\nimport sys\nimport traceback"},{"op":"replace","file":"app/src/main/python/kodi_runner.py","old":"    try:\n        sys.stdout = buffer\n        sys.stderr = buffer\n        try:\n            os.chdir(addon_abs)\n        except Exception:\n            pass\n        try:\n            importlib.invalidate_caches()\n            runpy.run_path(entry, run_name=\"__main__\")\n        except SystemExit:\n            pass\n        except BaseException:\n            error = traceback.format_exc()\n    finally:\n        sys.stdout = old_stdout\n        sys.stderr = old_stderr\n        sys.argv = old_argv\n        try:\n            os.chdir(old_cwd)\n        except Exception:\n            pass\n        if inserted:\n            try:\n                sys.path.remove(addon_abs)\n            except ValueError:\n                pass\n        for p in extra_paths:\n            try:\n                sys.path.remove(p)\n            except ValueError:\n                pass","new":"    old_socket_timeout = socket.getdefaulttimeout()\n    try:\n        socket.setdefaulttimeout(60.0)\n    except Exception:\n        pass\n    try:\n        sys.stdout = buffer\n        sys.stderr = buffer\n        try:\n            os.chdir(addon_abs)\n        except Exception:\n            pass\n        try:\n            importlib.invalidate_caches()\n            runpy.run_path(entry, run_name=\"__main__\")\n        except SystemExit:\n            pass\n        except BaseException:\n            error = traceback.format_exc()\n    finally:\n        try:\n            socket.setdefaulttimeout(old_socket_timeout)\n        except Exception:\n            pass\n        sys.stdout = old_stdout\n        sys.stderr = old_stderr\n        sys.argv = old_argv\n        try:\n            os.chdir(old_cwd)\n        except Exception:\n            pass\n        if inserted:\n            try:\n                sys.path.remove(addon_abs)\n            except ValueError:\n                pass\n        for p in extra_paths:\n            try:\n                sys.path.remove(p)\n            except ValueError:\n                pass"},{"op":"replace","file":"app/src/main/python/kodi_runner.py","old":"def run_plugin(addon_path, entry_name, plugin_url, handle, query):","new":"def request_abort():\n    _state.STATE[\"abort\"] = True\n    _state.log_line(\"abort requested by runner watchdog\")\n    return \"ok\"\n\n\ndef run_plugin(addon_path, entry_name, plugin_url, handle, query):"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt","old":"import de.stubebox.tv.core.network.StreamHeaders","new":"import de.stubebox.tv.R\nimport de.stubebox.tv.core.network.StreamHeaders"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt","old":"import java.util.concurrent.atomic.AtomicInteger","new":"import java.util.concurrent.Callable\nimport java.util.concurrent.Executors\nimport java.util.concurrent.TimeUnit\nimport java.util.concurrent.TimeoutException\nimport java.util.concurrent.atomic.AtomicInteger"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt","old":"    private val handleCounter = AtomicInteger(1)","new":"    private val handleCounter = AtomicInteger(1)\n\n    private const val RUN_TIMEOUT_SEC = 120L\n    private const val ABORT_GRACE_SEC = 15L"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt","old":"        val module = Python.getInstance().getModule(\"kodi_runner\")\n        module.callAttr(\"configure\", config.toString())\n        val handle = handleCounter.getAndIncrement()\n        val raw = module.callAttr(\n            \"run_plugin\",\n            addon.folder.absolutePath,\n            addon.library.ifBlank { \"default.py\" },\n            pluginUrl,\n            handle,\n            query,\n        ).toString()\n        val rootObj = JSONObject(raw)","new":"        val module = Python.getInstance().getModule(\"kodi_runner\")\n        module.callAttr(\"configure\", config.toString())\n        val handle = handleCounter.getAndIncrement()\n        val executor = Executors.newSingleThreadExecutor { runnable -> Thread(runnable).apply { isDaemon = true } }\n        try {\n            val future = executor.submit(Callable {\n                module.callAttr(\n                    \"run_plugin\",\n                    addon.folder.absolutePath,\n                    addon.library.ifBlank { \"default.py\" },\n                    pluginUrl,\n                    handle,\n                    query,\n                ).toString()\n            })\n            val raw = try {\n                future.get(RUN_TIMEOUT_SEC, TimeUnit.SECONDS)\n            } catch (timedOut: TimeoutException) {\n                runCatching { module.callAttr(\"request_abort\") }\n                val lateRaw = runCatching { future.get(ABORT_GRACE_SEC, TimeUnit.SECONDS) }.getOrNull()\n                val lateNote = lateRaw?.let { rawText ->\n                    val lateObj = JSONObject(rawText)\n                    lastArrayText(lateObj.optJSONArray(\"notifications\")) ?: lastArrayText(lateObj.optJSONArray(\"logs\"))\n                }\n                return KodiRunOutcome(errorLine = context.getString(R.string.kodi_timeout), endedEmpty = true, note = lateNote)\n            }\n            val rootObj = JSONObject(raw)"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt","old":"        val error = rootObj.optString(\"error\").ifBlank { null }\n        return KodiRunOutcome(errorLine = error?.let { lastNonBlankLine(it) }, endedEmpty = true, note = note)\n    }\n\n    fun directTarget(url: String, title: String?): KodiPlayTarget =","new":"        val error = rootObj.optString(\"error\").ifBlank { null }\n            return KodiRunOutcome(errorLine = error?.let { lastNonBlankLine(it) }, endedEmpty = true, note = note)\n        } finally {\n            executor.shutdownNow()\n        }\n    }\n\n    fun directTarget(url: String, title: String?): KodiPlayTarget ="},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt","old":"                status = failedText + separator + outcome.errorLine","new":"                status = failedText + separator + outcome.errorLine + (outcome.note?.let { separator + it } ?: String())"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt","old":"private const val PLUGIN_POINT = \"xbmc.python.pluginsource\"","new":"private const val PLUGIN_POINT = \"xbmc.python.pluginsource\"\nprivate const val SCRIPT_POINT = \"xbmc.python.script\"\nprivate const val CONTEXT_PREFIX = \"xbmc.context.\""},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt","old":"                    } else if (inAddon && tag == \"extension\") {\n                        if (parser.getAttributeValue(null, \"point\") == PLUGIN_POINT) {\n                            isPlugin = true\n                            library = parser.getAttributeValue(null, \"library\").orEmpty()\n                        } else if (parser.getAttributeValue(null, \"point\") == REPO_POINT) {\n                            isRepository = true\n                        }","new":"                    } else if (inAddon && tag == \"extension\") {\n                        val point = parser.getAttributeValue(null, \"point\").orEmpty()\n                        if (point == PLUGIN_POINT || point == SCRIPT_POINT || point.startsWith(CONTEXT_PREFIX)) {\n                            isPlugin = true\n                            library = parser.getAttributeValue(null, \"library\").orEmpty()\n                        } else if (point == REPO_POINT) {\n                            isRepository = true\n                        }"},{"op":"replace","file":"app/src/main/res/values/strings.xml","old":"    <string name=\"kodi_cannot_run\">Only plugins can be started</string>","new":"    <string name=\"kodi_cannot_run\">Only plugins can be started</string>\n    <string name=\"kodi_timeout\">Plugin timed out (stopped after 120s)</string>"},{"op":"replace","file":"app/src/main/res/values-de/strings.xml","old":"    <string name=\"kodi_cannot_run\">Nur Plugins können gestartet werden</string>","new":"    <string name=\"kodi_cannot_run\">Nur Plugins können gestartet werden</string>\n    <string name=\"kodi_timeout\">Plugin-Zeitlimit erreicht (nach 120 s abgebrochen)</string>"},{"op":"replace","file":"tools/i18n/safe_literals.txt","old":"5\tprotocol\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\tpoint","new":"4\tprotocol\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\tpoint"},{"op":"replace","file":"tools/i18n/safe_literals.txt","old":"1\tjson\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt\tlogs","new":"2\tjson\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt\tlogs"},{"op":"replace","file":"tools/i18n/safe_literals.txt","old":"1\tjson\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt\tnotifications","new":"2\tjson\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt\tnotifications"},{"op":"append","file":"tools/i18n/safe_literals.txt","content":"1\tprotocol\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\txbmc.python.script\n1\tprotocol\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\txbmc.context.\n1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt\trequest_abort\n"}]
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
