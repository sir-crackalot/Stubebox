#!/usr/bin/env python3
"""Stubebox (App): Sortierung+Suche in Filme/Serien ganz nach oben, Weiter-Pille überall raus.
Im Stubebox-Root ausfuehren: python3 apply_app_vod_toprow.py
Bricht mit Exit 1 ab, wenn ein Muster nicht gefunden wird.
"""
import sys
from pathlib import Path

ROOT = Path.cwd()
EDITS = []

def edit(rel, old, new):
    EDITS.append((rel, old, new))

edit("app/src/main/java/de/stubebox/tv/features/movies/MoviesScreen.kt",
r"""top = if (locked) 0.mpx else 128.mpx""",
r"""top = if (locked) 0.mpx else 56.mpx""")

edit("app/src/main/java/de/stubebox/tv/features/movies/MoviesScreen.kt",
r"""            Row(
                Modifier.fillMaxWidth().height(headerH).focusGroup(),""",
r"""            // Sort + search live at the very top now (the continue pill is gone).
            Row(
                Modifier.fillMaxWidth().height(48.mpx).focusGroup(),
                horizontalArrangement = Arrangement.Start,
                verticalAlignment = Alignment.CenterVertically,
            ) {
                if (selectedKey.hasFixedOrder) {
                    VodFixedSortTool(Modifier.focusRequester(sortFocus))
                } else {
                    StageTool(text = null, icon = StubeboxIcon.SORT, value = vodSortLabel(sortMode), trailingIcon = StubeboxIcon.CHEVRON_DOWN, onClick = { sortOpen = true }, modifier = Modifier.focusRequester(sortFocus))
                }
                StageSearchField(
                    query = searchQuery, onQueryChange = vm::setSearchQuery,
                    placeholder = stringResource(R.string.content_search_in, headerLabel),
                    modifier = Modifier.width(440.mpx).focusRequester(listSearchFocus).then(searchLeft),
                    onEditingChange = { searchEditing = it },
                )
            }
            Row(
                Modifier.fillMaxWidth().height(headerH).focusGroup(),""")

edit("app/src/main/java/de/stubebox/tv/features/movies/MoviesScreen.kt",
r"""                if (selectedKey.hasFixedOrder) {
                    VodFixedSortTool(Modifier.focusRequester(sortFocus).padding(top = 8.mpx))
                } else {
                    StageTool(text = null, icon = StubeboxIcon.SORT, value = vodSortLabel(sortMode), trailingIcon = StubeboxIcon.CHEVRON_DOWN, onClick = { sortOpen = true }, modifier = Modifier.focusRequester(sortFocus).padding(top = 8.mpx))
                }
                StageSearchField(
                    query = searchQuery, onQueryChange = vm::setSearchQuery,
                    placeholder = stringResource(R.string.content_search_in, headerLabel),
                    modifier = Modifier.width(440.mpx).padding(top = 8.mpx).focusRequester(listSearchFocus).then(searchLeft),
                    onEditingChange = { searchEditing = it },
                )
            }""",
r"""            }""")

edit("app/src/main/java/de/stubebox/tv/features/movies/MoviesScreen.kt",
r"""            x = 880f, top = 186.mpx,""",
r"""            x = 64f, top = 114.mpx,""")

edit("app/src/main/java/de/stubebox/tv/features/series/SeriesScreen.kt",
r"""top = if (locked) 0.mpx else 128.mpx""",
r"""top = if (locked) 0.mpx else 56.mpx""")

