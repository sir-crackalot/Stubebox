"""Minimal xbmc module for Kodi-Light (Phase 1b)."""
import gzip
import hashlib
import importlib
import json
import os
import re
import sys
import time
import zipfile
import xml.etree.ElementTree as ET
from urllib.request import Request, urlopen

import _kodi_state as _state

LOGDEBUG = 0
LOGINFO = 1
LOGNOTICE = 2
LOGWARNING = 3
LOGERROR = 4
LOGFATAL = 5
LOGNONE = 6

# Kodi exposes abortRequested as a plain bool attribute; plugins poll it
# in loops. It is served by the module __getattr__ below from the shared
# state, so the runner watchdog can flip it during a run.

PLAYER_CORE_AUTO = 0
PLAYER_CORE_MPLAYER = 1
PLAYER_CORE_DVDPLAYER = 2
PLAYLIST_MUSIC = 0
PLAYLIST_VIDEO = 1

ISO_639_1 = 0
ISO_639_2 = 1


def log(msg="", level=LOGINFO, *args, **kwargs):
    if not msg and kwargs.get("message"):
        msg = kwargs["message"]
    _state.log_line(msg)


def getSupportedMedia(media_type="video"):
    kind = str(media_type).lower()
    if kind == "music":
        return "aac|aif|aiff|ape|flac|m4a|mp3|ogg|wav|wma"
    if kind == "picture":
        return "bmp|gif|jpg|jpeg|png|tif|tiff|webp"
    return "3gp|3g2|asf|avi|avs|dts|dxa|flv|h264|m2ts|m3u8|mkv|mov|mp4|mpeg|mpg|ogm|ogv|rm|rmvb|ts|vob|webm|wmv"


def translatePath(path):
    return _state.translate_special(path)


def sleep(milliseconds):
    try:
        seconds = int(milliseconds) / 1000.0
    except Exception:
        seconds = 0.0
    if seconds > 10.0:
        seconds = 10.0
    if seconds > 0:
        time.sleep(seconds)


def getInfoLabel(label):
    values = {
        "System.BuildVersion": "21.0.0",
        "System.KodiVersion": "21.0.0",
        "System.FriendlyName": "Stubebox",
        "System.Platform": "Android",
        "Container.PluginName": _state.CONFIG.get("current_addon_id", ""),
        "Container.FolderPath": _state.CONFIG.get("current_plugin_url", ""),
        "Container.Viewmode": _state.STATE.get("viewmode", ""),
    }
    return values.get(str(label), "")


def _addons_dir():
    return _state.CONFIG.get("addons_dir", "")


def _addon_xml_path(addon_id):
    base = _addons_dir()
    if not base or not addon_id:
        return ""
    return os.path.join(base, addon_id, "addon.xml")


_SHIM_BINARY_ADDONS = frozenset((
    "inputstream.adaptive",
    "inputstream.ffmpegdirect",
    "inputstream.rtmp",
    "slyguy.inputstream.adaptive",
))


def _is_shim_addon(addon_id):
    return addon_id in _SHIM_BINARY_ADDONS


def _has_addon_folder(addon_id):
    if _is_shim_addon(addon_id):
        return True
    path = _addon_xml_path(addon_id)
    return bool(path) and os.path.isfile(path)


def _installed_addon_info(addon_id):
    path = _addon_xml_path(addon_id)
    info = {}
    if path and os.path.isfile(path):
        try:
            root = ET.parse(path).getroot()
            info.update(root.attrib)
        except Exception:
            pass
    if not info and _is_shim_addon(addon_id):
        info = {"id": addon_id, "name": addon_id, "version": "21.5.3"}
    return info


def getCondVisibility(condition):
    try:
        text = str(condition)
    except Exception:
        return False
    result = False
    platform_match = re.search(r"System\.Platform\.([A-Za-z0-9_.]+)", text, re.IGNORECASE)
    if platform_match:
        result = platform_match.group(1).lower() == "android"
    else:
        match = re.search(r"System\.HasAddon\(([^)]+)\)", text, re.IGNORECASE)
        if match:
            result = _has_addon_folder(match.group(1).strip().strip("'\""))
    seen = _state.STATE.setdefault("cond_seen", [])
    marker = text + " -> " + str(result)
    if marker not in seen:
        seen.append(marker)
        _state.log_line("cond: " + marker)
    return result


