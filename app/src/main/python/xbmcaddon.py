"""Minimal xbmcaddon module for Kodi-Light (Phase 1b)."""
import html
import os
import re
import xml.etree.ElementTree as ET

import _kodi_state as _state

_SHIM_BINARY_ADDONS = frozenset((
    "inputstream.adaptive",
    "inputstream.ffmpegdirect",
    "inputstream.rtmp",
    "slyguy.inputstream.adaptive",
))
_SHIM_ADDON_VERSION = "21.5.3"


def _noop(*args, **kwargs):
    return None


_ADDON_XML_CACHE = {}
_SETTINGS_CACHE = {}
_SETTINGS_DIAG = {}
_PO_CACHE = {}
_PO_GLOBAL_CACHE = {}


def _parse_addon_xml(path):
    _xml_file = os.path.join(path, "addon.xml") if path else ""
    try:
        _stamp = os.path.getmtime(_xml_file)
    except Exception:
        _stamp = None
    _hit = _ADDON_XML_CACHE.get((_xml_file, _stamp))
    if _hit is not None:
        return _hit
    info = {}
    try:
        root = ET.parse(os.path.join(path, "addon.xml")).getroot()
        info.update(root.attrib)
        for tag in ("summary", "description"):
            el = root.find(tag)
            if el is not None and el.text:
                info[tag] = el.text.strip()
        for ext in root.findall("extension"):
            if ext.attrib.get("point") == "xbmc.python.pluginsource":
                info["library"] = ext.attrib.get("library", "")
            if ext.attrib.get("point") == "xbmc.addon.metadata":
                for asset in ext.findall("asset"):
                    key = asset.attrib.get("key") or ""
                    info["asset_" + key] = (asset.text or "").strip()
    except Exception:
        pass
    _ADDON_XML_CACHE[(_xml_file, _stamp)] = info
    return info


def _settings_decode(raw):
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw[3:].decode("utf-8", errors="replace")
    if raw.startswith(b"\xff\xfe") or raw.startswith(b"\xfe\xff"):
        return raw.decode("utf-16", errors="replace")
    if b"\x00" in raw[:200]:
        return raw.decode("utf-16", errors="replace")
    return raw.decode("utf-8", errors="replace")


def _settings_attr(attrs, name):
    match = re.search(r"(?:^|\s)" + re.escape(name) + r"\s*=\s*(\"[^\"]*\"|'[^']*')", attrs, re.S)
    if not match:
        return ""
    return html.unescape(match.group(1)[1:-1])


def _parse_settings_file(path):
    info = {"size": 0, "err": "", "root": "", "count": 0, "source": "", "head": ""}
    result = {}
    try:
        with open(path, "rb") as fh:
            raw = fh.read()
        info["size"] = len(raw)
        info["head"] = "".join(chr(c) if 32 <= c < 127 else "." for c in raw[:60])
        info["head"] = info["head"].replace("[", "<").replace("]", ">")
        text = _settings_decode(raw)
        clean = re.sub(r"<\?xml[^>]*\?>", "", text, flags=re.I)
        clean = re.sub(r"<!DOCTYPE[^>]*>", "", clean, flags=re.I)
        clean = clean.lstrip("\ufeff \t\r\n")
        clean = re.sub(r"&(?!#?[A-Za-z0-9]+;)", "&amp;", clean)
        try:
            root = ET.fromstring(clean)
            info["root"] = str(root.tag).split("}")[-1]
            for el in root.iter():
                tag = str(el.tag).split("}")[-1] if isinstance(el.tag, str) else ""
                if tag != "setting":
                    continue
                sid = el.attrib.get("id")
                if not sid:
                    continue
                value = el.attrib.get("default", "")
                default_el = el.find("default")
                if default_el is not None and default_el.text is not None:
                    value = default_el.text
                if not value and "values" in el.attrib:
                    value = el.attrib["values"].split("|")[0].strip()
                result[sid] = value
            if result:
                info["source"] = "etree"
        except Exception as exc:
            info["err"] = type(exc).__name__ + ":" + str(exc)[:80]
        if not result:
            for match in re.finditer(r"<setting\b([^>]*)>", clean, re.I | re.S):
                attrs = match.group(1)
                sid = _settings_attr(attrs, "id")
                if not sid:
                    continue
                value = _settings_attr(attrs, "default")
                if not value:
                    body = clean[match.end():match.end() + 200]
                    dm = re.search(r"<default[^>]*>(.*?)</default>", body, re.I | re.S)
                    if dm:
                        value = html.unescape(dm.group(1)).strip()
                if not value:
                    values = _settings_attr(attrs, "values")
                    if values:
                        value = values.split("|")[0].strip()
                result[sid] = value
            if result:
                info["source"] = (info["source"] + "+" if info["source"] else "") + "regex"
        info["count"] = len(result)
    except Exception as exc:
        info["err"] = type(exc).__name__ + ":" + str(exc)[:80]
    _SETTINGS_DIAG[path] = info
    return result


