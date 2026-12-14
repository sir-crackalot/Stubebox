#!/usr/bin/env python3
"""Stubebox (App): Single-Master-Profil + Gedenk-Banner.

Im Stubebox-Root ausfuehren: python3 apply_app_master_profile.py
Bricht mit Exit 1, wenn ein Muster nicht gefunden wird.

Aendert:
- App-Start: kein "Willkommen bei Stubebox", kein Disclaimer (keine-Playlist-Hinweis),
  keine Profil-Erstellung. Nach der Display-Groesse wird still ein einziges "Master"-Profil
  angelegt (Neustart mitten im Wizard findet es wieder), dann geht es zur Playlist-Seite.
- Profil-Gate: kein "Profil hinzufuegen" mehr (nur noch Master).
- Einstellungen > Profil: keine "Profil hinzufuegen"-Zeile mehr; Master bleibt
  editierbar (Name, Avatar, Kids, PIN zum Sperren/Entsperren von Inhalten).
- Menueleiste (breit): statt Avatar+Name das Gedenk-Bild (Micha / Gatekeeper).

Voraussetzung: app/src/main/res/drawable-nodpi/micha_memorial.png muss existieren
(per curl aus dem Chat herunterladen, siehe Anleitung).
"""
import sys
from pathlib import Path

ROOT = Path.cwd()
EDITS = []

def edit(rel, old, new):
    EDITS.append((rel, old, new))

REQUIRED = [
    "app/src/main/res/drawable-nodpi/micha_memorial.png",
]

SW = "app/src/main/java/de/stubebox/tv/features/setup/SetupWizard.kt"
SVM = "app/src/main/java/de/stubebox/tv/features/setup/SetupViewModel.kt"
MA = "app/src/main/java/de/stubebox/tv/MainActivity.kt"
PG = "app/src/main/java/de/stubebox/tv/features/profiles/ProfileGate.kt"
PSR = "app/src/main/java/de/stubebox/tv/features/settings/ProfileSettingsRows.kt"
RAIL = "app/src/main/java/de/stubebox/tv/features/shell/components/StageRail.kt"
STR = "app/src/main/res/values/strings.xml"

# ---- 0) App-String fuer den Master-Namen ----
edit(STR,
"""    <string name="content_vod_position_count">%1$s / %2$s</string>
</resources>
""",
"""    <string name="content_vod_position_count">%1$s / %2$s</string>
    <string name="master_profile_name">Master</string>
</resources>
""")

# ---- 1) SetupWizard: Schritte streichen ----
edit(SW,
"""private enum class Step { WELCOME, DISPLAY_SIZE, DISCLAIMER, SETUP_CHOICE, SYNC_DEVICE, CREATE_PROFILE, ADD_CONTENT, ADD_SOURCE_REMOTE, ADD_SOURCE, IMPORTING, EXISTING, IMPORT_BACKUP_CHOOSER, IMPORT_BACKUP_REMOTE, IMPORT_BACKUP }
""",
"""private enum class Step { DISPLAY_SIZE, CREATE_PROFILE, ADD_CONTENT, ADD_SOURCE_REMOTE, ADD_SOURCE, IMPORTING, EXISTING, IMPORT_BACKUP_CHOOSER, IMPORT_BACKUP_REMOTE, IMPORT_BACKUP }
""")

edit(SW,
"""/**
 * Onboarding for one profile. [firstRun] shows language/welcome/disclaimer; otherwise it
 * starts at profile creation (used by "Add profile"). [onDone] receives the newly active profile id and
 * enters the app; [onCancel] backs out (to the gate). Every step is a [WizardFrame]; adding a playlist
 * reuses the Settings › Add a source pages.
 */""",
"""/**
 * Onboarding for the single Master profile. [firstRun] starts at the display-size step, creates
 * Master silently, then goes to the playlist step; otherwise it starts at profile creation
 * (recovery for a stale active id). [onDone] receives the newly active profile id and enters
 * the app; [onCancel] backs out (to the gate). Every step is a [WizardFrame]; adding a playlist
 * reuses the Settings › Add a source pages.
 */""")

