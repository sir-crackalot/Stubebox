#!/usr/bin/env python3
"""Stubebox (App): Preview-Strips - Buttons raus, Scrim + Fallback-Text.
Im Stubebox-Root ausfuehren: python3 apply_app_preview_buttons_scrim.py
Bricht mit Exit 1, wenn ein Muster nicht gefunden wird.

Was es tut (nur App, kein Core noetig):
- LivePreviewStrip (Filme/Serien-Fenster + angedockte Vorschau anderswo):
  Vollbild- und Stopp-Button ersatzlos entfernt. Fokus-Einstieg liegt jetzt auf dem
  Video (OK = Vollbild, wie bei VodPreviewStrip); Stopp nur noch ueber die Rail
  ("Aktuelle Wiedergabe"). onClose-Param bleibt (ungenutzt) fuer API-Kompatibilitaet,
  wie bei VodPreviewStrip.
- Scrim (Halbschatten) hinter die Info-Spalte aller drei Strips (Live/Vod/Shared),
  damit Sendungsinfos ueber Backdrops lesbar bleiben.
- Keine Sendungsinfo -> "Keine Informationen vorhanden" (neuer App-String
  content_preview_no_info, default EN + values-de).
"""
import sys
from pathlib import Path

ROOT = Path.cwd()
EDITS = []
ADDS = []

def edit(rel, old, new):
    EDITS.append((rel, old, new))

def add(rel, content):
    ADDS.append((rel, content))

LS = "app/src/main/java/de/stubebox/tv/features/live/LiveStage.kt"
SH = "app/src/main/java/de/stubebox/tv/features/shell/StubeboxShell.kt"
RS = "app/src/main/res/values/strings.xml"
RD = "app/src/main/res/values-de/strings.xml"

# 1) App-String EN (Default)
edit(RS,
"""<resources>
    <string name="content_vod_position_count">%1$s / %2$s</string>
</resources>
""",
"""<resources>
    <string name="content_vod_position_count">%1$s / %2$s</string>
    <string name="content_preview_no_info">No information available</string>
</resources>
""")

# 2) App-String DE (neue Datei)
add(RD,
"""<?xml version="1.0" encoding="utf-8"?>
<resources>
    <string name="content_preview_no_info">Keine Informationen vorhanden</string>
</resources>
""")

# 3) LivePreviewStrip: Doku anpassen
edit(LS,
""" * Preview window for Live TV: same docked pattern as [VodPreviewStrip] (video left,
 * channel + now/next + expand/close right). Shown when Back leaves a live fullscreen
 * into PREVIEW mode, so the rail keeps its "Aktuelle Wiedergabe" entry. Ton ist hier
 * immer an (Shell asserted unmuted beim Andocken); Stopp nur aktiv ueber X.""",
""" * Preview window for Live TV: same docked pattern as [VodPreviewStrip] (video left,
 * channel + now/next right, no buttons). Shown when Back leaves a live fullscreen
 * into PREVIEW mode, so the rail keeps its "Aktuelle Wiedergabe" entry. Ton ist hier
 * immer an (Shell asserted unmuted beim Andocken); Vollbild per OK auf dem Video,
 * Stopp nur ueber die Rail ("Aktuelle Wiedergabe").""")

# 4) LivePreviewStrip: Fokus-Einstieg aufs Video (statt Expand-Button), OK = Vollbild
edit(LS,
"""        Box(
            Modifier.width(480.mpx).aspectRatio(16f / 9f).clip(RoundedCornerShape(28.mpx)).background(Color.Black),
            contentAlignment = Alignment.Center,
        ) {
            if (channel != null && !playing && !loading) {""",
"""        Box(
            Modifier.width(480.mpx).aspectRatio(16f / 9f).clip(RoundedCornerShape(28.mpx)).background(Color.Black)
                .then(if (entryFocusRequester != null) Modifier.focusRequester(entryFocusRequester) else Modifier)
                .focusable()
                .onPreviewKeyEvent { e ->
                    if (e.type == KeyEventType.KeyDown && (e.key == Key.Enter || e.key == Key.DirectionCenter || e.key == Key.NumPadEnter)) {
                        onExpand(); true
                    } else false
                },
            contentAlignment = Alignment.Center,
        ) {
            if (channel != null && !playing && !loading) {""")

