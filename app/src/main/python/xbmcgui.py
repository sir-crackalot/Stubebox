"""Minimal xbmcgui module for Kodi-Light (Phase 1b)."""
import _kodi_state as _state


def _noop(*args, **kwargs):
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


class _InfoTagRecorder:
    """Records InfoTag setter calls into the bound ListItem info dict.

    script.module.infotagger drives Kodi 20+ ListItems through
    getVideoInfoTag()/getMusicInfoTag()/getGameInfoTag() setters.
    Without them, getattr() fell back to the ListItem __getattr__ noop,
    the tag object became None, and every directory item exceptioned
    out of the per-item handler (empty movie/series listings).
    """

    def __init__(self, listitem):
        object.__setattr__(self, "_listitem", listitem)

    def __getattr__(self, name):
        def _record(*args, **kwargs):
            item = object.__getattribute__(self, "_listitem")
            info = item._data.setdefault("info", {})
            if name == "setCast" and args:
                try:
                    info["cast"] = [str(getattr(a, "name", a)) for a in args[0]]
                except Exception:
                    pass
                return None
            if name.startswith("add") and name.endswith("Stream") and args:
                detail = args[0]
                kind = name[3:-6].lower()
                vals = {}
                if isinstance(detail, dict):
                    vals.update({str(k): v for k, v in detail.items()})
                else:
                    for attr in ("codec", "width", "height", "aspect", "hdrType", "hdrtype", "stereoMode", "name", "language", "channels", "bitrate", "sampleRate", "bitsPerSample"):
                        value = getattr(detail, attr, None)
                        if value is not None:
                            vals[attr] = value
                item._data.setdefault("streamInfo", {})[kind] = vals
                return None
            if name.startswith("set") and len(name) > 3 and args:
                key = name[3:].lower()
                value = args[0]
                if isinstance(value, (list, tuple)):
                    info[key] = ", ".join(str(v) for v in value)
                elif value is not None:
                    info[key] = str(value)
            return None

        return _record


