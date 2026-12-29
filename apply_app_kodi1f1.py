#!/usr/bin/env python3
"""
App 1f.1: YouTube rail section (Core 1.3.15) + TizenTube Cobalt page.
- Shell: YOUTUBE content branch (YouTubePage), youtubeEntry focus, stops live preview,
  suppresses shell preview strips on the YouTube page.
- New YouTubePage: shows TTC install state/version, starts the app, downloads the
  latest release APK (ABI-matched) with progress and opens the system installer;
  update check compares the installed version with the latest release.
- StageRail: YOUTUBE in rail order + play-glyph icon; KODI shows the Kodi logo
  (tinted like the glyphs) instead of the GRID glyph.
- StubeboxIcon.YOUTUBE (path comes from core StageGlyph.YOUTUBE), Pin 1.3.15,
  youtube_page_* strings EN+DE, safe_literals for the new file.
Run inside the Stubebox repo (feature/kodi):
  cd ~/stubebox-upload/Stubebox
  python3 apply_app_kodi1f1.py [--check]
Idempotent. Verify SHA-256 before running.
"""
import base64, json, sys
from pathlib import Path

OPS = [
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/shell/StubeboxShell.kt",
  "old": "    val kodiEntry = remember { FocusRequester() }",
  "new": "    val kodiEntry = remember { FocusRequester() }\n    val youtubeEntry = remember { FocusRequester() }",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/shell/StubeboxShell.kt",
  "old": "if ((selectedSection == MainSection.HOME || selectedSection == MainSection.MORE || selectedSection == MainSection.KODI || selectedSection == MainSection.SETTINGS) && playerMode == PlayerMode.NONE) liveVm.stopPreview()",
  "new": "if ((selectedSection == MainSection.HOME || selectedSection == MainSection.MORE || selectedSection == MainSection.KODI || selectedSection == MainSection.SETTINGS || selectedSection == MainSection.YOUTUBE) && playerMode == PlayerMode.NONE) liveVm.stopPreview()",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/shell/StubeboxShell.kt",
  "old": "val inlineVodActive = selectedSection == MainSection.MOVIES || selectedSection == MainSection.SERIES || selectedSection == MainSection.KODI",
  "new": "val inlineVodActive = selectedSection == MainSection.MOVIES || selectedSection == MainSection.SERIES || selectedSection == MainSection.KODI || selectedSection == MainSection.YOUTUBE",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/shell/StubeboxShell.kt",
  "old": "selectedSection != MainSection.KODI && selectedSection != MainSection.EPG) {",
  "new": "selectedSection != MainSection.KODI && selectedSection != MainSection.YOUTUBE && selectedSection != MainSection.EPG) {",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/shell/StubeboxShell.kt",
  "old": "                        selectedSection == MainSection.DOWNLOADS -> DownloadsScreen(",
  "new": "                        selectedSection == MainSection.YOUTUBE -> de.stubebox.tv.features.youtube.YouTubePage(\n                            entry = youtubeEntry,\n                            modifier = Modifier.fillMaxSize(),\n                        )\n\n                        selectedSection == MainSection.DOWNLOADS -> DownloadsScreen(",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/shell/StubeboxShell.kt",
  "old": "                    MainSection.KODI -> ({ runCatching { kodiEntry.requestFocus() }.isSuccess })",
  "new": "                    MainSection.KODI -> ({ runCatching { kodiEntry.requestFocus() }.isSuccess })\n                    MainSection.YOUTUBE -> ({ runCatching { youtubeEntry.requestFocus() }.isSuccess })",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/shell/components/StageRail.kt",
  "old": "    MainSection.MOVIES, MainSection.SERIES, MainSection.KODI, MainSection.DOWNLOADS,",
  "new": "    MainSection.MOVIES, MainSection.SERIES, MainSection.KODI, MainSection.YOUTUBE, MainSection.DOWNLOADS,",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/shell/components/StageRail.kt",
  "old": "        MainSection.KODI -> StubeboxIcon.GRID",
  "new": "        MainSection.KODI -> StubeboxIcon.GRID\n        MainSection.YOUTUBE -> StubeboxIcon.YOUTUBE",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/shell/components/StageRail.kt",
  "old": "    modifier: Modifier = Modifier,\n    accentIcon: Boolean = false,\n) {",
  "new": "    modifier: Modifier = Modifier,\n    accentIcon: Boolean = false,\n    imageRes: Int = 0,\n) {",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/shell/components/StageRail.kt",
  "old": "            StubeboxIcon(icon, iconTint, Modifier.size(27.mpx))",
  "new": "            if (imageRes != 0) {\n                Image(painterResource(imageRes), contentDescription = null, modifier = Modifier.size(27.mpx), colorFilter = ColorFilter.tint(iconTint))\n            } else {\n                StubeboxIcon(icon, iconTint, Modifier.size(27.mpx))\n            }",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/shell/components/StageRail.kt",
  "old": "            StubeboxIcon(icon, iconTint, Modifier.size(26.mpx))",
  "new": "            if (imageRes != 0) {\n                Image(painterResource(imageRes), contentDescription = null, modifier = Modifier.size(26.mpx), colorFilter = ColorFilter.tint(iconTint))\n            } else {\n                StubeboxIcon(icon, iconTint, Modifier.size(26.mpx))\n            }",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/shell/components/StageRail.kt",
  "old": "                    icon = section.stageIcon,",
  "new": "                    icon = section.stageIcon,\n                    imageRes = if (section == MainSection.KODI) R.drawable.kodi_logo else 0,",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/ui/components/StubeboxIcon.kt",
  "old": "    MIC,\n}",
  "new": "    MIC,\n    // The YouTube rail destination; its path lives in core StageGlyph.YOUTUBE.\n    YOUTUBE,\n}",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "gradle/libs.versions.toml",
  "old": "stubeboxCore = \"1.3.14\"",
  "new": "stubeboxCore = \"1.3.15\"",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/res/values/strings.xml",
  "old": "    <string name=\"kodi_page_settings_title\">Kodi page settings</string>",
  "new": "    <string name=\"kodi_page_settings_title\">Kodi page settings</string>\n    <string name=\"youtube_page_title\">YouTube</string>\n    <string name=\"youtube_page_not_installed\">YouTube app is not installed yet.</string>\n    <string name=\"youtube_page_installed\">Installed: %1$s</string>\n    <string name=\"youtube_page_new_version\">New version available: %1$s</string>\n    <string name=\"youtube_page_up_to_date\">YouTube app is up to date.</string>\n    <string name=\"youtube_page_checking\">Checking for updates...</string>\n    <string name=\"youtube_page_downloading\">Downloading... %1$d%%</string>\n    <string name=\"youtube_page_installing\">Opening the installer...</string>\n    <string name=\"youtube_page_failed\">Something went wrong. Please try again.</string>\n    <string name=\"youtube_page_start\">Start</string>\n    <string name=\"youtube_page_download\">Download YouTube app</string>\n    <string name=\"youtube_page_update\">Update</string>\n    <string name=\"youtube_page_check_updates\">Check for updates</string>",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/res/values-de/strings.xml",
  "old": "    <string name=\"kodi_page_settings_title\">Kodi-Seite Einstellungen</string>",
  "new": "    <string name=\"kodi_page_settings_title\">Kodi-Seite Einstellungen</string>\n    <string name=\"youtube_page_title\">YouTube</string>\n    <string name=\"youtube_page_not_installed\">Die YouTube-App ist noch nicht installiert.</string>\n    <string name=\"youtube_page_installed\">Installiert: %1$s</string>\n    <string name=\"youtube_page_new_version\">Neue Version verfügbar: %1$s</string>\n    <string name=\"youtube_page_up_to_date\">Die YouTube-App ist aktuell.</string>\n    <string name=\"youtube_page_checking\">Suche nach Updates...</string>\n    <string name=\"youtube_page_downloading\">Download läuft... %1$d%%</string>\n    <string name=\"youtube_page_installing\">Öffne den Installer...</string>\n    <string name=\"youtube_page_failed\">Etwas ist schiefgelaufen. Bitte erneut versuchen.</string>\n    <string name=\"youtube_page_start\">Starten</string>\n    <string name=\"youtube_page_download\">YouTube-App herunterladen</string>\n    <string name=\"youtube_page_update\">Aktualisieren</string>\n    <string name=\"youtube_page_check_updates\">Nach Updates suchen</string>",
  "expect": 1
 },
 {
  "op": "append",
  "file": "tools/i18n/safe_literals.txt",
  "content": "1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/youtube/YouTubePage.kt\t.fileprovider\n1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/youtube/YouTubePage.kt\tAccept\n1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/youtube/YouTubePage.kt\tStubebox\n1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/youtube/YouTubePage.kt\tUser-Agent\n1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/youtube/YouTubePage.kt\tapplication/vnd.android.package-archive\n1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/youtube/YouTubePage.kt\tapplication/vnd.github+json\n1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/youtube/YouTubePage.kt\tarm64\n1\tjson\tapp/src/main/java/de/stubebox/tv/features/youtube/YouTubePage.kt\tassets\n1\tjson\tapp/src/main/java/de/stubebox/tv/features/youtube/YouTubePage.kt\tbrowser_download_url\n1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/youtube/YouTubePage.kt\tcobalt-arm.apk\n1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/youtube/YouTubePage.kt\tcobalt-arm64.apk\n1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/youtube/YouTubePage.kt\thttps://api.github.com/repos/reisxd/TizenTubeCobalt/releases/latest\n1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/youtube/YouTubePage.kt\tio.gh.reisxd.tizentube.cobalt\n1\tjson\tapp/src/main/java/de/stubebox/tv/features/youtube/YouTubePage.kt\tname\n1\tjson\tapp/src/main/java/de/stubebox/tv/features/youtube/YouTubePage.kt\ttag_name\n1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/youtube/YouTubePage.kt\tv\n"
 },
 {
  "op": "writeBytes",
  "file": "app/src/main/java/de/stubebox/tv/features/youtube/YouTubePage.kt",
  "contentBase64": "cGFja2FnZSBkZS5zdHViZWJveC50di5mZWF0dXJlcy55b3V0dWJlCgppbXBvcnQgYW5kcm9pZC5jb250ZW50LkNvbnRleHQKaW1wb3J0IGFuZHJvaWQuY29udGVudC5JbnRlbnQKaW1wb3J0IGFuZHJvaWQub3MuQnVpbGQKaW1wb3J0IGFuZHJvaWR4LmNvbXBvc2UuZm91bmRhdGlvbi5mb2N1c0dyb3VwCmltcG9ydCBhbmRyb2lkeC5jb21wb3NlLmZvdW5kYXRpb24ubGF5b3V0LkFycmFuZ2VtZW50CmltcG9ydCBhbmRyb2lkeC5jb21wb3NlLmZvdW5kYXRpb24ubGF5b3V0LkNvbHVtbgppbXBvcnQgYW5kcm9pZHguY29tcG9zZS5mb3VuZGF0aW9uLmxheW91dC5Sb3cKaW1wb3J0IGFuZHJvaWR4LmNvbXBvc2UuZm91bmRhdGlvbi5sYXlvdXQuZmlsbE1heFNpemUKaW1wb3J0IGFuZHJvaWR4LmNvbXBvc2UuZm91bmRhdGlvbi5sYXlvdXQub2Zmc2V0CmltcG9ydCBhbmRyb2lkeC5jb21wb3NlLmZvdW5kYXRpb24ubGF5b3V0LnBhZGRpbmcKaW1wb3J0IGFuZHJvaWR4LmNvbXBvc2UuZm91bmRhdGlvbi5sYXlvdXQud2lkdGhJbgppbXBvcnQgYW5kcm9pZHguY29tcG9zZS5ydW50aW1lLkNvbXBvc2FibGUKaW1wb3J0IGFuZHJvaWR4LmNvbXBvc2UucnVudGltZS5MYXVuY2hlZEVmZmVjdAppbXBvcnQgYW5kcm9pZHguY29tcG9zZS5ydW50aW1lLmdldFZhbHVlCmltcG9ydCBhbmRyb2lkeC5jb21wb3NlLnJ1bnRpbWUubXV0YWJsZVN0YXRlT2YKaW1wb3J0IGFuZHJvaWR4LmNvbXBvc2UucnVudGltZS5yZW1lbWJlcgppbXBvcnQgYW5kcm9pZHguY29tcG9zZS5ydW50aW1lLnJlbWVtYmVyQ29yb3V0aW5lU2NvcGUKaW1wb3J0IGFuZHJvaWR4LmNvbXBvc2UucnVudGltZS5zZXRWYWx1ZQppbXBvcnQgYW5kcm9pZHguY29tcG9zZS51aS5Nb2RpZmllcgppbXBvcnQgYW5kcm9pZHguY29tcG9zZS51aS5mb2N1cy5Gb2N1c1JlcXVlc3RlcgppbXBvcnQgYW5kcm9pZHguY29tcG9zZS51aS5mb2N1cy5mb2N1c1JlcXVlc3RlcgppbXBvcnQgYW5kcm9pZHguY29tcG9zZS51aS5wbGF0Zm9ybS5Mb2NhbENvbnRleHQKaW1wb3J0IGFuZHJvaWR4LmNvbXBvc2UudWkucmVzLnN0cmluZ1Jlc291cmNlCmltcG9ydCBhbmRyb2lkeC5jb21wb3NlLnVpLnRleHQuc3R5bGUuVGV4dE92ZXJmbG93CmltcG9ydCBhbmRyb2lkeC5jb3JlLmNvbnRlbnQuRmlsZVByb3ZpZGVyCmltcG9ydCBhbmRyb2lkeC50di5tYXRlcmlhbDMuVGV4dAppbXBvcnQgZGUuc3R1YmVib3gudHYuUgppbXBvcnQgZGUuc3R1YmVib3gudHYudWkuY29tcG9uZW50cy5TdHViZWJveEljb24KaW1wb3J0IGRlLnN0dWJlYm94LnR2LnVpLnN0YWdlLlN0YWdlQnV0dG9uCmltcG9ydCBkZS5zdHViZWJveC50di51aS50aGVtZS5TdGFnZUNvbG9ycwppbXBvcnQgZGUuc3R1YmVib3gudHYudWkudGhlbWUubXB4CmltcG9ydCBkZS5zdHViZWJveC50di51aS50aGVtZS5zdGFnZVRleHQKaW1wb3J0IGphdmEuaW8uRmlsZQppbXBvcnQgamF2YS5uZXQuSHR0cFVSTENvbm5lY3Rpb24KaW1wb3J0IGphdmEubmV0LlVSTAppbXBvcnQga290bGlueC5jb3JvdXRpbmVzLkRpc3BhdGNoZXJzCmltcG9ydCBrb3RsaW54LmNvcm91dGluZXMubGF1bmNoCmltcG9ydCBrb3RsaW54LmNvcm91dGluZXMud2l0aENvbnRleHQKaW1wb3J0IG9yZy5qc29uLkpTT05PYmplY3QKCnByaXZhdGUgY29uc3QgdmFsIFRUQ19QQUNLQUdFID0gImlvLmdoLnJlaXN4ZC50aXplbnR1YmUuY29iYWx0Igpwcml2YXRlIGNvbnN0IHZhbCBUVENfTEFURVNUX1VSTCA9ICJodHRwczovL2FwaS5naXRodWIuY29tL3JlcG9zL3JlaXN4ZC9UaXplblR1YmVDb2JhbHQvcmVsZWFzZXMvbGF0ZXN0Igpwcml2YXRlIGNvbnN0IHZhbCBUVENfQVNTRVRfQVJNNjQgPSAiY29iYWx0LWFybTY0LmFwayIKcHJpdmF0ZSBjb25zdCB2YWwgVFRDX0FTU0VUX0FSTSA9ICJjb2JhbHQtYXJtLmFwayIKcHJpdmF0ZSBjb25zdCB2YWwgVFRDX0FQS19NSU1FID0gImFwcGxpY2F0aW9uL3ZuZC5hbmRyb2lkLnBhY2thZ2UtYXJjaGl2ZSIKcHJpdmF0ZSBjb25zdCB2YWwgVFRDX1BST1ZJREVSX1NVRkZJWCA9ICIuZmlsZXByb3ZpZGVyIgoKcHJpdmF0ZSBmdW4gdHRjSW5zdGFsbGVkVmVyc2lvbihjb250ZXh0OiBDb250ZXh0KTogU3RyaW5nPyA9CiAgICBydW5DYXRjaGluZyB7IGNvbnRleHQucGFja2FnZU1hbmFnZXIuZ2V0UGFja2FnZUluZm8oVFRDX1BBQ0tBR0UsIDApLnZlcnNpb25OYW1lIH0uZ2V0T3JOdWxsKCkKCnByaXZhdGUgZnVuIHR0Y1N0YXJ0KGNvbnRleHQ6IENvbnRleHQpOiBCb29sZWFuIHsKICAgIHZhbCBpbnRlbnQgPSBjb250ZXh0LnBhY2thZ2VNYW5hZ2VyLmdldExhdW5jaEludGVudEZvclBhY2thZ2UoVFRDX1BBQ0tBR0UpID86IHJldHVybiBmYWxzZQogICAgaW50ZW50LmFkZEZsYWdzKEludGVudC5GTEFHX0FDVElWSVRZX05FV19UQVNLKQogICAgcmV0dXJuIHJ1bkNhdGNoaW5nIHsgY29udGV4dC5zdGFydEFjdGl2aXR5KGludGVudCk7IHRydWUgfS5nZXRPckRlZmF1bHQoZmFsc2UpCn0KCnByaXZhdGUgZnVuIHR0Y0Fzc2V0TmFtZSgpOiBTdHJpbmcgPQogICAgaWYgKEJ1aWxkLlNVUFBPUlRFRF9BQklTLmZpcnN0T3JOdWxsKCk/LmNvbnRhaW5zKCJhcm02NCIpID09IHRydWUpIFRUQ19BU1NFVF9BUk02NCBlbHNlIFRUQ19BU1NFVF9BUk0KCnByaXZhdGUgZnVuIHR0Y0ZldGNoTGF0ZXN0KCk6IFBhaXI8U3RyaW5nLCBTdHJpbmc+IHsKICAgIHZhbCBjb25uID0gVVJMKFRUQ19MQVRFU1RfVVJMKS5vcGVuQ29ubmVjdGlvbigpIGFzIEh0dHBVUkxDb25uZWN0aW9uCiAgICBjb25uLnNldFJlcXVlc3RQcm9wZXJ0eSgiQWNjZXB0IiwgImFwcGxpY2F0aW9uL3ZuZC5naXRodWIranNvbiIpCiAgICBjb25uLnNldFJlcXVlc3RQcm9wZXJ0eSgiVXNlci1BZ2VudCIsICJTdHViZWJveCIpCiAgICBjb25uLmNvbm5lY3RUaW1lb3V0ID0gMzAwMDAKICAgIGNvbm4ucmVhZFRpbWVvdXQgPSA2MDAwMAogICAgaWYgKGNvbm4ucmVzcG9uc2VDb2RlICE9IEh0dHBVUkxDb25uZWN0aW9uLkhUVFBfT0spIHRocm93IElsbGVnYWxTdGF0ZUV4Y2VwdGlvbigpCiAgICB2YWwgYm9keSA9IGNvbm4uaW5wdXRTdHJlYW0ucmVhZEJ5dGVzKCkudG9TdHJpbmcoQ2hhcnNldHMuVVRGXzgpCiAgICB2YWwgcm9vdCA9IEpTT05PYmplY3QoYm9keSkKICAgIHZhbCB2ZXJzaW9uID0gcm9vdC5nZXRTdHJpbmcoInRhZ19uYW1lIikucmVtb3ZlUHJlZml4KCJ2IikKICAgIHZhbCBhc3NldE5hbWUgPSB0dGNBc3NldE5hbWUoKQogICAgdmFsIGFzc2V0cyA9IHJvb3QuZ2V0SlNPTkFycmF5KCJhc3NldHMiKQogICAgdmFyIHVybDogU3RyaW5nPyA9IG51bGwKICAgIGZvciAoaSBpbiAwIHVudGlsIGFzc2V0cy5sZW5ndGgoKSkgewogICAgICAgIHZhbCBhc3NldCA9IGFzc2V0cy5nZXRKU09OT2JqZWN0KGkpCiAgICAgICAgaWYgKGFzc2V0LmdldFN0cmluZygibmFtZSIpID09IGFzc2V0TmFtZSkgewogICAgICAgICAgICB1cmwgPSBhc3NldC5nZXRTdHJpbmcoImJyb3dzZXJfZG93bmxvYWRfdXJsIikKICAgICAgICAgICAgYnJlYWsKICAgICAgICB9CiAgICB9CiAgICByZXR1cm4gdmVyc2lvbiB0byAodXJsID86IHRocm93IElsbGVnYWxTdGF0ZUV4Y2VwdGlvbigpKQp9Cgpwcml2YXRlIGZ1biB0dGNEb3dubG9hZChjb250ZXh0OiBDb250ZXh0LCB1cmw6IFN0cmluZywgYXNzZXROYW1lOiBTdHJpbmcsIG9uUHJvZ3Jlc3M6IChJbnQpIC0+IFVuaXQpOiBGaWxlIHsKICAgIHZhbCBjb25uID0gVVJMKHVybCkub3BlbkNvbm5lY3Rpb24oKSBhcyBIdHRwVVJMQ29ubmVjdGlvbgogICAgY29ubi5jb25uZWN0VGltZW91dCA9IDMwMDAwCiAgICBjb25uLnJlYWRUaW1lb3V0ID0gNjAwMDAwCiAgICBpZiAoY29ubi5yZXNwb25zZUNvZGUgIT0gSHR0cFVSTENvbm5lY3Rpb24uSFRUUF9PSykgdGhyb3cgSWxsZWdhbFN0YXRlRXhjZXB0aW9uKCkKICAgIHZhbCBmaWxlID0gRmlsZShjb250ZXh0LmNhY2hlRGlyLCBhc3NldE5hbWUpCiAgICB2YWwgdG90YWwgPSBjb25uLmNvbnRlbnRMZW5ndGhMb25nCiAgICB2YXIgZG9uZSA9IDBMCiAgICBjb25uLmlucHV0U3RyZWFtLnVzZSB7IGlucHV0IC0+CiAgICAgICAgZmlsZS5vdXRwdXRTdHJlYW0oKS51c2UgeyBvdXRwdXQgLT4KICAgICAgICAgICAgdmFsIGJ1ZmZlciA9IEJ5dGVBcnJheSg2NCAqIDEwMjQpCiAgICAgICAgICAgIHdoaWxlICh0cnVlKSB7CiAgICAgICAgICAgICAgICB2YWwgcmVhZCA9IGlucHV0LnJlYWQoYnVmZmVyKQogICAgICAgICAgICAgICAgaWYgKHJlYWQgPCAwKSBicmVhawogICAgICAgICAgICAgICAgb3V0cHV0LndyaXRlKGJ1ZmZlciwgMCwgcmVhZCkKICAgICAgICAgICAgICAgIGRvbmUgKz0gcmVhZAogICAgICAgICAgICAgICAgaWYgKHRvdGFsID4gMCkgb25Qcm9ncmVzcygoKGRvbmUgKiAxMDApIC8gdG90YWwpLnRvSW50KCkpCiAgICAgICAgICAgIH0KICAgICAgICB9CiAgICB9CiAgICByZXR1cm4gZmlsZQp9Cgpwcml2YXRlIGZ1biB0dGNJbnN0YWxsKGNvbnRleHQ6IENvbnRleHQsIGZpbGU6IEZpbGUpIHsKICAgIHZhbCB1cmkgPSBGaWxlUHJvdmlkZXIuZ2V0VXJpRm9yRmlsZShjb250ZXh0LCBjb250ZXh0LnBhY2thZ2VOYW1lICsgVFRDX1BST1ZJREVSX1NVRkZJWCwgZmlsZSkKICAgIHZhbCBpbnRlbnQgPSBJbnRlbnQoSW50ZW50LkFDVElPTl9WSUVXKQogICAgaW50ZW50LnNldERhdGFBbmRUeXBlKHVyaSwgVFRDX0FQS19NSU1FKQogICAgaW50ZW50LmFkZEZsYWdzKEludGVudC5GTEFHX0dSQU5UX1JFQURfVVJJX1BFUk1JU1NJT04gb3IgSW50ZW50LkZMQUdfQUNUSVZJVFlfTkVXX1RBU0spCiAgICBjb250ZXh0LnN0YXJ0QWN0aXZpdHkoaW50ZW50KQp9CgpAQ29tcG9zYWJsZQpmdW4gWW91VHViZVBhZ2UoZW50cnk6IEZvY3VzUmVxdWVzdGVyLCBtb2RpZmllcjogTW9kaWZpZXIgPSBNb2RpZmllcikgewogICAgdmFsIGNvbnRleHQgPSBMb2NhbENvbnRleHQuY3VycmVudAogICAgdmFsIHNjb3BlID0gcmVtZW1iZXJDb3JvdXRpbmVTY29wZSgpCiAgICB2YXIgaW5zdGFsbGVkVmVyc2lvbiBieSByZW1lbWJlciB7IG11dGFibGVTdGF0ZU9mPFN0cmluZz8+KG51bGwpIH0KICAgIHZhciBsYXRlc3RWZXJzaW9uIGJ5IHJlbWVtYmVyIHsgbXV0YWJsZVN0YXRlT2Y8U3RyaW5nPz4obnVsbCkgfQogICAgdmFyIGJ1c3kgYnkgcmVtZW1iZXIgeyBtdXRhYmxlU3RhdGVPZihmYWxzZSkgfQogICAgdmFyIHByb2dyZXNzIGJ5IHJlbWVtYmVyIHsgbXV0YWJsZVN0YXRlT2YoLTEpIH0KICAgIHZhciBzdGF0dXMgYnkgcmVtZW1iZXIgeyBtdXRhYmxlU3RhdGVPZjxTdHJpbmc/PihudWxsKSB9CiAgICB2YWwgbm90SW5zdGFsbGVkVGV4dCA9IHN0cmluZ1Jlc291cmNlKFIuc3RyaW5nLnlvdXR1YmVfcGFnZV9ub3RfaW5zdGFsbGVkKQogICAgdmFsIGluc3RhbGxlZEZtdCA9IHN0cmluZ1Jlc291cmNlKFIuc3RyaW5nLnlvdXR1YmVfcGFnZV9pbnN0YWxsZWQpCiAgICB2YWwgbmV3VmVyc2lvbkZtdCA9IHN0cmluZ1Jlc291cmNlKFIuc3RyaW5nLnlvdXR1YmVfcGFnZV9uZXdfdmVyc2lvbikKICAgIHZhbCB1cFRvRGF0ZVRleHQgPSBzdHJpbmdSZXNvdXJjZShSLnN0cmluZy55b3V0dWJlX3BhZ2VfdXBfdG9fZGF0ZSkKICAgIHZhbCBjaGVja2luZ1RleHQgPSBzdHJpbmdSZXNvdXJjZShSLnN0cmluZy55b3V0dWJlX3BhZ2VfY2hlY2tpbmcpCiAgICB2YWwgZG93bmxvYWRpbmdGbXQgPSBzdHJpbmdSZXNvdXJjZShSLnN0cmluZy55b3V0dWJlX3BhZ2VfZG93bmxvYWRpbmcpCiAgICB2YWwgaW5zdGFsbGluZ1RleHQgPSBzdHJpbmdSZXNvdXJjZShSLnN0cmluZy55b3V0dWJlX3BhZ2VfaW5zdGFsbGluZykKICAgIHZhbCBmYWlsZWRUZXh0ID0gc3RyaW5nUmVzb3VyY2UoUi5zdHJpbmcueW91dHViZV9wYWdlX2ZhaWxlZCkKCiAgICBMYXVuY2hlZEVmZmVjdChVbml0KSB7CiAgICAgICAgaW5zdGFsbGVkVmVyc2lvbiA9IHdpdGhDb250ZXh0KERpc3BhdGNoZXJzLklPKSB7IHR0Y0luc3RhbGxlZFZlcnNpb24oY29udGV4dCkgfQogICAgfQoKICAgIGZ1biBjaGVja0ZvclVwZGF0ZSgpIHsKICAgICAgICBpZiAoYnVzeSkgcmV0dXJuCiAgICAgICAgYnVzeSA9IHRydWUKICAgICAgICBzdGF0dXMgPSBjaGVja2luZ1RleHQKICAgICAgICBzY29wZS5sYXVuY2ggewogICAgICAgICAgICB0cnkgewogICAgICAgICAgICAgICAgdmFsIGZvdW5kID0gd2l0aENvbnRleHQoRGlzcGF0Y2hlcnMuSU8pIHsgdHRjRmV0Y2hMYXRlc3QoKSB9CiAgICAgICAgICAgICAgICBsYXRlc3RWZXJzaW9uID0gZm91bmQuZmlyc3QKICAgICAgICAgICAgICAgIHZhbCBjdXJyZW50ID0gd2l0aENvbnRleHQoRGlzcGF0Y2hlcnMuSU8pIHsgdHRjSW5zdGFsbGVkVmVyc2lvbihjb250ZXh0KSB9CiAgICAgICAgICAgICAgICBpbnN0YWxsZWRWZXJzaW9uID0gY3VycmVudAogICAgICAgICAgICAgICAgc3RhdHVzID0gaWYgKGN1cnJlbnQgIT0gbnVsbCAmJiBmb3VuZC5maXJzdCA9PSBjdXJyZW50KSB7CiAgICAgICAgICAgICAgICAgICAgdXBUb0RhdGVUZXh0CiAgICAgICAgICAgICAgICB9IGVsc2UgewogICAgICAgICAgICAgICAgICAgIFN0cmluZy5mb3JtYXQobmV3VmVyc2lvbkZtdCwgZm91bmQuZmlyc3QpCiAgICAgICAgICAgICAgICB9CiAgICAgICAgICAgIH0gY2F0Y2ggKGU6IEV4Y2VwdGlvbikgewogICAgICAgICAgICAgICAgc3RhdHVzID0gZmFpbGVkVGV4dAogICAgICAgICAgICB9IGZpbmFsbHkgewogICAgICAgICAgICAgICAgYnVzeSA9IGZhbHNlCiAgICAgICAgICAgIH0KICAgICAgICB9CiAgICB9CgogICAgZnVuIGRvd25sb2FkTGF0ZXN0KCkgewogICAgICAgIGlmIChidXN5KSByZXR1cm4KICAgICAgICBidXN5ID0gdHJ1ZQogICAgICAgIHByb2dyZXNzID0gLTEKICAgICAgICBzdGF0dXMgPSBjaGVja2luZ1RleHQKICAgICAgICBzY29wZS5sYXVuY2ggewogICAgICAgICAgICB0cnkgewogICAgICAgICAgICAgICAgdmFsIGZvdW5kID0gd2l0aENvbnRleHQoRGlzcGF0Y2hlcnMuSU8pIHsgdHRjRmV0Y2hMYXRlc3QoKSB9CiAgICAgICAgICAgICAgICBsYXRlc3RWZXJzaW9uID0gZm91bmQuZmlyc3QKICAgICAgICAgICAgICAgIHZhbCBjdXJyZW50ID0gd2l0aENvbnRleHQoRGlzcGF0Y2hlcnMuSU8pIHsgdHRjSW5zdGFsbGVkVmVyc2lvbihjb250ZXh0KSB9CiAgICAgICAgICAgICAgICBpbnN0YWxsZWRWZXJzaW9uID0gY3VycmVudAogICAgICAgICAgICAgICAgaWYgKGN1cnJlbnQgIT0gbnVsbCAmJiBjdXJyZW50ID09IGZvdW5kLmZpcnN0KSB7CiAgICAgICAgICAgICAgICAgICAgc3RhdHVzID0gdXBUb0RhdGVUZXh0CiAgICAgICAgICAgICAgICB9IGVsc2UgewogICAgICAgICAgICAgICAgICAgIHN0YXR1cyA9IFN0cmluZy5mb3JtYXQoZG93bmxvYWRpbmdGbXQsIDApCiAgICAgICAgICAgICAgICAgICAgdmFsIGZpbGUgPSB3aXRoQ29udGV4dChEaXNwYXRjaGVycy5JTykgewogICAgICAgICAgICAgICAgICAgICAgICB0dGNEb3dubG9hZChjb250ZXh0LCBmb3VuZC5zZWNvbmQsIHR0Y0Fzc2V0TmFtZSgpKSB7IHBjdCAtPiBwcm9ncmVzcyA9IHBjdCB9CiAgICAgICAgICAgICAgICAgICAgfQogICAgICAgICAgICAgICAgICAgIHN0YXR1cyA9IGluc3RhbGxpbmdUZXh0CiAgICAgICAgICAgICAgICAgICAgdHRjSW5zdGFsbChjb250ZXh0LCBmaWxlKQogICAgICAgICAgICAgICAgfQogICAgICAgICAgICB9IGNhdGNoIChlOiBFeGNlcHRpb24pIHsKICAgICAgICAgICAgICAgIHN0YXR1cyA9IGZhaWxlZFRleHQKICAgICAgICAgICAgfSBmaW5hbGx5IHsKICAgICAgICAgICAgICAgIGJ1c3kgPSBmYWxzZQogICAgICAgICAgICAgICAgcHJvZ3Jlc3MgPSAtMQogICAgICAgICAgICB9CiAgICAgICAgfQogICAgfQoKICAgIENvbHVtbihtb2RpZmllci5vZmZzZXQoeSA9ICgtNjQpLm1weCkud2lkdGhJbihtYXggPSAxMTQwLm1weCkuZmlsbE1heFNpemUoKS5mb2N1c0dyb3VwKCkpIHsKICAgICAgICBUZXh0KAogICAgICAgICAgICBzdHJpbmdSZXNvdXJjZShSLnN0cmluZy55b3V0dWJlX3BhZ2VfdGl0bGUpLAogICAgICAgICAgICBzdHlsZSA9IHN0YWdlVGV4dCgzNCwgODAwKSwKICAgICAgICAgICAgY29sb3IgPSBTdGFnZUNvbG9ycy5UZXh0LAogICAgICAgICAgICBtYXhMaW5lcyA9IDEsCiAgICAgICAgICAgIG92ZXJmbG93ID0gVGV4dE92ZXJmbG93LkVsbGlwc2lzLAogICAgICAgICkKICAgICAgICB2YWwgaW5zdGFsbGVkID0gaW5zdGFsbGVkVmVyc2lvbgogICAgICAgIFRleHQoCiAgICAgICAgICAgIGlmIChpbnN0YWxsZWQgIT0gbnVsbCkgU3RyaW5nLmZvcm1hdChpbnN0YWxsZWRGbXQsIGluc3RhbGxlZCkgZWxzZSBub3RJbnN0YWxsZWRUZXh0LAogICAgICAgICAgICBzdHlsZSA9IHN0YWdlVGV4dCgxOSwgNjAwKSwKICAgICAgICAgICAgY29sb3IgPSBTdGFnZUNvbG9ycy5NdXRlZCwKICAgICAgICAgICAgbWF4TGluZXMgPSAxLAogICAgICAgICAgICBvdmVyZmxvdyA9IFRleHRPdmVyZmxvdy5FbGxpcHNpcywKICAgICAgICAgICAgbW9kaWZpZXIgPSBNb2RpZmllci5wYWRkaW5nKHRvcCA9IDEwLm1weCksCiAgICAgICAgKQogICAgICAgIFJvdyhNb2RpZmllci5wYWRkaW5nKHRvcCA9IDI4Lm1weCksIGhvcml6b250YWxBcnJhbmdlbWVudCA9IEFycmFuZ2VtZW50LnNwYWNlZEJ5KDEyLm1weCkpIHsKICAgICAgICAgICAgaWYgKGluc3RhbGxlZCAhPSBudWxsKSB7CiAgICAgICAgICAgICAgICBTdGFnZUJ1dHRvbigKICAgICAgICAgICAgICAgICAgICBzdHJpbmdSZXNvdXJjZShSLnN0cmluZy55b3V0dWJlX3BhZ2Vfc3RhcnQpLAogICAgICAgICAgICAgICAgICAgIG9uQ2xpY2sgPSB7CiAgICAgICAgICAgICAgICAgICAgICAgIGlmICghYnVzeSAmJiAhdHRjU3RhcnQoY29udGV4dCkpIHsKICAgICAgICAgICAgICAgICAgICAgICAgICAgIGluc3RhbGxlZFZlcnNpb24gPSBudWxsCiAgICAgICAgICAgICAgICAgICAgICAgICAgICBzdGF0dXMgPSBub3RJbnN0YWxsZWRUZXh0CiAgICAgICAgICAgICAgICAgICAgICAgIH0KICAgICAgICAgICAgICAgICAgICB9LAogICAgICAgICAgICAgICAgICAgIG1vZGlmaWVyID0gTW9kaWZpZXIuZm9jdXNSZXF1ZXN0ZXIoZW50cnkpLAogICAgICAgICAgICAgICAgICAgIGljb24gPSBTdHViZWJveEljb24uUExBWSwKICAgICAgICAgICAgICAgICkKICAgICAgICAgICAgfSBlbHNlIHsKICAgICAgICAgICAgICAgIFN0YWdlQnV0dG9uKAogICAgICAgICAgICAgICAgICAgIHN0cmluZ1Jlc291cmNlKFIuc3RyaW5nLnlvdXR1YmVfcGFnZV9kb3dubG9hZCksCiAgICAgICAgICAgICAgICAgICAgb25DbGljayA9IHsgZG93bmxvYWRMYXRlc3QoKSB9LAogICAgICAgICAgICAgICAgICAgIG1vZGlmaWVyID0gTW9kaWZpZXIuZm9jdXNSZXF1ZXN0ZXIoZW50cnkpLAogICAgICAgICAgICAgICAgICAgIGljb24gPSBTdHViZWJveEljb24uRE9XTkxPQURTLAogICAgICAgICAgICAgICAgKQogICAgICAgICAgICB9CiAgICAgICAgICAgIHZhbCB1cGRhdGVBdmFpbGFibGUgPSBpbnN0YWxsZWQgIT0gbnVsbCAmJiBsYXRlc3RWZXJzaW9uICE9IG51bGwgJiYgbGF0ZXN0VmVyc2lvbiAhPSBpbnN0YWxsZWRWZXJzaW9uCiAgICAgICAgICAgIGlmICh1cGRhdGVBdmFpbGFibGUpIHsKICAgICAgICAgICAgICAgIFN0YWdlQnV0dG9uKAogICAgICAgICAgICAgICAgICAgIHN0cmluZ1Jlc291cmNlKFIuc3RyaW5nLnlvdXR1YmVfcGFnZV91cGRhdGUpLAogICAgICAgICAgICAgICAgICAgIG9uQ2xpY2sgPSB7IGRvd25sb2FkTGF0ZXN0KCkgfSwKICAgICAgICAgICAgICAgICAgICBpY29uID0gU3R1YmVib3hJY29uLkRPV05MT0FEUywKICAgICAgICAgICAgICAgICAgICB0cmFpbGluZyA9IGxhdGVzdFZlcnNpb24sCiAgICAgICAgICAgICAgICApCiAgICAgICAgICAgIH0gZWxzZSB7CiAgICAgICAgICAgICAgICBTdGFnZUJ1dHRvbigKICAgICAgICAgICAgICAgICAgICBzdHJpbmdSZXNvdXJjZShSLnN0cmluZy55b3V0dWJlX3BhZ2VfY2hlY2tfdXBkYXRlcyksCiAgICAgICAgICAgICAgICAgICAgb25DbGljayA9IHsgY2hlY2tGb3JVcGRhdGUoKSB9LAogICAgICAgICAgICAgICAgICAgIGljb24gPSBTdHViZWJveEljb24uUkVGUkVTSCwKICAgICAgICAgICAgICAgICkKICAgICAgICAgICAgfQogICAgICAgIH0KICAgICAgICB2YWwgc2hvd25TdGF0dXMgPSBpZiAoYnVzeSAmJiBwcm9ncmVzcyA+PSAwKSBTdHJpbmcuZm9ybWF0KGRvd25sb2FkaW5nRm10LCBwcm9ncmVzcykgZWxzZSBzdGF0dXMKICAgICAgICBpZiAoc2hvd25TdGF0dXMgIT0gbnVsbCkgewogICAgICAgICAgICBUZXh0KAogICAgICAgICAgICAgICAgc2hvd25TdGF0dXMsCiAgICAgICAgICAgICAgICBzdHlsZSA9IHN0YWdlVGV4dCgxNywgNTAwKSwKICAgICAgICAgICAgICAgIGNvbG9yID0gU3RhZ2VDb2xvcnMuRGltLAogICAgICAgICAgICAgICAgbWF4TGluZXMgPSAxLAogICAgICAgICAgICAgICAgb3ZlcmZsb3cgPSBUZXh0T3ZlcmZsb3cuRWxsaXBzaXMsCiAgICAgICAgICAgICAgICBtb2RpZmllciA9IE1vZGlmaWVyLnBhZGRpbmcodG9wID0gMTgubXB4KSwKICAgICAgICAgICAgKQogICAgICAgIH0KICAgIH0KfQo="
 }
]


