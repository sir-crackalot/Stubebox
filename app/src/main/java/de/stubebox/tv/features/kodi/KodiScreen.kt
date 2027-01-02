package de.stubebox.tv.features.kodi

import androidx.compose.foundation.background
import androidx.compose.foundation.focusGroup
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.focus.FocusRequester
import androidx.compose.ui.focus.focusRequester
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.style.TextOverflow
import androidx.tv.material3.Text
import coil3.compose.AsyncImage
import androidx.activity.compose.BackHandler
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import de.stubebox.tv.R
import de.stubebox.tv.ui.components.StubeboxIcon
import de.stubebox.tv.ui.components.TextInputDialog
import kotlin.math.roundToInt
import de.stubebox.tv.ui.stage.StageFocus
import de.stubebox.tv.ui.stage.StageSurface
import de.stubebox.tv.ui.stage.StageSearchField
import de.stubebox.tv.ui.theme.StageColors
import de.stubebox.tv.ui.theme.stageAccent
import de.stubebox.tv.ui.theme.mpx
import de.stubebox.tv.ui.theme.stageText
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.runtime.collectAsState
import androidx.compose.ui.window.Dialog

/**
 * The Kodi page (More sheet item): switch, settings block, the installed addons as banners,
 * and the official repository index with install buttons. Phase 1a: installing unpacks the
 * addon into the app store; running addons follows with the Python runtime.
 */
class KodiNavState {
    var dirStack: List<KodiDirFrame> = emptyList()
    var settingsAddon: KodiInstalledAddon? = null
    var sectionSettings: Boolean = false
}

