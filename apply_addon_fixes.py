#!/usr/bin/env python3
"""Fix Kodi addon compatibility issues reported in the 21:44:20 diagnostics.

Run from the Stubebox repo root (Python 3):
    python3 apply_addon_fixes.py

Idempotent: re-running skips already-applied hunks.
"""
import os
import py_compile
import sys

BASE = os.getcwd()
if not os.path.isfile(os.path.join(BASE, "app", "src", "main", "python", "kodi_runner.py")):
    BASE = os.path.dirname(os.path.abspath(globals().get("__file__", "apply_addon_fixes.py")))

CHANGED = []


def apply(rel, old, new, label):
    path = os.path.join(BASE, rel)
    if not os.path.isfile(path):
        raise SystemExit("ERROR: missing file " + rel)
    with open(path, "r", encoding="utf-8") as handle:
        text = handle.read()
    if new in text:
        print("SKIP (already applied): " + label)
        return
    count = text.count(old)
    if count != 1:
        raise SystemExit("ERROR: expected 1 anchor for %s in %s, found %d" % (label, rel, count))
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text.replace(old, new, 1))
    CHANGED.append(rel)
    print("OK: " + label)


PY = os.path.join("app", "src", "main", "python")

# 1. Isolate stdlib network modules between addon runs so monkeypatches from
#    one addon cannot leak into the next (nonnumeric port: 'True').
apply(
    os.path.join(PY, "kodi_runner.py"),
    '''_NET_TRACE = {"on": False, "seen": set()}


def _net_log(kind, host, detail):''',
    '''_NET_TRACE = {"on": False, "seen": set()}

# Addons run in one shared Python process and sometimes patch urllib,
# http.client, requests or socket globally. Those patches leak into every
# later addon and produce bogus failures such as
# "http.client.InvalidURL: nonnumeric port: 'True'". Drop and re-import
# network stdlib modules around each run so every addon starts clean.
_NET_STDLIB_TOPS = frozenset((
    "urllib", "http", "ssl", "socket", "requests", "urllib3", "certifi",
    "idna", "charset_normalizer", "email", "mimetypes", "ftplib", "smtplib",
    "xmlrpc",
))
_NET_COMPAT_ALIASES = frozenset((
    "urllib2", "httplib", "cookielib", "Cookie", "urlparse",
    "HTMLParser", "BaseHTTPServer", "SimpleHTTPServer",
))


def _reset_net_env():
    import builtins
    import pkgutil
    saved = {
        "import": builtins.__import__,
        "walk_packages": pkgutil.walk_packages,
        "timeout": socket.getdefaulttimeout(),
    }
    for name in list(sys.modules):
        top = name.split(".", 1)[0]
        if top in _NET_STDLIB_TOPS or name in _NET_COMPAT_ALIASES:
            del sys.modules[name]
    _NET_TRACE["on"] = False
    _NET_TRACE["seen"].clear()
    return saved


def _restore_net_env(saved):
    import builtins
    import pkgutil
    builtins.__import__ = saved["import"]
    pkgutil.walk_packages = saved["walk_packages"]
    # Leave the freshly imported modules in sys.modules and discard the
    # possibly-patched ones from this run; the next run reloads clean ones.
    for name in list(sys.modules):
        top = name.split(".", 1)[0]
        if top in _NET_STDLIB_TOPS or name in _NET_COMPAT_ALIASES:
            del sys.modules[name]
    try:
        socket.setdefaulttimeout(saved["timeout"])
    except Exception:
        pass


def _net_log(kind, host, detail):''',
    "kodi_runner: stdlib network isolation helpers",
)

apply(
    os.path.join(PY, "kodi_runner.py"),
    '''def run_plugin(addon_path, entry_name, plugin_url, handle, query):
    _py2_compat.install()
    _state.reset()
    _install_net_trace()
    _NET_TRACE["seen"].clear()''',
    '''def run_plugin(addon_path, entry_name, plugin_url, handle, query):
    _state.reset()
    _net_env = _reset_net_env()
    _py2_compat.install()
    _install_net_trace()''',
    "kodi_runner: reset net env before each addon run",
)

apply(
    os.path.join(PY, "kodi_runner.py"),
    '''    old_socket_timeout = socket.getdefaulttimeout()
    try:
        socket.setdefaulttimeout(60.0)
    except Exception:
        pass''',
    '''    old_socket_timeout = socket.getdefaulttimeout()
    try:
        socket.setdefaulttimeout(60.0)
        fresh_socket = sys.modules.get("socket")
        if fresh_socket is not None and fresh_socket is not socket:
            fresh_socket.setdefaulttimeout(60.0)
    except Exception:
        pass''',
    "kodi_runner: apply timeout to freshly imported socket module",
)

apply(
    os.path.join(PY, "kodi_runner.py"),
    '''        sys.path[:] = old_path
    for line in buffer.getvalue().splitlines():''',
    '''        sys.path[:] = old_path
        _restore_net_env(_net_env)
    for line in buffer.getvalue().splitlines():''',
    "kodi_runner: restore net env in finally",
)

