"""Bridge between Kotlin (KodiRunner) and the running Kodi plugin."""
import copy
import importlib
import io
import json
import os
import re
import runpy
import socket
import sys
import traceback
import xml.etree.ElementTree as ET
import types
from urllib.parse import unquote_plus

import _kodi_state as _state
import kodi_py2_compat as _py2_compat


def _ensure_video_db():
    try:
        userdata = _state.CONFIG.get("userdata_dir", "")
        if not userdata:
            return
        db_dir = os.path.join(userdata, "Database")
        os.makedirs(db_dir, exist_ok=True)
        import sqlite3
        con = sqlite3.connect(os.path.join(db_dir, "MyVideos121.db"))
        try:
            con.execute("CREATE TABLE IF NOT EXISTS files (idFile INTEGER PRIMARY KEY, strFilename TEXT)")
            con.commit()
        finally:
            con.close()
    except Exception:
        pass


def _ensure_skin_stub():
    """Minimal special://skin/addon.xml + Font.xml for addons that read skin fonts."""
    try:
        root = _state.CONFIG.get("root_dir", "")
        if not root:
            return
        skin_dir = os.path.join(root, "skin")
        res_dir = os.path.join(skin_dir, "1080p")
        os.makedirs(res_dir, exist_ok=True)
        addon_xml = os.path.join(skin_dir, "addon.xml")
        if not os.path.exists(addon_xml):
            with open(addon_xml, "w", encoding="utf-8") as fh:
                fh.write('<addon id="skin.estuary" version="1.0.0" name="Kodi-Light">\n'
                         '  <extension point="xbmc.addon.metadata"><platform>android</platform></extension>\n'
                         '  <resolution width="1920" height="1080" aspect="16:9" default="true" folder="1080p"/>\n'
                         '</addon>\n')
        font_xml = os.path.join(res_dir, "Font.xml")
        if not os.path.exists(font_xml):
            lines = ["<fonts>", '  <fontset id="Default">']
            for name, size, bold in (("font10", 24, False), ("font11", 28, False),
                                     ("font12", 30, False), ("font13", 32, False),
                                     ("font14", 36, False), ("font13bold", 32, True)):
                lines.append('    <font><name>%s</name><size>%d</size><filename>%s.ttf</filename></font>'
                             % (name, size, "NotoSans-Bold" if bold else "NotoSans-Regular"))
            lines.extend(["  </fontset>", "</fonts>"])
            with open(font_xml, "w", encoding="utf-8") as fh:
                fh.write("\n".join(lines) + "\n")
    except Exception:
        pass


def _translate_play_urls(state):
    """Resolve special:// paths in resolved/playRequest targets before Kotlin sees them."""
    resolved = state.get("resolved")
    if isinstance(resolved, dict):
        item = resolved.get("item")
        if isinstance(item, dict) and isinstance(item.get("path"), str):
            item["path"] = _state.translate_special(item["path"])
    play = state.get("play_request")
    if isinstance(play, dict):
        if isinstance(play.get("url"), str):
            play["url"] = _state.translate_special(play["url"])
        item = play.get("item")
        if isinstance(item, dict) and isinstance(item.get("path"), str):
            item["path"] = _state.translate_special(item["path"])


def configure(config_json):
    try:
        cfg = json.loads(config_json)
        if isinstance(cfg, dict):
            _state.CONFIG.update(cfg)
    except Exception:
        pass
    _ensure_video_db()
    _ensure_skin_stub()
    return "ok"


def take_pending_select():
    request = _state.STATE.pop("pending_select", None)
    if not request:
        return ""
    return json.dumps(request)


def give_select_answer(value):
    _state.STATE["select_answer"] = int(value)
    return "ok"


def take_pending_text():
    request = _state.STATE.pop("pending_text", None)
    if not request:
        return ""
    return json.dumps(request)


def give_text_answer(text, confirmed):
    _state.STATE["text_answer"] = [str(text), int(bool(confirmed))]
    return "ok"


def take_pending_multiselect():
    request = _state.STATE.pop("pending_multiselect", None)
    if not request:
        return ""
    return json.dumps(request)


