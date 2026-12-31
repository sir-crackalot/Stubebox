"""Minimal xbmcplugin module for Kodi-Light (Phase 1b)."""
import _kodi_state as _state

SORT_METHOD_NONE = 0
SORT_METHOD_UNSORTED = 0
SORT_METHOD_LABEL = 1
SORT_METHOD_LABEL_IGNORE_THE = 2
SORT_METHOD_DATE = 3
SORT_METHOD_SIZE = 4
SORT_METHOD_FILE = 5
SORT_METHOD_TITLE = 9
SORT_METHOD_TITLE_IGNORE_THE = 10
SORT_METHOD_ARTIST = 11
SORT_METHOD_GENRE = 13
SORT_METHOD_DURATION = 14
SORT_METHOD_YEAR = 16
SORT_METHOD_RATING = 17
SORT_METHOD_COUNT = 18
SORT_METHOD_ARTIST_IGNORE_THE = 12
SORT_METHOD_ALBUM = 13
SORT_METHOD_ALBUM_IGNORE_THE = 14
SORT_METHOD_TITLE_IGNORE_THE = 10
SORT_METHOD_TRACKNUM = 7
SORT_METHOD_VIDEO_YEAR = 16
SORT_METHOD_VIDEO_RATING = 17
SORT_METHOD_EPISODE = 20
SORT_METHOD_VIDEO_TITLE = 21
SORT_METHOD_VIDEO_SORT_TITLE = 22
SORT_METHOD_VIDEO_SORT_TITLE_IGNORE_THE = 23
SORT_METHOD_DATEADDED = 31
SORT_METHOD_LABEL_IGNORE_FOLDERS = 33
SORT_METHOD_LASTPLAYED = 34
SORT_METHOD_PLAYCOUNT = 35
SORT_METHOD_CHANNEL = 38


def _noop(*args, **kwargs):
    return None


def _empty_item():
    return {"label": "", "label2": "", "path": "", "art": {}, "info": {}, "properties": {}, "streamInfo": {}, "mimeType": ""}


def _item_data(listitem):
    if listitem is not None and hasattr(listitem, "_data"):
        return listitem._data
    if listitem is None:
        return _empty_item()
    data = _empty_item()
    data["label"] = str(listitem)
    data["path"] = str(listitem)
    return data


def addDirectoryItem(handle, url, listitem=None, isFolder=False, totalItems=0, **kwargs):
    _state.STATE.setdefault("items", []).append({
        "url": str(url),
        "isFolder": bool(isFolder),
        "item": _item_data(listitem),
    })
    return True


def addDirectoryItems(handle, items, totalItems=0):
    try:
        for entry in items:
            url = entry[0]
            listitem = entry[1] if len(entry) > 1 else None
            is_folder = bool(entry[2]) if len(entry) > 2 else False
            addDirectoryItem(handle, url, listitem, isFolder=is_folder)
    except Exception as exc:
        _state.log_line("addDirectoryItems failed: " + str(exc))
    return True


def endOfDirectory(handle, succeeded=True, updateListing=False, cacheToDisc=True, **kwargs):
    _state.STATE["ended"] = True
    _state.STATE["succeeded"] = bool(succeeded)
    return True


def setContent(handle, content):
    _state.STATE["content"] = str(content)


def setPluginCategory(handle, category):
    _state.STATE["pluginCategory"] = str(category)
    return True


def addSortMethod(handle, sortMethod, labelMask="", *args, **kwargs):
    pass


def setResolvedUrl(handle, succeeded, listitem=None):
    _state.STATE["resolved"] = {
        "succeeded": bool(succeeded),
        "item": _item_data(listitem),
    }
    _state.STATE["abort"] = True
    return True


def setProperty(handle, key, value):
    """Kodi's xbmcplugin.setProperty() writes a shared plugin window property."""
    prop_key = "10000:" + str(key)
    text = str(value)
    _state.STATE.setdefault("window_properties", {})[prop_key] = text
    _state.CONFIG.setdefault("window_properties", {})[prop_key] = text


def __getattr__(name):
    if name.startswith("__") and name.endswith("__"):
        raise AttributeError(name)
    def _missing(*args, **kwargs):
        _state.note_missing("xbmcplugin." + name)
        return None
    return _missing