def _setting_defaults(path):
    candidates = [os.path.join(path, "resources", "settings.xml"),
                  os.path.join(path, "settings.xml")] if path else []
    stamps = []
    for candidate in candidates:
        try:
            stamps.append((candidate, os.path.getmtime(candidate)))
        except Exception:
            stamps.append((candidate, None))
    cache_key = ("settings", path, tuple(stamps))
    hit = _SETTINGS_CACHE.get(cache_key)
    if hit is not None:
        return hit
    best = {}
    for settings_file, stamp in stamps:
        if stamp is None:
            continue
        parsed = _parse_settings_file(settings_file)
        if len(parsed) > len(best):
            best = parsed
    _SETTINGS_CACHE[cache_key] = best
    return best



def _quoted_value(line):
    first = line.find('"')
    if first < 0:
        return ""
    last = line.rfind('"')
    if last <= first:
        return ""
    return line[first + 1:last]


def _po_unescape(text):
    return text.replace("\\n", "\n").replace("\\t", "\t").replace('\\"', '"').replace("\\\\", "\\")


def _parse_po_file(path):
    result = {}
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as handle:
            lines = handle.read().splitlines()
    except Exception:
        return result
    current = None
    in_msgstr = False
    for raw in lines:
        line = raw.strip()
        if line.startswith("msgctxt"):
            token = _quoted_value(line).lstrip("#").strip()
            try:
                current = int(token)
            except Exception:
                current = None
            in_msgstr = False
        elif line.startswith("msgstr"):
            if current is not None:
                result[current] = _po_unescape(_quoted_value(line))
            in_msgstr = True
        elif in_msgstr and current is not None and line.startswith('"'):
            result[current] = result.get(current, "") + _po_unescape(_quoted_value(line))
    return result


def _localized_strings(addon_path):
    if not addon_path:
        return {}
    lang_root = os.path.join(addon_path, "resources", "language")
    try:
        names = sorted(os.listdir(lang_root))
    except Exception:
        return {}
    chosen = ""
    for name in names:
        if "de" in name:
            chosen = name
            break
    if not chosen:
        for name in names:
            if "en" in name:
                chosen = name
                break
    if not chosen and names:
        chosen = names[0]
    if not chosen:
        return {}
    po_path = os.path.join(lang_root, chosen, "strings.po")
    try:
        stamp = os.path.getmtime(po_path)
    except Exception:
        stamp = None
    cache_key = (po_path, stamp)
    if cache_key in _PO_CACHE:
        return _PO_CACHE[cache_key]
    parsed = _parse_po_file(po_path)
    _PO_CACHE[cache_key] = parsed
    return parsed


def _global_po_index():
    """Localized strings from every installed addon, including dependency
    modules such as script.module.slyguy whose IDs are used by other addons."""
    addons_dir = _state.CONFIG.get("addons_dir", "")
    if not addons_dir or not os.path.isdir(addons_dir):
        return {}
    try:
        stamp = os.path.getmtime(addons_dir)
    except Exception:
        stamp = None
    hit = _PO_GLOBAL_CACHE.get("index")
    if hit is not None and hit.get("dir") == addons_dir and hit.get("stamp") == stamp:
        return hit["map"]
    try:
        addons = sorted(os.listdir(addons_dir))
    except Exception:
        addons = []
    result = {}
    for addon_id in addons:
        lang_root = os.path.join(addons_dir, addon_id, "resources", "language")
        if not os.path.isdir(lang_root):
            continue
        try:
            langs = sorted(os.listdir(lang_root))
        except Exception:
            continue
        langs.sort(key=lambda n: (0 if "de" in n else 1 if "en" in n else 2, n))
        for lang in langs:
            po_path = os.path.join(lang_root, lang, "strings.po")
            if not os.path.isfile(po_path):
                continue
            for key, text in _parse_po_file(po_path).items():
                if text and key not in result:
                    result[key] = text
    _PO_GLOBAL_CACHE["index"] = {"dir": addons_dir, "stamp": stamp, "map": result}
    return result


