#!/usr/bin/env python3
"""Kodi-Light Phase 1b.8: dependency resolution diagnostics.

User report with 1b.7 installed: xVAULT still says dependencies are
missing (script.module.requests, script.module.download-m3u8, ...).
ensureDependencies (1b.5) fails silently - every error was eaten by
runCatching, so the status line could not distinguish "not found in
any repository index" from "index download failed" from "zip install
failed" from "addon declares no dependencies we can see".

This patch makes ensureDependencies return a report list (only
failures) which KodiRunner puts into the outcome note shown in the
status line: "missing: X: not in repositories", "install failed: X -
<error>", "repository index failed: <base> - <error>", and for the
started addon itself "no declared dependencies: X" when its
addon.xml requires list parses empty. Binary deps (inputstream.*,
visualization.*) are now skipped silently instead of reported.
No behaviour change for successful installs.

Run in the App repo (~/stubebox-upload/Stubebox) on branch feature/kodi:
  python3 apply_kodi_phase1b8.py [--check]
Idempotent; aborts without changes if an anchor does not match exactly once.
"""
import base64, json, sys
from pathlib import Path

OPS = json.loads(r'''
[{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt","old":"    /**\n     * Installs missing dependency addons declared via requires elements\n     * from the given repository bases (Kodi behaviour), recursively,\n     * depth-limited. Core addons (xbmc.*) are skipped - the shim provides them.\n     */\n    fun ensureDependencies(context: Context, addon: KodiInstalledAddon, bases: List<String>) {\n        if (bases.isEmpty()) return\n        val visited = mutableSetOf(addon.id)\n        var index: List<KodiRepoAddon>? = null\n        fun repoIndex(): List<KodiRepoAddon> {\n            if (index == null) {\n                index = bases.flatMap { base -> runCatching { KodiRepository.fetchIndex(base) }.getOrDefault(emptyList()) }\n            }\n            return index ?: emptyList()\n        }\n        fun resolve(current: KodiInstalledAddon, depth: Int) {\n            if (depth > 4) return\n            for (depId in requiresOf(current.folder)) {\n                if (depId.startsWith(\"xbmc.\")) continue\n                if (!visited.add(depId)) continue\n                val installedDep = installed(context).firstOrNull { it.id == depId }\n                if (installedDep != null) {\n                    resolve(installedDep, depth + 1)\n                    continue\n                }\n                val entry = repoIndex().firstOrNull { it.id == depId } ?: continue\n                val base = entry.sourceBaseUrl.ifBlank { bases.firstOrNull().orEmpty() }\n                if (base.isBlank()) continue\n                runCatching { KodiInstaller.install(context, entry, base) }\n                installed(context).firstOrNull { it.id == depId }?.let { resolve(it, depth + 1) }\n            }\n        }\n        resolve(addon, 0)\n    }","new":"    /**\n     * Installs missing dependency addons declared via requires elements\n     * from the given repository bases (Kodi behaviour), recursively,\n     * depth-limited. Core addons (xbmc.*) and binary addons\n     * (inputstream.*, visualization.*) are skipped - the shim and the\n     * player provide those. Returns a short report of every dependency\n     * that could not be satisfied, for the on-screen status line.\n     */\n    fun ensureDependencies(context: Context, addon: KodiInstalledAddon, bases: List<String>): List<String> {\n        val report = mutableListOf<String>()\n        if (bases.isEmpty()) return report\n        val visited = mutableSetOf(addon.id)\n        var index: List<KodiRepoAddon>? = null\n        fun repoIndex(): List<KodiRepoAddon> {\n            if (index == null) {\n                index = bases.flatMap { base ->\n                    runCatching { KodiRepository.fetchIndex(base) }.getOrElse { failure ->\n                        report.add(\"repository index failed: \" + base + \" - \" + (failure.message ?: failure.javaClass.simpleName))\n                        emptyList()\n                    }\n                }\n            }\n            return index ?: emptyList()\n        }\n        fun resolve(current: KodiInstalledAddon, depth: Int) {\n            if (depth > 4) return\n            val deps = requiresOf(current.folder)\n            if (depth == 0 && deps.isEmpty()) {\n                report.add(\"no declared dependencies: \" + current.id)\n            }\n            for (depId in deps) {\n                if (depId.startsWith(\"xbmc.\")) continue\n                if (depId.startsWith(\"inputstream.\")) continue\n                if (depId.startsWith(\"visualization.\")) continue\n                if (!visited.add(depId)) continue\n                val installedDep = installed(context).firstOrNull { it.id == depId }\n                if (installedDep != null) {\n                    resolve(installedDep, depth + 1)\n                    continue\n                }\n                val entry = repoIndex().firstOrNull { it.id == depId }\n                if (entry == null) {\n                    report.add(\"missing: \" + depId + \": not in repositories\")\n                    continue\n                }\n                val base = entry.sourceBaseUrl.ifBlank { bases.firstOrNull().orEmpty() }\n                if (base.isBlank()) continue\n                runCatching { KodiInstaller.install(context, entry, base) }.onFailure { failure ->\n                    report.add(\"install failed: \" + depId + \" - \" + (failure.message ?: failure.javaClass.simpleName))\n                }\n                installed(context).firstOrNull { it.id == depId }?.let { resolve(it, depth + 1) }\n            }\n        }\n        resolve(addon, 0)\n        return report\n    }"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt","old":"        runCatching { KodiStore.ensureDependencies(context, addon, repoBases) }","new":"        val depReport = runCatching { KodiStore.ensureDependencies(context, addon, repoBases) }.getOrDefault(emptyList())\n        val depNote = depReport.joinToString(\" · \").ifBlank { null }"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt","old":"return KodiRunOutcome(errorLine = context.getString(R.string.kodi_timeout), endedEmpty = true, note = lateNote)","new":"return KodiRunOutcome(errorLine = context.getString(R.string.kodi_timeout), endedEmpty = true, note = depNote ?: lateNote)"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt","old":"        val note = lastArrayText(rootObj.optJSONArray(\"notifications\")) ?: lastArrayText(rootObj.optJSONArray(\"logs\"))","new":"        val pluginNote = lastArrayText(rootObj.optJSONArray(\"notifications\")) ?: lastArrayText(rootObj.optJSONArray(\"logs\"))\n        val note = depNote ?: pluginNote"},{"op":"append","file":"tools/i18n/safe_literals.txt","content":"1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\tmissing: \n1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\t: not in repositories\n1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\tinstall failed: \n1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\trepository index failed: \n1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\tno declared dependencies: \n2\ttechnical\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\t - \n1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\tinputstream.\n1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\tvisualization.\n1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt\t · \n"}]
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