_REPO_INDEX_CACHE = {}


def _repo_sources():
    """Repository (datadir, index_url) pairs: from installed repository
    addons (their addon.xml carries separate info/index and datadir
    elements, like Kodi itself) plus the bases Kotlin passed in via
    CONFIG["repo_bases"] (the official Kodi repo is always included
    from the Kotlin side)."""
    sources = []
    base_dir = _addons_dir()
    if base_dir and os.path.isdir(base_dir):
        try:
            for name in sorted(os.listdir(base_dir)):
                xml_path = os.path.join(base_dir, name, "addon.xml")
                if not os.path.isfile(xml_path):
                    continue
                try:
                    root = ET.parse(xml_path).getroot()
                except Exception:
                    continue
                for ext in root.findall("extension"):
                    if ext.attrib.get("point") != "xbmc.addon.repository":
                        continue
                    for dir_el in ext.findall("dir"):
                        datadir = (dir_el.findtext("datadir") or "").strip()
                        info_url = (dir_el.findtext("info") or "").strip()
                        if datadir:
                            sources.append((datadir.rstrip("/") + "/", info_url))
        except Exception:
            pass
    for base in _state.CONFIG.get("repo_bases", []) or []:
        text = str(base).strip()
        if text.endswith(".xml") or text.endswith(".xml.gz"):
            continue
        if text and (text.startswith("http://") or text.startswith("https://")):
            sources.append((text.rstrip("/") + "/", ""))
    seen = []
    for item in sources:
        if item not in seen:
            seen.append(item)
    return seen


def _fetch_index_root(datadir, info_url=""):
    key = datadir + "|" + info_url
    if key in _REPO_INDEX_CACHE:
        return _REPO_INDEX_CACHE[key]
    candidates = []
    if info_url:
        candidates.append(info_url)
    candidates.append(datadir + "addons.xml.gz")
    candidates.append(datadir + "addons.xml")
    root = None
    tried = []
    for url in candidates:
        if url in tried:
            continue
        tried.append(url)
        try:
            request = Request(url, headers={"User-Agent": "Stubebox-KodiLight"})
            with urlopen(request, timeout=20) as response:
                raw = response.read()
            if raw[:2] == b"\x1f\x8b":
                raw = gzip.decompress(raw)
            root = ET.fromstring(raw)
            break
        except Exception:
            continue
    _REPO_INDEX_CACHE[key] = root
    return root


def _download_to(url, destination):
    request = Request(url, headers={"User-Agent": "Stubebox-KodiLight"})
    with urlopen(request, timeout=30) as response:
        data = response.read()
    with open(destination, "wb") as handle:
        handle.write(data)


def _extract_addon_zip(path, expected_id):
    addons_dir = _addons_dir()
    if not addons_dir:
        return ""
    with zipfile.ZipFile(path) as archive:
        addon_xml_name = None
        for name in archive.namelist():
            normalized = name.replace("\\", "/")
            if normalized == "addon.xml" or normalized.endswith("/addon.xml"):
                addon_xml_name = normalized
                break
        if not addon_xml_name:
            return ""
        content = archive.read(addon_xml_name).decode("utf-8", "replace")
        try:
            root = ET.fromstring(content)
            addon_id = root.attrib.get("id", "")
        except Exception:
            addon_id = ""
        if expected_id and addon_id and addon_id != expected_id:
            return ""
        addon_id = addon_id or expected_id
        if not addon_id:
            return ""
        prefix = addon_xml_name[:-len("addon.xml")]
        destination = os.path.join(addons_dir, addon_id)
        os.makedirs(destination, exist_ok=True)
        for info in archive.infolist():
            name = info.filename.replace("\\", "/")
            if prefix:
                if not name.startswith(prefix):
                    continue
                relative = name[len(prefix):]
            else:
                relative = name
            if not relative or relative.endswith("/"):
                continue
            parts = [p for p in relative.split("/") if p and p != "."]
            if ".." in parts:
                continue
            target = os.path.join(destination, *parts)
            parent = os.path.dirname(target)
            if parent:
                os.makedirs(parent, exist_ok=True)
            with archive.open(info) as source, open(target, "wb") as output:
                while True:
                    chunk = source.read(65536)
                    if not chunk:
                        break
                    output.write(chunk)
    return addon_id


