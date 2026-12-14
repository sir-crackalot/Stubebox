#!/usr/bin/env python3
"""Stubebox (App): Fix zu Master-Patch - DisplaySizeStep onBack nullable.

Im Stubebox-Root ausfuehren: python3 apply_app_master_profile_fix2.py
"""
import sys
from pathlib import Path

ROOT = Path.cwd()
EDITS = []

def edit(rel, old, new):
    EDITS.append((rel, old, new))

SW = "app/src/main/java/de/stubebox/tv/features/setup/SetupWizard.kt"

edit(SW,
"""private fun DisplaySizeStep(onNext: () -> Unit, onBack: () -> Unit) {
""",
"""private fun DisplaySizeStep(onNext: () -> Unit, onBack: (() -> Unit)?) {
""")

edit(SW,
"""        back = WizardAction(stringResource(R.string.common_back), onBack),
""",
"""        back = onBack?.let { WizardAction(stringResource(R.string.common_back), it) },
""")

def main():
    fails = []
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
    if fails:
        print(f"\n{len(fails)} Stelle(n) fehlgeschlagen - nichts committen.")
        return 1
    print("\nAlle Edits drin.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