def give_multiselect_answer(value):
    result = []
    for part in str(value).split(","):
        part = part.strip()
        if part:
            try:
                result.append(int(part))
            except Exception:
                pass
    _state.STATE["multi_answer"] = result
    return "ok"


def _purge_addon_modules(addon_path):
    # Remove modules of ALL installed addons (not just the current one):
    # addon code stays in sys.modules across runs inside this process, and
    # a stale top-level "resources" package from a previous addon
    # would otherwise shadow this addon's own resources/lib imports.
    # Namespace packages have __file__ = None, so also inspect __path__.
    # NOTE: read __path__ via __dict__ and compare the underlying _path
    # list without evaluating the _NamespacePath itself - evaluating it
    # recalculates from sys.modules and raises KeyError once the parent
    # package was already removed. Some sys.modules entries have no
    # __dict__ at all, so guard the access.
    addons_dir = _state.CONFIG.get("addons_dir", "")
    root = os.path.abspath(addons_dir) if addons_dir else os.path.abspath(addon_path)
    prefix = root + os.sep
    for name in list(sys.modules.keys()):
        mod = sys.modules.get(name)
        if mod is None:
            continue
        try:
            mod_dict = mod.__dict__
        except Exception:
            continue
        mod_file = mod_dict.get("__file__")
        if mod_file and os.path.abspath(mod_file).startswith(prefix):
            del sys.modules[name]
            continue
        mod_path = mod_dict.get("__path__")
        if mod_path is not None:
            try:
                paths = getattr(mod_path, "_path", mod_path)
                if any(os.path.abspath(str(p)).startswith(prefix) for p in paths):
                    del sys.modules[name]
            except Exception:
                pass
    # A top-level "resources" package whose origin is NOT the current
    # addon (previous run, a dependency library on sys.path, pip) would
    # shadow this addon's own resources.lib imports, so drop it too.
    addon_prefix = os.path.abspath(addon_path) + os.sep
    for name in list(sys.modules.keys()):
        if name != "resources" and not name.startswith("resources."):
            continue
        mod = sys.modules.get(name)
        if mod is None:
            continue
        try:
            mod_dict = mod.__dict__
        except Exception:
            continue
        origins = []
        if mod_dict.get("__file__"):
            origins.append(str(mod_dict["__file__"]))
        mod_path = mod_dict.get("__path__")
        if mod_path is not None:
            try:
                origins.extend(str(p) for p in getattr(mod_path, "_path", mod_path))
            except Exception:
                pass
        if origins and all(os.path.abspath(o).startswith(addon_prefix) for o in origins):
            continue
        del sys.modules[name]


def request_abort():
    _state.STATE["abort"] = True
    _state.log_line("abort requested by runner watchdog")
    return "ok"


_NET_TRACE = {"on": False, "seen": set(), "requests_patched": False}
_RESOLVE_DEPTH = 0

# Addons run in one shared Python process and sometimes patch urllib,
# http.client, requests or socket globally. Those patches leak into every
# later addon and produce bogus failures such as
# "http.client.InvalidURL: nonnumeric port: 'True'". Drop and re-import
# network stdlib modules around each run so every addon starts clean.
_NET_STDLIB_TOPS = frozenset((
    "urllib", "http", "ssl", "socket", "email", "mimetypes", "ftplib",
    "smtplib", "xmlrpc", "requests", "urllib3", "certifi", "idna",
    "charset_normalizer", "chardet", "brotli", "brotlicffi",
))
_NET_COMPAT_ALIASES = frozenset((
    "urllib2", "httplib", "cookielib", "Cookie", "urlparse",
    "HTMLParser", "BaseHTTPServer", "SimpleHTTPServer",
))