def _register_module_path(addon_id):
    base = os.path.join(_addons_dir(), addon_id) if _addons_dir() else ""
    try:
        root = ET.parse(os.path.join(base, "addon.xml")).getroot()
        for ext in root.findall("extension"):
            if ext.attrib.get("point") == "xbmc.python.module":
                library = ext.attrib.get("library", "")
                if library:
                    lib_dir = os.path.normpath(os.path.join(base, library))
                    if lib_dir not in sys.path:
                        sys.path.insert(0, lib_dir)
    except Exception:
        pass
    try:
        importlib.invalidate_caches()
    except Exception:
        pass


def _install_addon_sync(addon_id, depth=0):
    """Synchronous InstallAddon(): find the addon in a known repository
    index, install its non-optional sub-dependencies first (like Kodi),
    download the zip and extract it into the addons folder. Returns
    True when the addon folder exists afterwards."""
    if not addon_id or addon_id.startswith("xbmc."):
        return _has_addon_folder(addon_id)
    if _has_addon_folder(addon_id):
        return True
    if depth > 3:
        return False
    for datadir, info_url in _repo_sources():
        root = _fetch_index_root(datadir, info_url)
        if root is None:
            continue
        node = None
        for candidate in root.findall("addon"):
            if candidate.attrib.get("id") == addon_id:
                node = candidate
                break
        if node is None:
            continue
        version = node.attrib.get("version", "")
        for req in node.findall("./requires/import"):
            dep_id = req.attrib.get("addon", "")
            if not dep_id or dep_id == addon_id or dep_id.startswith("xbmc."):
                continue
            if req.attrib.get("optional", "").lower() == "true":
                continue
            if not _has_addon_folder(dep_id):
                _install_addon_sync(dep_id, depth + 1)
        if not version:
            continue
        temp_dir = _state.CONFIG.get("temp_dir", "") or _addons_dir()
        if not temp_dir:
            continue
        zip_url = "%s%s/%s-%s.zip" % (datadir, addon_id, addon_id, version)
        try:
            os.makedirs(temp_dir, exist_ok=True)
            temp_zip = os.path.join(temp_dir, addon_id + "-" + version + ".zip")
            _download_to(zip_url, temp_zip)
            installed_id = _extract_addon_zip(temp_zip, addon_id)
            try:
                os.remove(temp_zip)
            except Exception:
                pass
            if installed_id:
                _register_module_path(installed_id)
                return True
        except Exception:
            continue
    return _has_addon_folder(addon_id)


def _jsonrpc_setting_value(key):
    # Kodi core settings are queried via Settings.GetSettingValue; the old
    # unconditional True made every proxy setting bool True and crashed
    # slyguy's get_kodi_proxy() with TypeError in ':'.join((proxy, ...)).
    kodi_settings = _state.STATE.setdefault("kodi_settings", {})
    if key in kodi_settings:
        return kodi_settings[key]
    overrides = _state.CONFIG.get("settings", {}) or {}
    if key in overrides and str(overrides[key]) != "":
        raw = str(overrides[key]).strip()
        if raw.lower() in ("true", "false"):
            return raw.lower() == "true"
        if raw.isdigit():
            return int(raw)
        return str(overrides[key])
    defaults = {
        "network.usehttpproxy": False,
        "network.httpproxytype": 0,
        "network.httpproxyserver": "",
        "network.httpproxyport": "",
        "network.httpproxyusername": "",
        "network.httpproxypassword": "",
        "network.usehttps": False,
        "locale.language": "de",
    }
    return defaults.get(key, "")


