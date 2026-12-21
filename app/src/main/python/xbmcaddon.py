"""Minimal xbmcaddon module for Kodi-Light (Phase 1b)."""
import os
import xml.etree.ElementTree as ET

import _kodi_state as _state


def _noop(*args, **kwargs):
    return None


def _parse_addon_xml(path):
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
    return info


def _setting_defaults(path):
    result = {}
    try:
        root = ET.parse(os.path.join(path, "resources", "settings.xml")).getroot()
        for setting in root.iter("setting"):
            sid = setting.attrib.get("id")
            if not sid:
                continue
            value = setting.attrib.get("default", "")
            default_el = setting.find("default")
            if default_el is not None and default_el.text is not None:
                value = default_el.text
            result[sid] = value
    except Exception:
        pass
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

    def getSetting(self, setting_id):
        overrides = _state.CONFIG.get("settings", {}) or {}
        key = str(setting_id)
        if key in overrides:
            return str(overrides[key])
        return str(self._defaults.get(key, ""))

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

    def getSettings(self):
        return _AddonSettings(self)

    def setSetting(self, setting_id, value):
        text = str(value)
        _state.STATE.setdefault("settings_dirty", {})[str(setting_id)] = text
        settings = _state.CONFIG.setdefault("settings", {})
        settings[str(setting_id)] = text

    def setSettingBool(self, setting_id, value):
        self.setSetting(setting_id, "true" if value else "false")

    def setSettingInt(self, setting_id, value):
        self.setSetting(setting_id, str(int(value)))

    def openSettings(self, *args, **kwargs):
        pass

    def __getattr__(self, name):
        return _noop
