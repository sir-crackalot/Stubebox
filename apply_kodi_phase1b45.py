#!/usr/bin/env python3
"""Kodi-Light Phase 1b.4+1b.5 (combined): argv order, Monitor, dependencies.

1b.4 (from TV screenshots):
- Kodi argv order is [entry, handle, url, query]; we passed
  [entry, url, handle, query], so addons reading int(sys.argv[1])
  (e.g. ARD) died with ValueError on the plugin:// url.
- Add a real xbmc.Monitor class (abortRequested/waitForAbort) and a
  PlayList stub; the module __getattr__ fallback made Monitor() == None.

1b.3 (included so this is the only patch needed):
- Bundle six, python-dateutil, simplejson, pytz, iso8601, future via pip.
- Purge modules of ALL installed addons before each run (stale
  "resources" packages shadowed the next addon's imports) +
  importlib.invalidate_caches().

1b.5 (dependency resolution like Kodi):
- Parse <requires><import addon="..."/> from addon.xml. Missing
  dependency addons (script.module.*) are downloaded from the configured
  repositories before the plugin starts (recursively, core xbmc.* skipped).
- Their python module library dirs (xbmc.python.module extension) are
  passed to the runner and put on sys.path during the run, so
  "import <module>" works like in Kodi.

Works on the 1b.2 state; every op is idempotent (already-applied parts
of 1b.3/1b.4 are skipped by the engine), so it is also safe if 1b.3 or
1b.4 were applied separately.

Run in the App repo (~/stubebox-upload/Stubebox) on branch feature/kodi:
  python3 apply_kodi_phase1b45.py [--check]
Idempotent; aborts without changes if an anchor does not match exactly once.
"""
import base64, json, sys
from pathlib import Path