def executeJSONRPC(request):
    req_id = 1
    method = ""
    params = {}
    try:
        payload = request if isinstance(request, dict) else json.loads(str(request))
    except Exception:
        payload = {}
    if isinstance(payload, dict):
        req_id = payload.get("id", 1)
        method = str(payload.get("method", ""))
        params = payload.get("params") or {}
    result = None
    error = None
    if method == "Addons.GetAddonDetails":
        addon_id = str(params.get("addonid", ""))
        info = _installed_addon_info(addon_id)
        if info:
            result = {"addon": {
                "addonid": addon_id,
                "id": addon_id,
                "name": info.get("name", addon_id),
                "version": info.get("version", ""),
                "enabled": True,
                "type": "",
                "path": os.path.join(_addons_dir(), addon_id) if _addons_dir() else "",
            }}
        else:
            error = {"code": -32000, "message": "Addon not found"}
    elif method == "Addons.SetAddonEnabled":
        result = "OK"
    elif method == "Addons.GetAddons":
        addons = []
        base_dir = _addons_dir()
        if base_dir and os.path.isdir(base_dir):
            for name in sorted(os.listdir(base_dir)):
                info = _installed_addon_info(name)
                if info:
                    addons.append({"addonid": name, "id": name, "version": info.get("version", ""), "enabled": True})
        for shim_id in sorted(_SHIM_BINARY_ADDONS):
            if not any(a.get("addonid") == shim_id for a in addons):
                addons.append({"addonid": shim_id, "id": shim_id, "version": "21.5.3", "enabled": True})
        result = {"addons": addons, "limits": {"start": 0, "end": len(addons), "total": len(addons)}}
    elif method == "Settings.GetSettingValue":
        result = {"value": _jsonrpc_setting_value(str(params.get("setting", "")))}
    elif method == "Settings.SetSettingValue":
        setting_key = str(params.get("setting", ""))
        if setting_key:
            _state.STATE.setdefault("kodi_settings", {})[setting_key] = params.get("value", "")
        result = "OK"
    elif method == "JSONRPC.Ping":
        result = "pong"
    elif method == "Application.GetProperties":
        result = {"version": {"major": 21, "minor": 0, "tag": "Omega", "revision": "21.0.0"}}
    elif method in ("VideoLibrary.GetMovies", "VideoLibrary.GetTVShows", "VideoLibrary.GetEpisodes"):
        # Kodi-Light has no local library; returning an empty result instead of
        # -32601 lets addons such as TMDb Helper fall back to their own data.
        key = method.split(".", 1)[1].lower()
        if key.startswith("get"):
            key = key[3:]
        result = {key: [], "limits": {"start": 0, "end": 0, "total": 0}}
    else:
        error = {"code": -32601, "message": "Method not found"}
    response = {"jsonrpc": "2.0", "id": req_id}
    if error is not None:
        response["error"] = error
    else:
        response["result"] = result
    return json.dumps(response)


