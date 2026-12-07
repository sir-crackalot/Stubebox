# Stubebox – AI-Session-Log (Stand 07.12.2026, Fortsetzung offen)

Repo: privat sir-crackalot/Stubebox, Branch main. Umgebung: Termux auf Gerät
(`~/stubebox-upload/Stubebox`), kein /tmp (nur Pipes), `cut -c` nur gegen Umbruch.
Alle Edits liefen als assert-gesicherte python3-Heredocs (`<<'PYEOF'`), danach Pflicht:
grep-Nachweis + Klammerbilanz (runde/eckig/spitz = 0/0/0) +
`python tools/i18n/check_hardcoded_strings.py verify --bootstrap` + `git diff`.

## Commits (Reihenfolge, alle gepusht, CI grün)
1. LiveTV Stage: VOD/Live-Dock in Fenster 2, Top-Strips in LiveTV raus
2. LiveTV Stage: Live-Overlay bei VOD-Dock aus, nur Stream-Titel
3. Filme/Serien: Live-Dock in Header-Slot (inlineLiveDock), kein Push-Down
4. Fix: showLivePreview vor Inline-Block deklarieren (CI Forward-Ref)
5. TV-Guide: Dock-Bild in Fenster 2, Strip raus, nur Sendungstitel
6. Serien: Vorschau-Fenster auch in Staffel-/Episoden-Ansicht
   (nach f24df05 „Fix: showLivePreview …" — exakten Hash per `git log` prüfen)

## Kern-Prinzip (überall gleich)
- Genau EIN Surface-Mount pro Engine („genau ein Mount").
- Breite Top-Strips (`VodPreviewStrip` ~H:1262, `LivePreviewStrip` ~H:1314,
  `SharedPreviewStrip` ~H:1244) sind im Flow (top = 120.mpx) und schieben Inhalt.
  Wo eine Stage-Pane oder ein Inline-Slot übernimmt, wird der Strip per Section-Gate
  ausgeblendet: `selectedSection != MainSection.X`.
- Inline-Slots (Filme/Serien/Episoden) rendern den Stream im Header-Slot,
  Fokus nur über Vorschau-Einstieg (Rail „Aktuelle Wiedergabe"), Grid↔Toolbar frei.

## Shell (StubeboxShell.kt) — Stand
- `showVodPreview`-Gate: `&& != LIVE_TV && != EPG` (+ `!inlineVodActive` deckt MOVIES/SERIES).
- `showLivePreview`-Gate: `&& != LIVE_TV && != MOVIES && != SERIES && != EPG`
  (Definition steht VOR dem Inline-Block — Kotlin Forward-Ref!).
- `inlineVodPreview`: VOD- oder Shared-Live-Branch → `inlinePreview` an Movies (1552)
  und Series; `inlineLiveDock = showLivePreview && (MOVIES||SERIES)` rendert
  `LivePreviewStrip` mit `fillMaxSize` inline.
- Durchgereichte Player-Params: `mpvPlayer = player`, `mpvEngine` (shell-lokal,
  `remember(player)`), `vodShowVideo = showVodPreview`,
  `dockedLiveVideo = showLivePreview`, `liveOnExo` (aus liveVm).
- `liveOnExo` (liveVm.liveOnExo): true = Exo-Route, false = mpv-Fallback.

## LiveStagePane (LiveStage.kt) — Stand
- Neue Params: `mpvPlayer?/mpvEngine?/vodShowVideo=false/liveOnExo=true`.
- `vodActive = vodShowVideo && mpvEngine != null && mpvPlayer != null`;
  `playing = (live-Zustand) || vodActive`; VOD-Collects
  (`currentMeta/position/duration`, conditional).
- Surface: VOD (mpv) hat Vorrang, sonst live per Exo bzw. mpv-Fallback.
- Bei VOD: Live-Overlay-Block aus (`!vodActive`), VOD-Titel + Fortschritt
  BottomStart; SingleSession-Hinweis + EPG-Unterblock (`now`/`next`) mit
  `!vodActive`; Column-Top-Padding bei VOD 0.
- Bottom-Zeile Live: nur Sendungstitel (`nowNext?.now?.title ?: channelName`).
- LiveScreen.showVideo: `effectivePreview && (...) || dockedLiveVideo || vodShowVideo`
  (`effectivePreview = previewEnabled && livePreviewSetting`, LiveScreen ~176).

## Guide (epg/) — Stand
- Guide-Section = `MainSection.EPG` (Shell 1605); LiveTV-Guide-Ansicht (1533)
  läuft als LIVE_TV. `GuideVideo` (GuideStage.kt:108) ist Fenster 2.
- `EpgScreen` +5 Params (wie LiveScreen), `GuideVideo` +5
  (`mpvPlayer/mpvEngine/vodShowVideo/liveOnExo/showChannelLine=true`).
- `showChannelLine=false` kommt nur aus EpgScreen → unten nur Sendungstitel
  (Fallback: nichts, wenn kein Titel); Sports-Caller (SportsMatchScreen:244)
  unverändert mit Kanalzeile. VOD-Overlay Titel + `ui.stage.StageProgress` (FQN).
- `engineHasPicture` deckt nur Live-Dock ab (kein VOD) — VOD braucht vodShowVideo.

## Serien (SeriesScreen.kt) — Stand
- `SeriesGrid` hatte den Slot schon (Header wie Filme). `EpisodeView` (1088) bekam
  `inlinePreview`-Param + fixe Box rechts oben übers Backdrop:
  `align(TopEnd).padding(top=120.mpx, end=fx(64)).width(screenW-fx(1064)-fx(64))`
  `.height(270.mpx)` — kein Flow → kein Rutsch. Titel-Spalte endet bei fx(1064),
  Tabs bei top=504 (Box endet 390) → keine Überlappung.

## Offen / To-dos
- Fire-TV-Test Serien-Slot (Episode starten → Back → Fenster oben rechts;
  Tabs/Liste unverschoben; Fokus-Wege; Ton an/aus wie bisher).
- Black-Picture in LiveTV/Guide war transient (selbst geheilt, „verschluckt").
  Falls es wiederkommt, VORHER melden: (1) Live- oder VOD-Dock, je Fenster?
  (2) LIVE-Badge/Spinner/Logo sichtbar oder reines Schwarz? (3) Startweg
  (Kategorie / Fortsetzen / Suche)? → dann Lifecycle-Diagnose
  (showVodPreview-Flags, Engine-States, playingCategoryId bei Resume).
- Sport/Downloads/Home/Search behalten breite Strips (unverändert, außer Scope).

## Wiederaufnahme (für nächsten Assistenten)
1. `git log --oneline -5` + `git status --short` prüfen.
2. Dieses Log lesen; bei Abweichung gilt der Code, nicht das Log.
3. Weiter mit User-Testfeedback; Diagnose immer erst per lesendem Batch,
   Edits nur als assert-gesicherte Skripte wie oben.