def _configure_ssl_certs():
    # Chaquopy's OpenSSL build has no default CA store on Android, so
    # urllib.request/ResolveURL/urllib3 fail certificate verification.
    # Point SSL_CERT_FILE/REQUESTS_CA_BUNDLE at the bundled certifi CA
    # bundle and add Android's system CA directory (also covers
    # user/operator-installed CAs). Locate certifi without leaving it in
    # sys.modules, so slyguy can import its own bundled copy.
    try:
        cert_file = ""
        try:
            import importlib.util
            spec = importlib.util.find_spec("certifi")
            if spec and spec.origin:
                candidate = os.path.join(os.path.dirname(spec.origin), "cacert.pem")
                if os.path.isfile(candidate):
                    cert_file = candidate
        except Exception:
            pass
        if not cert_file:
            try:
                import certifi
                cert_file = certifi.where()
                sys.modules.pop("certifi", None)
            except Exception:
                pass
        if cert_file and os.path.isfile(cert_file):
            os.environ["SSL_CERT_FILE"] = cert_file
            os.environ["REQUESTS_CA_BUNDLE"] = cert_file
        cert_dir = "/system/etc/security/cacerts"
        if os.path.isdir(cert_dir) and "SSL_CERT_DIR" not in os.environ:
            os.environ["SSL_CERT_DIR"] = cert_dir
        ssl_mod = sys.modules.get("ssl")
        if ssl_mod is not None:
            cafile = os.environ.get("SSL_CERT_FILE") or None
            capath = os.environ.get("SSL_CERT_DIR") or None
            ssl_mod._create_default_https_context = lambda *a, **kw: ssl_mod.create_default_context(
                cafile=cafile, capath=capath)
    except Exception:
        pass


def _reset_net_env():
    import builtins
    import pkgutil
    _configure_ssl_certs()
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
    _NET_TRACE["requests_patched"] = False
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


def _net_log(kind, host, detail):
    try:
        key = (kind, host, detail)
        if key in _NET_TRACE["seen"]:
            return
        _NET_TRACE["seen"].add(key)
        _state.log_line("net: " + kind + " " + host + " " + detail)
    except Exception:
        pass


def _patch_requests_trace():
    """Wrap requests.Session.request without importing requests ourselves.
    The shim importing requests would load Chaquopy's copy before the
    addon's dependency paths are on sys.path."""
    if _NET_TRACE.get("requests_patched"):
        return
    try:
        sessions = sys.modules.get("requests.sessions")
        if sessions is None or not hasattr(sessions, "Session"):
            return
        _orig_request = sessions.Session.request

        def _traced_request(self, *a, **kw):
            import urllib.parse as _up2
            method = a[0] if a else kw.get("method", "?")
            url = a[1] if len(a) > 1 else kw.get("url", "")
            host = _up2.urlparse(str(url)).netloc
            action = str(method).upper()
            try:
                resp = _orig_request(self, *a, **kw)
            except Exception as exc:
                _net_log("requests", host, action + " ERR " + type(exc).__name__)
                raise
            _net_log("requests", host, action + " " + str(getattr(resp, "status_code", "?")))
            return resp

        sessions.Session.request = _traced_request
        _NET_TRACE["requests_patched"] = True
    except Exception:
        pass