edit(SW,
"""    val defaultPortalName = stringResource(R.string.setup_default_portal)
    var step by rememberSaveable(firstRun) { mutableStateOf(if (firstRun) Step.WELCOME else Step.CREATE_PROFILE) }
""",
"""    val defaultPortalName = stringResource(R.string.setup_default_portal)
    val masterProfileName = stringResource(R.string.master_profile_name)
    var step by rememberSaveable(firstRun) { mutableStateOf(if (firstRun) Step.DISPLAY_SIZE else Step.CREATE_PROFILE) }
    // Guards the silent Master creation against a double-tap on Continue.
    var creatingMaster by remember { mutableStateOf(false) }
    val wizardScope = rememberCoroutineScope()
""")

edit(SW,
"""            Step.WELCOME -> WelcomeStep(onNext = { step = Step.DISPLAY_SIZE })
            // Before the disclaimer, which is the first screen with a paragraph of real text on it:
            // if the interface is too small to read, that is the screen it first hurts on.
            Step.DISPLAY_SIZE -> DisplaySizeStep(onNext = { step = Step.DISCLAIMER }, onBack = { step = Step.WELCOME })
""",
"""            // Display size first: leaving it creates the single Master profile, so a restart
            // mid-wizard finds it and attaches content to it instead of making a second one.
            Step.DISPLAY_SIZE -> DisplaySizeStep(
                onNext = {
                    if (!creatingMaster) {
                        creatingMaster = true
                        wizardScope.launch { vm.ensureMasterProfile(masterProfileName); step = Step.ADD_CONTENT }
                    }
                },
                onBack = null,
            )
""")

edit(SW,
"""                onBack = { if (firstRun) step = Step.SETUP_CHOICE else onCancel() },
""",
"""                onBack = onCancel,
""")

edit(SW,
"""            Step.DISCLAIMER -> WizardFrame(
                step = WizardStep.DISPLAY,
                title = stringResource(R.string.setup_before_you_start),
                sub = stringResource(R.string.setup_disclaimer),
                back = WizardAction(stringResource(R.string.common_back), { step = Step.DISPLAY_SIZE }),
                next = WizardAction(stringResource(R.string.setup_i_understand), { step = Step.SETUP_CHOICE }, rememberFirstFocus()),
            )
""",
"")

edit(SW,
"""            // First decision: start fresh or bring everything back from a backup (profiles included —
            // no point creating a profile first that the restore would replace).
            Step.SETUP_CHOICE -> {
                val first = rememberFirstFocus()
                WizardFrame(
                    step = WizardStep.PROFILE,
                    title = stringResource(R.string.setup_set_up_stubebox),
                    sub = stringResource(R.string.setup_setup_choice_description),
                    back = WizardAction(stringResource(R.string.common_back), { step = Step.DISCLAIMER }),
                    next = null,
                ) {
                    WizardCards(
                        listOf(
                            WizardCard(StubeboxIcon.PERSON, stringResource(R.string.setup_new_profile), stringResource(R.string.setup_create_profile_add_sources)) { step = Step.CREATE_PROFILE },
                            WizardCard(StubeboxIcon.DOWNLOADS, stringResource(R.string.setup_restore_a_backup), stringResource(R.string.setup_restore_card_line)) {
                                backupOrigin = Step.SETUP_CHOICE; step = Step.IMPORT_BACKUP_CHOOSER
                            },
                            WizardCard(StubeboxIcon.PHONE, stringResource(R.string.setup_sync_device), stringResource(R.string.setup_sync_device_description)) { step = Step.SYNC_DEVICE },
                        ),
                        first,
                    )
                }
            }
""",
"")

edit(SW,
"""            // A sync brings whole profiles with it, exactly as a restored backup does, so it finishes
            // the wizard the same way: hand over with no profile chosen and let MainActivity ask for
            // the PIN of whichever one the user picks.
            Step.SYNC_DEVICE -> SetupLocalSyncScreen(
                onRestored = { onDone(null) },
                onBack = { step = Step.SETUP_CHOICE },
            )
""",
"")