OPS = json.loads(r'''
[{"op":"replace","file":"app/build.gradle.kts","old":"        pip {\n            install(\"requests\")\n            install(\"beautifulsoup4\")\n        }","new":"        pip {\n            install(\"requests\")\n            install(\"beautifulsoup4\")\n            install(\"six\")\n            install(\"python-dateutil\")\n            install(\"simplejson\")\n            install(\"pytz\")\n            install(\"iso8601\")\n            install(\"future\")\n        }"},{"op":"replace","file":"app/src/main/python/kodi_runner.py","old":"import io\nimport json","new":"import importlib\nimport io\nimport json"},{"op":"replace","file":"app/src/main/python/kodi_runner.py","old":"def _purge_addon_modules(addon_path):\n    prefix = os.path.abspath(addon_path) + os.sep\n    for name in list(sys.modules.keys()):\n        mod = sys.modules.get(name)\n        mod_file = getattr(mod, \"__file__\", None)\n        if mod_file and os.path.abspath(mod_file).startswith(prefix):\n            del sys.modules[name]","new":"def _purge_addon_modules(addon_path):\n    # Remove modules of ALL installed addons (not just the current one):\n    # addon code stays in sys.modules across runs inside this process, and\n    # a stale top-level \"resources\" package from a previous addon\n    # would otherwise shadow this addon's own resources/lib imports.\n    # Namespace packages have __file__ = None, so also inspect __path__.\n    # NOTE: read __path__ via __dict__ and compare the underlying _path\n    # list without evaluating the _NamespacePath itself - evaluating it\n    # recalculates from sys.modules and raises KeyError once the parent\n    # package was already removed. Some sys.modules entries have no\n    # __dict__ at all, so guard the access.\n    addons_dir = _state.CONFIG.get(\"addons_dir\", \"\")\n    root = os.path.abspath(addons_dir) if addons_dir else os.path.abspath(addon_path)\n    prefix = root + os.sep\n    for name in list(sys.modules.keys()):\n        mod = sys.modules.get(name)\n        if mod is None:\n            continue\n        try:\n            mod_dict = mod.__dict__\n        except Exception:\n            continue\n        mod_file = mod_dict.get(\"__file__\")\n        if mod_file and os.path.abspath(mod_file).startswith(prefix):\n            del sys.modules[name]\n            continue\n        mod_path = mod_dict.get(\"__path__\")\n        if mod_path is not None:\n            try:\n                paths = getattr(mod_path, \"_path\", mod_path)\n                if any(os.path.abspath(str(p)).startswith(prefix) for p in paths):\n                    del sys.modules[name]\n            except Exception:\n                pass"},{"op":"replace","file":"app/src/main/python/kodi_runner.py","old":"        try:\n            runpy.run_path(entry, run_name=\"__main__\")","new":"        try:\n            importlib.invalidate_caches()\n            runpy.run_path(entry, run_name=\"__main__\")"},{"op":"replace","file":"app/src/main/python/kodi_runner.py","old":"    sys.argv = [entry, plugin_url, str(handle), query or \"\"]","new":"    # Kodi convention: argv[0]=entry path, argv[1]=handle, argv[2]=plugin url, argv[3]=query string.\n    sys.argv = [entry, str(handle), plugin_url, query or \"\"]"},{"op":"replace","file":"app/src/main/python/xbmc.py","old":"class Player:\n    def __init__(self, *args, **kwargs):\n        pass","new":"class Monitor:\n    \"\"\"Kodi monitor API stub. Plugins subclass this or poll instances\n    via abortRequested()/waitForAbort(); both must be real callables\n    returning False (never aborting inside a directory run).\"\"\"\n\n    def __init__(self, *args, **kwargs):\n        pass\n\n    def abortRequested(self):\n        return False\n\n    def waitForAbort(self, timeout=1):\n        try:\n            seconds = float(timeout)\n        except Exception:\n            seconds = 1.0\n        if seconds > 0:\n            time.sleep(min(seconds, 0.25))\n        return False\n\n    def onAbortRequested(self):\n        pass\n\n    def onSettingsChanged(self):\n        pass\n\n    def onNotification(self, *args, **kwargs):\n        pass\n\n    def __getattr__(self, name):\n        def _noop(*args, **kwargs):\n            return None\n        return _noop\n\n\nclass PlayList:\n    \"\"\"Minimal playlist stub (empty; directory runs do not queue).\"\"\"\n\n    def __init__(self, playlist_id=None, *args, **kwargs):\n        self._playlist_id = playlist_id\n        self._items = []\n\n    def getPlayList(self):\n        return list(self._items)\n\n    def size(self):\n        return len(self._items)\n\n    def __len__(self):\n        return len(self._items)\n\n    def clear(self):\n        self._items = []\n\n    def add(self, *args, **kwargs):\n        pass\n\n    def remove(self, *args, **kwargs):\n        pass\n\n    def __getattr__(self, name):\n        def _noop(*args, **kwargs):\n            return None\n        return _noop\n\n\nclass Player:\n    def __init__(self, *args, **kwargs):\n        pass"},{"op":"replace","file":"app/src/main/python/kodi_runner.py","old":"    inserted = False\n    if addon_abs not in sys.path:\n        sys.path.insert(0, addon_abs)\n        inserted = True","new":"    inserted = False\n    if addon_abs not in sys.path:\n        sys.path.insert(0, addon_abs)\n        inserted = True\n    extra_paths = [p for p in _state.CONFIG.get(\"module_paths\", []) if p and p not in sys.path]\n    for p in extra_paths:\n        sys.path.insert(0, p)"},{"op":"replace","file":"app/src/main/python/kodi_runner.py","old":"        if inserted:\n            try:\n                sys.path.remove(addon_abs)\n            except ValueError:\n                pass","new":"        if inserted:\n            try:\n                sys.path.remove(addon_abs)\n            except ValueError:\n                pass\n        for p in extra_paths:\n            try:\n                sys.path.remove(p)\n            except ValueError:\n                pass"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt","old":"    }\n}\n\n/** Reads a Kodi repository index (addons.xml.gz) and keeps the pluginsource entries. */","new":"    }\n\n    /** Dependency addon ids declared via requires/import elements in this addon's addon.xml. */\n    fun requiresOf(folder: File): List<String> {\n        val xml = File(folder, \"addon.xml\")\n        if (!xml.isFile) return emptyList()\n        val result = mutableListOf<String>()\n        var inRequires = false\n        val parser = XmlPullParserFactory.newInstance().newPullParser()\n        xml.inputStream().use { input ->\n            parser.setInput(input, null)\n            var event = parser.eventType\n            while (event != XmlPullParser.END_DOCUMENT) {\n                if (event == XmlPullParser.START_TAG) {\n                    val tag = parser.name\n                    if (tag == \"requires\") {\n                        inRequires = true\n                    } else if (inRequires && tag == \"import\") {\n                        val depId = parser.getAttributeValue(null, \"addon\").orEmpty()\n                        if (depId.isNotBlank()) result.add(depId)\n                    }\n                } else if (event == XmlPullParser.END_TAG && parser.name == \"requires\") {\n                    inRequires = false\n                }\n                event = parser.next()\n            }\n        }\n        return result\n    }\n\n    /** Directory to put on the python path so this addon's module can be imported. */\n    fun moduleLibraryDir(addon: KodiInstalledAddon): String {\n        val xml = File(addon.folder, \"addon.xml\")\n        var library = \"\"\n        if (xml.isFile) {\n            val parser = XmlPullParserFactory.newInstance().newPullParser()\n            xml.inputStream().use { input ->\n                parser.setInput(input, null)\n                var event = parser.eventType\n                while (event != XmlPullParser.END_DOCUMENT && library.isEmpty()) {\n                    if (event == XmlPullParser.START_TAG && parser.name == \"extension\" && parser.getAttributeValue(null, \"point\") == \"xbmc.python.module\") {\n                        library = parser.getAttributeValue(null, \"library\").orEmpty()\n                    }\n                    event = parser.next()\n                }\n            }\n        }\n        if (library.isBlank()) return addon.folder.absolutePath\n        val libFile = File(addon.folder, library)\n        return when {\n            libFile.isDirectory -> libFile.absolutePath\n            libFile.isFile -> libFile.parentFile?.absolutePath ?: addon.folder.absolutePath\n            else -> addon.folder.absolutePath\n        }\n    }\n\n    /** Transitive module library dirs of everything this addon depends on (installed ones). */\n    fun modulePathsFor(context: Context, addon: KodiInstalledAddon): List<String> {\n        val byId = installed(context).associateBy { it.id }\n        val out = LinkedHashSet<String>()\n        val visited = mutableSetOf(addon.id)\n        fun visit(current: KodiInstalledAddon) {\n            for (depId in requiresOf(current.folder)) {\n                if (!visited.add(depId)) continue\n                val dep = byId[depId] ?: continue\n                out.add(moduleLibraryDir(dep))\n                visit(dep)\n            }\n        }\n        visit(addon)\n        return out.toList()\n    }\n\n    /**\n     * Installs missing dependency addons declared via requires elements\n     * from the given repository bases (Kodi behaviour), recursively,\n     * depth-limited. Core addons (xbmc.*) are skipped - the shim provides them.\n     */\n    fun ensureDependencies(context: Context, addon: KodiInstalledAddon, bases: List<String>) {\n        if (bases.isEmpty()) return\n        val visited = mutableSetOf(addon.id)\n        var index: List<KodiRepoAddon>? = null\n        fun repoIndex(): List<KodiRepoAddon> {\n            if (index == null) {\n                index = bases.flatMap { base -> runCatching { KodiRepository.fetchIndex(base) }.getOrDefault(emptyList()) }\n            }\n            return index.orEmpty()\n        }\n        fun resolve(current: KodiInstalledAddon, depth: Int) {\n            if (depth > 4) return\n            for (depId in requiresOf(current.folder)) {\n                if (depId.startsWith(\"xbmc.\")) continue\n                if (!visited.add(depId)) continue\n                val installedDep = installed(context).firstOrNull { it.id == depId }\n                if (installedDep != null) {\n                    resolve(installedDep, depth + 1)\n                    continue\n                }\n                val entry = repoIndex().firstOrNull { it.id == depId } ?: continue\n                val base = entry.sourceBaseUrl.ifBlank { bases.firstOrNull().orEmpty() }\n                if (base.isBlank()) continue\n                runCatching { KodiInstaller.install(context, entry, base) }\n                installed(context).firstOrNull { it.id == depId }?.let { resolve(it, depth + 1) }\n            }\n        }\n        resolve(addon, 0)\n    }\n}\n\n/** Reads a Kodi repository index (addons.xml.gz) and keeps the pluginsource entries. */"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt","old":"    fun run(context: Context, addon: KodiInstalledAddon, pluginUrl: String, query: String): KodiRunOutcome {","new":"    fun run(context: Context, addon: KodiInstalledAddon, pluginUrl: String, query: String, repoBases: List<String> = emptyList()): KodiRunOutcome {"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt","old":"        KodiPython.ensureStarted(context)\n        val root = KodiStore.rootDir(context)","new":"        KodiPython.ensureStarted(context)\n        runCatching { KodiStore.ensureDependencies(context, addon, repoBases) }\n        val root = KodiStore.rootDir(context)"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt","old":"        config.put(\"root_dir\", root.absolutePath)","new":"        config.put(\"root_dir\", root.absolutePath)\n        val modulePaths = JSONArray()\n        for (path in KodiStore.modulePathsFor(context, addon)) modulePaths.put(path)\n        config.put(\"module_paths\", modulePaths)"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt","old":"KodiRunner.run(context, addon, pluginUrl, query)","new":"KodiRunner.run(context, addon, pluginUrl, query, repoBases)"},{"op":"replace","file":"tools/i18n/safe_literals.txt","old":"2\tfile-path\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\taddon.xml\n","new":"4\tfile-path\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\taddon.xml\n"},{"op":"replace","file":"tools/i18n/safe_literals.txt","old":"4\tprotocol\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\taddon\n","new":"5\tprotocol\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\taddon\n"},{"op":"replace","file":"tools/i18n/safe_literals.txt","old":"2\tprotocol\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\textension\n","new":"3\tprotocol\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\textension\n"},{"op":"replace","file":"tools/i18n/safe_literals.txt","old":"4\tprotocol\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\tpoint\n","new":"5\tprotocol\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\tpoint\n"},{"op":"replace","file":"tools/i18n/safe_literals.txt","old":"2\tprotocol\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\tlibrary\n","new":"3\tprotocol\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\tlibrary\n"},{"op":"append","file":"tools/i18n/safe_literals.txt","content":"2\ttechnical\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\trequires\n1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\timport\n1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\txbmc.python.module\n1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\txbmc.\n1\tjson\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt\tmodule_paths\n"}]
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
