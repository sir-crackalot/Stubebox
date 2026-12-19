"""Bridge between Kotlin (KodiRunner) and the running Kodi plugin."""
import io
import json
import os
import runpy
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
    prefix = os.path.abspath(addon_path) + os.sep
    for name in list(sys.modules.keys()):
        mod = sys.modules.get(name)
        mod_file = getattr(mod, "__file__", None)
        if mod_file and os.path.abspath(mod_file).startswith(prefix):
            del sys.modules[name]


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
    sys.argv = [entry, plugin_url, str(handle), query or ""]
    inserted = False
    if addon_abs not in sys.path:
        sys.path.insert(0, addon_abs)
        inserted = True
    try:
        sys.stdout = buffer
        sys.stderr = buffer
        try:
            os.chdir(addon_abs)
        except Exception:
            pass
        try:
            runpy.run_path(entry, run_name="__main__")
        except SystemExit:
            pass
        except BaseException:
            error = traceback.format_exc()
    finally:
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