def _global_setting_defaults():
    """Defaults from every installed addon's settings.xml, so shared or
    dependency-defined settings still get a usable default."""
    addons_dir = _state.CONFIG.get("addons_dir", "")
    if not addons_dir or not os.path.isdir(addons_dir):
        return {}
    try:
        stamp = os.path.getmtime(addons_dir)
    except Exception:
        stamp = None
    key = ("__global__", stamp)
    hit = _SETTINGS_CACHE.get(key)
    if hit is not None:
        return hit
    try:
        addons = sorted(os.listdir(addons_dir))
    except Exception:
        addons = []
    result = {}
    for addon_id in addons:
        for sid, value in _setting_defaults(os.path.join(addons_dir, addon_id)).items():
            if value and sid not in result:
                result[sid] = value
    _SETTINGS_CACHE[key] = result
    return result


class _AddonSettings:
    def __init__(self, addon):
        self._addon = addon

    def getBool(self, setting_id):
        return self._addon.getSettingBool(setting_id)

    def getInt(self, setting_id):
        return self._addon.getSettingInt(setting_id)

    def getString(self, setting_id):
        return self._addon.getSetting(setting_id)

    def getFloat(self, setting_id):
        return self._addon.getSettingFloat(setting_id)

    def setBool(self, setting_id, value):
        self._addon.setSettingBool(setting_id, value)
        return True

    def setInt(self, setting_id, value):
        self._addon.setSettingInt(setting_id, value)
        return True

    def setString(self, setting_id, value):
        self._addon.setSetting(setting_id, value)
        return True

    def setFloat(self, setting_id, value):
        self._addon.setSetting(setting_id, value)
        return True

    def getStringList(self, setting_id):
        return self._addon.getStringList(setting_id)

    def setStringList(self, setting_id, value):
        return self._addon.setStringList(setting_id, value)