class ListItem:
    def __init__(self, *args, **kwargs):
        label = ""
        label2 = ""
        path = ""
        if len(args) > 0 and args[0] is not None:
            label = str(args[0])
        if len(args) > 1 and args[1] is not None:
            label2 = str(args[1])
        if len(args) > 2 and args[2] is not None:
            path = str(args[2])
        if kwargs.get("label") is not None:
            label = str(kwargs["label"])
        if kwargs.get("label2") is not None:
            label2 = str(kwargs["label2"])
        if kwargs.get("path") is not None:
            path = str(kwargs["path"])
        art = {}
        if kwargs.get("iconImage"):
            art["icon"] = str(kwargs["iconImage"])
        if kwargs.get("thumbnailImage"):
            art["thumb"] = str(kwargs["thumbnailImage"])
        if isinstance(kwargs.get("art"), dict):
            for key, value in kwargs["art"].items():
                art[str(key)] = str(value)
        if not art.get("thumb"):
            art["thumb"] = art.get("poster") or art.get("icon") or ""
        self._data = {
            "label": label,
            "label2": label2,
            "path": path,
            "art": art,
            "info": {},
            "properties": {},
            "streamInfo": {},
            "mimeType": "",
            "contextMenuItems": [],
        }

    def getLabel(self):
        return self._data["label"]

    def setLabel(self, label):
        self._data["label"] = str(label)

    def getLabel2(self):
        return self._data["label2"]

    def setLabel2(self, label):
        self._data["label2"] = str(label)

    def getPath(self):
        return self._data["path"]

    def setPath(self, path):
        self._data["path"] = str(path)

    def setArt(self, art):
        if isinstance(art, dict):
            for key, value in art.items():
                self._data["art"][str(key)] = str(value)
        if not self._data["art"].get("thumb"):
            self._data["art"]["thumb"] = self._data["art"].get("poster") or self._data["art"].get("icon") or ""

    def getArt(self):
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
        self.setArt({"thumb": str(thumbnailImage)})

    def setInfo(self, info_type=None, info_labels=None, *args, **kwargs):
        if isinstance(info_labels, dict):
            for key, value in info_labels.items():
                if value is not None:
                    self._data["info"][str(key)] = str(value)
        for key, value in kwargs.items():
            if value is not None:
                self._data["info"][str(key)] = str(value)

    def getProperty(self, key):
        return self._data["properties"].get(str(key), "")

    def setProperty(self, key, value):
        self._data["properties"][str(key)] = str(value)

    def setProperties(self, *args, **kwargs):
        """Kodi's bulk property setter (dict positional and/or keyword args)."""
        values = {}
        for arg in args:
            if isinstance(arg, dict):
                values.update(arg)
            elif isinstance(arg, (list, tuple)):
                for entry in arg:
                    if isinstance(entry, (list, tuple)) and len(entry) > 1:
                        values[entry[0]] = entry[1]
        values.update(kwargs)
        for key, value in values.items():
            if value is not None:
                self.setProperty(key, value)

    def setDateTime(self, date):
        """Kodi's ListItem.setDateTime() records the date info label."""
        if date is not None:
            self._data["info"]["date"] = str(date)

    def setMimeType(self, mime_type):
        self._data["mimeType"] = str(mime_type)

    def setIsFolder(self, isFolder=True):
        self._data["properties"]["isFolder"] = "1" if isFolder else "0"

    def addContextMenuItems(self, items, replace=False):
        norm = []
        try:
            for entry in items or []:
                label = ""
                action = ""
                try:
                    label = str(entry[0])
                except Exception:
                    label = str(entry)
                try:
                    if len(entry) > 1:
                        action_obj = entry[1]
                        data = getattr(action_obj, "_data", None)
                        if isinstance(data, dict):
                            action = str(data.get("path", ""))
                        else:
                            action = str(action_obj)
                except Exception:
                    pass
                norm.append([label, action])
        except Exception:
            norm = []
        if replace:
            self._data["contextMenuItems"] = norm
        else:
            existing = self._data.get("contextMenuItems") or []
            self._data["contextMenuItems"] = list(existing) + norm

    def clearContextMenuItems(self):
        self._data["contextMenuItems"] = []

    def setContentLookup(self, lookup):
        self._data["properties"]["contentLookup"] = "1" if lookup else "0"

    def addStreamInfo(self, stream_type, values):
        if isinstance(values, dict):
            self._data["streamInfo"][str(stream_type)] = {
                str(k): str(v) for k, v in values.items()
            }

    def setStreamInfo(self, stream_type, values):
        self.addStreamInfo(stream_type, values)

    def setSubtitles(self, subtitles):
        try:
            self._data["info"]["subtitles"] = [str(s) for s in subtitles]
        except Exception:
            pass

    def getVideoInfoTag(self):
        return _InfoTagRecorder(self)

    def getMusicInfoTag(self):
        return _InfoTagRecorder(self)

    def getGameInfoTag(self):
        return _InfoTagRecorder(self)

    def select(self, selected=True):
        self._data["properties"]["selected"] = "1" if selected else "0"

    def __getattr__(self, name):
        if name.startswith("__") and name.endswith("__"):
            raise AttributeError(name)
        def _missing(*args, **kwargs):
            _state.note_missing("xbmcgui." + type(self).__name__ + "." + name)
            return None
        return _missing