# 2. xbmcvfs: empty path must be a no-op (Free TV crashed in mkdirs('')),
#    and implement readBytes/readString used by ARDundZDF.
apply(
    os.path.join(PY, "xbmcvfs.py"),
    '''def mkdir(path):
    try:
        os.makedirs(_state.translate_special(path), exist_ok=True)
        return True
    except Exception:
        return False


def mkdirs(path):
    os.makedirs(_state.translate_special(path), exist_ok=True)''',
    '''def mkdir(path):
    try:
        target = _state.translate_special(path)
        if not target:
            return True
        os.makedirs(target, exist_ok=True)
        return True
    except Exception:
        return False


def mkdirs(path):
    target = _state.translate_special(path)
    if not target:
        return True
    os.makedirs(target, exist_ok=True)
    return True''',
    "xbmcvfs: ignore empty paths in mkdir/mkdirs",
)

apply(
    os.path.join(PY, "xbmcvfs.py"),
    '''    def read(self, size=-1):
        return self._handle.read(size)

    def write(self, data):''',
    '''    def read(self, size=-1):
        return self._handle.read(size)

    def readBytes(self, numBytes=0):
        try:
            count = int(numBytes)
        except Exception:
            count = 0
        data = self.read(count if count > 0 else -1)
        if isinstance(data, str):
            return data.encode("utf-8")
        if isinstance(data, (bytes, bytearray)):
            return bytes(data)
        return bytes(str(data), "utf-8")

    def readString(self, numBytes=0):
        return self.readBytes(numBytes).decode("utf-8", "replace")

    def write(self, data):''',
    "xbmcvfs.File: add readBytes/readString",
)

# 3. xbmcgui: INPUT_*/CONTROL_* constants and legacy art setters.
apply(
    os.path.join(PY, "xbmcgui.py"),
    '''def _noop(*args, **kwargs):
    return None


class _InfoTagRecorder:''',
    '''def _noop(*args, **kwargs):
    return None


# Kodi keyboard input and control constants (slyguy/settings and others).
INPUT_ALPHANUM = 0
INPUT_NUMERIC = 1
INPUT_DATE = 2
INPUT_TIME = 3
INPUT_IPADDRESS = 4
INPUT_PASSWORD = 5

CONTROL_LABEL = 1
CONTROL_BUTTON = 2
CONTROL_EDIT = 3
CONTROL_SPIN = 4
CONTROL_CHECKMARK = 5
CONTROL_GROUP = 6
CONTROL_IMAGE = 7
CONTROL_SLIDER = 8
CONTROL_PROGRESS = 9
CONTROL_TEXTBOX = 10
CONTROL_SELECT = 11
CONTROL_SPINEX = 12
CONTROL_RADIOBUTTON = 13
CONTROL_LIST = 14
CONTROL_WRAPMULTILABEL = 15
CONTROL_MENU = 16


class _InfoTagRecorder:''',
    "xbmcgui: add INPUT_*/CONTROL_* constants",
)

apply(
    os.path.join(PY, "xbmcgui.py"),
    '''    def getArt(self):
        return dict(self._data["art"])''',
    '''    def getArt(self):
        return dict(self._data["art"])

    def setIconImage(self, iconImage):
        if iconImage is None:
            self._data["art"].pop("icon", None)
            return
        self.setArt({"icon": str(iconImage)})

    def setThumbnailImage(self, thumbnailImage):
        if thumbnailImage is None:
            self._data["art"].pop("thumb", None)
            return
        self.setArt({"thumb": str(thumbnailImage)})''',
    "xbmcgui.ListItem: add setIconImage/setThumbnailImage",
)

# 4. xbmc: resolve localized strings for the current addon, support ISO_639_2.
apply(
    os.path.join(PY, "xbmc.py"),
    '''def getLocalizedString(code):
    return ""


def getLanguage(*args, **kwargs):
    return "de"''',
    '''def getLocalizedString(code):
    try:
        import xbmcaddon as _xbmcaddon
        addon = _xbmcaddon.Addon(_state.CONFIG.get("current_addon_id", ""))
        text = addon.getLocalizedString(code)
        return text if isinstance(text, str) else ""
    except Exception:
        return ""


def getLanguage(*args, **kwargs):
    fmt = args[0] if args else kwargs.get("format", ISO_639_1)
    return "ger" if fmt == ISO_639_2 else "de"''',
    "xbmc: resolve getLocalizedString and handle ISO_639_2",
)

# 5. xbmcaddon: sensible German defaults for empty language/region settings
#    (Radio.de REGIONS[''] KeyError and similar first-run failures).
apply(
    os.path.join(PY, "xbmcaddon.py"),
    '''    def getSetting(self, setting_id):
        overrides = _state.CONFIG.get("settings", {}) or {}
        key = str(setting_id)
        if key in overrides:
            return str(overrides[key])
        return str(self._defaults.get(key, ""))''',
    '''    def getSetting(self, setting_id):
        overrides = _state.CONFIG.get("settings", {}) or {}
        key = str(setting_id)
        value = ""
        if key in overrides:
            value = str(overrides[key])
        else:
            value = str(self._defaults.get(key, ""))
        if value:
            return value
        # First-run addons often look up a language/region key before any
        # settings have been saved; an empty string crashes dict lookups.
        lower = key.lower()
        if "language" in lower or "lang" in lower or lower.endswith("locale"):
            return "de"
        if "region" in lower or "country" in lower:
            return "DE"
        return ""''',
    "xbmcaddon: fallback defaults for language/region settings",
)

for rel in sorted(set(CHANGED)):
    py_compile.compile(os.path.join(BASE, rel), doraise=True)
print("Syntax checks passed for %d file(s)." % len(set(CHANGED)))
