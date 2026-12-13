#!/usr/bin/env python3
"""Stubebox (App): Guide-Preview nimmt Sendungstitel aus LiveTV-Quelle als Fallback.
Im Stubebox-Root ausfuehren: python3 apply_app_guide_nowtitle.py
Bricht mit Exit 1, wenn ein Muster nicht gefunden wird.

Problem: GuideVideo bekam nowTitle nur aus dem Guide-Cache (vm.cachedProgrammes).
Ohne EPG-Match stand dort "Keine Informationen vorhanden", obwohl LiveTV fuer
denselben Sender einen Titel zeigt (LiveViewModel.nowPlaying aus Provider/Short-EPG).
Fix: Fallback auf liveVm.nowPlaying[channelId] - dieselbe Quelle wie die
LiveTV-Senderliste. Ohne Daten bleibt der Fallback-Text (korrekt).
"""
import sys
from pathlib import Path

ROOT = Path.cwd()
EDITS = []

def edit(rel, old, new):
    EDITS.append((rel, old, new))

ES = "app/src/main/java/de/stubebox/tv/features/epg/EpgScreen.kt"

# 1) LiveTV-Titelkarte einsammeln (dieselbe Quelle wie die LiveTV-Senderliste)
edit(ES,
"""    val previewChannel by liveVm.previewChannel.collectAsStateWithLifecycle()
    val previewArmed by liveVm.previewArmed.collectAsStateWithLifecycle()
""",
"""    val previewChannel by liveVm.previewChannel.collectAsStateWithLifecycle()
    val previewArmed by liveVm.previewArmed.collectAsStateWithLifecycle()
    // Sendungstitel wie in LiveTV (Provider-/Short-EPG), wenn der Guide-Cache leer ist.
    val liveNowPlaying by liveVm.nowPlaying.collectAsStateWithLifecycle()
""")

# 2) nowTitle: Guide-Cache zuerst, dann LiveTV-Quelle
edit(ES,
"""            nowTitle = videoChannel?.let { ch -> programmeAt(vm.cachedProgrammes(ch), liveNow)?.takeIf { liveNow < it.stopMs }?.title },
""",
"""            nowTitle = videoChannel?.let { ch ->
                programmeAt(vm.cachedProgrammes(ch), liveNow)?.takeIf { liveNow < it.stopMs }?.title
                    ?: liveNowPlaying[ch.id]
            },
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
