#!/usr/bin/env python3
"""Stubebox (App): Guide-Ansicht-Option in Live-TV raus, Guide-Preview mit Live-Infos.
Im Stubebox-Root ausfuehren: python3 apply_app_guideview_preview.py
Bricht mit Exit 1, wenn ein Muster nicht gefunden wird.

Was es tut (nur App, kein Core noetig):
- LiveScreen: "Guide-Ansicht"-Tool (StageTool) + onOpenGuide-Param entfernt.
  Shell: totes onOpenGuide-Argument am LiveScreen-Aufruf entfernt.
  Gespeicherte GUIDE-Werte: EpgScreen(liveMode) behaelt seinen "Listenansicht"-
  Zurueck-Knopf, d.h. Alt-Nutzer tippen einmal zurueck und landen nie wieder dort
  (GUIDE wird danach von nichts mehr geschrieben; Suche setzt bereits LIST).
- GuideVideo (Guide-Fenster + Sports): Spec-Chips oben rechts (1080P/50 FPS/
  STEREO, wie LiveStagePane) + unten Logo-Platte mit Sendungstitel (wie LiveTV).
  Keine Info -> "Keine Informationen vorhanden" (content_preview_no_info).
"""
import sys
from pathlib import Path

ROOT = Path.cwd()
EDITS = []

def edit(rel, old, new):
    EDITS.append((rel, old, new))

LS = "app/src/main/java/de/stubebox/tv/features/live/LiveScreen.kt"
SH = "app/src/main/java/de/stubebox/tv/features/shell/StubeboxShell.kt"
GS = "app/src/main/java/de/stubebox/tv/features/epg/GuideStage.kt"

# 1) LiveScreen: onOpenGuide-Param raus
edit(LS,
"""    /** Guide view (Live TV tool row): opens the TV Guide until an in-place guide exists. */
    onOpenGuide: () -> Unit = {},
""",
"")

# 2) LiveScreen: Guide-Ansicht-Tool raus
edit(LS,
"""                    de.stubebox.tv.ui.stage.StageTool(
                        text = stringResource(R.string.content_live_guide_view),
                        icon = StubeboxIcon.GRID,
                        onClick = onOpenGuide,
                    )
""",
"")

# 3) Shell: totes onOpenGuide-Argument am LiveScreen-Aufruf raus
edit(SH,
"""                            onOpenGuide = { liveVm.setLiveView(de.stubebox.tv.core.settings.SettingsRepository.LiveView.GUIDE) },
""",
"")

# 4) GuideStage: StageSpecChip-Import dazu
edit(GS,
"""import de.stubebox.tv.ui.stage.StageMenuItem
import de.stubebox.tv.ui.stage.StageSurface
""",
"""import de.stubebox.tv.ui.stage.StageMenuItem
import de.stubebox.tv.ui.stage.StageSpecChip
import de.stubebox.tv.ui.stage.StageSurface
""")

# 5) GuideVideo: Chips-State einsammeln
edit(GS,
"""    val r = 28.mpx
    val videoShadow = de.stubebox.tv.ui.theme.stageShadow(0.55f)
""",
"""    val r = 28.mpx
    val videoShadow = de.stubebox.tv.ui.theme.stageShadow(0.55f)
    val streamChips by previewEngine.streamChips.collectAsStateWithLifecycle()
""")

# 6) GuideVideo: Chips oben rechts + unten Logo-Platte mit Sendungstitel (wie LiveTV)
edit(GS,
"""        if (channel != null && !vodActive) {
            Box(Modifier.align(Alignment.TopStart).padding(start = 20.mpx, top = 18.mpx)) { StageLiveBadge(stringResource(R.string.player_live)) }
            if (showChannelLine) {
                Text(
                    buildAnnotatedString {
                        append(channelLine.orEmpty())
                        if (!nowTitle.isNullOrBlank()) withStyle(SpanStyle(color = StageColors.Muted, fontWeight = androidx.compose.ui.text.font.FontWeight.SemiBold)) { append(" \u00b7 $nowTitle") }
                    },
                    style = stageText(19, 700), color = Color.White, maxLines = 1, overflow = TextOverflow.Ellipsis,
                    modifier = Modifier.align(Alignment.BottomStart).padding(start = 22.mpx, end = 22.mpx, bottom = 18.mpx),
                )
            } else if (!nowTitle.isNullOrBlank()) {
                Text(
                    nowTitle,
                    style = stageText(19, 700), color = Color.White, maxLines = 1, overflow = TextOverflow.Ellipsis,
                    modifier = Modifier.align(Alignment.BottomStart).padding(start = 22.mpx, end = 22.mpx, bottom = 18.mpx),
                )
            }
        }""",
"""        if (channel != null && !vodActive) {
            Box(Modifier.align(Alignment.TopStart).padding(start = 20.mpx, top = 18.mpx)) { StageLiveBadge(stringResource(R.string.player_live)) }
            if (playing && streamChips.isNotEmpty()) {
                Row(Modifier.align(Alignment.TopEnd).padding(end = 20.mpx, top = 18.mpx), horizontalArrangement = Arrangement.spacedBy(6.mpx)) {
                    streamChips.filterNot { it.contains(':') || it.endsWith("Mbps") }.forEach { StageSpecChip(it) }
                }
            }
            val bottomInfo = when {
                showChannelLine && (channelLine.orEmpty().isNotBlank() || !nowTitle.isNullOrBlank()) -> buildAnnotatedString {
                    append(channelLine.orEmpty())
                    if (!nowTitle.isNullOrBlank()) withStyle(SpanStyle(color = StageColors.Muted, fontWeight = androidx.compose.ui.text.font.FontWeight.SemiBold)) { append(" \u00b7 $nowTitle") }
                }
                !showChannelLine && !nowTitle.isNullOrBlank() -> buildAnnotatedString { append(nowTitle.orEmpty()) }
                else -> null
            }
            Row(
                Modifier.align(Alignment.BottomStart).padding(start = 22.mpx, end = 22.mpx, bottom = 18.mpx),
                horizontalArrangement = Arrangement.spacedBy(12.mpx),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                LivePlate(channel.displayLogoUrl, 56.mpx, 40.mpx)
                if (bottomInfo != null) {
                    Text(
                        bottomInfo,
                        style = stageText(19, 700), color = Color.White, maxLines = 1, overflow = TextOverflow.Ellipsis,
                        modifier = Modifier.weight(1f, fill = false),
                    )
                } else {
                    Text(
                        stringResource(R.string.content_preview_no_info),
                        style = stageText(19, 700), color = StageColors.Muted, maxLines = 1, overflow = TextOverflow.Ellipsis,
                    )
                }
            }
        }""")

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