# 5) LivePreviewStrip: Scrim hinter Info-Spalte + Fallback-Text
edit(LS,
"""        Column(Modifier.weight(1f).padding(start = 28.mpx)) {
            if (channel != null) {
                Text(
                    ProviderTags.parse(channel.name).name,
                    style = stageText(20, 700), color = StageColors.Muted,
                    maxLines = 1, overflow = TextOverflow.Ellipsis,
                )
            }
            val now = nowNext?.now
            if (now != null) {
                Text(now.title, style = stageText(32, 800, (-0.5).mpxSp), color = StageColors.Text, maxLines = 2, overflow = TextOverflow.Ellipsis)
                Text(
                    detailsLine(now, nowNext?.nowDetails),
                    style = stageText(17, 400), color = StageColors.Muted, maxLines = 1, overflow = TextOverflow.Ellipsis,
                    modifier = Modifier.padding(top = 6.mpx, bottom = 10.mpx),
                )
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(14.mpx)) {
                    StageProgress(progressOf(now), Modifier.weight(1f))
                    Text(timeLeftText(minutesLeft(now)), style = stageText(16, 400).copy(fontFeatureSettings = Tabular), color = StageColors.Muted, maxLines = 1, overflow = TextOverflow.Ellipsis)
                }
            } else if (channel != null) {
                Text(
                    channel.number?.toString().orEmpty(),
                    style = stageText(20, 600).copy(textAlign = TextAlign.End, fontFeatureSettings = Tabular),
                    color = StageColors.Dim,
                    maxLines = 1, overflow = TextOverflow.Ellipsis,
                )
            }""",
"""        // Scrim hinter den Infos: Lesbarkeit ueber Videoraendern/Backdrops.
        Column(
            Modifier.weight(1f).padding(start = 28.mpx)
                .background(Color.Black.copy(alpha = 0.55f), RoundedCornerShape(16.mpx))
                .padding(horizontal = 18.mpx, vertical = 14.mpx),
        ) {
            if (channel != null) {
                Text(
                    ProviderTags.parse(channel.name).name,
                    style = stageText(20, 700), color = StageColors.Muted,
                    maxLines = 1, overflow = TextOverflow.Ellipsis,
                )
            }
            val now = nowNext?.now
            if (now != null) {
                Text(now.title, style = stageText(32, 800, (-0.5).mpxSp), color = StageColors.Text, maxLines = 2, overflow = TextOverflow.Ellipsis)
                Text(
                    detailsLine(now, nowNext?.nowDetails),
                    style = stageText(17, 400), color = StageColors.Muted, maxLines = 1, overflow = TextOverflow.Ellipsis,
                    modifier = Modifier.padding(top = 6.mpx, bottom = 10.mpx),
                )
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(14.mpx)) {
                    StageProgress(progressOf(now), Modifier.weight(1f))
                    Text(timeLeftText(minutesLeft(now)), style = stageText(16, 400).copy(fontFeatureSettings = Tabular), color = StageColors.Muted, maxLines = 1, overflow = TextOverflow.Ellipsis)
                }
            } else {
                Text(
                    stringResource(R.string.content_preview_no_info),
                    style = stageText(20, 600), color = StageColors.Muted,
                    maxLines = 2, overflow = TextOverflow.Ellipsis,
                )
            }""")

# 6) LivePreviewStrip: Button-Zeile (Vollbild/Stopp) entfernen
edit(LS,
"""            Row(
                horizontalArrangement = Arrangement.spacedBy(12.mpx),
                modifier = Modifier.padding(top = 14.mpx),
            ) {
                androidx.tv.material3.Button(
                    onClick = onExpand,
                    modifier = if (entryFocusRequester != null) Modifier.focusRequester(entryFocusRequester) else Modifier,
                ) {
                    StubeboxIcon(StubeboxIcon.EXPAND, tint = StageColors.Text, modifier = Modifier.size(28.mpx))
                }
                androidx.tv.material3.Button(onClick = onClose) {
                    StubeboxIcon(StubeboxIcon.CLOSE, tint = StageColors.Text, modifier = Modifier.size(28.mpx))
                }
            }
        }
    }
}""",
"""        }
    }
}""")

# 7) VodPreviewStrip (Staffel/Episoden-Fenster): Scrim hinter Info-Spalte
edit(LS,
"""        Column(Modifier.weight(1f).padding(start = 28.mpx, top = 30.mpx)) {""",
"""        // Scrim hinter den Infos: Lesbarkeit ueber Backdrops.
        Column(
            Modifier.weight(1f).padding(start = 28.mpx, top = 30.mpx)
                .background(Color.Black.copy(alpha = 0.55f), RoundedCornerShape(16.mpx))
                .padding(horizontal = 18.mpx, vertical = 14.mpx),
        ) {""")

# 8) VodPreviewStrip: Fallback-Text bei leerem Titel
edit(LS,
"""            Text(
                titleText,
                style = stageText(32, 800, (-0.5).mpxSp),
                color = StageColors.Text,
                maxLines = 2,
                overflow = TextOverflow.Ellipsis,
            )""",
"""            Text(
                titleText.takeIf { it.isNotBlank() } ?: stringResource(R.string.content_preview_no_info),
                style = stageText(32, 800, (-0.5).mpxSp),
                color = StageColors.Text,
                maxLines = 2,
                overflow = TextOverflow.Ellipsis,
            )""")