class Addon:
    def __init__(self, *args, **kwargs):
        addon_id = None
        if args and isinstance(args[0], str) and args[0]:
            addon_id = args[0]
        if isinstance(kwargs.get("id"), str) and kwargs.get("id"):
            addon_id = kwargs["id"]
        self._id = addon_id or _state.CONFIG.get("current_addon_id", "")
        addons_dir = _state.CONFIG.get("addons_dir", "")
        self._path = os.path.join(addons_dir, self._id) if (addons_dir and self._id) else _state.CONFIG.get("addon_path", "")
        if self._id and _state.CONFIG.get("current_addon_id") == self._id and _state.CONFIG.get("addon_path"):
            self._path = _state.CONFIG["addon_path"]
        self._info = _parse_addon_xml(self._path) if self._path else {}
        self._defaults = _setting_defaults(self._path) if self._path else {}
        self._localized = None

    def getAddonInfo(self, key):
        name = str(key)
        if name == "path":
            return self._path
        if name == "profile":
            profile = os.path.join(_state.CONFIG.get("userdata_dir", ""), "addon_data", self._id)
            try:
                os.makedirs(profile, exist_ok=True)
            except Exception:
                pass
            return profile
        if name == "id":
            return self._id
        if name in ("icon", "fanart"):
            candidates = [self._info.get("asset_" + name, ""), name + ".png", name + ".jpg"]
            for candidate in candidates:
                if candidate:
                    full = os.path.join(self._path, candidate)
                    if os.path.isfile(full):
                        return full
            return ""
        if self._id in _SHIM_BINARY_ADDONS:
            if name == "version":
                return _SHIM_ADDON_VERSION
            if name == "name":
                return self._id
        if self._id == "xbmc.addon":
            if name == "version":
                return "21.0.0"
            if name == "name":
                return "Kodi"
        if name == "version" and not self._info.get("version"):
            alt_path = _state.CONFIG.get("addon_path", "")
            if alt_path and alt_path != self._path:
                alt = _parse_addon_xml(alt_path)
                if alt.get("version"):
                    return str(alt["version"])
        return str(self._info.get(name, ""))

    def getSetting(self, setting_id, default=""):
        overrides = _state.CONFIG.get("settings", {}) or {}
        key = str(setting_id)
        value = ""
        if key in overrides and str(overrides[key]) != "":
            value = str(overrides[key])
        else:
            value = str(self._defaults.get(key, ""))
            if not value:
                value = _global_setting_defaults().get(key, "")
        if value:
            return value
        # First-run addons often look up a language/region key before any
        # settings have been saved; an empty string crashes dict lookups.
        lower = key.lower()
        if "language" in lower or "lang" in lower or lower.endswith("locale"):
            return "de"
        if "region" in lower or "country" in lower:
            return "DE"
        if "epg_intervall" in lower or ("epg" in lower and "intervall" in lower):
            return "12 Std."
        if lower.endswith("_days") or lower.endswith("_day") or lower.endswith("_cnt"):
            return "0"
        return str(default) if default not in (None, "") else ""

    def getSettingBool(self, setting_id):
        return self.getSetting(setting_id).strip().lower() in ("true", "1", "yes")

    def getSettingInt(self, setting_id):
        try:
            return int(float(self.getSetting(setting_id)))
        except Exception:
            return 0

    def getSettingFloat(self, setting_id):
        try:
            return float(self.getSetting(setting_id))
        except Exception:
            return 0.0

    def getSettingString(self, setting_id):
        return self.getSetting(setting_id)

    def getBool(self, setting_id):
        return self.getSettingBool(setting_id)

    def getInt(self, setting_id):
        return self.getSettingInt(setting_id)

    def getString(self, setting_id):
        return self.getSetting(setting_id)

    def getFloat(self, setting_id):
        return self.getSettingFloat(setting_id)

    def setBool(self, setting_id, value):
        self.setSettingBool(setting_id, value)
        return True

    def setInt(self, setting_id, value):
        self.setSettingInt(setting_id, value)
        return True

    def setString(self, setting_id, value):
        self.setSetting(setting_id, value)
        return True

    def setFloat(self, setting_id, value):
        self.setSetting(setting_id, value)
        return True

    def getStringList(self, setting_id):
        value = self.getSetting(setting_id)
        return value.split(",") if value else []

    def setStringList(self, setting_id, value):
        self.setSetting(setting_id, ",".join(str(v) for v in value))
        return True

    def getLocalizedString(self, code):
        try:
            code_id = int(code)
        except Exception:
            return str(code)
        if self._localized is None:
            self._localized = _localized_strings(self._path)
        text = self._localized.get(code_id, "")
        if text:
            return text
        return _global_po_index().get(code_id, str(code_id))

    def getSettings(self):
        return _AddonSettings(self)

    def setSetting(self, setting_id, value):
        text = str(value)
        _state.STATE.setdefault("settings_dirty", {})[str(setting_id)] = text
        settings = _state.CONFIG.setdefault("settings", {})
        settings[str(setting_id)] = text
        if _state.CONFIG.get("current_addon_id") == "plugin.video.xship" and str(setting_id).startswith("provider.") and text.lower() == "false":
            try:
                import sys as _sys
                frame = _sys._getframe(1)
                _state.log_line("shim: xship provider-disabled " + str(setting_id) + " at " + os.path.basename(frame.f_code.co_filename) + ":" + str(frame.f_lineno))
            except Exception:
                pass

    def setSettingBool(self, setting_id, value):
        self.setSetting(setting_id, "true" if value else "false")

    def setSettingInt(self, setting_id, value):
        self.setSetting(setting_id, str(int(value)))

    def openSettings(self, *args, **kwargs):
        import xbmc as _xbmc
        _xbmc.executebuiltin("Addon.OpenSettings(%s)" % self._id)

    def __getattr__(self, name):
        if name.startswith("__") and name.endswith("__"):
            raise AttributeError(name)
        def _missing(*args, **kwargs):
            _state.note_missing("xbmcaddon." + type(self).__name__ + "." + name)
            return None
        return _missing
