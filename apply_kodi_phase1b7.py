#!/usr/bin/env python3
"""Kodi-Light Phase 1b.7: dependency modules were invisible to the resolver.

User report (xVAULT): the plugin itself reported missing dependencies
("Abhaengigkeiten fehlen: script.module.requests, ...") and then ran
into the 1b.6 watchdog timeout. Root cause: KodiRepository.parseIndex
only kept xbmc.python.pluginsource and xbmc.addon.repository entries,
so script.module.* addons (xbmc.python.module) never entered the
index - ensureDependencies (1b.5) could therefore never find or
install them, no matter which repositories were configured.

Fix: parseIndex now also keeps xbmc.python.module entries (flagged
isModule on KodiRepoAddon; script/context points count as startable
plugins there too, matching parseInstalled). The on-screen repository
list filters modules out again, so it still shows only startable
addons. moduleLibraryDir now uses the MODULE_POINT constant (the
literal count for "xbmc.python.module" stays 1) and the "point"
literal count in KodiStore drops 4 -> 3 (shared val in parseIndex).
Also: runner notes now go through cleanMarkup() so plugin messages
like [B]xVAULT[/B] render as plain text in the status line.

Run in the App repo (~/stubebox-upload/Stubebox) on branch feature/kodi:
  python3 apply_kodi_phase1b7.py [--check]
Idempotent; aborts without changes if an anchor does not match exactly once.
"""
import base64, json, sys
from pathlib import Path

OPS = json.loads(r'''
[{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt","old":"private const val REPO_POINT = \"xbmc.addon.repository\"","new":"private const val REPO_POINT = \"xbmc.addon.repository\"\nprivate const val MODULE_POINT = \"xbmc.python.module\""},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt","old":"    val isRepository: Boolean = false,\n    val repoBaseUrl: String? = null,\n    val sourceBaseUrl: String = \"\",","new":"    val isRepository: Boolean = false,\n    val repoBaseUrl: String? = null,\n    val sourceBaseUrl: String = \"\",\n    val isModule: Boolean = false,"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt","old":"private fun cleanMarkup(text: String): String {","new":"fun cleanMarkup(text: String): String { // also used for runner notes (1b.7)"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt","old":"parser.getAttributeValue(null, \"point\") == \"xbmc.python.module\"","new":"parser.getAttributeValue(null, \"point\") == MODULE_POINT"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt","old":"        var isPlugin = false\n        var iconUrl: String? = null","new":"        var isPlugin = false\n        var isModule = false\n        var iconUrl: String? = null"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt","old":"                    inAddon = true\n                    isPlugin = false\n                    library = \"\"","new":"                    inAddon = true\n                    isPlugin = false\n                    isModule = false\n                    library = \"\""},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt","old":"                } else if (inAddon && tag == \"extension\") {\n                    if (parser.getAttributeValue(null, \"point\") == PLUGIN_POINT) {\n                        isPlugin = true\n                        library = parser.getAttributeValue(null, \"library\").orEmpty()\n                    } else if (parser.getAttributeValue(null, \"point\") == REPO_POINT) {\n                        isRepository = true\n                    }","new":"                } else if (inAddon && tag == \"extension\") {\n                    val point = parser.getAttributeValue(null, \"point\").orEmpty()\n                    if (point == PLUGIN_POINT || point == SCRIPT_POINT || point.startsWith(CONTEXT_PREFIX)) {\n                        isPlugin = true\n                        library = parser.getAttributeValue(null, \"library\").orEmpty()\n                    } else if (point == MODULE_POINT) {\n                        isModule = true\n                    } else if (point == REPO_POINT) {\n                        isRepository = true\n                    }"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt","old":"                if (inAddon && isPlugin && id.isNotBlank()) {\n                    result.add(KodiRepoAddon(id, cleanMarkup(name).ifBlank { id }, version, library, iconUrl, fanartUrl, sourceBaseUrl = sourceBase))\n                } else if (inAddon && isRepository && id.isNotBlank()) {","new":"                if (inAddon && isPlugin && id.isNotBlank()) {\n                    result.add(KodiRepoAddon(id, cleanMarkup(name).ifBlank { id }, version, library, iconUrl, fanartUrl, sourceBaseUrl = sourceBase))\n                } else if (inAddon && isModule && id.isNotBlank()) {\n                    result.add(\n                        KodiRepoAddon(\n                            id, cleanMarkup(name).ifBlank { id }, version, library, iconUrl, fanartUrl,\n                            isModule = true,\n                            sourceBaseUrl = sourceBase,\n                        ),\n                    )\n                } else if (inAddon && isRepository && id.isNotBlank()) {"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt","old":"                                        repoBases.flatMap { base -> runCatching { KodiRepository.fetchIndex(base) }.getOrDefault(emptyList()) }\n                                            .distinctBy { it.id + it.sourceBaseUrl + it.version }","new":"                                        repoBases.flatMap { base -> runCatching { KodiRepository.fetchIndex(base) }.getOrDefault(emptyList()) }\n                                            .filter { !it.isModule }\n                                            .distinctBy { it.id + it.sourceBaseUrl + it.version }"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt","old":"    private fun lastArrayText(array: JSONArray?): String? {\n        if (array == null || array.length() == 0) return null\n        return array.optString(array.length() - 1).ifBlank { null }\n    }","new":"    private fun lastArrayText(array: JSONArray?): String? {\n        if (array == null || array.length() == 0) return null\n        return cleanMarkup(array.optString(array.length() - 1)).ifBlank { null }\n    }"},{"op":"replace","file":"tools/i18n/safe_literals.txt","old":"4\tprotocol\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\tpoint","new":"3\tprotocol\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\tpoint"}]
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