@Composable
fun KodiPage(entry: FocusRequester, modifier: Modifier = Modifier, onPlayKodiUrl: (KodiPlayTarget) -> Unit = {}, navState: KodiNavState? = null, bannersOnly: Boolean = false, showLettering: Boolean = false, inlinePreview: (@Composable () -> Unit)? = null) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    var enabled by remember { mutableStateOf(KodiPrefs.enabled(context)) }
    var installed by remember { mutableStateOf<List<KodiInstalledAddon>>(emptyList()) }
    var repo by remember { mutableStateOf<List<KodiRepoAddon>>(emptyList()) }
    var status by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }
    val repoUrl = stringResource(R.string.kodi_repo_url_default)
    var customRepos by remember { mutableStateOf(KodiPrefs.repositories(context)) }
    var repoInput by remember { mutableStateOf(repoUrl) }
    val loadingText = stringResource(R.string.kodi_status_loading)
    val doneText = stringResource(R.string.kodi_status_done)
    val failedText = stringResource(R.string.kodi_status_failed)
    val installingText = stringResource(R.string.kodi_status_installing)
    val separator = stringResource(R.string.content_epg_bits_separator)
    val zipMime = stringResource(R.string.kodi_zip_mime)
    val pythonIdleText = stringResource(R.string.kodi_python_status)
    val pythonReadyText = stringResource(R.string.kodi_python_ready)
    var pythonStatus by remember { mutableStateOf(pythonIdleText) }
    var dirStack by remember { mutableStateOf(navState?.dirStack ?: emptyList()) }
    var dirLoading by remember { mutableStateOf(false) }
    val dirEntry = remember { FocusRequester() }
    var settingsAddon by remember { mutableStateOf(navState?.settingsAddon) }
    var sectionSettings by remember { mutableStateOf(navState?.sectionSettings ?: false) }
    var hiddenIds by remember { mutableStateOf(KodiPrefs.hiddenAddons(context).toSet()) }
    var orderIds by remember { mutableStateOf(KodiPrefs.addonOrder(context)) }
    var settingsEntries by remember { mutableStateOf<List<KodiSettingEntry>>(emptyList()) }
    var settingsValues by remember { mutableStateOf<Map<String, String>>(emptyMap()) }
    var editingSetting by remember { mutableStateOf<KodiSettingEntry?>(null) }
    LaunchedEffect(dirStack, settingsAddon, sectionSettings) {
        navState?.let { holder ->
            holder.dirStack = dirStack
            holder.settingsAddon = settingsAddon
            holder.sectionSettings = sectionSettings
        }
    }
    val settingsEmptyText = stringResource(R.string.kodi_addon_settings_empty)
    val settingsSeparatorText = stringResource(R.string.kodi_estuary_context_separator)
    val settingsLabels = remember(settingsEntries, settingsSeparatorText) {
        kodiSettingDisambiguatedLabels(settingsEntries, settingsSeparatorText)
    }
    val settingsOnText = stringResource(R.string.common_on)
    val settingsOffText = stringResource(R.string.common_off)
    val cannotRunText = stringResource(R.string.kodi_cannot_run)
    val dirEmptyText = stringResource(R.string.kodi_dir_empty)
    val repoBases = (listOf(repoUrl) + customRepos + installed.mapNotNull { it.repoBaseUrl }).map { KodiRepository.normalizeBase(it) }.filter { it.isNotBlank() }.distinct()

    val avInstalled = installed.filter { addon -> addon.isAvPlugin }
    val orderedAvInstalled = if (orderIds.isEmpty()) avInstalled else avInstalled.sortedBy { addon -> orderIds.indexOf(addon.id).takeIf { it >= 0 } ?: orderIds.size }
    val shownInstalled = if (!bannersOnly) installed else orderedAvInstalled.filter { addon -> addon.id !in hiddenIds }
    val zipLauncher = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) {
            busy = true
            status = installingText
            scope.launch {
                try {
                    withContext(Dispatchers.IO) { KodiInstaller.installLocal(context, uri) }
                    installed = withContext(Dispatchers.IO) { KodiStore.installed(context) }
                    status = doneText
                } catch (e: Exception) {
                    status = failedText + separator + (e.message ?: "")
                } finally {
                    busy = false
                }
            }
        }
    }

    LaunchedEffect(Unit) {
        installed = withContext(Dispatchers.IO) { runCatching { KodiStore.installed(context) }.getOrDefault(emptyList()) }
        pythonStatus = withContext(Dispatchers.IO) {
            runCatching { KodiPython.version(context) }.fold(
                onSuccess = { pythonReadyText + separator + it },
                onFailure = { failedText + separator + (it.message ?: it.javaClass.simpleName) },
            )
        }
    }

    fun persistSetting(addon: KodiInstalledAddon, settingId: String, value: String) {
        settingsValues = settingsValues + (settingId to value)
        scope.launch {
            withContext(Dispatchers.IO) {
                runCatching { KodiAddonSettings.saveValue(context, addon, settingId, value) }
            }
        }
    }

    fun openSettingsPage(addon: KodiInstalledAddon) {
        KodiDiagnosticsLog.event(addon.id + " settings opened")
        settingsAddon = addon
        settingsEntries = emptyList()
        settingsValues = emptyMap()
        scope.launch {
            val loaded = withContext(Dispatchers.IO) {
                runCatching { KodiAddonSettings.load(context, addon) }
                    .getOrDefault(Pair(emptyList<KodiSettingEntry>(), emptyMap<String, String>()))
            }
            if (settingsAddon?.id == addon.id) {
                settingsEntries = loaded.first
                settingsValues = loaded.second
            }
        }
    }
    fun runPlugin(addon: KodiInstalledAddon, pluginUrl: String, query: String, frameTitle: String) {
        if (dirLoading) return
        KodiDiagnosticsLog.event(addon.id + " open: " + frameTitle)
        dirLoading = true
        status = loadingText
        scope.launch {
            val outcome = withContext(Dispatchers.IO) {
                runCatching { KodiRunner.run(context, addon, pluginUrl, query, repoBases) }.getOrElse { e ->
                    KodiRunOutcome(errorLine = e.message ?: e.javaClass.simpleName, endedEmpty = true)
                }
            }
            KodiDiagnosticsLog.event(addon.id + " result: items=" + outcome.items.size + " play=" + (outcome.playTarget != null) + " error=" + (outcome.errorLine != null))
            dirLoading = false
            val target = outcome.playTarget
            if (target != null) {
                onPlayKodiUrl(target)
                status = doneText
            } else if (outcome.openSettingsId != null) {
                // The addon still built its main menu before asking for settings
                // (e.g. TLC's first-run settings.xml check). Keep the directory
                // frame behind the settings page so Back returns to the menu.
                dirStack = dirStack + KodiDirFrame(title = frameTitle, addon = addon, items = outcome.items)
                val settingsTarget = installed.firstOrNull { it.id == outcome.openSettingsId } ?: addon
                openSettingsPage(settingsTarget)
                status = doneText
            } else if (outcome.errorLine == null) {
                dirStack = dirStack + KodiDirFrame(title = frameTitle, addon = addon, items = outcome.items)
                status = if (outcome.items.isEmpty()) outcome.note ?: doneText else doneText
            } else {
                status = failedText + separator + outcome.errorLine + (outcome.note?.let { separator + it } ?: String())
            }
        }
    }

    fun launchAddon(addon: KodiInstalledAddon) {
        if (!addon.isPlugin) {
            KodiDiagnosticsLog.event(addon.id + " launch refused: not a plugin")
            status = cannotRunText + separator + addon.name
            return
        }
        runPlugin(addon, "plugin://" + addon.id + '/', String(), addon.name)
    }

    fun queryOf(url: String): String {
        val at = url.indexOf('?')
        return if (at >= 0) url.substring(at) else String()
    }

    fun openItem(frame: KodiDirFrame, item: KodiDirItem) {
        val raw = item.url.trim()
        val url = when {
            raw.startsWith("?") -> "plugin://" + frame.addon.id + "/" + raw
            raw.isEmpty() && item.isFolder -> "plugin://" + frame.addon.id + "/"
            else -> raw
        }
        if (item.isFolder || url.startsWith("plugin://")) {
            runPlugin(frame.addon, url, queryOf(url), item.label)
        } else {
            onPlayKodiUrl(KodiRunner.directTarget(url, item.label))
        }
    }

    // queryOf moved above openItem (1b.1.3)
    BackHandler(enabled = dirStack.isNotEmpty() || settingsAddon != null || sectionSettings) {
        if (settingsAddon != null) settingsAddon = null else if (sectionSettings) sectionSettings = false else dirStack = dirStack.dropLast(1)
    }

    LaunchedEffect(dirStack, settingsAddon, sectionSettings) {
        if (dirStack.isNotEmpty() || settingsAddon != null || sectionSettings) {
            runCatching { dirEntry.requestFocus() }
        }
    }

    val selectRequest by KodiDialogBridge.pending.collectAsState()
    val shownSelect = selectRequest
    if (shownSelect != null) {
        KodiSelectDialog(request = shownSelect, onAnswer = { value -> KodiDialogBridge.answer(shownSelect, value) })
    }
    val multiRequest by KodiDialogBridge.pendingMulti.collectAsState()
    val shownMulti = multiRequest
    if (shownMulti != null) {
        KodiMultiSelectDialog(request = shownMulti, onAnswer = { value -> KodiDialogBridge.answerMulti(shownMulti, value) })
    }
    val textRequest by KodiDialogBridge.pendingText.collectAsState()
    val shownText = textRequest
    if (shownText != null) {
        val textTitle = if (shownText.heading.isNotBlank()) shownText.heading else shownText.defaultText
        TextInputDialog(
            title = textTitle,
            initial = shownText.defaultText,
            onConfirm = { value -> KodiDialogBridge.answerText(shownText, value, true) },
            onDismiss = { KodiDialogBridge.answerText(shownText, String(), false) },
        )
    }
    val editing = editingSetting
    if (editing != null) {
        TextInputDialog(
            title = settingsLabels[editing.id] ?: editing.label,
            initial = settingsValues[editing.id].orEmpty(),
            onConfirm = { value ->
                val currentAddon = settingsAddon
                if (currentAddon != null) persistSetting(currentAddon, editing.id, value)
                editingSetting = null
            },
            onDismiss = { editingSetting = null },
        )
    }
    Column(modifier.offset(y = (-64).mpx).widthIn(max = 1140.mpx).fillMaxSize().focusGroup()) {
        if (!bannersOnly) {
            Text(stringResource(R.string.kodi_title), style = stageText(34, 800), color = StageColors.Text, maxLines = 1, overflow = TextOverflow.Ellipsis)
        }
        if (bannersOnly) {
            // Header slot like in the Movies window: the docked stream sits here, the
            // lettering overlay takes the same spot when idle, content below never moves.
            Box(Modifier.fillMaxWidth().height(454.mpx).padding(start = 64.mpx, top = 184.mpx)) {
                val slotPreview = inlinePreview
                if (slotPreview != null) slotPreview()
                if (dirStack.isEmpty() && settingsAddon == null && !sectionSettings) {
                    StageSurface(
                        onClick = { sectionSettings = true },
                        radius = 16.mpx,
                        modifier = Modifier.align(Alignment.TopEnd),
                        focusStyle = StageFocus.FX,
                        idle = Modifier.background(StageColors.ControlFill, RoundedCornerShape(16.mpx)),
                    ) { focused ->
                        Row(Modifier.height(56.mpx).padding(horizontal = 18.mpx), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.mpx)) {
                            StubeboxIcon(StubeboxIcon.SETTINGS, if (focused) StageColors.Text else StageColors.Muted, Modifier.size(26.mpx))
                            Text(stringResource(R.string.kodi_page_settings_title), style = stageText(17, 600), color = if (focused) StageColors.Text else StageColors.Muted, maxLines = 1, overflow = TextOverflow.Ellipsis)
                        }
                    }
                }
            }
        }
        if (bannersOnly && status.isNotBlank()) {
            Text(status, style = stageText(16, 500), color = StageColors.Dim, maxLines = 1, overflow = TextOverflow.Ellipsis, modifier = Modifier.padding(top = 6.mpx))
        }
        val frame = dirStack.lastOrNull()
        val settingsTarget = settingsAddon
        if (settingsTarget != null) {
            KodiEstuarySettingsList(
                addon = settingsTarget,
                entries = settingsEntries,
                values = settingsValues,
                entry = dirEntry,
                emptyText = settingsEmptyText,
                onText = settingsOnText,
                offText = settingsOffText,
                onValue = { settingId, value -> persistSetting(settingsTarget, settingId, value) },
                onAction = { setting ->
                    val actionUrl = KodiAddonSettings.actionPluginUrl(setting.actionUrl, settingsTarget.id)
                    if (actionUrl.isNotBlank()) {
                        settingsAddon = null
                        runPlugin(settingsTarget, actionUrl, queryOf(actionUrl), setting.label)
                    }
                },
                onEditText = { setting -> editingSetting = setting },
                onBack = { settingsAddon = null },
            )
        } else if (bannersOnly && sectionSettings) {
            KodiSectionSettingsList(
                addons = orderedAvInstalled,
                hiddenIds = hiddenIds,
                entry = dirEntry,
                emptyText = stringResource(R.string.kodi_section_empty),
                onToggle = { addon ->
                    hiddenIds = if (addon.id in hiddenIds) hiddenIds - addon.id else hiddenIds + addon.id
                    KodiPrefs.setHiddenAddons(context, hiddenIds.toList())
                },
                onMove = { addon, delta ->
                    val order = orderedAvInstalled.map { it.id }.toMutableList()
                    val from = order.indexOf(addon.id)
                    if (from >= 0) {
                        val to = (from + delta).coerceIn(0, order.lastIndex)
                        if (to != from) {
                            order.removeAt(from)
                            order.add(to, addon.id)
                            orderIds = order
                            KodiPrefs.setAddonOrder(context, orderIds)
                        }
                    }
                },
            )
        } else if (frame != null) {
            KodiDirectoryList(
                frame = frame,
                entry = dirEntry,
                loading = dirLoading,
                emptyText = dirEmptyText,
                loadingText = loadingText,
                onOpen = { item -> openItem(frame, item) },
                shifted = bannersOnly,
            )
        } else {
        LazyColumn(
            Modifier.padding(start = if (bannersOnly) 64.mpx else 0.mpx, top = 22.mpx).weight(1f).fillMaxWidth(),
            contentPadding = PaddingValues(bottom = 40.mpx),
            verticalArrangement = Arrangement.spacedBy(16.mpx),
        ) {
            if (!bannersOnly) {
            item {
                StageSurface(
                    onClick = {
                        enabled = !enabled
                        KodiPrefs.setEnabled(context, enabled)
                    },
                    radius = 18.mpx,
                    modifier = Modifier.fillMaxWidth().focusRequester(entry),
                    focusStyle = StageFocus.FX,
                    idle = Modifier.background(StageColors.ControlFill, RoundedCornerShape(18.mpx)),
                ) { focused ->
                    Row(Modifier.fillMaxWidth().height(64.mpx).padding(horizontal = 20.mpx), verticalAlignment = Alignment.CenterVertically) {
                        Text(stringResource(R.string.kodi_enabled), style = stageText(19, 600), color = if (focused) StageColors.Text else StageColors.Muted, maxLines = 1, overflow = TextOverflow.Ellipsis)
                        Spacer(Modifier.weight(1f))
                        Text(
                            if (enabled) stringResource(R.string.common_on) else stringResource(R.string.common_off),
                            style = stageText(17, 700), color = StageColors.Dim, maxLines = 1,
                        )
                    }
                }
            }
            item { KodiSectionTitle(stringResource(R.string.kodi_settings_title)) }
            items(repoBases) { base ->
                val removable = KodiRepository.normalizeBase(base) != KodiRepository.normalizeBase(repoUrl)
                StageSurface(
                    onClick = {},
                    onLongClick = {
                        if (removable) {
                            customRepos = customRepos.filter { KodiRepository.normalizeBase(it) != KodiRepository.normalizeBase(base) }
                            KodiPrefs.setRepositories(context, customRepos)
                            status = doneText
                        }
                    },
                    radius = 18.mpx,
                    modifier = Modifier.fillMaxWidth(),
                    focusStyle = StageFocus.FX,
                    idle = Modifier.background(StageColors.ControlFill, RoundedCornerShape(18.mpx)),
                    enabled = removable,
                ) { focused ->
                    Row(Modifier.fillMaxWidth().height(64.mpx).padding(horizontal = 20.mpx), verticalAlignment = Alignment.CenterVertically) {
                        Text(base, style = stageText(17, 500), color = if (focused) StageColors.Text else StageColors.Muted, maxLines = 1, overflow = TextOverflow.Ellipsis, modifier = Modifier.weight(1f))
                        if (removable) StubeboxIcon(StubeboxIcon.TRASH, StageColors.Dim, Modifier.size(20.mpx))
                    }
                }
            }
            item {
                StageSearchField(query = repoInput, onQueryChange = { repoInput = it }, placeholder = stringResource(R.string.kodi_repo_add_hint), modifier = Modifier.fillMaxWidth())
            }
            item {
                StageSurface(
                    onClick = {
                        val normalized = KodiRepository.normalizeBase(repoInput)
                        if (normalized.isNotBlank() && !repoBases.contains(normalized)) {
                            customRepos = customRepos + normalized
                            KodiPrefs.setRepositories(context, customRepos)
                            status = doneText
                        }
                    },
                    radius = 18.mpx,
                    modifier = Modifier.fillMaxWidth(),
                    focusStyle = StageFocus.FX,
                    idle = Modifier.background(StageColors.ControlFill, RoundedCornerShape(18.mpx)),
                ) { focused ->
                    Row(Modifier.fillMaxWidth().height(64.mpx).padding(horizontal = 20.mpx), verticalAlignment = Alignment.CenterVertically) {
                        Text(stringResource(R.string.kodi_repo_add), style = stageText(19, 600), color = if (focused) StageColors.Text else StageColors.Muted, maxLines = 1, overflow = TextOverflow.Ellipsis)
                    }
                }
            }
            item {
                Text(
                    stringResource(R.string.kodi_repo_remove_hint), style = stageText(16, 500), color = StageColors.Dim,
                    maxLines = 1, overflow = TextOverflow.Ellipsis, modifier = Modifier.padding(horizontal = 4.mpx),
                )
            }
            item {
                Text(
                    pythonStatus, style = stageText(16, 500), color = StageColors.Dim,
                    maxLines = 1, overflow = TextOverflow.Ellipsis, modifier = Modifier.padding(horizontal = 4.mpx),
                )
            }
            }
            if (!bannersOnly) {
                item { KodiSectionTitle(stringResource(R.string.kodi_installed_title)) }
            }
            if (shownInstalled.isNotEmpty()) {
                item {
                    Text(
                        stringResource(R.string.kodi_addon_settings_hint), style = stageText(16, 500), color = StageColors.Dim,
                        maxLines = 1, overflow = TextOverflow.Ellipsis, modifier = Modifier.padding(horizontal = 4.mpx),
                    )
                }
            }
            if (shownInstalled.isEmpty()) {
                item {
                    Text(
                        stringResource(if (bannersOnly) R.string.kodi_section_empty else R.string.kodi_installed_empty), style = stageText(17, 500), color = StageColors.Muted,
                        modifier = Modifier.padding(horizontal = 4.mpx),
                    )
                }
            } else {
                items(shownInstalled.chunked(if (bannersOnly) 5 else 3)) { row ->
                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(20.mpx)) {
                        row.forEach { addon -> KodiBannerCard(addon, Modifier.weight(1f), onOpen = { launchAddon(addon) }, onSettings = { openSettingsPage(addon) }, entry = if (bannersOnly && shownInstalled.firstOrNull()?.id == addon.id) entry else null) }
                        repeat((if (bannersOnly) 5 else 3) - row.size) { Spacer(Modifier.weight(1f)) }
                    }
                }
            if (!bannersOnly) {
                item {
                    StageSurface(
                        onClick = {
                            scope.launch {
                                withContext(Dispatchers.IO) { KodiStore.clearInstalled(context) }
                                installed = emptyList()
                                status = doneText
                            }
                        },
                        radius = 18.mpx,
                        modifier = Modifier.fillMaxWidth(),
                        focusStyle = StageFocus.FX,
                        idle = Modifier.background(StageColors.ControlFill, RoundedCornerShape(18.mpx)),
                    ) { focused ->
                        Row(Modifier.fillMaxWidth().height(60.mpx).padding(horizontal = 20.mpx), verticalAlignment = Alignment.CenterVertically) {
                            StubeboxIcon(StubeboxIcon.WARNING, stageAccent.accent, Modifier.padding(end = 10.mpx).size(22.mpx))
                            Text(stringResource(R.string.kodi_clear_addons), style = stageText(19, 600), color = if (focused) StageColors.Text else StageColors.Muted, maxLines = 1, overflow = TextOverflow.Ellipsis)
                        }
                    }
                }
            }
            }
            if (!bannersOnly) {
            item {
                StageSurface(
                    onClick = { if (!busy) zipLauncher.launch(arrayOf(zipMime)) },
                    radius = 18.mpx,
                    modifier = Modifier.fillMaxWidth(),
                    focusStyle = StageFocus.FX,
                    idle = Modifier.background(StageColors.ControlFill, RoundedCornerShape(18.mpx)),
                    enabled = !busy,
                ) { focused ->
                    Row(Modifier.fillMaxWidth().height(64.mpx).padding(horizontal = 20.mpx), verticalAlignment = Alignment.CenterVertically) {
                        Text(stringResource(R.string.kodi_install_from_zip), style = stageText(19, 600), color = if (focused) StageColors.Text else StageColors.Muted, maxLines = 1, overflow = TextOverflow.Ellipsis)
                    }
                }
            }
            item { KodiSectionTitle(stringResource(R.string.kodi_repo_title)) }
            item {
                StageSurface(
                    onClick = {
                        if (!busy) {
                            busy = true
                            status = loadingText
                            scope.launch {
                                try {
                                    repo = withContext(Dispatchers.IO) {
                                        repoBases.flatMap { base -> runCatching { KodiRepository.fetchIndex(base) }.getOrDefault(emptyList()) }
                                            .filter { !it.isModule }
                                            .distinctBy { it.id + it.sourceBaseUrl + it.version }
                                    }
                                    status = doneText
                                } catch (e: Exception) {
                                    status = failedText + separator + (e.message ?: "")
                                } finally {
                                    busy = false
                                }
                            }
                        }
                    },
                    radius = 18.mpx,
                    modifier = Modifier.fillMaxWidth(),
                    focusStyle = StageFocus.FX,
                    idle = Modifier.background(StageColors.ControlFill, RoundedCornerShape(18.mpx)),
                    enabled = !busy,
                ) { focused ->
                    Row(Modifier.fillMaxWidth().height(64.mpx).padding(horizontal = 20.mpx), verticalAlignment = Alignment.CenterVertically) {
                        Text(stringResource(R.string.kodi_load_repo), style = stageText(19, 600), color = if (focused) StageColors.Text else StageColors.Muted, maxLines = 1, overflow = TextOverflow.Ellipsis)
                        Spacer(Modifier.weight(1f))
                        Text(if (busy) loadingText else repo.size.toString(), style = stageText(17, 700), color = StageColors.Dim, maxLines = 1)
                    }
                }
            }
            if (status.isNotBlank()) {
                item {
                    Text(
                        status, style = stageText(16, 500), color = StageColors.Dim,
                        maxLines = 1, overflow = TextOverflow.Ellipsis, modifier = Modifier.padding(horizontal = 4.mpx),
                    )
                }
            }
            items(repo) { repoAddon ->
                val isInstalled = installed.any { it.id == repoAddon.id }
                StageSurface(
                    onClick = {
                        busy = true
                        status = installingText + separator + repoAddon.name
                        scope.launch {
                            try {
                                withContext(Dispatchers.IO) { KodiInstaller.install(context, repoAddon, repoAddon.sourceBaseUrl.ifBlank { repoUrl }) }
                                installed = withContext(Dispatchers.IO) { KodiStore.installed(context) }
                                status = doneText
                            } catch (e: Exception) {
                                status = failedText + separator + (e.message ?: "")
                            } finally {
                                busy = false
                            }
                        }
                    },
                    radius = 18.mpx,
                    modifier = Modifier.fillMaxWidth(),
                    focusStyle = StageFocus.FX,
                    idle = Modifier.background(StageColors.ControlFill, RoundedCornerShape(18.mpx)),
                    enabled = !isInstalled && !busy,
                ) { focused ->
                    Row(Modifier.fillMaxWidth().height(64.mpx).padding(horizontal = 20.mpx), verticalAlignment = Alignment.CenterVertically) {
                        Text(repoAddon.name, style = stageText(19, 600), color = if (focused) StageColors.Text else StageColors.Muted, maxLines = 1, overflow = TextOverflow.Ellipsis, modifier = Modifier.weight(1f))
                        Text(repoAddon.version, style = stageText(16, 500), color = StageColors.Dim, maxLines = 1, modifier = Modifier.padding(horizontal = 16.mpx))
                        Text(
                            if (isInstalled) stringResource(R.string.kodi_installed_badge) else stringResource(R.string.kodi_install),
                            style = stageText(17, 700), color = StageColors.Dim, maxLines = 1,
                        )
                    }
                }
            }
            }
        }
    }
}
    if (showLettering && dirStack.isEmpty() && settingsAddon == null && !sectionSettings) {
        Box(Modifier.offset(x = 64.mpx, y = 120.mpx).width(480.mpx).aspectRatio(16f / 9f).clip(RoundedCornerShape(28.mpx)).background(StageColors.GlassOff), contentAlignment = Alignment.Center) {
            androidx.compose.foundation.Image(painter = androidx.compose.ui.res.painterResource(R.drawable.kodi_logo), contentDescription = null, modifier = Modifier.size(210.mpx), colorFilter = androidx.compose.ui.graphics.ColorFilter.tint(StageColors.Muted))
            Text(stringResource(R.string.kodi_title), style = stageText(54, 800), color = StageColors.Text, maxLines = 1)
        }
    }
    if (dirLoading) {
        Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
            Row(Modifier.clip(RoundedCornerShape(18.mpx)).background(StageColors.GlassOff).padding(horizontal = 24.mpx, vertical = 18.mpx), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(16.mpx)) {
                var angle by remember { mutableStateOf(0f) }
                LaunchedEffect(Unit) {
                    while (true) {
                        kotlinx.coroutines.delay(50)
                        angle = (angle + 18f) % 360f
                    }
                }
                val spinnerColor = stageAccent.accent
                androidx.compose.foundation.Canvas(Modifier.size(30.mpx)) {
                    drawArc(color = spinnerColor, startAngle = angle, sweepAngle = 270f, useCenter = false, style = androidx.compose.ui.graphics.drawscope.Stroke(width = 4.mpx.toPx(), cap = androidx.compose.ui.graphics.StrokeCap.Round))
                }
                Text(loadingText, style = stageText(19, 600), color = StageColors.Text, maxLines = 1, overflow = TextOverflow.Ellipsis)
            }
        }
    }
}