def executebuiltin(command, *args, **kwargs):
    text = str(command)
    addon_id = str(_state.CONFIG.get("current_addon_id") or "")

    def _plugin_url(url):
        clean = str(url or "").strip().strip(chr(34)).strip(chr(39))
        if addon_id:
            clean = clean.replace("plugin://$ID", "plugin://" + addon_id).replace("$ID", addon_id)
            if not clean:
                clean = "plugin://" + addon_id + "/"
            elif clean.startswith("?"):
                clean = "plugin://" + addon_id + "/" + clean
            elif clean.startswith(addon_id + "?"):
                clean = "plugin://" + clean
        return clean

    builtins = _state.STATE.setdefault("builtins", [])
    builtins.append(text)
    if len(builtins) > 100:
        del builtins[:-100]
    if text.startswith("Notification(") and text.endswith(")"):
        parts = [p.strip() for p in text[len("Notification("):-1].split(",")]
        heading = parts[0].strip("'\"") if parts else ""
        message = parts[1].strip("'\"") if len(parts) > 1 else ""
        note = (heading + ": " + message) if message else heading
        if note:
            _state.STATE.setdefault("notifications", []).append(note)
        return
    match = re.match(r"InstallAddon\(([^)]+)\)", text)
    if match:
        addon_id = match.group(1).strip().strip("'\"")
        _state.log_line("InstallAddon: " + addon_id)
        try:
            _install_addon_sync(addon_id)
        except Exception as error:
            _state.log_line("InstallAddon failed: " + str(error))
        return
    viewmode_match = re.match(r"Container\.SetViewMode\(([^)]*)\)", text, re.IGNORECASE)
    if viewmode_match:
        _state.STATE["viewmode"] = viewmode_match.group(1).strip()
    refresh_match = re.match(r"Container\.(Refresh|Update)(?:\(([^)]*)\))?", text, re.IGNORECASE)
    if refresh_match:
        refresh_url = _plugin_url(refresh_match.group(2) or "")
        _state.STATE["refresh"] = {"url": refresh_url}
        _state.log_line("Container.Refresh: " + refresh_url)
        return
    run_match = re.match(r"RunPlugin\(([^)]+)\)", text, re.IGNORECASE)
    if run_match:
        run_url = _plugin_url(run_match.group(1))
        _state.STATE["refresh"] = {"url": run_url}
        _state.log_line("RunPlugin: " + run_url)
        return
    script_match = re.match(r"Run\s*[Ss]cript\(([^)]+)\)", text)
    if script_match:
        _state.log_line("Runscript ignored (background scripts unsupported): " + script_match.group(1).strip())
        return
    settings_match = re.match(r"Addon\.OpenSettings\(([^)]+)\)", text)
    if settings_match:
        # Some addons (TLC) decide whether to open settings by checking for
        # their profile settings.xml. Create a valid empty one on first open so
        # the Back button does not send the user straight back into settings.
        addon_id = settings_match.group(1).strip().strip("'\"")
        userdata = _state.CONFIG.get("userdata_dir", "")
        if addon_id and userdata:
            try:
                import os as _os
                profile = _os.path.join(userdata, "addon_data", addon_id)
                settings_file = _os.path.join(profile, "settings.xml")
                if not _os.path.isfile(settings_file):
                    _os.makedirs(profile, exist_ok=True)
                    with open(settings_file, "w", encoding="utf-8") as fh:
                        fh.write('<settings version="2">\n</settings>\n')
            except Exception:
                pass
    _state.log_line("executebuiltin: " + text)
    if text.startswith("Dialog.Close("):
        # Addons such as xShip call control.idle() before giving up on sources.
        # Log the addon-side caller so a silent abort can be located without
        # needing the addon's exact source version.
        try:
            frames = []
            frame = sys._getframe(1)
            while frame is not None and len(frames) < 7:
                filename = frame.f_code.co_filename.replace("\\", "/")
                if "addons" in filename:
                    frames.append(os.path.basename(filename) + ":" + str(frame.f_lineno) + " " + frame.f_code.co_name)
                frame = frame.f_back
            if frames:
                _state.log_line("shim: idle@ " + " <- ".join(frames))
                if (_state.CONFIG.get("current_addon_id") == "plugin.video.xship"
                        and not _state.STATE.get("xship_settings_diag_sent")
                        and ("sources.py" in "\n".join(frames) or "default.py" in "\n".join(frames))):
                    _state.STATE["xship_settings_diag_sent"] = True
                    try:
                        import xbmcaddon as _xaddon
                        addon = _xaddon.Addon("plugin.video.xship")
                        defaults = _xaddon._setting_defaults(addon._path)
                        overrides = _state.CONFIG.get("settings", {}) or {}
                        enabled, disabled = [], []
                        for key, val in sorted(defaults.items()):
                            if key.startswith("provider.") and not key.endswith((".domain", ".check")):
                                eff = str(overrides.get(key, "") or val)
                                chk = str(overrides.get(key + ".check", "") or defaults.get(key + ".check", ""))
                                item = key[9:] + "=" + eff + "/chk:" + chk
                                (enabled if eff.lower() != "false" and chk.lower() != "false" else disabled).append(item)
                        _state.log_line("shim: xship providers enabled=" + str(len(enabled)) + " disabled=" + str(len(disabled)) + " " + ",".join(disabled[:20]))
                        settings_file = os.path.join(addon._path, "resources", "settings.xml")
                        alt_file = os.path.join(addon._path, "settings.xml")
                        sample = [(p, addon.getSetting("provider." + p) + "/" + addon.getSetting("provider." + p + ".check")) for p in ("aniworld", "burningseries", "einschalten", "vavoo")]
                        sample_text = ",".join(p + ":" + v for p, v in sample)
                        _state.log_line("shim: xship settings path=" + str(addon._path) + " xml=" + str(os.path.isfile(settings_file)) + " keys=" + str(len(defaults)) + " first=" + ",".join(sorted(defaults)[:10]) + " overrides=" + str(len(overrides)) + " sample=" + sample_text)
                        for fpath in (settings_file, alt_file):
                            try:
                                diag = _xaddon._SETTINGS_DIAG.get(fpath)
                                if diag:
                                    _state.log_line("shim: xship xmlfile=" + fpath[-45:] + " size=" + str(diag["size"]) + " err=" + diag["err"].replace("[", "<").replace("]", ">") + " root=" + diag["root"] + " count=" + str(diag["count"]) + " src=" + diag["source"] + " head=" + diag["head"])
                            except Exception:
                                pass
                        _state.log_line("shim: xship providers-enabled " + ",".join(enabled[:16]))
                        pov = [(k, v) for k, v in sorted(overrides.items()) if str(k).startswith("provider.")][:12]
                        if pov:
                            _state.log_line("shim: xship provider-overrides " + str(pov).replace("[", "<").replace("]", ">"))
                    except Exception:
                        pass
        except Exception:
            pass


