#!/usr/bin/env python3
"""Close the fullscreen player when a film (or last episode) finishes.

The shell already had an end-of-film detector, but it required
isPlaying == false. mpv keeps its pause flag unset at natural
EOF, so isPlaying stayed true on the black end frame and the
detector never fired: the player stood open on a black picture.
The detector now keys on the position no longer advancing at
the end (sustained 2 s, same tolerances and guards as before:
fullscreen VOD only, no next queue item, no error/buffering,
not PiP/Multiview), which is reliable for both engines and does
not disturb episode auto-advance or catch-up continuation
(navigation "hasNext" and the position reset on the next load
both reset the detector).

Run in the App repo (~/stubebox-upload/Stubebox):
  python3 apply_movie_end_close.py [--check]
Idempotent. Verify SHA-256 before running.
"""
import base64, json, sys
from pathlib import Path

OPS = json.loads(base64.b64decode("W3sib3AiOiJyZXBsYWNlIiwiZmlsZSI6ImFwcC9zcmMvbWFpbi9qYXZhL2RlL3N0dWJlYm94L3R2L2ZlYXR1cmVzL3NoZWxsL1N0dWJlYm94U2hlbGwua3QiLCJvbGQiOiIgICAgTGF1bmNoZWRFZmZlY3QocGxheWVyTW9kZSkge1xuICAgICAgICBpZiAocGxheWVyTW9kZSAhPSBQbGF5ZXJNb2RlLkZVTExTQ1JFRU4pIHJldHVybkBMYXVuY2hlZEVmZmVjdFxuICAgICAgICB2YXIgZW5kU2luY2UgPSAwTFxuICAgICAgICB3aGlsZSAodHJ1ZSkge1xuICAgICAgICAgICAga290bGlueC5jb3JvdXRpbmVzLmRlbGF5KDFfMDAwKVxuICAgICAgICAgICAgaWYgKHBsYXllck1vZGUgIT0gUGxheWVyTW9kZS5GVUxMU0NSRUVOIHx8IG11bHRpdmlldyAhPSBudWxsIHx8IGluUGlwKSByZXR1cm5ATGF1bmNoZWRFZmZlY3RcbiAgICAgICAgICAgIHZhbCBkdXIgPSBtcHZFbmdpbmUuZHVyYXRpb24udmFsdWVcbiAgICAgICAgICAgIHZhbCBhdEVuZCA9ICFwbGF5ZXIuaXNMaXZlQ29udGVudCAmJiBtcHZFbmdpbmUuZXJyb3IudmFsdWUgPT0gbnVsbCAmJlxuICAgICAgICAgICAgICAgICFtcHZFbmdpbmUuYnVmZmVyaW5nLnZhbHVlICYmIGR1ciA+IDBMICYmXG4gICAgICAgICAgICAgICAgbXB2RW5naW5lLnBvc2l0aW9uLnZhbHVlID49IGR1ciAtIG1pbk9mKDhfMDAwTCwgZHVyIC8gNCkgJiZcbiAgICAgICAgICAgICAgICAhbXB2RW5naW5lLm5hdi52YWx1ZS5oYXNOZXh0ICYmICFtcHZFbmdpbmUuaXNQbGF5aW5nLnZhbHVlXG4gICAgICAgICAgICBpZiAoYXRFbmQpIHtcbiAgICAgICAgICAgICAgICBpZiAoZW5kU2luY2UgPT0gMEwpIGVuZFNpbmNlID0gU3lzdGVtLmN1cnJlbnRUaW1lTWlsbGlzKClcbiAgICAgICAgICAgICAgICBpZiAoU3lzdGVtLmN1cnJlbnRUaW1lTWlsbGlzKCkgLSBlbmRTaW5jZSA+PSAyXzAwMEwpIHtcbiAgICAgICAgICAgICAgICAgICAgZXhpdFBsYXllcigpXG4gICAgICAgICAgICAgICAgICAgIHJldHVybkBMYXVuY2hlZEVmZmVjdFxuICAgICAgICAgICAgICAgIH1cbiAgICAgICAgICAgIH0gZWxzZSB7XG4gICAgICAgICAgICAgICAgZW5kU2luY2UgPSAwTFxuICAgICAgICAgICAgfVxuICAgICAgICB9XG4gICAgfVxuIiwibmV3IjoiICAgIExhdW5jaGVkRWZmZWN0KHBsYXllck1vZGUpIHtcbiAgICAgICAgaWYgKHBsYXllck1vZGUgIT0gUGxheWVyTW9kZS5GVUxMU0NSRUVOKSByZXR1cm5ATGF1bmNoZWRFZmZlY3RcbiAgICAgICAgdmFyIGVuZFNpbmNlID0gMExcbiAgICAgICAgdmFyIGxhc3RQb3MgPSAtMUxcbiAgICAgICAgd2hpbGUgKHRydWUpIHtcbiAgICAgICAgICAgIGtvdGxpbnguY29yb3V0aW5lcy5kZWxheSgxXzAwMClcbiAgICAgICAgICAgIGlmIChwbGF5ZXJNb2RlICE9IFBsYXllck1vZGUuRlVMTFNDUkVFTiB8fCBtdWx0aXZpZXcgIT0gbnVsbCB8fCBpblBpcCkgcmV0dXJuQExhdW5jaGVkRWZmZWN0XG4gICAgICAgICAgICB2YWwgZHVyID0gbXB2RW5naW5lLmR1cmF0aW9uLnZhbHVlXG4gICAgICAgICAgICB2YWwgcG9zID0gbXB2RW5naW5lLnBvc2l0aW9uLnZhbHVlXG4gICAgICAgICAgICAvLyBtcHYga2VlcHMgaXRzIHBhdXNlIGZsYWcgdW5zZXQgYXQgbmF0dXJhbCBFT0YsIHNvIGlzUGxheWluZyBzdGF5cyB0cnVlIG9uIHRoZSBibGFja1xuICAgICAgICAgICAgLy8gZW5kIGZyYW1lIGFuZCBtdXN0IG5vdCBnYXRlIHRoaXM6IGEgcG9zaXRpb24gdGhhdCBubyBsb25nZXIgYWR2YW5jZXMgYXQgdGhlIGVuZFxuICAgICAgICAgICAgLy8gKHN1c3RhaW5lZCBiZWxvdykgaXMgdGhlIHJlbGlhYmxlIGZpbmlzaGVkIHNpZ25hbCBmb3IgYm90aCBlbmdpbmVzLlxuICAgICAgICAgICAgdmFsIGF0RW5kID0gIXBsYXllci5pc0xpdmVDb250ZW50ICYmIG1wdkVuZ2luZS5lcnJvci52YWx1ZSA9PSBudWxsICYmXG4gICAgICAgICAgICAgICAgIW1wdkVuZ2luZS5idWZmZXJpbmcudmFsdWUgJiYgZHVyID4gMEwgJiZcbiAgICAgICAgICAgICAgICBwb3MgPj0gZHVyIC0gbWluT2YoOF8wMDBMLCBkdXIgLyA0KSAmJlxuICAgICAgICAgICAgICAgICFtcHZFbmdpbmUubmF2LnZhbHVlLmhhc05leHQgJiYgcG9zID09IGxhc3RQb3NcbiAgICAgICAgICAgIGxhc3RQb3MgPSBwb3NcbiAgICAgICAgICAgIGlmIChhdEVuZCkge1xuICAgICAgICAgICAgICAgIGlmIChlbmRTaW5jZSA9PSAwTCkgZW5kU2luY2UgPSBTeXN0ZW0uY3VycmVudFRpbWVNaWxsaXMoKVxuICAgICAgICAgICAgICAgIGlmIChTeXN0ZW0uY3VycmVudFRpbWVNaWxsaXMoKSAtIGVuZFNpbmNlID49IDJfMDAwTCkge1xuICAgICAgICAgICAgICAgICAgICBleGl0UGxheWVyKClcbiAgICAgICAgICAgICAgICAgICAgcmV0dXJuQExhdW5jaGVkRWZmZWN0XG4gICAgICAgICAgICAgICAgfVxuICAgICAgICAgICAgfSBlbHNlIHtcbiAgICAgICAgICAgICAgICBlbmRTaW5jZSA9IDBMXG4gICAgICAgICAgICB9XG4gICAgICAgIH1cbiAgICB9XG4ifV0="))


