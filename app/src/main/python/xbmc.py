"""Minimal xbmc module for Kodi-Light (Phase 1b)."""
import hashlib
import time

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


def log(message="", level=LOGINFO):
    _state.log_line(message)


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
    }
    return values.get(str(label), "")


def getCondVisibility(condition):
    return False


def executebuiltin(command):
    _state.log_line("executebuiltin: " + str(command))
    text = str(command)
    if text.startswith("Notification(") and text.endswith(")"):
        parts = [p.strip() for p in text[len("Notification("):-1].split(",")]
        heading = parts[0] if parts else ""
        message = parts[1] if len(parts) > 1 else ""
        note = (heading + ": " + message) if message else heading
        if note:
            _state.STATE.setdefault("notifications", []).append(note)


def getGlobalSetting(key):
    return ""


def getRegion(region):
    values = {"date": "%d.%m.%Y", "time": "%H:%M", "meridiem": "AM/PM"}
    return values.get(str(region), "")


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

    def onAbortRequested(self):
        pass

    def onSettingsChanged(self):
        pass

    def onNotification(self, *args, **kwargs):
        pass

    def __getattr__(self, name):
        def _noop(*args, **kwargs):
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
        def _noop(*args, **kwargs):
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
        return False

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
        def _noop(*args, **kwargs):
            return None
        return _noop


class Keyboard:
    def __init__(self, *args, **kwargs):
        self._text = str(args[0]) if args else ""

    def doModal(self, *args, **kwargs):
        pass

    def isConfirmed(self, *args, **kwargs):
        return False

    def getText(self, *args, **kwargs):
        return ""

    def getHeader(self, *args, **kwargs):
        return ""


def __getattr__(name):
    if name == "abortRequested":
        return bool(_state.STATE.get("abort", False))
    def _noop(*args, **kwargs):
        return None
    return _noop
