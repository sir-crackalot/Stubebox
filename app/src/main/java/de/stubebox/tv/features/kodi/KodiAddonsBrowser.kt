
package de.stubebox.tv.features.kodi

import androidx.activity.compose.BackHandler
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.focusGroup
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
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
import androidx.compose.ui.focus.FocusRequester
import androidx.compose.ui.focus.focusRequester
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.style.TextOverflow
import androidx.tv.material3.Text
import coil3.compose.AsyncImage
import de.stubebox.tv.R
import de.stubebox.tv.ui.components.StubeboxIcon
import de.stubebox.tv.ui.components.TextInputDialog
import de.stubebox.tv.ui.stage.StageFocus
import de.stubebox.tv.ui.stage.StageSearchField
import de.stubebox.tv.ui.stage.StageSurface
import de.stubebox.tv.ui.theme.StageColors
import de.stubebox.tv.ui.theme.mpx
import de.stubebox.tv.ui.theme.stageAccent
import de.stubebox.tv.ui.theme.stageText
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

/**
 * The Kodi add-on browser shown under More › Kodi: the classic Kodi Add-ons menu
 * (My add-ons, Recently updated, Install from zip, Install from repository, Add source)
 * for installing and managing add-ons and sources only — separate from the main-menu
 * Kodi browsing UI ([KodiPage]).
 */
private sealed class AddonBrowserScreen {
    object Root : AddonBrowserScreen()
    object UserAddons : AddonBrowserScreen()
    object Recent : AddonBrowserScreen()
    object Repositories : AddonBrowserScreen()
    data class RepoAddons(val base: String) : AddonBrowserScreen()
    object AddSource : AddonBrowserScreen()
    data class AddonDetails(val addonId: String) : AddonBrowserScreen()
    data class AddonSettings(val addonId: String) : AddonBrowserScreen()
}