edit("app/src/main/java/de/stubebox/tv/features/series/SeriesScreen.kt",
r"""            Row(
                Modifier.fillMaxWidth().height(headerH).focusGroup(),""",
r"""            // Sort + search live at the very top now (the continue pill is gone).
            Row(
                Modifier.fillMaxWidth().height(48.mpx).focusGroup(),
                horizontalArrangement = Arrangement.Start,
                verticalAlignment = Alignment.CenterVertically,
            ) {
                if (selectedKey.hasFixedOrder) {
                    VodFixedSortTool(Modifier.focusRequester(sortFocus))
                } else {
                    StageTool(text = null, icon = StubeboxIcon.SORT, value = vodSortLabel(sortMode), trailingIcon = StubeboxIcon.CHEVRON_DOWN, onClick = { sortOpen = true }, modifier = Modifier.focusRequester(sortFocus))
                }
                StageSearchField(
                    query = searchQuery, onQueryChange = vm::setSearchQuery,
                    placeholder = stringResource(R.string.content_search_in, headerLabel),
                    modifier = Modifier.width(440.mpx).focusRequester(listSearchFocus).then(searchLeft),
                    onEditingChange = { searchEditing = it },
                )
            }
            Row(
                Modifier.fillMaxWidth().height(headerH).focusGroup(),""")

edit("app/src/main/java/de/stubebox/tv/features/series/SeriesScreen.kt",
r"""                if (selectedKey.hasFixedOrder) {
                    VodFixedSortTool(Modifier.focusRequester(sortFocus).padding(top = 8.mpx))
                } else {
                    StageTool(text = null, icon = StubeboxIcon.SORT, value = vodSortLabel(sortMode), trailingIcon = StubeboxIcon.CHEVRON_DOWN, onClick = { sortOpen = true }, modifier = Modifier.focusRequester(sortFocus).padding(top = 8.mpx))
                }
                StageSearchField(
                    query = searchQuery, onQueryChange = vm::setSearchQuery,
                    placeholder = stringResource(R.string.content_search_in, headerLabel),
                    modifier = Modifier.width(440.mpx).padding(top = 8.mpx).focusRequester(listSearchFocus).then(searchLeft),
                    onEditingChange = { searchEditing = it },
                )
            }""",
r"""            }""")

edit("app/src/main/java/de/stubebox/tv/features/series/SeriesScreen.kt",
r"""            x = 880f, top = 186.mpx,""",
r"""            x = 64f, top = 114.mpx,""")

edit("app/src/main/java/de/stubebox/tv/features/shell/StubeboxShell.kt",
r"""            de.stubebox.tv.features.shell.components.StageStatusCluster(
                // Not on Sports: its header runs to the top right, and in a long language the pill
                // covered its tabs.
                continuePill = continueTarget?.takeIf { selectedSection != MainSection.SPORTS }?.let { target ->
                    val live = target.kind == de.stubebox.tv.features.home.ContinueKind.LIVE
                    de.stubebox.tv.features.shell.components.ContinuePill(
                        icon = if (live) StubeboxIcon.LIVE_TV else StubeboxIcon.PLAY,
                        iconFilled = !live,
                        action = stringResource(
                            when (target.action) {
                                de.stubebox.tv.features.home.ContinueAction.RESUME -> R.string.content_action_resume
                                de.stubebox.tv.features.home.ContinueAction.PLAY -> R.string.content_action_play
                                de.stubebox.tv.features.home.ContinueAction.NEXT_UP -> R.string.content_action_next_episode
                                de.stubebox.tv.features.home.ContinueAction.LAST_CHANNEL -> R.string.content_action_last_channel
                            },
                        ),
                        title = target.name,
                        onClick = continueLastWatched,
                    )
                },""",
r"""            de.stubebox.tv.features.shell.components.StageStatusCluster(
                // No continue pill anywhere: the top row stays clean (clock/weather/playlist only).
                continuePill = null,""")

def main():
    fails = []
    for rel, old, new in EDITS:
        p = ROOT / rel
        if not p.is_file():
            print(f"FEHLT Datei: {rel}")
            fails.append(rel)
            continue
        t = p.read_text()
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
        print(f"\n{len(fails)} Stelle(n) fehlgeschlagen - nichts comitten.")
        return 1
    print("\nAlle Edits drin.")
    return 0

if __name__ == "__main__":
    sys.exit(main())