edit(SW,
"""                    step = if (backupOrigin == Step.SETUP_CHOICE) WizardStep.PROFILE else WizardStep.PLAYLIST,
""",
"""                    step = WizardStep.PLAYLIST,
""")

edit(SW,
"""                wizardStep = if (backupOrigin == Step.SETUP_CHOICE) WizardStep.PROFILE else WizardStep.PLAYLIST,
""",
"""                wizardStep = WizardStep.PLAYLIST,
""")

edit(SW,
"""/** Welcome without language choice — fresh installs start in German (see StubeboxApp). */
@Composable
private fun WelcomeStep(onNext: () -> Unit) {
    WizardFrame(
        step = WizardStep.DISPLAY,
        title = stringResource(R.string.setup_welcome_title),
        sub = null,
        back = null,
        next = WizardAction(stringResource(R.string.setup_get_started), onNext, rememberFirstFocus()),
    )
}

""",
"")

edit(SW,
"""import de.stubebox.tv.features.settings.SetupLocalSyncScreen
""",
"")

edit(SW,
"""import androidx.compose.runtime.setValue
""",
"""import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
""")

edit(SW,
"""import androidx.tv.material3.Text
import org.koin.androidx.compose.koinViewModel
""",
"""import androidx.tv.material3.Text
import kotlinx.coroutines.launch
import org.koin.androidx.compose.koinViewModel
""")

# ---- 2) SetupViewModel: Master sicherstellen ----
edit(SVM,
"""    fun createProfile(name: String, avatarId: Int, isKids: Boolean, pin: String?, picture: File?, onCreated: (Long) -> Unit = {}) {
        viewModelScope.launch {
            val id = importer.createProfile(name, avatarId, isKids, pin)
            if (picture != null) profileDao.getById(id)?.let { profiles.setCustomAvatar(it, picture) }
            onCreated(id)
        }
    }
""",
"""    fun createProfile(name: String, avatarId: Int, isKids: Boolean, pin: String?, picture: File?, onCreated: (Long) -> Unit = {}) {
        viewModelScope.launch {
            val id = importer.createProfile(name, avatarId, isKids, pin)
            if (picture != null) profileDao.getById(id)?.let { profiles.setCustomAvatar(it, picture) }
            onCreated(id)
        }
    }

    /**
     * Single-profile mode: returns the Master profile, creating it on a truly fresh install.
     * A restart mid-wizard finds the already-created Master and attaches content to it ([useProfile])
     * instead of creating a second profile.
     */
    suspend fun ensureMasterProfile(name: String): Long {
        profileDao.getAllOnce().firstOrNull()?.let { importer.useProfile(it.id); return it.id }
        return importer.createProfile(name, -1, false, null)
    }
""")

# ---- 3) MainActivity: kein Hinzufuegen mehr ----
edit(MA,
"""            val addingProfile = gateSession.addingProfile
""",
"")

edit(MA,
"""            BackHandler(enabled = switchProfileRequested && !addingProfile) {
""",
"""            BackHandler(enabled = switchProfileRequested) {
""")

edit(MA,
"""                            // Adding a profile from the gate → onboard the new profile.
                            addingProfile -> Onboarding(
                                firstRun = false,
                                onDone = { profileId -> gateSession.completeAddingProfile(profileId) },
                                onCancel = { gateSession.cancelAddingProfile() },
                                modifier = Modifier.fillMaxSize(),
                            )
""",
"")

edit(MA,
"""                            gateRequired && !authenticatedForActiveProfile -> ProfileGate(
                                onEnter = { profileId -> gateSession.authenticateProfile(profileId) },
                                onAddProfile = { gateSession.startAddingProfile() },
                                modifier = Modifier.fillMaxSize(),
                            )
""",
"""                            gateRequired && !authenticatedForActiveProfile -> ProfileGate(
                                onEnter = { profileId -> gateSession.authenticateProfile(profileId) },
                                modifier = Modifier.fillMaxSize(),
                            )
""")