def _install_net_trace():
    # Diagnostics only: one log line per (client, host, status) so empty
    # scraper results in addons that swallow every exception (xShip)
    # become visible in the Kodi diagnostics section.
    if _NET_TRACE["on"]:
        return
    _NET_TRACE["on"] = True
    try:
        import urllib.parse as _up
        import urllib.request as _ur

        _orig_open = _ur.OpenerDirector.open

        def _traced_open(self, *a, **kw):
            fullurl = a[0] if a else kw.get("fullurl", "")
            url_text = fullurl.full_url if hasattr(fullurl, "full_url") else str(fullurl)
            host = _up.urlparse(url_text).netloc
            try:
                resp = _orig_open(self, *a, **kw)
            except Exception as exc:
                _net_log("urllib", host, "ERR " + type(exc).__name__)
                raise
            code = getattr(resp, "status", None) or getattr(resp, "code", None) or "?"
            _net_log("urllib", host, str(code))
            return resp

        _ur.OpenerDirector.open = _traced_open
    except Exception:
        pass
    try:
        import builtins as _bi

        _orig_import = _bi.__import__

        def _traced_import(name, globals=None, locals=None, fromlist=(), level=0):
            try:
                mod = _orig_import(name, globals, locals, fromlist, level)
            except (ImportError, ModuleNotFoundError) as exc:
                _net_log("import", name, type(exc).__name__)
                raise
            if name == "requests" or name.startswith("requests."):
                _patch_requests_trace()
            return mod

        _bi.__import__ = _traced_import
    except Exception:
        pass
    try:
        import threading as _threading

        # Wrap Thread.start rather than Thread.run: xShip's resources/lib/workers.py
        # subclasses Thread and overrides run(), so a global Thread.run patch
        # never sees those scraper threads. Guarding the bound run at start()
        # covers both plain threads and subclasses.
        if not getattr(_threading.Thread.start, "_kodi_traced", False):
            _orig_thread_start = _threading.Thread.start

            def _traced_thread_start(self):
                target = getattr(self, "_target", None)
                name = (getattr(target, "__name__", None) or getattr(self, "name", "thread"))[:60]
                _net_log("thread", name, "start")
                orig_run = self.run

                def _guarded_run():
                    try:
                        return orig_run()
                    except Exception as exc:
                        _net_log("thread", name, "ERR " + type(exc).__name__ + ": " + str(exc)[:160])
                        raise

                self.run = _guarded_run
                return _orig_thread_start(self)

            _traced_thread_start._kodi_traced = True
            _threading.Thread.start = _traced_thread_start
    except Exception:
        pass
    try:
        import concurrent.futures as _cf

        _orig_submit = _cf.ThreadPoolExecutor.submit

        def _traced_submit(self, fn, /, *args, **kwargs):
            def _traced_fn(*a, **kw):
                try:
                    return fn(*a, **kw)
                except Exception as exc:
                    name = getattr(fn, "__name__", type(fn).__name__)
                    _net_log("thread", name, "ERR " + type(exc).__name__ + ": " + str(exc)[:160])
                    raise
            return _orig_submit(self, _traced_fn, *args, **kwargs)

        _cf.ThreadPoolExecutor.submit = _traced_submit
    except Exception:
        pass
    try:
        import importlib.machinery as _mach
        import pkgutil as _pk

        _orig_walk = _pk.walk_packages

        def _traced_walk(path=None, prefix="", onerror=None):
            result = list(_orig_walk(path, prefix, onerror))
            try:
                names = ",".join(sorted(n for _f, n, _p in result))[:240]
                where = (path[0] if path else "")[-60:]
                _net_log("walk", where, str(len(result)) + " " + names)
            except Exception:
                pass
            return iter(result)

        _pk.walk_packages = _traced_walk
        _net_log("loader", "FileFinder", "find_module=" + str(hasattr(_mach.FileFinder, "find_module")) + " srcload=" + str(hasattr(_mach.SourceFileLoader, "load_module")))
        if not getattr(_mach.SourceFileLoader.load_module, "_kodi_traced", False):
            _orig_load_module = _mach.SourceFileLoader.load_module

            _loadmodule_ok = [0]

            def _traced_load_module(self, fullname):
                try:
                    mod = _orig_load_module(self, fullname)
                    if _loadmodule_ok[0] < 25:
                        _loadmodule_ok[0] += 1
                        _net_log("loadmodule", str(fullname)[-60:], "ok")
                    return mod
                except Exception as exc:
                    _net_log("loadmodule", str(fullname)[-60:], "ERR " + type(exc).__name__ + ": " + str(exc)[:120])
                    raise

            _traced_load_module._kodi_traced = True
            _mach.SourceFileLoader.load_module = _traced_load_module
    except Exception:
        pass


def _addon_entry_points(addon_abs):
    """Return (pluginsource, script, service) library paths declared in addon.xml."""
    result = ["", "", ""]
    try:
        root = ET.parse(os.path.join(addon_abs, "addon.xml")).getroot()
        for ext in root.findall("extension"):
            point = ext.attrib.get("point", "")
            lib = ext.attrib.get("library", "")
            if not lib:
                continue
            if point == "xbmc.python.pluginsource" and not result[0]:
                result[0] = lib
            elif point == "xbmc.python.script" and not result[1]:
                result[1] = lib
            elif point == "xbmc.service" and not result[2]:
                result[2] = lib
    except Exception:
        pass
    return result


