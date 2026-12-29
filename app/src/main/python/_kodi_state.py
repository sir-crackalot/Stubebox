"""Shared state for the Kodi-Light xbmc shim modules."""
import os

CONFIG = {
    "addons_dir": "",
    "temp_dir": "",
    "userdata_dir": "",
    "home_dir": "",
    "root_dir": "",
    "current_addon_id": "",
    "addon_path": "",
    "settings": {},
}
STATE = {}


def reset():
    STATE.clear()
    STATE.update({
        "items": [],
        "resolved": None,
        "play_request": None,
        "ended": False,
        "succeeded": True,
        "content": "",
        "logs": [],
        "notifications": [],
        "builtins": [],
        "settings_dirty": {},
        "abort": False,
        "current_handle": 0,
        "window_properties": {},
    })


def log_line(message):
    logs = STATE.setdefault("logs", [])
    text = str(message)
    for line in text.splitlines() or [""]:
        logs.append(line)
    if len(logs) > 300:
        del logs[:-300]

def note_missing(label):
    seen = STATE.setdefault("missing_api", set())
    if label in seen:
        return
    seen.add(label)
    text = "missing api: " + label
    log_line(text)
    STATE.setdefault("notifications", []).append(text)


def translate_special(path):
    if not isinstance(path, str):
        try:
            path = os.fspath(path)
        except Exception:
            return path
    if not path.startswith("special://"):
        return path
    rest = path[len("special://"):]
    mapping = [
        ("home/addons/", CONFIG.get("addons_dir", "")),
        ("xbmc/addons/", CONFIG.get("addons_dir", "")),
        ("addons/", CONFIG.get("addons_dir", "")),
        ("profile/addons/", CONFIG.get("addons_dir", "")),
        ("masterprofile/addons/", CONFIG.get("addons_dir", "")),
        ("temp/", CONFIG.get("temp_dir", "")),
        ("temp", CONFIG.get("temp_dir", "")),
        ("skin/", os.path.join(CONFIG.get("root_dir", ""), "skin")),
        ("skin", os.path.join(CONFIG.get("root_dir", ""), "skin")),
        ("database/", os.path.join(CONFIG.get("userdata_dir", ""), "Database")),
        ("userdata/addon_data/", os.path.join(CONFIG.get("userdata_dir", ""), "addon_data")),
        ("profile/addon_data/", os.path.join(CONFIG.get("userdata_dir", ""), "addon_data")),
        ("masterprofile/addon_data/", os.path.join(CONFIG.get("userdata_dir", ""), "addon_data")),
        ("userdata/", CONFIG.get("userdata_dir", "")),
        ("profile/", CONFIG.get("userdata_dir", "")),
        ("masterprofile/", CONFIG.get("userdata_dir", "")),
        ("home/", CONFIG.get("home_dir", "")),
        ("xbmc/", CONFIG.get("root_dir", "")),
        ("home", CONFIG.get("home_dir", "")),
    ]
    for prefix, base in mapping:
        if rest == prefix.rstrip("/") or rest.startswith(prefix):
            tail = rest[len(prefix):]
            return os.path.join(base, tail) if tail else base
    return path