def main():
    check = "--check" in sys.argv
    root = Path(".")
    pending = {}
    pending_bytes = {}
    for op in OPS:
        p = root / op["file"]
        if op["op"] == "writeBytes":
            data = base64.b64decode(op["contentBase64"])
            if p.is_file():
                if p.read_bytes() == data:
                    continue
                if not op.get("overwrite"):
                    print(f"EXISTS DIFFERENT {p}")
                    return 1
            pending_bytes[str(p)] = data
            continue
        s = pending.get(str(p))
        if s is None:
            if not p.is_file():
                print(f"MISSING {p}")
                return 1
            s = p.read_text(encoding="utf-8")
        if op["op"] == "append":
            if op["content"] in s:
                continue
            pending[str(p)] = s + ("" if s.endswith("\n") else "\n") + op["content"]
            continue
        if op["new"] and op["new"] in s:
            continue
        if not op["new"] and op["old"] not in s:
            continue
        n = s.count(op["old"])
        expected = op.get("expect", 1)
        if n != expected:
            print(f"ANCHOR MISMATCH ({n}x) in {p}:\n{op['old'][:120]}")
            return 1
        pending[str(p)] = s.replace(op["old"], op["new"])
    for path, s in pending.items():
        print(("CHECK OK " if check else "PATCHED ") + path)
        if not check:
            out = Path(path)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(s, encoding="utf-8")
    for path, data in pending_bytes.items():
        print(("CHECK OK " if check else "PATCHED ") + path)
        if not check:
            out = Path(path)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(data)
    if not pending and not pending_bytes:
        print("already applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