@Composable
fun KodiAddonsBrowser(entry: FocusRequester, modifier: Modifier = Modifier) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    var screen by remember { mutableStateOf<AddonBrowserScreen>(AddonBrowserScreen.Root) }
    var backStack by remember { mutableStateOf<List<AddonBrowserScreen>>(emptyList()) }
    var installed by remember { mutableStateOf<List<KodiInstalledAddon>>(emptyList()) }
    var enabled by remember { mutableStateOf(KodiPrefs.enabled(context)) }
    var hiddenIds by remember { mutableStateOf(KodiPrefs.hiddenAddons(context).toSet()) }
    var customRepos by remember { mutableStateOf(KodiPrefs.repositories(context)) }
    var repoInput by remember { mutableStateOf("") }
    var repoFilter by remember { mutableStateOf("") }
    var repoIndex by remember { mutableStateOf<List<KodiRepoAddon>>(emptyList()) }
    var repoLoading by remember { mutableStateOf(false) }
    var busy by remember { mutableStateOf(false) }
    var status by remember { mutableStateOf("") }
    var confirmUninstall by remember { mutableStateOf<String?>(null) }
    var settingsEntries by remember { mutableStateOf<List<KodiSettingEntry>>(emptyList()) }
    var settingsValues by remember { mutableStateOf<Map<String, String>>(emptyMap()) }
    var editingSetting by remember { mutableStateOf<KodiSettingEntry?>(null) }
    var pythonStatus by remember { mutableStateOf("") }

    val contentEntry = remember { FocusRequester() }
    val defaultBase = stringResource(R.string.kodi_repo_url_default)
    val loadingText = stringResource(R.string.kodi_status_loading)
    val doneText = stringResource(R.string.kodi_status_done)
    val failedText = stringResource(R.string.kodi_status_failed)
    val sep = stringResource(R.string.content_epg_bits_separator)
    val zipMime = stringResource(R.string.kodi_zip_mime)
    val onText = stringResource(R.string.common_on)
    val offText = stringResource(R.string.common_off)
    val emptySettingsText = stringResource(R.string.kodi_addon_settings_empty)
    val pythonReadyText = stringResource(R.string.kodi_python_ready)

    val repoBases = (listOf(defaultBase) + customRepos + installed.mapNotNull { it.repoBaseUrl })
        .map { KodiRepository.normalizeBase(it) }.filter { it.isNotBlank() }.distinct()
    val defaultNormalized = KodiRepository.normalizeBase(defaultBase)

    fun navigate(to: AddonBrowserScreen) {
        backStack = backStack + screen
        screen = to
        status = ""
        repoFilter = ""
        confirmUninstall = null
    }

    fun goBack() {
        screen = backStack.lastOrNull() ?: AddonBrowserScreen.Root
        backStack = backStack.dropLast(1)
        status = ""
        confirmUninstall = null
    }

    fun refreshInstalled() {
        scope.launch {
            installed = withContext(Dispatchers.IO) {
                runCatching { KodiStore.installed(context) }.getOrDefault(emptyList())
            }
        }
    }

    fun loadRepo(base: String) {
        if (busy) return
        busy = true
        repoLoading = true
        status = loadingText
        scope.launch {
            try {
                repoIndex = withContext(Dispatchers.IO) {
                    KodiRepository.fetchIndex(base)
                        .filter { !it.isModule }
                        .distinctBy { it.id + it.sourceBaseUrl + it.version }
                }
                status = doneText
            } catch (e: Exception) {
                repoIndex = emptyList()
                status = failedText + sep + (e.message ?: e.javaClass.simpleName)
            } finally {
                repoLoading = false
                busy = false
            }
        }
    }

    fun openAddonSettings(addon: KodiInstalledAddon) {
        settingsEntries = emptyList()
        settingsValues = emptyMap()
        navigate(AddonBrowserScreen.AddonSettings(addon.id))
        scope.launch {
            val loaded = withContext(Dispatchers.IO) {
                runCatching { KodiAddonSettings.load(context, addon) }
                    .getOrDefault(Pair(emptyList<KodiSettingEntry>(), emptyMap<String, String>()))
            }
            settingsEntries = loaded.first
            settingsValues = loaded.second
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

    fun removeSource(base: String) {
        if (KodiRepository.normalizeBase(base) == defaultNormalized) return
        customRepos = customRepos.filter { KodiRepository.normalizeBase(it) != KodiRepository.normalizeBase(base) }
        KodiPrefs.setRepositories(context, customRepos)
        status = doneText
    }

    fun addSource() {
        val normalized = KodiRepository.normalizeBase(repoInput)
        if (normalized.isBlank() || repoBases.contains(normalized)) return
        customRepos = customRepos + normalized
        KodiPrefs.setRepositories(context, customRepos)
        repoInput = ""
        status = doneText
    }

    val zipLauncher = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) {
            busy = true
            status = loadingText
            scope.launch {
                try {
                    withContext(Dispatchers.IO) { KodiInstaller.installLocal(context, uri) }
                    refreshInstalled()
                    status = doneText
                } catch (e: Exception) {
                    status = failedText + sep + (e.message ?: e.javaClass.simpleName)
                } finally {
                    busy = false
                }
            }
        }
    }

    LaunchedEffect(Unit) {
        refreshInstalled()
        pythonStatus = withContext(Dispatchers.IO) {
            runCatching { KodiPython.version(context) }
                .fold(
                    onSuccess = { pythonReadyText + sep + it },
                    onFailure = { failedText + sep + (it.message ?: it.javaClass.simpleName) },
                )
        }
    }

    LaunchedEffect(screen) {
        if (screen is AddonBrowserScreen.RepoAddons) loadRepo((screen as AddonBrowserScreen.RepoAddons).base)
        if (screen == AddonBrowserScreen.Root) runCatching { entry.requestFocus() }
        else runCatching { contentEntry.requestFocus() }
    }

    BackHandler(enabled = backStack.isNotEmpty() || editingSetting != null) {
        if (editingSetting != null) editingSetting = null else goBack()
    }

    val editing = editingSetting
    val settingsSeparatorText = stringResource(R.string.kodi_estuary_context_separator)
    val settingsLabels = remember(settingsEntries, settingsSeparatorText) {
        kodiSettingDisambiguatedLabels(settingsEntries, settingsSeparatorText)
    }
    if (editing != null) {
        TextInputDialog(
            title = settingsLabels[editing.id] ?: editing.label,
            initial = settingsValues[editing.id].orEmpty(),
            onConfirm = { value ->
                (screen as? AddonBrowserScreen.AddonSettings)?.let { s ->
                    installed.firstOrNull { it.id == s.addonId }?.let { addon -> persistSetting(addon, editing.id, value) }
                }
                editingSetting = null
            },
            onDismiss = { editingSetting = null },
        )
    }

    Column(modifier = modifier.fillMaxSize().focusGroup()) {
        when (val current = screen) {
            AddonBrowserScreen.Root -> {
                KodiBrowserHeader(
                    title = stringResource(R.string.kodi_browser_title),
                    status = status,
                )
                LazyColumn(
                    Modifier.padding(top = 18.mpx).weight(1f).fillMaxWidth(),
                    contentPadding = PaddingValues(bottom = 40.mpx),
                    verticalArrangement = Arrangement.spacedBy(12.mpx),
                ) {
                    item {
                        KodiBrowserRow(
                            icon = StubeboxIcon.LAYERS,
                            title = stringResource(R.string.kodi_browser_user_addons),
                            value = installed.size.toString(),
                            onClick = { navigate(AddonBrowserScreen.UserAddons) },
                            modifier = Modifier.focusRequester(entry).focusRequester(contentEntry),
                        )
                    }
                    item {
                        KodiBrowserRow(
                            icon = StubeboxIcon.CLOCK,
                            title = stringResource(R.string.kodi_browser_recent),
                            onClick = { navigate(AddonBrowserScreen.Recent) },
                        )
                    }
                    item {
                        KodiBrowserRow(
                            icon = StubeboxIcon.DOWNLOADS,
                            title = stringResource(R.string.kodi_browser_install_zip),
                            subtitle = stringResource(R.string.kodi_browser_install_zip_hint),
                            onClick = { if (!busy) zipLauncher.launch(arrayOf(zipMime)) },
                        )
                    }
                    item {
                        KodiBrowserRow(
                            icon = StubeboxIcon.NETWORK,
                            title = stringResource(R.string.kodi_browser_install_repo),
                            value = repoBases.size.toString(),
                            onClick = { navigate(AddonBrowserScreen.Repositories) },
                        )
                    }
                    item {
                        KodiBrowserRow(
                            icon = StubeboxIcon.ADD,
                            title = stringResource(R.string.kodi_browser_add_source),
                            subtitle = stringResource(R.string.kodi_browser_add_source_hint),
                            onClick = { navigate(AddonBrowserScreen.AddSource) },
                        )
                    }
                    item { KodiSectionTitle(stringResource(R.string.kodi_browser_settings_title)) }
                    item {
                        KodiBrowserRow(
                            icon = StubeboxIcon.SETTINGS,
                            title = stringResource(R.string.kodi_enabled),
                            value = if (enabled) onText else offText,
                            onClick = {
                                enabled = !enabled
                                KodiPrefs.setEnabled(context, enabled)
                            },
                        )
                    }
                    if (pythonStatus.isNotBlank()) {
                        item {
                            Text(
                                pythonStatus, style = stageText(15, 500), color = StageColors.Dim,
                                maxLines = 1, overflow = TextOverflow.Ellipsis,
                                modifier = Modifier.padding(start = 6.mpx, end = 6.mpx, top = 4.mpx),
                            )
                        }
                    }
                }
            }

            AddonBrowserScreen.UserAddons, AddonBrowserScreen.Recent -> {
                val recent = current is AddonBrowserScreen.Recent
                KodiBrowserHeader(
                    title = stringResource(if (recent) R.string.kodi_browser_recent else R.string.kodi_browser_user_addons),
                    onBack = { goBack() },
                    status = status,
                )
                val list = if (recent) {
                    installed.sortedByDescending { it.folder.lastModified() }
                } else {
                    installed.sortedBy { it.name.lowercase(Locale.ROOT) }
                }
                LazyColumn(
                    Modifier.padding(top = 16.mpx).weight(1f).fillMaxWidth(),
                    contentPadding = PaddingValues(bottom = 40.mpx),
                    verticalArrangement = Arrangement.spacedBy(12.mpx),
                ) {
                    if (list.isEmpty()) {
                        item {
                            Text(
                                stringResource(if (recent) R.string.kodi_browser_no_recent else R.string.kodi_browser_no_addons),
                                style = stageText(17, 500), color = StageColors.Muted,
                                modifier = Modifier.padding(start = 6.mpx, end = 6.mpx, top = 8.mpx),
                            )
                        }
                    }
                    itemsIndexed(list, key = { _, addon -> addon.id }) { index, addon ->
                        val badge = if (addon.id in hiddenIds) stringResource(R.string.common_off) else stringResource(R.string.common_on)
                        val sub = if (recent) {
                            stringResource(R.string.kodi_browser_updated, formatTime(addon.folder.lastModified()))
                        } else {
                            addon.version + if (addon.isPlugin) "" else sep + stringResource(R.string.kodi_browser_type_other)
                        }
                        KodiAddonRow(
                            addon = addon,
                            subtitle = sub,
                            badge = badge,
                            onClick = { navigate(AddonBrowserScreen.AddonDetails(addon.id)) },
                            modifier = if (index == 0) Modifier.focusRequester(contentEntry) else Modifier,
                        )
                    }
                }
            }

            is AddonBrowserScreen.AddonDetails -> {
                val addon = installed.firstOrNull { it.id == current.addonId }
                KodiBrowserHeader(
                    title = addon?.name ?: current.addonId,
                    onBack = { goBack() },
                    status = status,
                )
                if (addon == null) {
                    Text(
                        stringResource(R.string.kodi_browser_no_addons),
                        style = stageText(17, 500), color = StageColors.Muted,
                        modifier = Modifier.padding(start = 6.mpx, end = 6.mpx, top = 12.mpx),
                    )
                } else {
                    LazyColumn(
                        Modifier.padding(top = 16.mpx).weight(1f).fillMaxWidth(),
                        contentPadding = PaddingValues(bottom = 40.mpx),
                        verticalArrangement = Arrangement.spacedBy(12.mpx),
                    ) {
                        item {
                            Row(
                                Modifier.fillMaxWidth().padding(horizontal = 6.mpx),
                                verticalAlignment = Alignment.CenterVertically,
                                horizontalArrangement = Arrangement.spacedBy(16.mpx),
                            ) {
                                KodiAddonIcon(addon, Modifier.size(64.mpx))
                                Column {
                                    Text(addon.name, style = stageText(22, 800), color = StageColors.Text, maxLines = 1, overflow = TextOverflow.Ellipsis)
                                    Text(
                                        stringResource(R.string.kodi_browser_installed_version, addon.version),
                                        style = stageText(16, 500), color = StageColors.Dim, maxLines = 1,
                                    )
                                    Text(
                                        stringResource(R.string.kodi_browser_updated, formatTime(addon.folder.lastModified())),
                                        style = stageText(15, 500), color = StageColors.Dim, maxLines = 1,
                                    )
                                }
                            }
                        }
                        item { KodiSectionTitle(stringResource(R.string.kodi_browser_actions)) }
                        item {
                            KodiBrowserRow(
                                icon = StubeboxIcon.SETTINGS,
                                title = stringResource(R.string.kodi_browser_addon_settings),
                                onClick = { openAddonSettings(addon) },
                                modifier = Modifier.focusRequester(contentEntry),
                            )
                        }
                        item {
                            val visible = addon.id !in hiddenIds
                            KodiBrowserRow(
                                icon = StubeboxIcon.EYE_OFF,
                                title = stringResource(R.string.kodi_browser_toggle_visible),
                                value = if (visible) onText else offText,
                                onClick = {
                                    hiddenIds = if (visible) hiddenIds + addon.id else hiddenIds - addon.id
                                    KodiPrefs.setHiddenAddons(context, hiddenIds.toList())
                                    status = doneText
                                },
                            )
                        }
                        item {
                            KodiBrowserRow(
                                icon = StubeboxIcon.TRASH,
                                title = if (confirmUninstall == addon.id) stringResource(R.string.kodi_browser_confirm_uninstall, addon.name) else stringResource(R.string.kodi_browser_uninstall),
                                onClick = {
                                    if (confirmUninstall != addon.id) {
                                        confirmUninstall = addon.id
                                    } else {
                                        confirmUninstall = null
                                        busy = true
                                        scope.launch {
                                            withContext(Dispatchers.IO) { runCatching { addon.folder.deleteRecursively() } }
                                            refreshInstalled()
                                            status = doneText
                                            busy = false
                                            goBack()
                                        }
                                    }
                                },
                            )
                        }
                        item { KodiSectionTitle(stringResource(R.string.kodi_browser_info)) }
                        item {
                            Text(
                                addon.id + sep + (addon.library.ifBlank { stringResource(R.string.kodi_browser_type_other) }),
                                style = stageText(15, 500), color = StageColors.Dim,
                                maxLines = 1, overflow = TextOverflow.Ellipsis,
                                modifier = Modifier.padding(horizontal = 6.mpx),
                            )
                        }
                    }
                }
            }

            is AddonBrowserScreen.AddonSettings -> {
                val addon = installed.firstOrNull { it.id == current.addonId }
                KodiBrowserHeader(
                    title = addon?.name ?: stringResource(R.string.kodi_browser_addon_settings),
                    onBack = { goBack() },
                    status = status,
                )
                if (addon != null) {
                    KodiEstuarySettingsList(
                        addon = addon,
                        entries = settingsEntries,
                        values = settingsValues,
                        entry = contentEntry,
                        emptyText = emptySettingsText,
                        onText = onText,
                        offText = offText,
                        onValue = { settingId, value -> persistSetting(addon, settingId, value) },
                        onAction = {},
                        onEditText = { setting -> editingSetting = setting },
                        onBack = { goBack() },
                    )
                }
            }

            AddonBrowserScreen.Repositories -> {
                KodiBrowserHeader(
                    title = stringResource(R.string.kodi_browser_select_repo),
                    onBack = { goBack() },
                    status = status,
                )
                LazyColumn(
                    Modifier.padding(top = 16.mpx).weight(1f).fillMaxWidth(),
                    contentPadding = PaddingValues(bottom = 40.mpx),
                    verticalArrangement = Arrangement.spacedBy(12.mpx),
                ) {
                    items(repoBases, key = { it }) { base ->
                        KodiBrowserRow(
                            icon = StubeboxIcon.NETWORK,
                            title = base,
                            subtitle = if (base == defaultNormalized) stringResource(R.string.kodi_browser_default_source) else null,
                            onClick = { navigate(AddonBrowserScreen.RepoAddons(base)) },
                            modifier = if (base == repoBases.firstOrNull()) Modifier.focusRequester(contentEntry) else Modifier,
                        )
                    }
                }
            }

            is AddonBrowserScreen.RepoAddons -> {
                KodiBrowserHeader(
                    title = current.base,
                    onBack = { goBack() },
                    status = status,
                )
                val query = repoFilter.trim().lowercase(Locale.ROOT)
                val shown = if (query.isEmpty()) repoIndex else repoIndex.filter {
                    it.name.lowercase(Locale.ROOT).contains(query) || it.id.lowercase(Locale.ROOT).contains(query)
                }
                LazyColumn(
                    Modifier.padding(top = 16.mpx).weight(1f).fillMaxWidth(),
                    contentPadding = PaddingValues(bottom = 40.mpx),
                    verticalArrangement = Arrangement.spacedBy(12.mpx),
                ) {
                    item {
                        StageSearchField(
                            query = repoFilter,
                            onQueryChange = { repoFilter = it },
                            placeholder = stringResource(R.string.kodi_browser_search_hint),
                            modifier = Modifier.fillMaxWidth().focusRequester(contentEntry),
                        )
                    }
                    if (repoLoading) {
                        item {
                            Text(
                                loadingText, style = stageText(16, 500), color = StageColors.Dim,
                                modifier = Modifier.padding(horizontal = 6.mpx),
                            )
                        }
                    } else if (shown.isEmpty()) {
                        item {
                            Text(
                                stringResource(R.string.kodi_browser_repo_empty),
                                style = stageText(17, 500), color = StageColors.Muted,
                                modifier = Modifier.padding(horizontal = 6.mpx),
                            )
                        }
                    }
                    items(shown, key = { it.id + it.sourceBaseUrl + it.version }) { addon ->
                        val isInstalled = installed.any { it.id == addon.id }
                        KodiBrowserRow(
                            icon = StubeboxIcon.DOWNLOADS,
                            title = addon.name,
                            subtitle = addon.id + sep + addon.version,
                            value = if (isInstalled) stringResource(R.string.kodi_installed_badge) else stringResource(R.string.kodi_install),
                            onClick = {
                                if (isInstalled || busy) return@KodiBrowserRow
                                busy = true
                                status = loadingText
                                scope.launch {
                                    try {
                                        withContext(Dispatchers.IO) {
                                            KodiInstaller.install(context, addon, addon.sourceBaseUrl.ifBlank { current.base })
                                        }
                                        refreshInstalled()
                                        status = doneText
                                    } catch (e: Exception) {
                                        status = failedText + sep + (e.message ?: e.javaClass.simpleName)
                                    } finally {
                                        busy = false
                                    }
                                }
                            },
                        )
                    }
                }
            }

            AddonBrowserScreen.AddSource -> {
                KodiBrowserHeader(
                    title = stringResource(R.string.kodi_browser_add_source),
                    onBack = { goBack() },
                    status = status,
                )
                LazyColumn(
                    Modifier.padding(top = 16.mpx).weight(1f).fillMaxWidth(),
                    contentPadding = PaddingValues(bottom = 40.mpx),
                    verticalArrangement = Arrangement.spacedBy(12.mpx),
                ) {
                    item {
                        StageSearchField(
                            query = repoInput,
                            onQueryChange = { repoInput = it },
                            placeholder = stringResource(R.string.kodi_repo_add_hint),
                            modifier = Modifier.fillMaxWidth().focusRequester(contentEntry),
                        )
                    }
                    item {
                        KodiBrowserRow(
                            icon = StubeboxIcon.ADD,
                            title = stringResource(R.string.kodi_repo_add),
                            onClick = { addSource() },
                        )
                    }
                    item {
                        Text(
                            stringResource(R.string.kodi_repo_remove_hint),
                            style = stageText(15, 500), color = StageColors.Dim,
                            maxLines = 1, overflow = TextOverflow.Ellipsis,
                            modifier = Modifier.padding(horizontal = 6.mpx),
                        )
                    }
                    item { KodiSectionTitle(stringResource(R.string.kodi_browser_sources)) }
                    items(repoBases, key = { it }) { base ->
                        val removable = base != defaultNormalized
                        KodiBrowserRow(
                            icon = StubeboxIcon.NETWORK,
                            title = base,
                            subtitle = if (removable) null else stringResource(R.string.kodi_browser_default_source),
                            value = if (removable) stringResource(R.string.kodi_browser_remove_short) else "",
                            onClick = { if (removable) removeSource(base) },
                        )
                    }
                }
            }
        }
    }
}