def _addon_sqlite_setup_script(path):
    """Read the literal DDL assigned to _setupScript in an addon's SQLite setup."""
    try:
        import ast
        with open(path, "r", encoding="utf-8") as fh:
            tree = ast.parse(fh.read())
        for node in ast.walk(tree):
            if not isinstance(node, ast.Assign):
                continue
            value = getattr(node.value, "value", None)
            if not isinstance(value, str):
                continue
            for target in node.targets:
                if (isinstance(target, ast.Attribute) and target.attr == "_setupScript") or (
                        isinstance(target, ast.Name) and target.id == "_setupScript"):
                    return value
    except Exception:
        pass
    return ""


def _addon_sqlite_db_name(addon_abs):
    """Read databaseFilename from the addon's StoreSQLite implementation."""
    for rel in ("resources/lib/storeSqlite.py", "resources/lib/storeSQLite.py"):
        path = os.path.join(addon_abs, rel)
        if not os.path.isfile(path):
            continue
        try:
            with open(path, "r", encoding="utf-8") as fh:
                text = fh.read()
            match = re.search(r"databaseFilename\s*=\s*['\"]([^'\"]+)['\"]", text)
            if match:
                return match.group(1)
        except Exception:
            pass
    return ""


def _ensure_addon_sqlite_db(addon_abs, addon_data_dir, addon_id):
    """Initialize an xbmc.service addon's SQLite database when Kodi-Light does
    not launch services. Only runs on a database without its film table so an
    existing populated filmliste is never overwritten."""
    setup_path = os.path.join(addon_abs, "resources", "lib", "storeSqliteSetup.py")
    if not setup_path or not os.path.isfile(setup_path) or not addon_data_dir:
        return
    db_name = _addon_sqlite_db_name(addon_abs) or "filmliste-v3.db"
    db_path = os.path.join(addon_data_dir, db_name)
    try:
        import sqlite3
        con = sqlite3.connect(db_path, timeout=30)
        try:
            has_film = con.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='film'"
            ).fetchone()
            if has_film:
                try:
                    con.execute("SELECT 1 FROM status").fetchone()
                except Exception:
                    con.execute('CREATE TABLE "status" ("status" TEXT(32,0), "lastupdate" integer(11,0), '
                                '"lastFullUpdate" integer(11,0), "filmupdate" integer(11,0), "version" integer(11,0))')
                    con.execute("INSERT INTO status (status, lastupdate, lastFullUpdate, filmupdate, version) "
                                "values ('IDLE', 0, 0, 0, 3)")
                    con.commit()
                return
            script = _addon_sqlite_setup_script(setup_path)
            if not script:
                return
            con.executescript(script)
            con.commit()
            _state.log_line("addon: initialized " + db_name + " schema for " + str(addon_id))
            # Mirror the status table into addon settings so the DB info view
            # reports IDLE instead of "Kein Status verfügbar" (settings.xml's
            # default "0"), and so the updater skips StoreSQLiteSetup.
            settings = _state.CONFIG.setdefault("settings", {})
            dirty = _state.STATE.setdefault("settings_dirty", {})
            if str(settings.get("databaseStatus", "")) in ("", "0"):
                for key, val in (("databaseStatus", "IDLE"), ("databaseVersion", "3"),
                                 ("lastUpdate", "0"), ("lastFullUpdate", "0")):
                    settings[key] = val
                    dirty[key] = val
            _state.STATE.setdefault("notifications", []).append(
                "MediathekView-Datenbank initialisiert. Filmliste bitte einmalig aktualisieren.")
        finally:
            con.close()
    except Exception as exc:
        _state.log_line("addon: sqlite init " + type(exc).__name__ + ": " + str(exc))