def getGlobalSetting(key):
    return ""


def getRegion(region):
    values = {"date": "%d.%m.%Y", "time": "%H:%M", "meridiem": "AM/PM"}
    return values.get(str(region), "")


def getLocalizedString(code):
    try:
        import xbmcaddon as _xbmcaddon
        addon = _xbmcaddon.Addon(_state.CONFIG.get("current_addon_id", ""))
        text = addon.getLocalizedString(code)
        return text if isinstance(text, str) else ""
    except Exception:
        return ""


def getLanguage(*args, **kwargs):
    fmt = args[0] if args else kwargs.get("format", ISO_639_1)
    lang = str(_state.CONFIG.get("language") or "de").strip().lower()
    two = lang[:2] if len(lang) >= 2 else "de"
    three = {
        "de": "ger", "en": "eng", "fr": "fre", "es": "spa", "it": "ita",
        "nl": "dut", "pl": "pol", "pt": "por", "ru": "rus", "sv": "swe",
        "tr": "tur", "cs": "cze", "da": "dan", "fi": "fin", "hu": "hun",
        "no": "nor", "uk": "ukr", "zh": "chi",
    }.get(two, two)
    return three if fmt == ISO_639_2 else two


def getSkinDir(*args, **kwargs):
    return "skin.estuary"


def version():
    return "21.0.0"


def makeLegalFilename(filename, *args, **kwargs):
    out = []
    for ch in str(filename):
        if ch.isalnum() or ch in "._- ":
            out.append(ch)
        else:
            out.append("_")
    return "".join(out)


def getCacheThumbName(source, *args, **kwargs):
    return hashlib.md5(str(source).encode("utf-8", "ignore")).hexdigest()


def getUserAgent():
    return ""


class Monitor:
    """Kodi monitor API stub. Plugins subclass this or poll instances
    via abortRequested()/waitForAbort(); both must be real callables
    returning False (never aborting inside a directory run)."""

    def __init__(self, *args, **kwargs):
        pass

    def abortRequested(self):
        return bool(_state.STATE.get("abort", False))

    def waitForAbort(self, timeout=1):
        try:
            seconds = float(timeout)
        except Exception:
            seconds = 1.0
        deadline = time.monotonic() + max(0.0, seconds)
        while not _state.STATE.get("abort", False):
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            time.sleep(min(0.1, remaining))
        return bool(_state.STATE.get("abort", False))

    def abort_requested(self):
        return self.abortRequested()

    def wait_for_abort(self, timeout=1):
        return self.waitForAbort(timeout)

    def onAbortRequested(self):
        pass

    def onSettingsChanged(self):
        pass

    def onNotification(self, *args, **kwargs):
        pass

    def __getattr__(self, name):
        if name.startswith("__") and name.endswith("__"):
            raise AttributeError(name)
        def _noop(*args, **kwargs):
            _state.note_missing("xbmc." + type(self).__name__ + "." + name)
            return None
        return _noop


class PlayList:
    """Minimal playlist stub (empty; directory runs do not queue)."""

    def __init__(self, playlist_id=None, *args, **kwargs):
        self._playlist_id = playlist_id
        self._items = []

    def getPlayList(self):
        return list(self._items)

    def size(self):
        return len(self._items)

    def __len__(self):
        return len(self._items)

    def clear(self):
        self._items = []

    def add(self, *args, **kwargs):
        pass

    def remove(self, *args, **kwargs):
        pass

    def __getattr__(self, name):
        if name.startswith("__") and name.endswith("__"):
            raise AttributeError(name)
        def _noop(*args, **kwargs):
            _state.note_missing("xbmc." + type(self).__name__ + "." + name)
            return None
        return _noop


