#!/usr/bin/env python3
"""Kodi-Light Phase 1b.0: Chaquopy build integration + Python smoke test.

Adds the Chaquopy plugin (17.2.0, supports AGP 9.4), embedded Python 3.11
(armeabi-v7a native builds end at 3.11; the standard flavor ships it for
the 2015/2017 Shield TV), pip packages requests + beautifulsoup4, a
setup-python 3.11 step in both CI jobs so buildPython matches, R8 keeps
for the Chaquopy runtime, and a lazy KodiPython.version() smoke test shown
in the Kodi page status line. No addon execution yet (Phase 1b.1).

Run in the App repo (~/stubebox-upload/Stubebox) on branch feature/kodi:
  python3 apply_kodi_phase1b0.py [--check]
Idempotent; aborts without changes if an anchor does not match.
"""
import base64, json, sys
from pathlib import Path

OPS = json.loads(r'''
[{"op":"replace","file":"gradle/libs.versions.toml","old":"stubeboxCore = \"1.3.4\"\n","new":"stubeboxCore = \"1.3.4\"\nchaquopy = \"17.2.0\"\n"},{"op":"replace","file":"gradle/libs.versions.toml","old":"baselineprofile = { id = \"androidx.baselineprofile\", version.ref = \"benchmark\" }\n","new":"baselineprofile = { id = \"androidx.baselineprofile\", version.ref = \"benchmark\" }\nchaquo-python = { id = \"com.chaquo.python\", version.ref = \"chaquopy\" }\n"},{"op":"replace","file":"build.gradle.kts","old":"    alias(libs.plugins.baselineprofile) apply false\n","new":"    alias(libs.plugins.baselineprofile) apply false\n    alias(libs.plugins.chaquo.python) apply false\n"},{"op":"replace","file":"app/build.gradle.kts","old":"    alias(libs.plugins.baselineprofile)\n}\n","new":"    alias(libs.plugins.baselineprofile)\n    alias(libs.plugins.chaquo.python)\n}\n"},{"op":"replace","file":"app/build.gradle.kts","old":"        variant.androidResources.localeFilters.addAll(\"en-rXA\", \"ar-rXB\")\n    }\n}\n","new":"        variant.androidResources.localeFilters.addAll(\"en-rXA\", \"ar-rXB\")\n    }\n}\n\n// Chaquopy (Kodi-Light): embedded CPython for running Kodi addons. Python\n// 3.11 because armeabi-v7a native builds only exist up to 3.11 and the\n// standard flavor ships armeabi-v7a (2015/2017 Shield TV). CI runs\n// actions/setup-python 3.11 so the buildPython match holds.\nchaquopy {\n    defaultConfig {\n        version = \"3.11\"\n        pip {\n            install(\"requests\")\n            install(\"beautifulsoup4\")\n        }\n    }\n}\n"},{"op":"replace","file":".github/workflows/android.yml","old":"java-version: '25'","new":"java-version: '25'\n\n      - name: Set up Python 3.11 (Chaquopy buildPython)\n        uses: actions/setup-python@v6\n        with:\n          python-version: '3.11'","expect":2},{"op":"replace","file":"app/proguard-rules.pro","old":"-keep enum de.stubebox.tv.** { *; }\n","new":"-keep enum de.stubebox.tv.** { *; }\n\n# --- Chaquopy: the Python runtime is entered from JNI; keep its Java side intact ---\n-keep class com.chaquo.python.** { *; }\n"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt","old":"    val zipMime = stringResource(R.string.kodi_zip_mime)\n","new":"    val zipMime = stringResource(R.string.kodi_zip_mime)\n    val pythonIdleText = stringResource(R.string.kodi_python_status)\n    val pythonReadyText = stringResource(R.string.kodi_python_ready)\n    var pythonStatus by remember { mutableStateOf(pythonIdleText) }\n"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt","old":"    LaunchedEffect(Unit) {\n        installed = withContext(Dispatchers.IO) { runCatching { KodiStore.installed(context) }.getOrDefault(emptyList()) }\n    }\n","new":"    LaunchedEffect(Unit) {\n        installed = withContext(Dispatchers.IO) { runCatching { KodiStore.installed(context) }.getOrDefault(emptyList()) }\n        pythonStatus = withContext(Dispatchers.IO) {\n            runCatching { KodiPython.version(context) }.fold(\n                onSuccess = { pythonReadyText + separator + it },\n                onFailure = { failedText + separator + (it.message ?: it.javaClass.simpleName) },\n            )\n        }\n    }\n"},{"op":"replace","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt","old":"stringResource(R.string.kodi_python_status), style = stageText(16, 500), color = StageColors.Dim,","new":"pythonStatus, style = stageText(16, 500), color = StageColors.Dim,"},{"op":"replace","file":"app/src/main/res/values/strings.xml","old":"<string name=\"kodi_python_status\">Python runtime: not installed yet (next step)</string>","new":"<string name=\"kodi_python_status\">Python runtime: not installed yet (next step)</string>\n    <string name=\"kodi_python_ready\">Python runtime: running</string>"},{"op":"replace","file":"app/src/main/res/values-de/strings.xml","old":"<string name=\"kodi_python_status\">Python-Laufzeit: noch nicht installiert (nächster Schritt)</string>","new":"<string name=\"kodi_python_status\">Python-Laufzeit: noch nicht installiert (nächster Schritt)</string>\n    <string name=\"kodi_python_ready\">Python-Laufzeit: läuft</string>"},{"op":"append","file":"tools/i18n/safe_literals.txt","content":"1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiPython.kt\tkodi_smoke\n"},{"op":"writeBytes","file":"app/src/main/python/kodi_smoke.py","contentBase64":"aW1wb3J0IHBsYXRmb3JtCgoKZGVmIHZlcnNpb24oKToKICAgIHJldHVybiBwbGF0Zm9ybS5weXRob25fdmVyc2lvbigpCg=="},{"op":"writeBytes","file":"app/src/main/java/de/stubebox/tv/features/kodi/KodiPython.kt","contentBase64":"cGFja2FnZSBkZS5zdHViZWJveC50di5mZWF0dXJlcy5rb2RpCgppbXBvcnQgYW5kcm9pZC5jb250ZW50LkNvbnRleHQKaW1wb3J0IGNvbS5jaGFxdW8ucHl0aG9uLlB5dGhvbgppbXBvcnQgY29tLmNoYXF1by5weXRob24uYW5kcm9pZC5BbmRyb2lkUGxhdGZvcm0KCi8qKgogKiBMYXp5IENoYXF1b3B5IHN0YXJ0dXAgZm9yIEtvZGktTGlnaHQgKFBoYXNlIDFiKS4gUHl0aG9uIG9ubHkgc3RhcnRzIHdoZW4KICogdGhlIEtvZGkgcGFnZSBmaXJzdCBhc2tzIGZvciBpdCwgc28gdGhlIHJlc3Qgb2YgdGhlIGFwcCBwYXlzIG5vdGhpbmcuCiAqLwpvYmplY3QgS29kaVB5dGhvbiB7CgogICAgZnVuIGVuc3VyZVN0YXJ0ZWQoY29udGV4dDogQ29udGV4dCkgewogICAgICAgIGlmICghUHl0aG9uLmlzU3RhcnRlZCgpKSB7CiAgICAgICAgICAgIFB5dGhvbi5zdGFydChBbmRyb2lkUGxhdGZvcm0oY29udGV4dC5hcHBsaWNhdGlvbkNvbnRleHQpKQogICAgICAgIH0KICAgIH0KCiAgICAvKiogU21va2UgdGVzdCBmb3IgdGhlIHJ1bnRpbWUgaW50ZWdyYXRpb246IHZlcnNpb24gb2YgdGhlIGVtYmVkZGVkIENQeXRob24uICovCiAgICBmdW4gdmVyc2lvbihjb250ZXh0OiBDb250ZXh0KTogU3RyaW5nIHsKICAgICAgICBlbnN1cmVTdGFydGVkKGNvbnRleHQpCiAgICAgICAgcmV0dXJuIFB5dGhvbi5nZXRJbnN0YW5jZSgpLmdldE1vZHVsZSgia29kaV9zbW9rZSIpLmNhbGxBdHRyKCJ2ZXJzaW9uIikudG9TdHJpbmcoKQogICAgfQp9Cg=="}]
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