class Dialog:
    def ok(self, *args, **kwargs):
        prev_logs = list(_state.STATE.get("logs") or [])
        _state.log_line("Dialog.ok: " + " ".join(str(a) for a in args))
        if prev_logs:
            chosen = ""
            for entry in reversed(prev_logs):
                low = entry.lower()
                if "fehler" in low or "error" in low or "exception" in low:
                    chosen = entry.strip()
                    break
            if not chosen:
                chosen = prev_logs[-1].strip()
            if chosen:
                _state.STATE.setdefault("notifications", []).append(chosen)
        return True

    def yesno(self, *args, **kwargs):
        # Unattended directory runs must never auto-confirm: "No" is the
        # safe default for update/repair/delete prompts.
        _state.log_line("Dialog.yesno: " + " | ".join(str(a)[:160] for a in args))
        return False

    def notification(self, *args, **kwargs):
        heading = str(args[0]) if args else str(kwargs.get("heading", ""))
        message = str(args[1]) if len(args) > 1 else str(kwargs.get("message", ""))
        prev_logs = list(_state.STATE.get("logs") or [])
        _state.log_line("Dialog.notification: " + heading + " " + message)
        note = (heading + ": " + message) if message else heading
        if note.strip():
            _state.STATE.setdefault("notifications", []).append(note.strip())
        if prev_logs:
            chosen = ""
            for entry in reversed(prev_logs):
                low = entry.lower()
                if "fehler" in low or "error" in low or "exception" in low:
                    chosen = entry.strip()
                    break
            if not chosen:
                chosen = prev_logs[-1].strip()
            if chosen and chosen != note.strip():
                _state.STATE.setdefault("notifications", []).append(chosen)

    def select(self, *args, **kwargs):
        heading = str(args[0]) if args else str(kwargs.get("heading", ""))
        options = []
        if len(args) > 1:
            options = args[1]
        elif "list" in kwargs:
            options = kwargs["list"]
        elif "options" in kwargs:
            options = kwargs["options"]
        preselect = -1
        if len(args) > 2:
            try:
                preselect = int(args[2])
            except Exception:
                preselect = -1
        if "preselect" in kwargs:
            try:
                preselect = int(kwargs["preselect"])
            except Exception:
                pass
        labels = []
        try:
            for entry in list(options or []):
                label = ""
                try:
                    if hasattr(entry, "getLabel"):
                        label = str(entry.getLabel())
                    else:
                        label = str(entry)
                except Exception:
                    label = str(entry)
                labels.append(label[:160])
        except Exception:
            labels = []
        if not labels:
            _state.log_line("Dialog.select: " + heading + " |  -> -1 (no options)")
            return -1
        import time
        _state.STATE.pop("select_answer", None)
        _state.STATE["pending_select"] = {"heading": heading, "options": labels, "preselect": preselect}
        deadline = time.time() + 110
        chosen = -1
        while time.time() < deadline:
            if _state.STATE.get("abort"):
                break
            if "select_answer" in _state.STATE:
                chosen = int(_state.STATE.pop("select_answer"))
                break
            time.sleep(0.15)
        _state.STATE.pop("pending_select", None)
        _state.log_line("Dialog.select: " + heading + " | " + " ;; ".join(labels[:20]) + " -> " + str(chosen))
        return chosen

    def input(self, *args, **kwargs):
        heading = str(args[0]) if args else str(kwargs.get("heading", ""))
        default = str(args[1]) if len(args) > 1 and args[1] is not None else str(kwargs.get("default", ""))
        import time
        _state.STATE["pending_text"] = {"heading": heading, "default": default, "hidden": False}
        deadline = time.time() + 110
        result = ""
        while time.time() < deadline:
            if _state.STATE.get("abort"):
                break
            if "text_answer" in _state.STATE:
                answer = _state.STATE.pop("text_answer")
                try:
                    if int(answer[1]):
                        result = str(answer[0])
                except Exception:
                    result = ""
                break
            time.sleep(0.15)
        _state.STATE.pop("pending_text", None)
        _state.log_line("Dialog.input: " + heading + " -> " + result[:80])
        return result

    def multiselect(self, *args, **kwargs):
        heading = str(args[0]) if args else str(kwargs.get("heading", ""))
        options = []
        if len(args) > 1:
            options = args[1]
        elif "options" in kwargs:
            options = kwargs["options"]
        elif "list" in kwargs:
            options = kwargs["list"]
        raw_preselect = kwargs.get("preselect")
        if raw_preselect is None and len(args) > 2:
            raw_preselect = args[2]
        labels = []
        try:
            for entry in list(options or []):
                try:
                    if hasattr(entry, "getLabel"):
                        labels.append(str(entry.getLabel())[:160])
                    else:
                        labels.append(str(entry)[:160])
                except Exception:
                    labels.append(str(entry)[:160])
        except Exception:
            labels = []
        preselect = []
        try:
            for entry in list(raw_preselect or []):
                index = int(entry)
                if 0 <= index < len(labels) and index not in preselect:
                    preselect.append(index)
        except Exception:
            preselect = []
        if not labels:
            _state.log_line("Dialog.multiselect: " + heading + " -> [] (no options)")
            return []
        import time
        _state.STATE.pop("multi_answer", None)
        _state.STATE["pending_multiselect"] = {"heading": heading, "options": labels, "preselect": preselect}
        deadline = time.time() + 110
        result = []
        while time.time() < deadline:
            if _state.STATE.get("abort"):
                break
            if "multi_answer" in _state.STATE:
                answer = _state.STATE.pop("multi_answer")
                try:
                    for entry in list(answer or []):
                        index = int(entry)
                        if 0 <= index < len(labels) and index not in result:
                            result.append(index)
                except Exception:
                    result = []
                break
            time.sleep(0.15)
        _state.STATE.pop("pending_multiselect", None)
        _state.log_line("Dialog.multiselect: " + heading + " -> " + str(result))
        return result

    def textviewer(self, *args, **kwargs):
        heading = str(args[0]) if args else str(kwargs.get("heading", ""))
        text = str(args[1]) if len(args) > 1 else str(kwargs.get("text", ""))
        _state.log_line("Dialog.textviewer: " + heading + " " + text[:500])
        note = (heading + ": " + text[:180]) if text else heading
        if note.strip():
            _state.STATE.setdefault("notifications", []).append(note.strip()[:200])
        return True

    def browse(self, *args, **kwargs):
        _state.log_line("Dialog.browse: " + " | ".join(str(a)[:120] for a in args))
        return ""

    def busy(self, *args, **kwargs):
        return self

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class DialogProgress:
    def create(self, *args, **kwargs):
        return self

    def update(self, *args, **kwargs):
        pass

    def close(self, *args, **kwargs):
        pass

    def isActive(self, *args, **kwargs):
        return False

    def iscanceled(self, *args, **kwargs):
        return False

    def isCancelled(self, *args, **kwargs):
        return False

    def enable(self, *args, **kwargs):
        pass

    def __getattr__(self, name):
        if name.startswith("__") and name.endswith("__"):
            raise AttributeError(name)
        def _missing(*args, **kwargs):
            _state.note_missing("xbmcgui." + type(self).__name__ + "." + name)
            return None
        return _missing