@Composable
private fun KodiBrowserHeader(
    title: String,
    onBack: (() -> Unit)? = null,
    status: String = "",
) {
    Column(Modifier.fillMaxWidth()) {
        if (onBack != null) {
            StageSurface(
                onClick = onBack,
                radius = 16.mpx,
                focusStyle = StageFocus.FX,
                idle = Modifier.background(StageColors.ControlFill, RoundedCornerShape(16.mpx)),
            ) { focused ->
                Row(
                    Modifier.height(48.mpx).padding(horizontal = 16.mpx),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(10.mpx),
                ) {
                    StubeboxIcon(StubeboxIcon.BACK, if (focused) StageColors.Text else StageColors.Muted, Modifier.size(20.mpx))
                    Text(stringResource(R.string.kodi_browser_back), style = stageText(16, 600), color = if (focused) StageColors.Text else StageColors.Muted, maxLines = 1)
                }
            }
        }
        Text(
            title, style = stageText(32, 800), color = StageColors.Text,
            maxLines = 1, overflow = TextOverflow.Ellipsis,
            modifier = Modifier.padding(top = if (onBack == null) 0.mpx else 14.mpx),
        )
        if (status.isNotBlank()) {
            Text(
                status, style = stageText(15, 500), color = StageColors.Dim,
                maxLines = 1, overflow = TextOverflow.Ellipsis,
                modifier = Modifier.padding(top = 4.mpx),
            )
        }
    }
}

