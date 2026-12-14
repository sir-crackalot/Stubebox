#!/usr/bin/env python3
"""Stubebox (App): Banner + Splashscreen neu (User-Artwork).

Im Stubebox-Root ausfuehren: python3 apply_app_splash_banner.py
Bricht mit Exit 1, wenn eine Datei fehlt.

Voraussetzung (per curl laden):
  splash-icon.png       -> Splash-Icon 864x864 (weisser Drache, transparent)
  banner_sb.png         -> TV-Banner 640x360 (Drache + "stube.box", schwarz)
  splash-schriftzug.png -> Splash-Branding 800x200 (Micha-Schriftzug, transparent)

Macht (alles App-Res-Overrides gleicher Namen, Core bleibt unangetastet):
- 9x drawable-nodpi/stubebox_banner_<v>.png <- banner_sb.png
  (TV-Launcher-Kachel; ersetzt auch den schwarzen Drachen-Banner aus dem
  Single-Logo-Patch.)
- 9x drawable-xxxhdpi/stubebox_splash_static_<v>.png <- splash-icon.png
  (Splash-Icon; xxxhdpi-Bucket wie das Original, System skaliert auf
  xhdpi-TV auf 432 px.)
- 9x drawable-xxxhdpi/stubebox_splash_name_<v>.png <- splash-schriftzug.png
  (Splash-Branding unten, max. 200x80 dp; 800x200 passt ohne Skalierung.)
Keine XML-Aenderungen: Manifest + Themes referenzieren dieselben Namen.
"""

import sys
from pathlib import Path

ROOT = Path.cwd()
EDITS = []
COPIES = []  # (src, dst)

def edit(rel, old, new):
    EDITS.append((rel, old, new))

def copy(src, dst):
    COPIES.append((src, dst))

ICON = "splash-icon.png"
BANNER = "banner_sb.png"
SCHRIFTZUG = "splash-schriftzug.png"
REQUIRED = [ICON, BANNER, SCHRIFTZUG]

VARIANTS = ["tomato", "sunflower", "pixel", "petrol", "olive", "olive_cream",
            "eggshell", "cobalt", "board"]

RES = "app/src/main/res"
for v in VARIANTS:
    copy(BANNER, f"{RES}/drawable-nodpi/stubebox_banner_{v}.png")
    copy(ICON, f"{RES}/drawable-xxxhdpi/stubebox_splash_static_{v}.png")
    copy(SCHRIFTZUG, f"{RES}/drawable-xxxhdpi/stubebox_splash_name_{v}.png")

def main():
    fails = []
    for rel in REQUIRED:
        if not (ROOT / rel).is_file():
            print(f"FEHLT Datei (zuerst per curl laden): {rel}")
            fails.append(rel)
    for rel, old, new in EDITS:
        p = ROOT / rel
        if not p.is_file():
            print(f"FEHLT Datei: {rel}")
            fails.append(rel)
            continue
        t = p.read_text()
        if old == "":
            continue
        if old not in t:
            if new in t:
                print(f"OK (bereits drin): {rel}")
            else:
                print(f"MUSTER NICHT GEFUNDEN: {rel}")
                fails.append(rel)
            continue
        p.write_text(t.replace(old, new, 1))
        print(f"OK: {rel}")
    for src, dst in COPIES:
        s = ROOT / src
        d = ROOT / dst
        if not s.is_file():
            print(f"FEHLT Datei: {src}")
            fails.append(src)
            continue
        d.parent.mkdir(parents=True, exist_ok=True)
        d.write_bytes(s.read_bytes())
    if not fails:
        print(f"OK: {len(COPIES)} Dateien kopiert (Banner + Splash).")
    if fails:
        print(f"\n{len(fails)} Stelle(n) fehlgeschlagen - nichts committen.")
        return 1
    print("\nAlle Edits drin.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
