#!/usr/bin/env python3
"""Stubebox (App): Sport-Fenster - zweites Vorschau-Video entfernen.
Im Stubebox-Root ausfuehren: python3 apply_app_sport_single_preview.py
Bricht mit Exit 1, wenn ein Muster nicht gefunden wird.

Problem: Wer im Sport-Fenster (Spielseite, "Uebertragungen") einen TV-Sender
vorschaut/abspielt, sieht das Bild doppelt: im Shell-Strip oben (Fenster 1) und
im seiten-eigenen GuideVideo rechts (Fenster 2) - zwei Mounts, zwei Decoder.
Fix: Die Spielseite mountet kein eigenes Video mehr. Der fokussierte Sender
laeuft weiter im Shell-Strip (Fenster 1); Liste, Filter und Buttons bleiben.
"""
import sys
from pathlib import Path

ROOT = Path.cwd()
EDITS = []

def edit(rel, old, new):
    EDITS.append((rel, old, new))

SM = "app/src/main/java/de/stubebox/tv/features/sports/SportsMatchScreen.kt"

# 1) GuideVideo-Import raus (keine Verwendung mehr)
edit(SM,
"""import de.stubebox.tv.features.epg.GuideVideo
""",
"")

# 2) ProviderTags-Import raus (nur noch im entfernten Block verwendet)
edit(SM,
"""import de.stubebox.tv.core.live.ProviderTags
""",
"")

# 3) Doku: Vorschau laeuft im Shell-Strip
edit(SM,
""" * when asked); then the preview (Live TV's own engine), the filter chips, every channel showing it with
 * the reason, and how many the filters hide. \u25b2 \u25bc in the list preview each channel, OK plays it full
 * screen, Hold OK remembers it for the competition, \u25c0 opens the filter panel.
""",
""" * when asked); then the filter chips, every channel showing it with the reason, and how many the
 * filters hide. The focused channel plays in the shell's top strip, so this page mounts no second
 * video. \u25b2 \u25bc in the list preview each channel, OK plays it full screen, Hold OK remembers it for
 * the competition, \u25c0 opens the filter panel.
""")

# 4) Fokus-Kommentar anpassen
edit(SM,
"""    // The focused channel plays in the box above after the focus settles, exactly as in Live TV.
""",
"""    // The focused channel plays in the shell's top strip after the focus settles, exactly as in Live TV.
""")

# 5) Fenster 2 (seiten-eigenes Video) entfernen - Bild nur noch in Fenster 1
edit(SM,
"""                val video = focused ?: shown.firstOrNull()
                GuideVideo(
                    channel = video?.channel,
                    channelLine = video?.channel?.let { listOfNotNull(it.number?.toString(), ProviderTags.parse(it.name).name).joinToString(sep) },
                    nowTitle = video?.guideTitle,
                    previewEngine = liveVm.previewEngine,
                    showVideo = previewOn && focused != null,
                    modifier = Modifier.fillMaxWidth(),
                )
""",
"")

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