public data class KodiDirFrame(val title: String, val addon: KodiInstalledAddon, val items: List<KodiDirItem>)

@Composable
private fun KodiDirectoryList(
    frame: KodiDirFrame,
    entry: FocusRequester,
    loading: Boolean,
    emptyText: String,
    loadingText: String,
    onOpen: (KodiDirItem) -> Unit,
    shifted: Boolean = false,
) {
    Column(Modifier.padding(start = if (shifted) 64.mpx else 0.mpx, top = 22.mpx).fillMaxSize()) {
        Text(frame.title, style = stageText(22, 800), color = StageColors.Text, maxLines = 1, overflow = TextOverflow.Ellipsis, modifier = Modifier.padding(bottom = 12.mpx))
        LazyColumn(
            Modifier.weight(1f).fillMaxWidth(),
            contentPadding = PaddingValues(bottom = 40.mpx),
            verticalArrangement = Arrangement.spacedBy(12.mpx),
        ) {
            if (loading) {
                item {
                    Text(loadingText, style = stageText(17, 500), color = StageColors.Muted, modifier = Modifier.padding(horizontal = 4.mpx))
                }
            }
            if (frame.items.isEmpty() && !loading) {
                item {
                    Text(emptyText, style = stageText(17, 500), color = StageColors.Muted, modifier = Modifier.padding(horizontal = 4.mpx))
                }
            }
            itemsIndexed(frame.items) { index, item ->
                StageSurface(
                    onClick = { onOpen(item) },
                    radius = 18.mpx,
                    modifier = Modifier.fillMaxWidth().then(if (index == 0) Modifier.focusRequester(entry) else Modifier),
                    focusStyle = StageFocus.FX,
                    idle = Modifier.background(StageColors.ControlFill, RoundedCornerShape(18.mpx)),
                ) { focused ->
                    Row(Modifier.fillMaxWidth().height(64.mpx).padding(horizontal = 16.mpx), verticalAlignment = Alignment.CenterVertically) {
                        Box(Modifier.width(84.mpx).height(47.mpx).clip(RoundedCornerShape(8.mpx))) {
                            if (!item.thumb.isNullOrBlank()) {
                                AsyncImage(model = item.thumb, contentDescription = null, contentScale = ContentScale.Crop, modifier = Modifier.fillMaxSize())
                            } else {
                                Box(Modifier.fillMaxSize().background(StageColors.ControlFill))
                            }
                        }
                        Column(Modifier.padding(start = 16.mpx).weight(1f)) {
                            Text(item.label, style = stageText(19, 600), color = if (focused) StageColors.Text else StageColors.Muted, maxLines = 1, overflow = TextOverflow.Ellipsis)
                            if (item.label2.isNotBlank()) {
                                Text(item.label2, style = stageText(15, 500), color = StageColors.Dim, maxLines = 1, overflow = TextOverflow.Ellipsis)
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
fun KodiSectionTitle(text: String) {
    Text(text, style = stageText(22, 800), color = StageColors.Text, maxLines = 1, overflow = TextOverflow.Ellipsis, modifier = Modifier.padding(top = 10.mpx))
}

@Composable
private fun KodiBannerCard(addon: KodiInstalledAddon, modifier: Modifier = Modifier, onOpen: () -> Unit = {}, onSettings: () -> Unit = {}, entry: FocusRequester? = null) {
    StageSurface(
        onClick = onOpen,
        onLongClick = onSettings,
        radius = 18.mpx,
        modifier = if (entry != null) modifier.focusRequester(entry) else modifier,
        focusStyle = StageFocus.POSTER,
        idle = Modifier.background(StageColors.ControlFill, RoundedCornerShape(18.mpx)),
    ) { focused ->
        Column {
            Box(Modifier.fillMaxWidth().aspectRatio(16f / 9f).clip(RoundedCornerShape(topStart = 18.mpx, topEnd = 18.mpx))) {
                val art = addon.fanartFile ?: addon.iconFile
                if (art != null) {
                    AsyncImage(model = art, contentDescription = null, contentScale = ContentScale.Crop, modifier = Modifier.fillMaxSize())
                } else {
                    Box(Modifier.fillMaxSize().background(StageColors.ControlFill), contentAlignment = Alignment.Center) {
                        StubeboxIcon(StubeboxIcon.GRID, StageColors.Muted, Modifier.size(44.mpx))
                    }
                }
            }
            Text(
                addon.name, style = stageText(17, 700), color = if (focused) StageColors.Text else StageColors.Muted,
                maxLines = 1, overflow = TextOverflow.Ellipsis, modifier = Modifier.padding(start = 12.mpx, end = 12.mpx, top = 10.mpx),
            )
            Text(
                addon.version, style = stageText(14, 500), color = StageColors.Dim,
                maxLines = 1, overflow = TextOverflow.Ellipsis, modifier = Modifier.padding(start = 12.mpx, end = 12.mpx, bottom = 10.mpx),
            )
        }
    }
}

internal fun kodiSettingCurrent(entry: KodiSettingEntry, values: Map<String, String>): String =
    values[entry.id] ?: entry.defaultValue

internal fun kodiSettingBool(text: String): Boolean =
    text.trim().equals("true", true) || text.trim() == "1"

internal fun kodiSettingEnumIndex(entry: KodiSettingEntry, current: String): Int {
    val direct = entry.enumValues.indexOf(current)
    if (direct >= 0) return direct
    val asIndex = current.toIntOrNull()
    if (asIndex != null && asIndex in entry.enumLabels.indices) return asIndex
    return entry.enumLabels.indexOf(current)
}

internal fun kodiSettingEnumLabel(entry: KodiSettingEntry, current: String): String {
    val index = kodiSettingEnumIndex(entry, current)
    return if (index >= 0 && index < entry.enumLabels.size) entry.enumLabels[index] else current
}

internal fun kodiSettingCycleEnum(entry: KodiSettingEntry, current: String, direction: Int): String {
    if (entry.enumValues.isEmpty()) return current
    val index = kodiSettingEnumIndex(entry, current)
    if (index < 0) return if (direction > 0) entry.enumValues.first() else entry.enumValues.last()
    val size = entry.enumValues.size
    val next = (((index + direction) % size) + size) % size
    return entry.enumValues[next]
}

internal fun kodiSettingCycleNumber(entry: KodiSettingEntry, current: String, direction: Int): String {
    val parsed = current.toDoubleOrNull() ?: entry.defaultValue.toDoubleOrNull() ?: entry.minimum
    var next = parsed + direction * entry.step
    if (next > entry.maximum) next = entry.minimum
    if (next < entry.minimum) next = entry.maximum
    return if (entry.integer) {
        next.roundToInt().toString()
    } else {
        next.toString().trimEnd('0').trimEnd('.')
    }
}

private fun kodiSettingDisplay(entry: KodiSettingEntry, values: Map<String, String>, onText: String, offText: String): String {
    val current = kodiSettingCurrent(entry, values)
    return when (entry.type) {
        KodiAddonSettings.TYPE_BOOL -> if (kodiSettingBool(current)) onText else offText
        KodiAddonSettings.TYPE_ENUM -> kodiSettingEnumLabel(entry, current)
        else -> current
    }
}

@Composable
private fun KodiSelectDialog(request: KodiSelectRequest, onAnswer: (Int) -> Unit) {
    val focusers = remember(request) { List(request.options.size) { FocusRequester() } }
    val startIndex = if (request.preselect in request.options.indices) request.preselect else 0
    val listState = rememberLazyListState(initialFirstVisibleItemIndex = startIndex)
    LaunchedEffect(request) {
        if (focusers.isNotEmpty()) runCatching { focusers[startIndex].requestFocus() }
    }
    Dialog(onDismissRequest = { onAnswer(-1) }) {
        Column(
            Modifier.widthIn(min = 520.mpx, max = 760.mpx).clip(RoundedCornerShape(18.mpx)).background(StageColors.GlassOff).padding(20.mpx),
        ) {
            if (request.heading.isNotBlank()) {
                Text(request.heading, style = stageText(20, 700), color = StageColors.Text, maxLines = 2, overflow = TextOverflow.Ellipsis, modifier = Modifier.padding(bottom = 14.mpx))
            }
            LazyColumn(
                state = listState,
                modifier = Modifier.heightIn(max = 420.mpx).fillMaxWidth(),
                verticalArrangement = Arrangement.spacedBy(10.mpx),
            ) {
                itemsIndexed(request.options) { index, option ->
                    StageSurface(
                        onClick = { onAnswer(index) },
                        radius = 14.mpx,
                        modifier = Modifier.fillMaxWidth().focusRequester(focusers[index]),
                        focusStyle = StageFocus.FX,
                        idle = Modifier.background(StageColors.ControlFill, RoundedCornerShape(14.mpx)),
                    ) { focused ->
                        Row(Modifier.fillMaxWidth().height(56.mpx).padding(horizontal = 16.mpx), verticalAlignment = Alignment.CenterVertically) {
                            Text(option, style = stageText(17, 600), color = if (focused) StageColors.Text else StageColors.Muted, maxLines = 1, overflow = TextOverflow.Ellipsis)
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun KodiMultiSelectDialog(request: KodiMultiSelectRequest, onAnswer: (List<Int>) -> Unit) {
    var checked by remember(request) { mutableStateOf(request.preselect.filter { it in request.options.indices }.toSet()) }
    val focusers = remember(request) { List(request.options.size) { FocusRequester() } }
    val okFocus = remember(request) { FocusRequester() }
    val listState = rememberLazyListState()
    val accent = stageAccent.accent
    LaunchedEffect(request) {
        if (focusers.isNotEmpty()) runCatching { focusers[0].requestFocus() } else runCatching { okFocus.requestFocus() }
    }
    Dialog(onDismissRequest = { onAnswer(emptyList()) }) {
        Column(
            Modifier.widthIn(min = 520.mpx, max = 760.mpx).clip(RoundedCornerShape(18.mpx)).background(StageColors.GlassOff).padding(20.mpx),
        ) {
            if (request.heading.isNotBlank()) {
                Text(request.heading, style = stageText(20, 700), color = StageColors.Text, maxLines = 2, overflow = TextOverflow.Ellipsis, modifier = Modifier.padding(bottom = 14.mpx))
            }
            LazyColumn(
                state = listState,
                modifier = Modifier.heightIn(max = 420.mpx).fillMaxWidth(),
                verticalArrangement = Arrangement.spacedBy(10.mpx),
            ) {
                itemsIndexed(request.options) { index, option ->
                    val isChecked = index in checked
                    StageSurface(
                        onClick = { checked = if (isChecked) checked - index else checked + index },
                        radius = 14.mpx,
                        modifier = Modifier.fillMaxWidth().focusRequester(focusers[index]),
                        focusStyle = StageFocus.FX,
                        idle = Modifier.background(StageColors.ControlFill, RoundedCornerShape(14.mpx)),
                    ) { focused ->
                        Row(Modifier.fillMaxWidth().height(56.mpx).padding(horizontal = 16.mpx), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(14.mpx)) {
                            Box(Modifier.size(26.mpx).clip(RoundedCornerShape(6.mpx)).background(if (isChecked) accent else StageColors.ControlFill))
                            Text(option, style = stageText(17, 600), color = if (focused) StageColors.Text else StageColors.Muted, maxLines = 1, overflow = TextOverflow.Ellipsis)
                        }
                    }
                }
            }
            Row(Modifier.fillMaxWidth().padding(top = 16.mpx), horizontalArrangement = Arrangement.spacedBy(12.mpx)) {
                de.stubebox.tv.ui.stage.StageButton(stringResource(R.string.common_cancel), onClick = { onAnswer(emptyList()) }, height = 56.mpx, textSize = 19)
                de.stubebox.tv.ui.stage.StageButton(stringResource(R.string.common_done), onClick = { onAnswer(checked.sorted()) }, height = 56.mpx, textSize = 19, modifier = Modifier.focusRequester(okFocus))
            }
        }
    }
}

@Composable
private fun KodiSectionSettingsList(
    addons: List<KodiInstalledAddon>,
    hiddenIds: Set<String>,
    entry: FocusRequester,
    emptyText: String,
    onToggle: (KodiInstalledAddon) -> Unit,
    onMove: (KodiInstalledAddon, Int) -> Unit,
) {
    Column(Modifier.padding(top = 22.mpx).fillMaxSize()) {
        Text(stringResource(R.string.kodi_page_settings_title), style = stageText(22, 800), color = StageColors.Text, maxLines = 1, overflow = TextOverflow.Ellipsis, modifier = Modifier.padding(bottom = 12.mpx))
        LazyColumn(
            Modifier.weight(1f).fillMaxWidth(),
            contentPadding = PaddingValues(bottom = 40.mpx),
            verticalArrangement = Arrangement.spacedBy(12.mpx),
        ) {
            if (addons.isEmpty()) {
                item {
                    Text(emptyText, style = stageText(17, 500), color = StageColors.Muted, modifier = Modifier.padding(horizontal = 4.mpx))
                }
            }
            itemsIndexed(addons) { index, addon ->
                val visible = addon.id !in hiddenIds
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(12.mpx), verticalAlignment = Alignment.CenterVertically) {
                    StageSurface(
                        onClick = { onToggle(addon) },
                        radius = 14.mpx,
                        modifier = Modifier.weight(1f).then(if (index == 0) Modifier.focusRequester(entry) else Modifier),
                        focusStyle = StageFocus.FX,
                        idle = Modifier.background(StageColors.ControlFill, RoundedCornerShape(14.mpx)),
                    ) { focused ->
                        Row(Modifier.fillMaxWidth().height(64.mpx).padding(horizontal = 16.mpx), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(14.mpx)) {
                            Box(Modifier.size(26.mpx).clip(RoundedCornerShape(6.mpx)).background(if (visible) stageAccent.accent else StageColors.ControlFill))
                            Column(Modifier.weight(1f)) {
                                Text(addon.name, style = stageText(19, 600), color = if (focused) StageColors.Text else StageColors.Muted, maxLines = 1, overflow = TextOverflow.Ellipsis)
                                Text(addon.version, style = stageText(15, 500), color = StageColors.Dim, maxLines = 1, overflow = TextOverflow.Ellipsis)
                            }
                        }
                    }
                    StageSurface(
                        onClick = { onMove(addon, -1) },
                        radius = 14.mpx,
                        modifier = Modifier.size(56.mpx),
                        focusStyle = StageFocus.FX,
                        idle = Modifier.background(StageColors.ControlFill, RoundedCornerShape(14.mpx)),
                    ) { focused ->
                        Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                            StubeboxIcon(StubeboxIcon.CHEVRON_UP, if (focused) StageColors.Text else StageColors.Muted, Modifier.size(26.mpx))
                        }
                    }
                    StageSurface(
                        onClick = { onMove(addon, 1) },
                        radius = 14.mpx,
                        modifier = Modifier.size(56.mpx),
                        focusStyle = StageFocus.FX,
                        idle = Modifier.background(StageColors.ControlFill, RoundedCornerShape(14.mpx)),
                    ) { focused ->
                        Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                            StubeboxIcon(StubeboxIcon.CHEVRON_DOWN, if (focused) StageColors.Text else StageColors.Muted, Modifier.size(26.mpx))
                        }
                    }
                }
            }
        }
    }
}

@Composable
fun KodiAddonSettingsList(
    addon: KodiInstalledAddon,
    entries: List<KodiSettingEntry>,
    values: Map<String, String>,
    entry: FocusRequester,
    emptyText: String,
    onText: String,
    offText: String,
    onValue: (String, String) -> Unit,
    onAction: (KodiSettingEntry) -> Unit,
    onEditText: (KodiSettingEntry) -> Unit,
) {
    val groups = entries.groupBy { it.category }
    val firstCategory = entries.firstOrNull()?.category
    Column(Modifier.padding(top = 22.mpx).fillMaxSize()) {
        Text(addon.name, style = stageText(22, 800), color = StageColors.Text, maxLines = 1, overflow = TextOverflow.Ellipsis, modifier = Modifier.padding(bottom = 12.mpx))
        LazyColumn(
            Modifier.weight(1f).fillMaxWidth(),
            contentPadding = PaddingValues(bottom = 40.mpx),
            verticalArrangement = Arrangement.spacedBy(12.mpx),
        ) {
            if (entries.isEmpty()) {
                item {
                    Text(emptyText, style = stageText(17, 500), color = StageColors.Muted, modifier = Modifier.padding(horizontal = 4.mpx))
                }
            }
            groups.forEach { (category, groupEntries) ->
                if (category.isNotBlank()) {
                    item { KodiSectionTitle(category) }
                }
                itemsIndexed(groupEntries) { index, setting ->
                    val isFirst = index == 0 && category == firstCategory
                    when (setting.type) {
                        KodiAddonSettings.TYPE_LSEP -> {
                            Text(setting.label, style = stageText(17, 700), color = StageColors.Muted, maxLines = 1, overflow = TextOverflow.Ellipsis, modifier = Modifier.padding(horizontal = 4.mpx, vertical = 2.mpx))
                        }
                        KodiAddonSettings.TYPE_INFO -> {
                            Text(setting.label, style = stageText(16, 500), color = StageColors.Dim, modifier = Modifier.padding(horizontal = 4.mpx, vertical = 2.mpx))
                        }
                        else -> {
                            val current = kodiSettingCurrent(setting, values)
                            StageSurface(
                                onClick = {
                                    when (setting.type) {
                                        KodiAddonSettings.TYPE_BOOL -> onValue(setting.id, if (kodiSettingBool(current)) "false" else "true")
                                        KodiAddonSettings.TYPE_ENUM -> onValue(setting.id, kodiSettingCycleEnum(setting, current, 1))
                                        KodiAddonSettings.TYPE_SLIDER, KodiAddonSettings.TYPE_NUMBER -> onValue(setting.id, kodiSettingCycleNumber(setting, current, 1))
                                        KodiAddonSettings.TYPE_STRING -> onEditText(setting)
                                        KodiAddonSettings.TYPE_ACTION -> onAction(setting)
                                        else -> Unit
                                    }
                                },
                                onLongClick = {
                                    when (setting.type) {
                                        KodiAddonSettings.TYPE_ENUM -> onValue(setting.id, kodiSettingCycleEnum(setting, current, -1))
                                        KodiAddonSettings.TYPE_SLIDER, KodiAddonSettings.TYPE_NUMBER -> onValue(setting.id, kodiSettingCycleNumber(setting, current, -1))
                                        else -> Unit
                                    }
                                },
                                radius = 18.mpx,
                                modifier = Modifier.fillMaxWidth().then(if (isFirst) Modifier.focusRequester(entry) else Modifier),
                                focusStyle = StageFocus.FX,
                                idle = Modifier.background(StageColors.ControlFill, RoundedCornerShape(18.mpx)),
                            ) { focused ->
                                Row(Modifier.fillMaxWidth().height(64.mpx).padding(horizontal = 20.mpx), verticalAlignment = Alignment.CenterVertically) {
                                    Text(setting.label, style = stageText(17, 600), color = if (focused) StageColors.Text else StageColors.Muted, maxLines = 1, overflow = TextOverflow.Ellipsis, modifier = Modifier.weight(1f))
                                    if (setting.type != KodiAddonSettings.TYPE_ACTION) {
                                        Text(kodiSettingDisplay(setting, values, onText, offText), style = stageText(16, 600), color = StageColors.Dim, maxLines = 1, overflow = TextOverflow.Ellipsis, modifier = Modifier.padding(start = 16.mpx))
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
