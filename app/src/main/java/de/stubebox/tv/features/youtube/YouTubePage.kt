package de.stubebox.tv.features.youtube

import android.content.Context
import android.content.Intent
import android.os.Build
import androidx.compose.foundation.focusGroup
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.focus.FocusRequester
import androidx.compose.ui.focus.focusRequester
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.style.TextOverflow
import androidx.core.content.FileProvider
import androidx.tv.material3.Text
import de.stubebox.tv.R
import de.stubebox.tv.ui.components.StubeboxIcon
import de.stubebox.tv.ui.stage.StageButton
import de.stubebox.tv.ui.theme.StageColors
import de.stubebox.tv.ui.theme.mpx
import de.stubebox.tv.ui.theme.stageText
import java.io.File
import java.net.HttpURLConnection
import java.net.URL
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONObject

private const val TTC_PACKAGE = "io.gh.reisxd.tizentube.cobalt"
private const val TTC_LATEST_URL = "https://api.github.com/repos/reisxd/TizenTubeCobalt/releases/latest"
private const val TTC_ASSET_ARM64 = "cobalt-arm64.apk"
private const val TTC_ASSET_ARM = "cobalt-arm.apk"
private const val TTC_APK_MIME = "application/vnd.android.package-archive"
private const val TTC_PROVIDER_SUFFIX = ".fileprovider"

private fun ttcInstalledVersion(context: Context): String? =
    runCatching { context.packageManager.getPackageInfo(TTC_PACKAGE, 0).versionName }.getOrNull()

private fun ttcStart(context: Context): Boolean {
    val intent = context.packageManager.getLaunchIntentForPackage(TTC_PACKAGE) ?: return false
    intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
    return runCatching { context.startActivity(intent); true }.getOrDefault(false)
}

private fun ttcAssetName(): String =
    if (Build.SUPPORTED_ABIS.firstOrNull()?.contains("arm64") == true) TTC_ASSET_ARM64 else TTC_ASSET_ARM

private fun ttcFetchLatest(): Pair<String, String> {
    val conn = URL(TTC_LATEST_URL).openConnection() as HttpURLConnection
    conn.setRequestProperty("Accept", "application/vnd.github+json")
    conn.setRequestProperty("User-Agent", "Stubebox")
    conn.connectTimeout = 30000
    conn.readTimeout = 60000
    if (conn.responseCode != HttpURLConnection.HTTP_OK) throw IllegalStateException()
    val body = conn.inputStream.readBytes().toString(Charsets.UTF_8)
    val root = JSONObject(body)
    val version = root.getString("tag_name").removePrefix("v")
    val assetName = ttcAssetName()
    val assets = root.getJSONArray("assets")
    var url: String? = null
    for (i in 0 until assets.length()) {
        val asset = assets.getJSONObject(i)
        if (asset.getString("name") == assetName) {
            url = asset.getString("browser_download_url")
            break
        }
    }
    return version to (url ?: throw IllegalStateException())
}

private fun ttcDownload(context: Context, url: String, assetName: String, onProgress: (Int) -> Unit): File {
    val conn = URL(url).openConnection() as HttpURLConnection
    conn.connectTimeout = 30000
    conn.readTimeout = 600000
    if (conn.responseCode != HttpURLConnection.HTTP_OK) throw IllegalStateException()
    val file = File(context.cacheDir, assetName)
    val total = conn.contentLengthLong
    var done = 0L
    conn.inputStream.use { input ->
        file.outputStream().use { output ->
            val buffer = ByteArray(64 * 1024)
            while (true) {
                val read = input.read(buffer)
                if (read < 0) break
                output.write(buffer, 0, read)
                done += read
                if (total > 0) onProgress(((done * 100) / total).toInt())
            }
        }
    }
    return file
}

private fun ttcInstall(context: Context, file: File) {
    val uri = FileProvider.getUriForFile(context, context.packageName + TTC_PROVIDER_SUFFIX, file)
    val intent = Intent(Intent.ACTION_VIEW)
    intent.setDataAndType(uri, TTC_APK_MIME)
    intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_ACTIVITY_NEW_TASK)
    context.startActivity(intent)
}