@Composable
private fun KodiBrowserRow(
    icon: StubeboxIcon,
    title: String,
    subtitle: String? = null,
    value: String? = null,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
) {
    StageSurface(
        onClick = onClick,
        radius = 18.mpx,
        modifier = modifier.fillMaxWidth(),
        focusStyle = StageFocus.FX,
        idle = Modifier.background(StageColors.ControlFill, RoundedCornerShape(18.mpx)),
    ) { focused ->
        Row(
            Modifier.height(68.mpx).padding(horizontal = 20.mpx),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(16.mpx),
        ) {
            StubeboxIcon(icon, if (focused) stageAccent.accent else StageColors.Muted, Modifier.size(26.mpx))
            Column(Modifier.weight(1f)) {
                Text(title, style = stageText(19, 600), color = if (focused) StageColors.Text else StageColors.Muted, maxLines = 1, overflow = TextOverflow.Ellipsis)
                if (!subtitle.isNullOrBlank()) {
                    Text(subtitle, style = stageText(14, 500), color = StageColors.Dim, maxLines = 1, overflow = TextOverflow.Ellipsis)
                }
            }
            if (!value.isNullOrBlank()) {
                Text(value, style = stageText(16, 700), color = StageColors.Dim, maxLines = 1)
            }
            StubeboxIcon(StubeboxIcon.CHEVRON, if (focused) StageColors.Text else StageColors.Dim, Modifier.size(18.mpx))
        }
    }
}