def _play_target_of(state):
    """Return (container_key, url, item) for a resolved/playRequest target."""
    resolved = state.get("resolved")
    if isinstance(resolved, dict):
        item = resolved.get("item")
        if isinstance(item, dict):
            path = str(item.get("path") or "")
            if path:
                return "resolved", path, item
        if resolved.get("url"):
            return "resolved", str(resolved.get("url")), item
    play = state.get("play_request")
    if isinstance(play, dict):
        item = play.get("item")
        url = str(play.get("url") or (item.get("path") if isinstance(item, dict) else "") or "")
        if url:
            return "play_request", url, item
    return "", "", None


def _resolve_plugin_play_target(state, plugin_url, handle):
    """Kodi evaluates a plugin:// URL handed to setResolvedUrl/Player.play by
    running that addon and using the stream it resolves to. Do the same here so
    addons that pass a nested play link (RTL+ play_vod) reach mpv as a URL."""
    global _RESOLVE_DEPTH
    seen = set()
    for _ in range(4):
        if _RESOLVE_DEPTH >= 4:
            return
        kind, url, _item = _play_target_of(state)
        if not url.startswith("plugin://") or url in seen:
            return
        seen.add(url)
        parsed = _up_urlparse(url)
        addon_id = parsed.netloc
        addons_dir = _state.CONFIG.get("addons_dir", "")
        addon_abs = os.path.abspath(os.path.join(addons_dir, addon_id))
        if not addon_id or not addons_dir or not os.path.isdir(addon_abs):
            return
        plugin_lib, _, _ = _addon_entry_points(addon_abs)
        if not plugin_lib:
            _state.log_line("plugin play resolution: no plugin entry for " + addon_id)
            return
        parent_state = copy.deepcopy(_state.STATE)
        cfg_keys = ("current_addon_id", "addon_path", "settings")
        parent_cfg = {k: copy.deepcopy(_state.CONFIG.get(k)) for k in cfg_keys}
        _RESOLVE_DEPTH += 1
        try:
            run_plugin(addon_abs, plugin_lib, url, handle, parsed.query)
            child = _state.STATE
            _ckind, child_url, child_item = _play_target_of(child)
            child_logs = [str(x) for x in child.get("logs", [])[-20:]]
        finally:
            _RESOLVE_DEPTH -= 1
            _state.STATE.clear()
            _state.STATE.update(parent_state)
            for k, v in parent_cfg.items():
                if v is None:
                    _state.CONFIG.pop(k, None)
                else:
                    _state.CONFIG[k] = v
        if not child_url or child_url.startswith("plugin://"):
            _state.log_line("plugin play resolution: " + addon_id + " returned no direct URL")
            if child_logs:
                _state.log_line("plugin play resolution log: " + child_logs[-1][:160])
            return
        for line in child_logs[-6:]:
            _state.log_line("resolved " + addon_id + ": " + line[:180])
        _state.log_line("plugin play resolution: " + addon_id + " -> stream")
        if kind == "resolved" and isinstance(state.get("resolved"), dict):
            state["resolved"]["item"] = copy.deepcopy(child_item) if child_item else {}
            state["resolved"]["item"]["path"] = child_url
            state["resolved"]["succeeded"] = True
        elif isinstance(state.get("play_request"), dict):
            state["play_request"]["url"] = child_url
            state["play_request"]["item"] = copy.deepcopy(child_item) if child_item else {}


def _up_urlparse(url):
    from urllib.parse import urlparse
    return urlparse(url)


