"""Minimal xbmcvfs module for Kodi-Light (Phase 1b)."""
import os
import shutil

import _kodi_state as _state


def _noop(*args, **kwargs):
    return None


def translatePath(path):
    return _state.translate_special(path)


def exists(path):
    return os.path.exists(_state.translate_special(path))


def mkdir(path):
    os.mkdir(_state.translate_special(path))


def mkdirs(path):
    os.makedirs(_state.translate_special(path), exist_ok=True)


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
        self._handle = open(_state.translate_special(pathname), mode)

    def read(self, size=-1):
        return self._handle.read(size)

    def write(self, data):
        if isinstance(data, str):
            data = data.encode("utf-8")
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
        return _noop


def __getattr__(name):
    return _noop