@Composable
private fun KodiAddonIcon(addon: KodiInstalledAddon, modifier: Modifier = Modifier) {
    val icon = addon.iconFile
    if (icon != null && icon.isFile) {
        AsyncImage(model = icon, contentDescription = null, modifier = modifier)
    } else {
        Box(modifier, contentAlignment = Alignment.Center) {
            StubeboxIcon(StubeboxIcon.LAYERS, StageColors.Muted, Modifier.size(28.mpx))
        }
    }
}

@Composable
private fun KodiAddonRow(
    addon: KodiInstalledAddon,
    subtitle: String,
    badge: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
) {
    StageSurface(
        onClick = onClick,
        radius = 18.mpx,
        modifier = modifier.fillMaxWidth(),
        focusStyle = StageFocus.FX,
        idle = Modifier.background(StageColors.ControlFill, RoundedCornerShape(18.mpx)),
    ) { focused ->
        Row(
            Modifier.height(68.mpx).padding(horizontal = 20.mpx),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(16.mpx),
        ) {
            KodiAddonIcon(addon, Modifier.size(40.mpx))
            Column(Modifier.weight(1f)) {
                Text(addon.name, style = stageText(19, 600), color = if (focused) StageColors.Text else StageColors.Muted, maxLines = 1, overflow = TextOverflow.Ellipsis)
                Text(subtitle, style = stageText(14, 500), color = StageColors.Dim, maxLines = 1, overflow = TextOverflow.Ellipsis)
            }
            Text(badge, style = stageText(15, 700), color = StageColors.Dim, maxLines = 1)
            StubeboxIcon(StubeboxIcon.CHEVRON, if (focused) StageColors.Text else StageColors.Dim, Modifier.size(18.mpx))
        }
    }
}

private fun formatTime(ms: Long): String {
    val formatter = SimpleDateFormat("dd.MM.yyyy HH:mm", Locale.getDefault())
    return formatter.format(Date(ms))
}