@Composable
fun YouTubePage(entry: FocusRequester, modifier: Modifier = Modifier) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    var installedVersion by remember { mutableStateOf<String?>(null) }
    var latestVersion by remember { mutableStateOf<String?>(null) }
    var busy by remember { mutableStateOf(false) }
    var progress by remember { mutableStateOf(-1) }
    var status by remember { mutableStateOf<String?>(null) }
    val notInstalledText = stringResource(R.string.youtube_page_not_installed)
    val installedFmt = stringResource(R.string.youtube_page_installed)
    val newVersionFmt = stringResource(R.string.youtube_page_new_version)
    val upToDateText = stringResource(R.string.youtube_page_up_to_date)
    val checkingText = stringResource(R.string.youtube_page_checking)
    val downloadingFmt = stringResource(R.string.youtube_page_downloading)
    val installingText = stringResource(R.string.youtube_page_installing)
    val failedText = stringResource(R.string.youtube_page_failed)

    LaunchedEffect(Unit) {
        installedVersion = withContext(Dispatchers.IO) { ttcInstalledVersion(context) }
    }

    fun checkForUpdate() {
        if (busy) return
        busy = true
        status = checkingText
        scope.launch {
            try {
                val found = withContext(Dispatchers.IO) { ttcFetchLatest() }
                latestVersion = found.first
                val current = withContext(Dispatchers.IO) { ttcInstalledVersion(context) }
                installedVersion = current
                status = if (current != null && found.first == current) {
                    upToDateText
                } else {
                    String.format(newVersionFmt, found.first)
                }
            } catch (e: Exception) {
                status = failedText
            } finally {
                busy = false
            }
        }
    }

    fun downloadLatest() {
        if (busy) return
        busy = true
        progress = -1
        status = checkingText
        scope.launch {
            try {
                val found = withContext(Dispatchers.IO) { ttcFetchLatest() }
                latestVersion = found.first
                val current = withContext(Dispatchers.IO) { ttcInstalledVersion(context) }
                installedVersion = current
                if (current != null && current == found.first) {
                    status = upToDateText
                } else {
                    status = String.format(downloadingFmt, 0)
                    val file = withContext(Dispatchers.IO) {
                        ttcDownload(context, found.second, ttcAssetName()) { pct -> progress = pct }
                    }
                    status = installingText
                    ttcInstall(context, file)
                }
            } catch (e: Exception) {
                status = failedText
            } finally {
                busy = false
                progress = -1
            }
        }
    }

    Column(modifier.offset(y = (-64).mpx).widthIn(max = 1140.mpx).fillMaxSize().focusGroup()) {
        Text(
            stringResource(R.string.youtube_page_title),
            style = stageText(34, 800),
            color = StageColors.Text,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
        )
        val installed = installedVersion
        Text(
            if (installed != null) String.format(installedFmt, installed) else notInstalledText,
            style = stageText(19, 600),
            color = StageColors.Muted,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
            modifier = Modifier.padding(top = 10.mpx),
        )
        Row(Modifier.padding(top = 28.mpx), horizontalArrangement = Arrangement.spacedBy(12.mpx)) {
            if (installed != null) {
                StageButton(
                    stringResource(R.string.youtube_page_start),
                    onClick = {
                        if (!busy && !ttcStart(context)) {
                            installedVersion = null
                            status = notInstalledText
                        }
                    },
                    modifier = Modifier.focusRequester(entry),
                    icon = StubeboxIcon.PLAY,
                )
            } else {
                StageButton(
                    stringResource(R.string.youtube_page_download),
                    onClick = { downloadLatest() },
                    modifier = Modifier.focusRequester(entry),
                    icon = StubeboxIcon.DOWNLOADS,
                )
            }
            val updateAvailable = installed != null && latestVersion != null && latestVersion != installedVersion
            if (updateAvailable) {
                StageButton(
                    stringResource(R.string.youtube_page_update),
                    onClick = { downloadLatest() },
                    icon = StubeboxIcon.DOWNLOADS,
                    trailing = latestVersion,
                )
            } else {
                StageButton(
                    stringResource(R.string.youtube_page_check_updates),
                    onClick = { checkForUpdate() },
                    icon = StubeboxIcon.REFRESH,
                )
            }
        }
        val shownStatus = if (busy && progress >= 0) String.format(downloadingFmt, progress) else status
        if (shownStatus != null) {
            Text(
                shownStatus,
                style = stageText(17, 500),
                color = StageColors.Dim,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
                modifier = Modifier.padding(top = 18.mpx),
            )
        }
    }
}
