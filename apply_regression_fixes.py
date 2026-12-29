#!/usr/bin/env python3
"""Fix regressions from the report fixes patch.

1. Drop dangerous _hashlib/_json/_pickle/_ssl/_socket aliases that broke hmac
   (hashlib.compare_digest) and therewith requests/urllib3 in many addons.
2. Fix Kotlin SCHEME_RE replacement that dropped "://" from stream URLs.
3. Harden YouTube launch override and add htmlentitydefs alias.

Run in ~/stubebox-upload/Stubebox:
    python3 apply_regression_fixes.py
    git add -A && git commit -m "kodi: fix hmac/URL regressions" && git push
    gh workflow run android.yml --ref feature/kodi
"""
import pathlib
import py_compile

ROOT = pathlib.Path.home() / "stubebox-upload" / "Stubebox"
PY = ROOT / "app/src/main/python"
KT = ROOT / "app/src/main/java/de/stubebox/tv/features/kodi"


def replace_once(path, old, new):
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    assert count == 1, f"Expected 1 anchor in {path.name}, found {count}: {old[:80]!r}"
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def main():
    assert PY.is_dir() and KT.is_dir(), "Run this from the Stubebox repo root"

    compat = PY / "kodi_py2_compat.py"
    ctext = compat.read_text(encoding="utf-8")
    old_aliases = '''    # CPython 2 C-accelerator names; Chaquopy's CPython 3.11 omits some.
    "_uuid": "uuid",
    "_pickle": "pickle",
    "_json": "json",
    "_hashlib": "hashlib",
    "_ssl": "ssl",
    "_socket": "socket",
    "_cElementTree": "xml.etree.ElementTree",
'''
    new_aliases = '''    # Alias only names that Py3 stdlib does NOT probe as an optional C
    # accelerator. Aliasing _hashlib/_json/_pickle/_ssl to their pure-Python
    # parents makes stdlib.hmac expect hashlib.compare_digest and breaks
    # requests/urllib3 imports in addons.
    "_uuid": "uuid",
    "htmlentitydefs": "html.entities",
'''
    if old_aliases in ctext:
        replace_once(compat, old_aliases, new_aliases)
        print("patched kodi_py2_compat.py (removed unsafe C-accelerator aliases)")
    elif '"_hashlib": "hashlib"' in ctext:
        print("already patched kodi_py2_compat.py")
    else:
        print("kodi_py2_compat.py: no accelerator aliases found, skipping")

    runner = PY / "kodi_runner.py"
    rtext = runner.read_text(encoding="utf-8")
    old_yt = '''    if _state.CONFIG.get("current_addon_id") == "plugin.video.youtube":
        _state.CONFIG.setdefault("settings", {})["open_tv_on_launch"] = "false"
'''
    new_yt = '''    if _state.CONFIG.get("current_addon_id") == "plugin.video.youtube":
        settings = _state.CONFIG.get("settings")
        if not isinstance(settings, dict):
            settings = {}
            _state.CONFIG["settings"] = settings
        settings["open_tv_on_launch"] = "false"
        settings["show_tv_interface"] = "false"
'''
    if old_yt in rtext:
        replace_once(runner, old_yt, new_yt)
        print("patched kodi_runner.py (YouTube settings override hardened)")
    elif '"show_tv_interface"' in rtext:
        print("already patched kodi_runner.py")
    else:
        raise AssertionError("YouTube override anchor not found in kodi_runner.py")

    kr = KT / "KodiRunner.kt"
    ktext = kr.read_text(encoding="utf-8")
    old_scheme = '            cleanUrl = m.groupValues[1].lowercase() + cleanUrl.substring(m.range.last + 1)\n'
    new_scheme = '            cleanUrl = m.groupValues[1].lowercase() + cleanUrl.substring(m.groupValues[1].length)\n'
    if old_scheme in ktext:
        replace_once(kr, old_scheme, new_scheme)
        print("patched KodiRunner.kt (preserve :// in play URLs)")
    elif new_scheme in ktext:
        print("already patched KodiRunner.kt")
    else:
        raise AssertionError("SCHEME_RE anchor not found in KodiRunner.kt")

    py_compile.compile(str(compat), doraise=True)
    py_compile.compile(str(runner), doraise=True)
    print("python syntax OK")


if __name__ == "__main__":
    main()
