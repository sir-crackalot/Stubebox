#!/usr/bin/env python3
"""Stubebox (App): Master-String nachziehen (Fix zu apply_app_master_profile.py).

Im Stubebox-Root ausfuehren: python3 apply_app_master_profile_fix.py
Nur eine Zeile in app/src/main/res/values/strings.xml.
"""
import sys
from pathlib import Path

ROOT = Path.cwd()
p = ROOT / "app/src/main/res/values/strings.xml"
if not p.is_file():
    print("FEHLT Datei: app/src/main/res/values/strings.xml")
    sys.exit(1)

t = p.read_text()
if 'name="master_profile_name"' in t:
    print("OK (bereits drin): app/src/main/res/values/strings.xml")
    sys.exit(0)

old = """    <string name="content_preview_no_info">No information available</string>
</resources>
"""
new = """    <string name="content_preview_no_info">No information available</string>
    <string name="master_profile_name">Master</string>
</resources>
"""
if old not in t:
    print("MUSTER NICHT GEFUNDEN: app/src/main/res/values/strings.xml")
    sys.exit(1)
p.write_text(t.replace(old, new, 1))
print("OK: app/src/main/res/values/strings.xml")
print("\nAlle Edits drin.")