# 9) SharedPreviewStrip: Scrim hinter Info-Spalte (eindeutiger Anker ueber liveOnExo-lose Chips-Zeile)
edit(LS,
"""            if (playing && streamChips.isNotEmpty()) {
                Row(Modifier.align(Alignment.TopEnd).padding(end = 18.mpx, top = 18.mpx), horizontalArrangement = Arrangement.spacedBy(6.mpx)) {
                    streamChips.filterNot { it.contains(':') || it.endsWith("Mbps") }.forEach { StageSpecChip(it) }
                }
            }
            if (singleSessionBlocked && !playing) {
                Text(
                    stringResource(R.string.content_preview_single_stream),
                    style = stageText(15, 700), color = Color.White,
                    modifier = Modifier.align(Alignment.Center).background(Color.Black.copy(alpha = 0.7f), RoundedCornerShape(8.mpx)).padding(horizontal = 12.mpx, vertical = 6.mpx),
                )
            }
        }
        Column(Modifier.weight(1f).padding(start = 28.mpx)) {""",
"""            if (playing && streamChips.isNotEmpty()) {
                Row(Modifier.align(Alignment.TopEnd).padding(end = 18.mpx, top = 18.mpx), horizontalArrangement = Arrangement.spacedBy(6.mpx)) {
                    streamChips.filterNot { it.contains(':') || it.endsWith("Mbps") }.forEach { StageSpecChip(it) }
                }
            }
            if (singleSessionBlocked && !playing) {
                Text(
                    stringResource(R.string.content_preview_single_stream),
                    style = stageText(15, 700), color = Color.White,
                    modifier = Modifier.align(Alignment.Center).background(Color.Black.copy(alpha = 0.7f), RoundedCornerShape(8.mpx)).padding(horizontal = 12.mpx, vertical = 6.mpx),
                )
            }
        }
        // Scrim hinter den Infos: Lesbarkeit ueber Videoraendern/Backdrops.
        Column(
            Modifier.weight(1f).padding(start = 28.mpx)
                .background(Color.Black.copy(alpha = 0.55f), RoundedCornerShape(16.mpx))
                .padding(horizontal = 18.mpx, vertical = 14.mpx),
        ) {""")

# 10) SharedPreviewStrip: Fallback-Text (eindeutiger Anker ueber Next-Schedule-Block)
edit(LS,
"""                val next = nowNext?.next
                val later = nowNext?.upcoming?.firstOrNull()
                if (next != null) {
                    Row(
                        Modifier.padding(top = 12.mpx).offset(x = (-12).mpx),
                        horizontalArrangement = Arrangement.spacedBy(6.mpx),
                    ) {
                        LiveScheduleItem(next, accentTime = true)
                        if (later != null) LiveScheduleItem(later, accentTime = false)
                    }
                }
            } else if (channel != null) {
                Text(
                    channel.number?.toString().orEmpty(),
                    style = stageText(20, 600).copy(textAlign = TextAlign.End, fontFeatureSettings = Tabular),
                    color = StageColors.Dim,
                    maxLines = 1, overflow = TextOverflow.Ellipsis,
                )
            }""",
"""                val next = nowNext?.next
                val later = nowNext?.upcoming?.firstOrNull()
                if (next != null) {
                    Row(
                        Modifier.padding(top = 12.mpx).offset(x = (-12).mpx),
                        horizontalArrangement = Arrangement.spacedBy(6.mpx),
                    ) {
                        LiveScheduleItem(next, accentTime = true)
                        if (later != null) LiveScheduleItem(later, accentTime = false)
                    }
                }
            } else {
                Text(
                    stringResource(R.string.content_preview_no_info),
                    style = stageText(20, 600), color = StageColors.Muted,
                    maxLines = 2, overflow = TextOverflow.Ellipsis,
                )
            }""")

# 11) Shell-Kommentar anpassen (X-Button gibt es nicht mehr)
edit(SH,
"""                // Live TV docked like VOD: Back from fullscreen keeps the channel playing with sound
                // in this strip; the rail keeps "Aktuelle Wiedergabe" to expand or stop it. Stopp erfolgt
                // nur aktiv ueber das X im Strip (closeLivePreview). Mutually exclusive mit VOD (ein Live-
                // Start stoppt ein previewendes VOD-Item vorher via stopVodPreview).""",
"""                // Live TV docked like VOD: Back from fullscreen keeps the channel playing with sound
                // in this strip; the rail keeps "Aktuelle Wiedergabe" to expand or stop it (der Strip
                // selbst hat keine Buttons mehr). Mutually exclusive mit VOD (ein Live-Start stoppt
                // ein previewendes VOD-Item vorher via stopVodPreview).""")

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
    for rel, content in ADDS:
        p = ROOT / rel
        if p.is_file():
            if p.read_text() == content:
                print(f"OK (bereits drin): {rel}")
            else:
                print(f"DATEI EXISTIERT ABWEICHEND: {rel}")
                fails.append(rel)
            continue
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content)
        print(f"OK (neu): {rel}")
    if fails:
        print(f"\n{len(fails)} Stelle(n) fehlgeschlagen - nichts committen.")
        return 1
    print("\nAlle Edits drin.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