def run_plugin(addon_path, entry_name, plugin_url, handle, query):
    _state.reset()
    _net_env = _reset_net_env()
    _py2_compat.install()
    _configure_ssl_certs()
    _state.STATE["current_handle"] = handle
    addon_abs = os.path.abspath(addon_path)
    entry = os.path.join(addon_abs, entry_name or "default.py")
    _state.CONFIG["current_addon_id"] = os.path.basename(addon_abs)
    _state.CONFIG["addon_path"] = addon_abs
    # YouTube's TV window needs a full Kodi skin UI; Kodi-Light has none,
    # so default launch to the browsable main menu directory.
    if _state.CONFIG.get("current_addon_id") == "plugin.video.youtube":
        settings = _state.CONFIG.get("settings")
        if not isinstance(settings, dict):
            settings = {}
            _state.CONFIG["settings"] = settings
        settings["open_tv_on_launch"] = "false"
        settings["show_tv_interface"] = "false"
    try:
        addon_data_dir = os.path.join(_state.CONFIG.get("userdata_dir", ""), "addon_data", _state.CONFIG["current_addon_id"])
        os.makedirs(addon_data_dir, exist_ok=True)
        # xShip/xVAULT-family addons keep a per-host cookie jar under
        # addon_data/<id>/cookies/ and log a failure on every request
        # while the folder is missing (their builtin open() writes
        # cannot create it, so cookies never persist).
        os.makedirs(os.path.join(addon_data_dir, "cookies"), exist_ok=True)
    except Exception:
        pass
    _purge_addon_modules(addon_abs)
    old_argv = sys.argv
    old_cwd = os.getcwd()
    old_stdout = sys.stdout
    old_stderr = sys.stderr
    buffer = io.StringIO()
    error = None
    # Kodi convention: argv[0]=plugin base URL (no query), argv[1]=handle,
    # argv[2]=query string (leading '?', may be empty), argv[3]=full plugin
    # URL. Addons build item URLs as sys.argv[0] + "?action=..."; a
    # filesystem path there turns every playable item into a bogus local
    # file path for the player. (1b.21: argv[2]/[3] were swapped - addons
    # parsing sys.argv[2][1:] like Vavooto lost their action parameter.)
    plugin_base = (plugin_url or "").split("?", 1)[0]
    query_text = query or ""
    if query_text and not query_text.startswith("?"):
        query_text = "?" + query_text
    # xbmc.python.script addons are launched by Kodi with RunScript(id, args...)
    # rather than a plugin URL; passing plugin argv ([base, handle, '', base])
    # makes script entry points such as TMDb Helper's resources/script.py treat
    # the handle and URL as router parameters and crash with
    # "KeyError: 'pop from an empty set'".
    _plugin_lib, _script_lib, _service_lib = _addon_entry_points(addon_abs)
    if _service_lib:
        _ensure_addon_sqlite_db(addon_abs, addon_data_dir, _state.CONFIG["current_addon_id"])
    _entry_rel = os.path.relpath(os.path.abspath(entry), addon_abs).replace(os.sep, "/")
    _is_script_entry = (
        (not _plugin_lib or _plugin_lib.replace("\\", "/") != _entry_rel)
        and _script_lib.replace("\\", "/") == _entry_rel
    )
    if _is_script_entry:
        _script_args = [unquote_plus(part) for part in query_text.lstrip("?").split("&") if part]
        sys.argv = [entry] + _script_args
    else:
        sys.argv = [plugin_base, str(handle), query_text, plugin_base + query_text]
    # Drop leftover addon/module dirs from earlier runs (InstallAddon
    # registrations leak into sys.path otherwise); this run re-adds
    # exactly what it needs from CONFIG. Snapshot the cleaned path so
    # the finally block can restore it after the run.
    addons_dir_cfg = _state.CONFIG.get("addons_dir", "")
    if addons_dir_cfg:
        drop_prefix = os.path.abspath(addons_dir_cfg) + os.sep
        sys.path[:] = [p for p in sys.path if not os.path.abspath(p).startswith(drop_prefix)]
    old_path = list(sys.path)
    extra_paths = [p for p in _state.CONFIG.get("module_paths", []) if p and p not in sys.path]
    for p in extra_paths:
        sys.path.insert(0, p)
    # The addon's own root must come FIRST: dependency library dirs
    # inserted above may contain their own top-level "resources"
    # package, which would otherwise shadow this addon's resources.lib
    # imports (ModuleNotFoundError: No module named 'resources.lib').
    entry_dir = os.path.dirname(entry)
    if entry_dir and entry_dir != addon_abs and entry_dir not in sys.path:
        sys.path.insert(0, entry_dir)
    if addon_abs in sys.path:
        sys.path.remove(addon_abs)
    sys.path.insert(0, addon_abs)
    _state.CONFIG["current_plugin_url"] = plugin_base + query_text
    _install_net_trace()
    old_socket_timeout = socket.getdefaulttimeout()
    try:
        socket.setdefaulttimeout(60.0)
        fresh_socket = sys.modules.get("socket")
        if fresh_socket is not None and fresh_socket is not socket:
            fresh_socket.setdefaulttimeout(60.0)
    except Exception:
        pass
    old_main = sys.modules.get("__main__")
    addon_main = types.ModuleType("__main__")
    addon_main.__dict__.update({
        "__name__": "__main__",
        "__file__": entry,
        "__cached__": None,
        "__loader__": None,
        "__package__": None,
    })
    sys.modules["__main__"] = addon_main
    try:
        sys.stdout = buffer
        sys.stderr = buffer
        try:
            os.chdir(addon_abs)
        except Exception:
            pass
        refresh_round = 0
        seen_refreshes = {plugin_base + query_text}
        while True:
            try:
                importlib.invalidate_caches()
                with open(entry, "rb") as fh:
                    code = compile(fh.read(), entry, "exec")
                exec(code, addon_main.__dict__)
            except SystemExit:
                pass
            except BaseException:
                error = re.sub(r'File "[^"]*/', 'File "', traceback.format_exc())
            refresh = _state.STATE.pop("refresh", None)
            if not refresh or error is not None or refresh_round >= 3:
                break
            if _state.STATE.get("abort") or _state.STATE.get("resolved") or _state.STATE.get("play_request"):
                break
            refresh_url = str(refresh.get("url") or (plugin_base + query_text))
            # Bare Container.Refresh() on a directory that just showed a dialog
            # must not re-run the same URL three times and stack dialogs.
            if refresh_url in seen_refreshes or refresh_round >= 3:
                break
            seen_refreshes.add(refresh_url)
            refresh_round += 1
            _state.log_line("Container.Refresh: re-run " + str(refresh_round) + " " + refresh_url)
            _state.STATE["items"] = []
            _state.STATE["resolved"] = None
            _state.STATE["play_request"] = None
            _state.STATE["ended"] = False
            _state.STATE["succeeded"] = True
            _purge_addon_modules(addon_abs)
            sys.modules["__main__"] = addon_main
            refresh_base = refresh_url.split("?", 1)[0]
            refresh_query = ""
            if "?" in refresh_url:
                refresh_query = "?" + refresh_url.split("?", 1)[1]
            if _is_script_entry:
                sys.argv = [entry] + [unquote_plus(part) for part in refresh_query.lstrip("?").split("&") if part]
            else:
                sys.argv = [refresh_base, str(handle), refresh_query, refresh_url]
    finally:
        if old_main is not None:
            sys.modules["__main__"] = old_main
        try:
            socket.setdefaulttimeout(old_socket_timeout)
        except Exception:
            pass
        sys.stdout = old_stdout
        sys.stderr = old_stderr
        sys.argv = old_argv
        try:
            os.chdir(old_cwd)
        except Exception:
            pass
        sys.path[:] = old_path
        _restore_net_env(_net_env)
    for line in buffer.getvalue().splitlines():
        if line.strip():
            _state.log_line(line)
    state = _state.STATE
    _resolve_plugin_play_target(state, plugin_base + query_text, state.get("current_handle", handle))
    _translate_play_urls(state)
    return json.dumps({
        "items": state.get("items", []),
        "resolved": state.get("resolved"),
        "playRequest": state.get("play_request"),
        "ended": bool(state.get("ended")),
        "succeeded": bool(state.get("succeeded", True)),
        "error": error,
        "logs": state.get("logs", [])[-80:],
        "notifications": ([n for n in state.get("notifications", []) if not str(n).startswith("missing api:")] + [n for n in state.get("notifications", []) if str(n).startswith("missing api:")])[-50:],
        "builtins": state.get("builtins", [])[-50:],
        "settingsChanged": state.get("settings_dirty", {}),
        "content": state.get("content", ""),
    })
