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
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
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
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import de.stubebox.tv.R
import de.stubebox.tv.ui.components.StubeboxIcon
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

/**
 * The Kodi page (More sheet item): switch, settings block, the installed addons as banners,
 * and the official repository index with install buttons. Phase 1a: installing unpacks the
 * addon into the app store; running addons follows with the Python runtime.
 */
@Composable
fun KodiPage(entry: FocusRequester, modifier: Modifier = Modifier) {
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
    val repoBases = (listOf(repoUrl) + customRepos + installed.mapNotNull { it.repoBaseUrl }).map { KodiRepository.normalizeBase(it) }.filter { it.isNotBlank() }.distinct()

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

    Column(modifier.offset(y = (-64).mpx).widthIn(max = 1140.mpx).fillMaxSize().focusGroup()) {
        Text(stringResource(R.string.kodi_title), style = stageText(34, 800), color = StageColors.Text, maxLines = 1, overflow = TextOverflow.Ellipsis)
        LazyColumn(
            Modifier.padding(top = 22.mpx).weight(1f).fillMaxWidth(),
            contentPadding = PaddingValues(bottom = 40.mpx),
            verticalArrangement = Arrangement.spacedBy(16.mpx),
        ) {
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
            item { KodiSectionTitle(stringResource(R.string.kodi_installed_title)) }
            if (installed.isEmpty()) {
                item {
                    Text(
                        stringResource(R.string.kodi_installed_empty), style = stageText(17, 500), color = StageColors.Muted,
                        modifier = Modifier.padding(horizontal = 4.mpx),
                    )
                }
            } else {
                items(installed.chunked(3)) { row ->
                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(20.mpx)) {
                        row.forEach { addon -> KodiBannerCard(addon, Modifier.weight(1f)) }
                        repeat(3 - row.size) { Spacer(Modifier.weight(1f)) }
                    }
                }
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

@Composable
private fun KodiSectionTitle(text: String) {
    Text(text, style = stageText(22, 800), color = StageColors.Text, maxLines = 1, overflow = TextOverflow.Ellipsis, modifier = Modifier.padding(top = 10.mpx))
}

@Composable
private fun KodiBannerCard(addon: KodiInstalledAddon, modifier: Modifier = Modifier) {
    StageSurface(
        onClick = {},
        radius = 18.mpx,
        modifier = modifier,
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
