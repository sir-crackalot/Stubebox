#!/usr/bin/env python3
"""Kodi-Light: Python-2-Kompatibilitaet (cPickle u.a.) ergaenzen + doModal-Log_Rauschen entfernen.

Ausfuehren im Repo ~/stubebox-upload/Stubebox:
    python3 apply_py2_compat.py
    git add -A && git commit -m "kodi: py2 stdlib compat aliases (cPickle)" && git push
    gh workflow run android.yml --ref feature/kodi
"""
import pathlib

ROOT = pathlib.Path.home() / "stubebox-upload" / "Stubebox"
PY = ROOT / "app/src/main/python"

COMPAT = '''"""Python 2 stdlib compatibility aliases for Kodi-Light addons.

Chaquopy embeds CPython 3.11, while many Kodi addons still import Python 2
stdlib names such as cPickle. Registering aliases in sys.modules before an
addon runs lets those imports resolve to the Python 3 equivalents without
modifying the addon files. Nothing already in sys.modules is replaced.
"""
import io
import sys
import types

_SIMPLE = {
    "cPickle": "pickle",
    "Queue": "queue",
    "ConfigParser": "configparser",
    "urlparse": "urllib.parse",
    "HTMLParser": "html.parser",
    "cookielib": "http.cookiejar",
    "Cookie": "http.cookies",
    "httplib": "http.client",
    "BaseHTTPServer": "http.server",
    "SimpleHTTPServer": "http.server",
    "SocketServer": "socketserver",
    "cElementTree": "xml.etree.ElementTree",
    "xmlrpclib": "xmlrpc.client",
    "SimpleXMLRPCServer": "xmlrpc.server",
    "thread": "_thread",
    "dummy_thread": "_dummy_thread",
    "copy_reg": "copyreg",
    "repr": "reprlib",
    "UserDict": "collections",
    "UserList": "collections",
    "UserString": "collections",
}


class _StringIO(io.StringIO):
    """cStringIO/StringIO replacement that also tolerates Py2-style bytes writes."""

    def write(self, s):
        if isinstance(s, (bytes, bytearray)):
            s = s.decode("utf-8", "replace")
        return super().write(s)

    def writelines(self, lines):
        for line in lines:
            self.write(line)


def _stringio_module(name):
    mod = types.ModuleType(name)
    mod.StringIO = _StringIO
    return mod


def _urllib2_module():
    import urllib.error
    import urllib.parse
    import urllib.request
    import urllib.response

    mod = types.ModuleType("urllib2")
    for src in (urllib.parse, urllib.error, urllib.request, urllib.response):
        for key, value in vars(src).items():
            if not key.startswith("_"):
                setattr(mod, key, value)
    return mod


def install():
    for old, target in _SIMPLE.items():
        if old in sys.modules:
            continue
        try:
            __import__(target, fromlist=["*"])
        except ImportError:
            continue
        mod = sys.modules.get(target)
        if mod is not None:
            sys.modules[old] = mod
    for old in ("cStringIO", "StringIO"):
        if old not in sys.modules:
            sys.modules[old] = _stringio_module(old)
    if "urllib2" not in sys.modules:
        sys.modules["urllib2"] = _urllib2_module()
    # Py2 code also calls urllib.urlencode / urllib.quote directly.
    import urllib.parse
    import urllib.request
    for name in ("urlencode", "quote", "quote_plus", "unquote", "unquote_plus",
                 "urlparse", "urlunparse", "urlsplit", "urljoin", "parse_qs", "parse_qsl"):
        if not hasattr(urllib, name) and hasattr(urllib.parse, name):
            setattr(urllib, name, getattr(urllib.parse, name))
    for name in ("urlopen", "Request", "urlretrieve"):
        if not hasattr(urllib, name) and hasattr(urllib.request, name):
            setattr(urllib, name, getattr(urllib.request, name))
'''


def replace_once(path, old, new):
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    assert count == 1, f"Expected 1 anchor in {path.name}, found {count}: {old!r}"
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def main():
    assert PY.is_dir(), f"Missing directory: {PY}"

    compat = PY / "kodi_py2_compat.py"
    if compat.exists():
        print("kodi_py2_compat.py already exists, skipping")
    else:
        compat.write_text(COMPAT, encoding="utf-8")
        print("created app/src/main/python/kodi_py2_compat.py")

    runner = PY / "kodi_runner.py"
    replace_once(
        runner,
        "import _kodi_state as _state\n",
        "import _kodi_state as _state\nimport kodi_py2_compat as _py2_compat\n",
    )
    replace_once(
        runner,
        "def run_plugin(addon_path, entry_name, plugin_url, handle, query):\n    _state.reset()\n",
        "def run_plugin(addon_path, entry_name, plugin_url, handle, query):\n    _py2_compat.install()\n    _state.reset()\n",
    )
    print("patched app/src/main/python/kodi_runner.py")

    gui = PY / "xbmcgui.py"
    replace_once(
        gui,
        '        _state.log_line("Window.doModal: " + type(self).__name__)\n',
        "        # Intentionally silent: this no-op stub is not an error condition.\n",
    )
    print("patched app/src/main/python/xbmcgui.py")

    import py_compile
    for f in (compat, runner, gui):
        py_compile.compile(str(f), doraise=True)
    print("python syntax OK")


if __name__ == "__main__":
    main()
