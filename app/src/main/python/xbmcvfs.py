"""Minimal xbmcvfs module for Kodi-Light (Phase 1b)."""
import os
import shutil

import _kodi_state as _state


def _noop(*args, **kwargs):
    return None


def translatePath(path):
    return _state.translate_special(path)


def validatePath(path):
    if not isinstance(path, str):
        return ""
    parts = []
    for part in path.replace("\\", "/").split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            if parts:
                parts.pop()
            continue
        parts.append(part)
    prefix = "/" if path.startswith("/") else ""
    joined = "/".join(parts)
    return prefix + joined if joined else prefix


def exists(path):
    return os.path.exists(_state.translate_special(path))


def mkdir(path):
    try:
        target = _state.translate_special(path)
        if not target:
            return True
        os.makedirs(target, exist_ok=True)
        return True
    except Exception:
        return False


def mkdirs(path):
    target = _state.translate_special(path)
    if not target:
        return True
    os.makedirs(target, exist_ok=True)
    return True


def rmdir(path, recursive=False):
    target = _state.translate_special(path)
    if recursive:
        shutil.rmtree(target, ignore_errors=True)
    else:
        os.rmdir(target)


def delete(path):
    try:
        os.remove(_state.translate_special(path))
        return True
    except Exception:
        return False


def rename(source, dest):
    shutil.move(_state.translate_special(source), _state.translate_special(dest))
    return True


def copy(source, dest):
    shutil.copy(_state.translate_special(source), _state.translate_special(dest))
    return True


def listdir(path):
    target = _state.translate_special(path)
    dirs = []
    files = []
    try:
        for name in os.listdir(target):
            if os.path.isdir(os.path.join(target, name)):
                dirs.append(name)
            else:
                files.append(name)
    except Exception:
        pass
    return (dirs, files)


def stat(path):
    target = _state.translate_special(path)
    info = os.stat(target)
    return {"size": info.st_size, "mtime": info.st_mtime, "attrib": 32 if os.path.isfile(target) else 16}


class File:
    def __init__(self, pathname, mode="r", cache=0, *args, **kwargs):
        target = pathname if isinstance(pathname, str) else os.fspath(pathname)
        target = _state.translate_special(target)
        if any(c in mode for c in "wax+") and isinstance(target, str) and target:
            parent = os.path.dirname(target)
            if parent:
                try:
                    os.makedirs(parent, exist_ok=True)
                except Exception:
                    pass
        self._mode = mode
        try:
            self._handle = open(target, mode)
        except FileNotFoundError:
            if isinstance(mode, str) and mode.startswith("r") and "+" not in mode:
                self._handle = open(os.devnull, mode)
            else:
                raise

    def read(self, size=-1):
        return self._handle.read(size)

    def readBytes(self, numBytes=0):
        try:
            count = int(numBytes)
        except Exception:
            count = 0
        data = self.read(count if count > 0 else -1)
        if isinstance(data, str):
            return data.encode("utf-8")
        if isinstance(data, (bytes, bytearray)):
            return bytes(data)
        return bytes(str(data), "utf-8")

    def readString(self, numBytes=0):
        return self.readBytes(numBytes).decode("utf-8", "replace")

    def write(self, data):
        mode = getattr(self, "_mode", "r")
        if isinstance(data, str) and "b" in mode:
            data = data.encode("utf-8")
        elif isinstance(data, (bytes, bytearray)) and "b" not in mode:
            data = bytes(data).decode("utf-8", "replace")
        return self._handle.write(data)

    def close(self):
        self._handle.close()

    def size(self):
        return os.fstat(self._handle.fileno()).st_size

    def seek(self, *args, **kwargs):
        return self._handle.seek(*args, **kwargs)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
        return False

    def __getattr__(self, name):
        if name.startswith("__") and name.endswith("__"):
            raise AttributeError(name)
        def _missing(*args, **kwargs):
            _state.note_missing("xbmcvfs." + type(self).__name__ + "." + name)
            return None
        return _missing


def __getattr__(name):
    if name.startswith("__") and name.endswith("__"):
        raise AttributeError(name)
    def _missing(*args, **kwargs):
        _state.note_missing("xbmcvfs." + name)
        return None
    return _missing

class VFS:
    """Kodi Omega style instance API delegating to the module functions."""

    def translatePath(self, path):
        return translatePath(path)

    def exists(self, path):
        return exists(path)

    def mkdir(self, path, recursive=False):
        try:
            if recursive:
                mkdirs(path)
            else:
                mkdir(path)
            return True
        except Exception:
            return False

    def mkdirs(self, path):
        return self.mkdir(path, recursive=True)

    def rmdir(self, path, recursive=False):
        try:
            rmdir(path, recursive)
            return True
        except Exception:
            return False

    def delete(self, path):
        return delete(path)

    def rename(self, source, dest):
        return rename(source, dest)

    def copy(self, source, dest):
        return copy(source, dest)

    def listdir(self, path):
        return listdir(path)

    def stat(self, path):
        return stat(path)