# ---- 4) ProfileGate: Kachel zum Hinzufuegen raus ----
edit(PG,
"""/**
 * The "Who's watching?" launch gate. Shown when more than one profile exists. Picking a
 * profile makes it active (and prompts for a PIN if it's locked); [onEnter] records the selected
 * profile id and proceeds into the shell.
 */
@Composable
fun ProfileGate(onEnter: (Long) -> Unit, onAddProfile: () -> Unit, modifier: Modifier = Modifier) {
""",
"""/**
 * The "Who's watching?" launch gate. Shown for a PIN-locked Master or when more than one
 * profile exists (restored backups). Picking a profile makes it active (and prompts for a PIN
 * if it's locked); [onEnter] records the selected profile id and proceeds into the shell.
 * Profiles can no longer be added here — there is exactly one Master profile.
 */
@Composable
fun ProfileGate(onEnter: (Long) -> Unit, modifier: Modifier = Modifier) {
""")

edit(PG,
"""                item { AddTile(onClick = onAddProfile) }
""",
"")

edit(PG,
"""@Composable
private fun AddTile(onClick: () -> Unit) {
    Column(horizontalAlignment = Alignment.CenterHorizontally) {
        de.stubebox.tv.ui.stage.StageSurface(
            onClick = onClick,
            radius = 24.dp,
            modifier = Modifier.size(132.dp),
            focusStyle = de.stubebox.tv.ui.stage.StageFocus.FX,
            contentAlignment = Alignment.Center,
        ) { _ ->
            Box(
                modifier = Modifier.size(104.dp).clip(CircleShape).background(de.stubebox.tv.ui.theme.StageColors.Ink.copy(alpha = 0.08f)),
                contentAlignment = Alignment.Center,
            ) {
                StubeboxIcon(StubeboxIcon.ADD, tint = de.stubebox.tv.ui.theme.StageColors.Muted, modifier = Modifier.size(40.dp))
            }
        }
        Spacer(Modifier.height(10.dp))
        Text(stringResource(R.string.profiles_add), style = de.stubebox.tv.ui.theme.stageText(32, 600), color = de.stubebox.tv.ui.theme.StageColors.Muted)
    }
}
""",
"")

# ---- 5) Einstellungen: "Profil hinzufuegen" raus ----
edit(PSR,
"""private const val ADD_ROW = -1L

""",
"")

edit(PSR,
"""    val defaultProfileName = stringResource(R.string.profiles_default_name)
""",
"")

edit(PSR,
"""    var creating by remember { mutableStateOf(false) }
""",
"")

edit(PSR,
"""    val addFocus = remember { FocusRequester() }
""",
"")

edit(PSR,
"""    LaunchedEffect(editing, creating, confirmDelete, pinFirst, profiles) {
        if (editing != null || creating || confirmDelete != null || pinFirst != null) return@LaunchedEffect
        val id = returnTo ?: return@LaunchedEffect
        withFrameNanos { }
        val target = rowFocus[id].takeIf { profiles.any { it.id == id } } ?: profiles.lastOrNull()?.let { rowFocus[it.id] } ?: addFocus
        if (id == ADD_ROW) runCatching { addFocus.requestFocus() } else runCatching { target.requestFocus() }
        returnTo = null
    }
""",
"""    LaunchedEffect(editing, confirmDelete, pinFirst, profiles) {
        if (editing != null || confirmDelete != null || pinFirst != null) return@LaunchedEffect
        val id = returnTo ?: return@LaunchedEffect
        withFrameNanos { }
        val target = rowFocus[id].takeIf { profiles.any { it.id == id } } ?: profiles.lastOrNull()?.let { rowFocus[it.id] } ?: return@LaunchedEffect
        runCatching { target.requestFocus() }
        returnTo = null
    }
""")

