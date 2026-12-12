#!/usr/bin/env python3
"""Stubebox (App): LiveTV-Anzeige fest auf "Liste", Option aus Einstellungen entfernen.
Im Stubebox-Root ausfuehren: python3 apply_app_liveview_list.py
Bricht mit Exit 1, wenn ein Muster nicht gefunden wird.

Was es tut (nur App, kein Core noetig):
- Core-Default ist bereits LIST (SettingsRepository.liveView faellt auf LIST zurueck),
  der Guide-Umschalter in LiveTV (liveVm.liveView/setLiveView) bleibt voll funktionsfaehig.
- Entfernt wird nur die Einstellungen-UI: Root-Zeile, Sucheintrag, Dialog,
  stageRowExtras-Segment sowie die 2 SettingsHelpTable-Eintraege.
- Bestehende GUIDE-Nutzer stellen einmalig per Umschalter in LiveTV auf Liste.
"""
import sys
from pathlib import Path

ROOT = Path.cwd()
EDITS = []

def edit(rel, old, new):
    EDITS.append((rel, old, new))

S = "app/src/main/java/de/stubebox/tv/features/shell/components/SettingsScreen.kt"
H = "app/src/main/java/de/stubebox/tv/features/settings/SettingsHelpTable.kt"

# 1) Sucheintrag raus
edit(S,
"            SettingsSearchEntry(stringResource(R.string.settings_group_layout), stringResource(R.string.settings_live_opens_in), stringResource(R.string.settings_search_keywords_live_opens_in), StubeboxIcon.LIVE_TV, TileTone.PRIMARY) { saveScroll(); dialogReturn = searchFieldFocus; stageSettings.open = StageSettingsDialog.LIVE_OPENS_IN },\n",
"")

# 2) Enum-Eintrag raus
edit(S,
"private enum class StageSettingsDialog { LIVE_OPENS_IN, REMINDERS, REMINDER_LEAD }",
"private enum class StageSettingsDialog { REMINDERS, REMINDER_LEAD }")

# 3) Spread-Zeile der (dann einzigen) Layout-Stage-Zeile raus
edit(S,
"        *stageLayoutRows(settingsVm, stageSettings) { saveScroll(); dialogReturn = it }.toTypedArray(),\n",
"")

# 4) stageLayoutRows-Funktion raus
edit(S,
"""/** Layout: Live TV opens in. [onOpen] saves the scroll and names the focus to return to. */
@Composable
private fun stageLayoutRows(settingsVm: SettingsViewModel, state: StageSettingsState, onOpen: (FocusRequester) -> Unit): List<RootRow> {
    val f = state.focus.getValue(StageSettingsDialog.LIVE_OPENS_IN)
    return listOf(liveOpensInRootRow(settingsVm, f) { onOpen(f); state.open = StageSettingsDialog.LIVE_OPENS_IN })
}

""",
"")

# 5) Dialog-Host-Zweig raus
edit(S,
"        StageSettingsDialog.LIVE_OPENS_IN -> LiveOpensInDialog(settingsVm, close)\n",
"")

# 6) Root-Zeile raus
edit(S,
"""/** Layout \u203a Live TV opens in: List view or Guide view \u2014 the same value Live TV's toggle sets. */
@Composable
private fun liveOpensInRootRow(settingsVm: SettingsViewModel, focus: FocusRequester, onClick: () -> Unit): RootRow {
    val view by settingsVm.liveView.collectAsStateWithLifecycle()
    return RootRow(
        "live_opens_in", TileTone.PRIMARY, StubeboxIcon.LIVE_TV,
        title = stringResource(R.string.settings_live_opens_in),
        desc = stringResource(R.string.settings_live_opens_in_description),
        chip = stringResource(liveViewLabelRes(view)),
        chipTone = TileTone.PRIMARY,
        focus = focus,
        onClick = onClick,
    )
}

""",
"")

# 7) Chip-Label-Helper raus (nur von der entfernten Zeile/Dialog genutzt)
edit(S,
"""private fun liveViewLabelRes(view: de.stubebox.tv.core.settings.SettingsRepository.LiveView): Int =
    if (view == de.stubebox.tv.core.settings.SettingsRepository.LiveView.GUIDE) R.string.content_live_guide_view else R.string.content_live_list_view

""",
"")

# 8) Picker-Dialog raus
edit(S,
"""@Composable
private fun LiveOpensInDialog(settingsVm: SettingsViewModel, onClose: () -> Unit) {
    val current by settingsVm.liveView.collectAsStateWithLifecycle()
    de.stubebox.tv.features.settings.PickerDialog(
        title = stringResource(R.string.settings_live_opens_in),
        subtitle = stringResource(R.string.settings_live_opens_in_description),
        options = de.stubebox.tv.core.settings.SettingsRepository.LiveView.entries.map { it.name to stringResource(liveViewLabelRes(it)) },
        selected = current.name,
        onSelect = { settingsVm.setLiveView(de.stubebox.tv.core.settings.SettingsRepository.LiveView.valueOf(it)); onClose() },
        onDismiss = onClose,
    )
}

""",
"")

# 9) stageRowExtras: liveView-Collect raus
edit(S,
"    val liveView by vm.liveView.collectAsStateWithLifecycle()\n",
"")

# 10) stageRowExtras: liveViews-Liste raus
edit(S,
"    val liveViews = de.stubebox.tv.core.settings.SettingsRepository.LiveView.entries\n",
"")

# 11) stageRowExtras: Segment-Eintrag raus
edit(S,
"""        "live_opens_in" to RowExtra(
            SettingValue.Segmented(liveViews.map { stringResource(if (it == de.stubebox.tv.core.settings.SettingsRepository.LiveView.LIST) R.string.settings_view_list else R.string.settings_seg_guide) }, liveViews.indexOf(liveView)),
            onStep = { vm.setLiveView(cycle(liveViews, liveView, it)) },
            onClick = { vm.setLiveView(cycle(liveViews, liveView, 1)) },
        ),
""",
"")

# 12) HelpTable: Kurzzeile raus
edit(H,
'    "live_opens_in" to R.string.settings_line_live_opens_in,\n',
"")

# 13) HelpTable: Hilfetext raus
edit(H,
'    "live_opens_in" to R.string.settings_live_opens_in_description,\n',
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
        if new in t and old not in t:
            print(f"OK (bereits drin): {rel}")
            continue
        if old not in t:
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
