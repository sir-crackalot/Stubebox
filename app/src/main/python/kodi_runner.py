"""Bridge between Kotlin (KodiRunner) and the running Kodi plugin."""
import importlib
import io
import json
import os
import runpy
import socket
import sys
import traceback

import _kodi_state as _state


def configure(config_json):
    try:
        cfg = json.loads(config_json)
        if isinstance(cfg, dict):
            _state.CONFIG.update(cfg)
    except Exception:
        pass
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


def request_abort():
    _state.STATE["abort"] = True
    _state.log_line("abort requested by runner watchdog")
    return "ok"


def run_plugin(addon_path, entry_name, plugin_url, handle, query):
    _state.reset()
    _state.STATE["current_handle"] = handle
    addon_abs = os.path.abspath(addon_path)
    entry = os.path.join(addon_abs, entry_name or "default.py")
    _state.CONFIG["current_addon_id"] = os.path.basename(addon_abs)
    _state.CONFIG["addon_path"] = addon_abs
    _purge_addon_modules(addon_abs)
    old_argv = sys.argv
    old_cwd = os.getcwd()
    old_stdout = sys.stdout
    old_stderr = sys.stderr
    buffer = io.StringIO()
    error = None
    # Kodi convention: argv[0]=entry path, argv[1]=handle, argv[2]=plugin url, argv[3]=query string.
    sys.argv = [entry, str(handle), plugin_url, query or ""]
    inserted = False
    if addon_abs not in sys.path:
        sys.path.insert(0, addon_abs)
        inserted = True
    extra_paths = [p for p in _state.CONFIG.get("module_paths", []) if p and p not in sys.path]
    for p in extra_paths:
        sys.path.insert(0, p)
    old_socket_timeout = socket.getdefaulttimeout()
    try:
        socket.setdefaulttimeout(60.0)
    except Exception:
        pass
    try:
        sys.stdout = buffer
        sys.stderr = buffer
        try:
            os.chdir(addon_abs)
        except Exception:
            pass
        try:
            importlib.invalidate_caches()
            runpy.run_path(entry, run_name="__main__")
        except SystemExit:
            pass
        except BaseException:
            error = traceback.format_exc()
    finally:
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
        if inserted:
            try:
                sys.path.remove(addon_abs)
            except ValueError:
                pass
        for p in extra_paths:
            try:
                sys.path.remove(p)
            except ValueError:
                pass
    for line in buffer.getvalue().splitlines():
        if line.strip():
            _state.log_line(line)
    state = _state.STATE
    return json.dumps({
        "items": state.get("items", []),
        "resolved": state.get("resolved"),
        "playRequest": state.get("play_request"),
        "ended": bool(state.get("ended")),
        "succeeded": bool(state.get("succeeded", True)),
        "error": error,
        "logs": state.get("logs", [])[-80:],
        "notifications": state.get("notifications", []),
        "settingsChanged": state.get("settings_dirty", {}),
        "content": state.get("content", ""),
    })