class Player:
    def __init__(self, *args, **kwargs):
        pass

    def play(self, url=None, listitem=None, windowed=False, *args, **kwargs):
        data = None
        if listitem is not None and hasattr(listitem, "_data"):
            data = listitem._data
        _state.STATE["play_request"] = {"url": url, "item": data}

    def stop(self, *args, **kwargs):
        pass

    def pause(self, *args, **kwargs):
        pass

    def isPlaying(self, *args, **kwargs):
        return False

    def isPlayingVideo(self, *args, **kwargs):
        return bool(_state.STATE.get("resolved") or _state.STATE.get("play_request"))

    def isPlayingAudio(self, *args, **kwargs):
        return False

    def getPlayingFile(self, *args, **kwargs):
        return ""

    def getTime(self, *args, **kwargs):
        return 0.0

    def getDuration(self, *args, **kwargs):
        return 0.0

    def getTotalTime(self, *args, **kwargs):
        return 0.0

    def getVideoStreams(self, *args, **kwargs):
        return []

    def getAudioStreams(self, *args, **kwargs):
        return []

    def getSubtitleStreams(self, *args, **kwargs):
        return []

    def getStreamDetails(self, *args, **kwargs):
        return {}

    def __getattr__(self, name):
        if name.startswith("__") and name.endswith("__"):
            raise AttributeError(name)
        def _noop(*args, **kwargs):
            _state.note_missing("xbmc." + type(self).__name__ + "." + name)
            return None
        return _noop


class Keyboard:
    def __init__(self, *args, **kwargs):
        self._text = str(args[0]) if args and args[0] is not None else ""
        if "default" in kwargs and kwargs["default"] is not None:
            self._text = str(kwargs["default"])
        self._heading = str(args[1]) if len(args) > 1 and args[1] is not None else str(kwargs.get("heading", ""))
        self._hidden = False
        if len(args) > 2:
            self._hidden = bool(args[2])
        if "hidden" in kwargs:
            self._hidden = bool(kwargs["hidden"])
        self._confirmed = False

    def setDefault(self, text=""):
        self._text = str(text)

    def setHeading(self, heading=""):
        self._heading = str(heading)

    def setHiddenInput(self, hidden=True):
        self._hidden = bool(hidden)

    def doModal(self, *args, **kwargs):
        _state.STATE["pending_text"] = {"heading": self._heading, "default": self._text, "hidden": self._hidden}
        deadline = time.time() + 110
        while time.time() < deadline:
            if _state.STATE.get("abort"):
                break
            if "text_answer" in _state.STATE:
                answer = _state.STATE.pop("text_answer")
                try:
                    self._confirmed = bool(int(answer[1]))
                    if self._confirmed:
                        self._text = str(answer[0])
                except Exception:
                    self._confirmed = False
                break
            time.sleep(0.15)
        _state.STATE.pop("pending_text", None)
        shown = "<hidden>" if self._hidden else self._text[:80]
        _state.log_line("Keyboard: " + self._heading + " | " + shown + " -> confirmed=" + str(self._confirmed))
        return self._confirmed

    def isConfirmed(self, *args, **kwargs):
        return self._confirmed

    def getText(self, *args, **kwargs):
        return self._text

    def getHeader(self, *args, **kwargs):
        return self._heading


class _KodiDetail:
    _fields = ()

    def __init__(self, *args, **kwargs):
        for field, value in zip(self._fields, args):
            setattr(self, field, value)
        for field, value in kwargs.items():
            setattr(self, field, value)

    def __getattr__(self, name):
        return None


class Actor(_KodiDetail):
    _fields = ("name", "role", "order", "thumbnail")


class VideoStreamDetail(_KodiDetail):
    _fields = ("codec", "width", "height", "aspect", "hdrType", "stereoMode")


class AudioStreamDetail(_KodiDetail):
    _fields = ("codec", "name", "channels", "language", "bitrate", "sampleRate", "bitsPerSample")


class SubtitleStreamDetail(_KodiDetail):
    _fields = ("name", "language", "isforced", "isimpaired", "ishearingimpaired")


def __getattr__(name):
    if name.startswith("__") and name.endswith("__"):
        raise AttributeError(name)
    if name == "abortRequested":
        return bool(_state.STATE.get("abort", False))
    def _noop(*args, **kwargs):
        _state.note_missing("xbmc." + name)
        return None
    return _noop
