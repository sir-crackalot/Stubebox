#!/usr/bin/env python3
"""Kodi-Light Phase 1b.3: pip modules + cross-addon import contamination.

User report after 1b.2: addons do not start, missing modules (e.g. six),
and at the ARD addon "resources.lib.ardaktuell" not found, as if the
addon's subfolders were not read.

Fixes:
1) Bundle the pure-Python libraries Kodi addons commonly import via
   Chaquopy pip: six, python-dateutil, simplejson, pytz, iso8601, future
   (in addition to requests + beautifulsoup4).
2) _purge_addon_modules() previously only removed modules located under
   the CURRENT addon folder. Python stays alive across runs, so a stale
   top-level "resources" package (regular or namespace) from a previously
   run addon shadowed the next addon's resources/lib imports. The purge
   now removes modules of ALL installed addons, including namespace
   packages (detected via __path__ WITHOUT evaluating the _NamespacePath
   object, which would recalculate from sys.modules and raise KeyError
   after the parent package was removed; entries without __dict__ are
   skipped), and importlib.invalidate_caches() drops stale finder
   caches before the addon code runs.

Run in the App repo (~/stubebox-upload/Stubebox) on branch feature/kodi:
  python3 apply_kodi_phase1b3.py [--check]
Idempotent; aborts without changes if an anchor does not match exactly once.
"""
import base64, json, sys
from pathlib import Path

OPS = json.loads(r'''
[{"op":"replace","file":"app/build.gradle.kts","old":"        pip {\n            install(\"requests\")\n            install(\"beautifulsoup4\")\n        }","new":"        pip {\n            install(\"requests\")\n            install(\"beautifulsoup4\")\n            install(\"six\")\n            install(\"python-dateutil\")\n            install(\"simplejson\")\n            install(\"pytz\")\n            install(\"iso8601\")\n            install(\"future\")\n        }"},{"op":"replace","file":"app/src/main/python/kodi_runner.py","old":"import io\nimport json","new":"import importlib\nimport io\nimport json"},{"op":"replace","file":"app/src/main/python/kodi_runner.py","old":"def _purge_addon_modules(addon_path):\n    prefix = os.path.abspath(addon_path) + os.sep\n    for name in list(sys.modules.keys()):\n        mod = sys.modules.get(name)\n        mod_file = getattr(mod, \"__file__\", None)\n        if mod_file and os.path.abspath(mod_file).startswith(prefix):\n            del sys.modules[name]","new":"def _purge_addon_modules(addon_path):\n    # Remove modules of ALL installed addons (not just the current one):\n    # addon code stays in sys.modules across runs inside this process, and\n    # a stale top-level \"resources\" package from a previous addon\n    # would otherwise shadow this addon's own resources/lib imports.\n    # Namespace packages have __file__ = None, so also inspect __path__.\n    # NOTE: read __path__ via __dict__ and compare the underlying _path\n    # list without evaluating the _NamespacePath itself - evaluating it\n    # recalculates from sys.modules and raises KeyError once the parent\n    # package was already removed. Some sys.modules entries have no\n    # __dict__ at all, so guard the access.\n    addons_dir = _state.CONFIG.get(\"addons_dir\", \"\")\n    root = os.path.abspath(addons_dir) if addons_dir else os.path.abspath(addon_path)\n    prefix = root + os.sep\n    for name in list(sys.modules.keys()):\n        mod = sys.modules.get(name)\n        if mod is None:\n            continue\n        try:\n            mod_dict = mod.__dict__\n        except Exception:\n            continue\n        mod_file = mod_dict.get(\"__file__\")\n        if mod_file and os.path.abspath(mod_file).startswith(prefix):\n            del sys.modules[name]\n            continue\n        mod_path = mod_dict.get(\"__path__\")\n        if mod_path is not None:\n            try:\n                paths = getattr(mod_path, \"_path\", mod_path)\n                if any(os.path.abspath(str(p)).startswith(prefix) for p in paths):\n                    del sys.modules[name]\n            except Exception:\n                pass"},{"op":"replace","file":"app/src/main/python/kodi_runner.py","old":"        try:\n            runpy.run_path(entry, run_name=\"__main__\")","new":"        try:\n            importlib.invalidate_caches()\n            runpy.run_path(entry, run_name=\"__main__\")"}]
''')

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
        if n != 1:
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