def main():
    check = "--check" in sys.argv
    root = Path(".")
    pending = {}
    pending_bytes = {}
    for op in OPS:
        p = root / op["file"]
        if op["op"] == "writeBytes":
            data = base64.b64decode(op["contentBase64"])
            if p.is_file():
                if p.read_bytes() == data:
                    continue
                if not op.get("overwrite"):
                    print(f"EXISTS DIFFERENT {p}")
                    return 1
            pending_bytes[str(p)] = data
            continue
        s = pending.get(str(p))
        if s is None:
            if not p.is_file():
                print(f"MISSING {p}")
                return 1
            s = p.read_text(encoding="utf-8")
        if op["op"] == "append":
            if op["content"] in s:
                continue
            pending[str(p)] = s + ("" if s.endswith("\n") else "\n") + op["content"]
            continue
        if op["new"] and op["new"] in s:
            continue
        if not op["new"] and op["old"] not in s:
            continue
        n = s.count(op["old"])
        expected = op.get("expect", 1)
        if n != expected:
            print(f"ANCHOR MISMATCH ({n}x) in {p}:\n{op['old'][:120]}")
            return 1
        pending[str(p)] = s.replace(op["old"], op["new"])
    for path, s in pending.items():
        print(("CHECK OK " if check else "PATCHED ") + path)
        if not check:
            out = Path(path)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(s, encoding="utf-8")
    for path, data in pending_bytes.items():
        print(("CHECK OK " if check else "PATCHED ") + path)
        if not check:
            out = Path(path)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(data)
    if not pending and not pending_bytes:
        print("already applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