class DialogProgressBG(DialogProgress):
    pass


class Window:
    def __init__(self, *args, **kwargs):
        self._window_id = str(args[0]) if args else "10001"

    def _prop_key(self, key):
        return self._window_id + ":" + str(key)

    def getFocusId(self):
        return 10001

    def getProperty(self, key):
        prop_key = self._prop_key(key)
        local = _state.STATE.setdefault("window_properties", {})
        return local.get(prop_key, _state.CONFIG.setdefault("window_properties", {}).get(prop_key, ""))

    def setProperty(self, key, value):
        prop_key = self._prop_key(key)
        text = str(value)
        _state.STATE.setdefault("window_properties", {})[prop_key] = text
        _state.CONFIG.setdefault("window_properties", {})[prop_key] = text

    def clearProperty(self, key):
        prop_key = self._prop_key(key)
        _state.STATE.setdefault("window_properties", {}).pop(prop_key, None)
        _state.CONFIG.setdefault("window_properties", {}).pop(prop_key, None)

    def doModal(self, *args, **kwargs):
        # No real modal loop in Kodi-Light: return immediately so addons
        # that open a window and continue afterwards keep running.
        # Intentionally silent: this no-op stub is not an error condition.
        return None

    def show(self, *args, **kwargs):
        return None

    def close(self, *args, **kwargs):
        return None

    def getControl(self, control_id):
        return Control()

    def addControl(self, control):
        return None

    def setFocus(self, control):
        return None

    def __getattr__(self, name):
        if name.startswith("__") and name.endswith("__"):
            raise AttributeError(name)
        def _missing(*args, **kwargs):
            _state.note_missing("xbmcgui." + type(self).__name__ + "." + name)
            return None
        return _missing


class WindowXML(Window):
    pass


class WindowXMLDialog(WindowXML):
    pass


class WindowDialog(Window):
    pass


class TVWindow(Window):
    pass


class Control(Window):
    def setEnabled(self, enabled):
        self._enabled = bool(enabled)
        return None

    def isEnabled(self):
        return bool(getattr(self, "_enabled", True))

    def setVisible(self, visible):
        self._visible = bool(visible)
        return None

    def isVisible(self):
        return bool(getattr(self, "_visible", True))

    def setLabel(self, *args, **kwargs):
        return None

    def getLabel(self):
        return ""

    def setPosition(self, *args, **kwargs):
        return None

    def setWidth(self, width):
        return None

    def setHeight(self, height):
        return None

    def setAlpha(self, alpha):
        return None

    def setAnimations(self, *args, **kwargs):
        return None


class ControlLabel(Control):
    pass


class ControlEdit(Control):
    pass


class ControlImage(Control):
    pass


class ControlButton(Control):
    pass


class ControlList(Control):
    pass


class ControlGroup(Control):
    pass


class ControlSlider(Control):
    pass


class ControlTextBox(Control):
    pass


class ControlRadioButton(Control):
    pass


class ControlSpinControl(Control):
    pass


class ControlFadeLabel(Control):
    pass


class ControlProgress(Control):
    pass


class ControlCheckBox(Control):
    pass


def getCurrentWindowId():
    return 10001


def __getattr__(name):
    if name.startswith("__") and name.endswith("__"):
        raise AttributeError(name)
    def _missing(*args, **kwargs):
        _state.note_missing("xbmcgui." + name)
        return None
    return _missing