edit(PSR,
"""    StageSettingRow(
        icon = StubeboxIcon.SPARKLE,
        title = stringResource(R.string.settings_profile_add),
        desc = stringResource(R.string.settings_profile_add_line),
        value = null,
        onClick = { returnTo = ADD_ROW; creating = true },
        help = help,
        modifier = Modifier.focusRequester(addFocus),
    )

""",
"")

edit(PSR,
"""    if (creating) {
        ProfileEditorDialog(
            initial = null,
            onConfirm = { name, avatarId, isKids, pin, picture -> vm.create(name, avatarId, isKids, pin, defaultProfileName, picture); creating = false },
            onDismiss = { creating = false },
            // Names must stay unique (backup restore matches profiles by name).
            takenNames = profiles.map { it.name.trim().lowercase() }.toSet(),
        )
    }
""",
"")

edit(PSR,
"""/**
 * Settings › Profile: the profiles themselves, then Add a profile. OK edits a profile (the profile
 * editor), a held OK offers to delete it while more than one exists. The panel explains
 * profiles as a whole.
 */""",
"""/**
 * Settings › Profile: the single Master profile. OK edits it (the profile editor, including
 * its PIN); a held OK offers to delete it while more than one exists (restored backups).
 * The panel explains profiles as a whole.
 */""")

# ---- 6) Menueleiste: Gedenk-Bild statt Profil ----
edit(RAIL,
"""import androidx.compose.foundation.background
""",
"""import androidx.compose.foundation.Image
import androidx.compose.foundation.background
""")

edit(RAIL,
"""import androidx.compose.ui.layout.layout
""",
"""import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.layout.layout
""")

edit(RAIL,
"""import androidx.compose.ui.res.stringResource
""",
"""import androidx.compose.ui.res.painterResource
import androidx.compose.ui.res.stringResource
""")

edit(RAIL,
"""/**
 * The profile: the 46 px avatar alone in the capsule, avatar + name when open, with "All playlists ·
 * switch ›" under it from Size Wide up ([line]). OK switches profile; a long press changes the avatar.
 */
@Composable
private fun RailProfile(open: Boolean, namesAlpha: () -> Float, name: String, line: String?, avatarId: Int, avatarPath: String, onSwitchProfile: () -> Unit, onPickAvatar: () -> Unit) {
    val a = stageAccent
    val initial = name.trim().take(1).uppercase().ifEmpty { "?" }
""",
"""/**
 * The profile: the 46 px avatar alone in the capsule, the memorial banner when open. OK opens
 * the profile gate (a PIN check when Master is locked); a long press changes the avatar.
 */
@Composable
private fun RailProfile(open: Boolean, namesAlpha: () -> Float, name: String, line: String?, avatarId: Int, avatarPath: String, onSwitchProfile: () -> Unit, onPickAvatar: () -> Unit) {
    val initial = name.trim().take(1).uppercase().ifEmpty { "?" }
""")

edit(RAIL,
"""        Row(
            Modifier.padding(horizontal = 12.mpx),
            horizontalArrangement = Arrangement.spacedBy(14.mpx),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            RailAvatar(initial, avatarId = avatarId, imagePath = avatarPath)
            Column(Modifier.graphicsLayer { alpha = namesAlpha() }) {
                Text(name, style = stageText(19, 700), color = if (focused) a.onAccent else StageColors.Text, maxLines = 1, overflow = TextOverflow.Ellipsis)
                if (line != null) {
                    Text("$line \u203a", style = stageText(15, 400), color = if (focused) a.onAccent else StageColors.Muted, maxLines = 1, overflow = TextOverflow.Ellipsis)
                }
            }
        }
""",
"""        // Memorial for Micha / Gatekeeper in place of the profile name.
        Image(
            painter = painterResource(R.drawable.micha_memorial),
            contentDescription = null,
            modifier = Modifier.fillMaxWidth().padding(horizontal = 12.mpx).graphicsLayer { alpha = namesAlpha() },
            contentScale = ContentScale.FillWidth,
        )
""")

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
    if fails:
        print(f"\n{len(fails)} Stelle(n) fehlgeschlagen - nichts committen.")
        return 1
    print("\nAlle Edits drin.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
