#!/usr/bin/env python3
"""Kodi-Light Phase 1b.9: uncompressed repository indexes.

1b.8 diagnostics worked: xVAULT reported
"missing: script.module.download-m3u8: not in repositories".
That module only exists in third-party repositories whose indexes
are UNCOMPRESSED (addons.xml, compressed="false"): kc-kodi
(raw.githubusercontent.com/chrisklietsch/repository.kc-kodi/main/repo),
Gujal's ResolveURL repo (raw.githubusercontent.com/Gujal00/smrzips/master/zips)
and xVAULT's own repo (xvault.repowork.de). Our fetchIndex only ever
requested addons.xml.gz, so those bases always 404ed.

fetchIndex now tries addons.xml.gz first and falls back to plain
addons.xml (same parser). No other change; declare the new
"addons.xml" literal (trimmed form, per 1b.8.1).

After this patch, add the repository base URLs under
Kodi > Repositories ("Repository-URL" field + "Repository
hinzufuegen"):
  https://raw.githubusercontent.com/chrisklietsch/repository.kc-kodi/main/repo
  https://raw.githubusercontent.com/Gujal00/smrzips/master/zips
  https://xvault.repowork.de
Then start xVAULT again - missing modules install from there.

Run in the App repo (~/stubebox-upload/Stubebox) on branch feature/kodi:
  python3 apply_kodi_phase1b9.py [--check]
Idempotent; aborts without changes if an anchor does not match exactly once.
"""
import base64, json, sys
from pathlib import Path

OPS = json.loads(r'''
[{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt","old":"    fun fetchIndex(baseUrl: String): List<KodiRepoAddon> {\n        val url = URL(baseUrl.trimEnd(SLASH) + SLASH + \"addons.xml.gz\")\n        val conn = (url.openConnection() as HttpURLConnection).apply {\n            connectTimeout = 20000\n            readTimeout = 60000\n        }\n        try {\n            GZIPInputStream(conn.inputStream).use { input -> return parseIndex(input, baseUrl) }\n        } finally {\n            conn.disconnect()\n        }\n    }","new":"    fun fetchIndex(baseUrl: String): List<KodiRepoAddon> {\n        val base = baseUrl.trimEnd(SLASH)\n        try {\n            return fetchCompressed(base + SLASH + \"addons.xml.gz\", baseUrl)\n        } catch (failure: Exception) {\n            return fetchPlain(base + SLASH + \"addons.xml\", baseUrl)\n        }\n    }\n\n    private fun fetchCompressed(urlText: String, sourceBase: String): List<KodiRepoAddon> {\n        val conn = (URL(urlText).openConnection() as HttpURLConnection).apply {\n            connectTimeout = 20000\n            readTimeout = 60000\n        }\n        try {\n            GZIPInputStream(conn.inputStream).use { input -> return parseIndex(input, sourceBase) }\n        } finally {\n            conn.disconnect()\n        }\n    }\n\n    private fun fetchPlain(urlText: String, sourceBase: String): List<KodiRepoAddon> {\n        val conn = (URL(urlText).openConnection() as HttpURLConnection).apply {\n            connectTimeout = 20000\n            readTimeout = 60000\n        }\n        try {\n            return conn.inputStream.use { input -> parseIndex(input, sourceBase) }\n        } finally {\n            conn.disconnect()\n        }\n    }"},{"op":"append","file":"tools/i18n/safe_literals.txt","content":"1\tfile-path\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiStore.kt\taddons.xml\n"}]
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
