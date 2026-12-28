package de.stubebox.tv.features.youtube

import android.content.Context
import android.content.Intent
import android.os.Build
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.focusGroup
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.ui.Alignment
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.style.TextAlign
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
import de.stubebox.tv.ui.components.StubeboxPopup
import de.stubebox.tv.ui.components.longPressMenuGuard
import de.stubebox.tv.ui.components.trapAllFocusExit
import de.stubebox.tv.ui.stage.StageButton
import de.stubebox.tv.ui.theme.StageColors
import de.stubebox.tv.ui.theme.mpx
import de.stubebox.tv.ui.theme.stageText
import java.io.File
import java.net.HttpURLConnection
import java.net.URL
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONObject

private const val TTC_PACKAGE = "io.gh.reisxd.tizentube.cobalt"
private const val TTC_LATEST_URL = "https://api.github.com/repos/reisxd/TizenTubeCobalt/releases/latest"
private const val TTC_ASSET_ARM64 = "cobalt-arm64.apk"
private const val TTC_ASSET_ARM = "cobalt-arm.apk"
private const val TTC_APK_MIME = "application/vnd.android.package-archive"
private const val TTC_PROVIDER_SUFFIX = ".fileprovider"

fun ttcInstalledVersion(context: Context): String? =
    runCatching { context.packageManager.getPackageInfo(TTC_PACKAGE, 0).versionName }.getOrNull()

fun ttcStart(context: Context): Boolean {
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

/**
 * Shown only when TizenTube is NOT installed and the user selects YouTube.
 * There is no separate YouTube destination and no update-check button: one download/install action
 * over the YouTube wallpaper, and Cancel to go back.
 */
@Composable
fun YouTubeInstallDialog(onDismiss: () -> Unit) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    var busy by remember { mutableStateOf(false) }
    var progress by remember { mutableStateOf(-1) }
    var status by remember { mutableStateOf<String?>(null) }
    val checkingText = stringResource(R.string.youtube_page_checking)
    val downloadingFmt = stringResource(R.string.youtube_page_downloading)
    val installingText = stringResource(R.string.youtube_page_installing)
    val failedText = stringResource(R.string.youtube_page_failed)
    val installFocus = remember { FocusRequester() }
    LaunchedEffect(Unit) {
        delay(60)
        runCatching { installFocus.requestFocus() }
    }

    fun downloadLatest() {
        if (busy) return
        busy = true
        progress = -1
        status = checkingText
        scope.launch {
            try {
                val found = withContext(Dispatchers.IO) { ttcFetchLatest() }
                status = String.format(downloadingFmt, 0)
                val file = withContext(Dispatchers.IO) {
                    ttcDownload(context, found.second, ttcAssetName()) { pct -> progress = pct }
                }
                status = installingText
                ttcInstall(context, file)
                onDismiss()
            } catch (e: Exception) {
                status = failedText
            } finally {
                busy = false
                progress = -1
            }
        }
    }

    StubeboxPopup(
        onDismissRequest = { if (!busy) onDismiss() },
        dismissOnBackPress = !busy,
        dismissOnClickOutside = !busy,
        stageLayout = true,
    ) {
        Box(
            Modifier.fillMaxSize().background(Color.Black).longPressMenuGuard().trapAllFocusExit().focusGroup(),
        ) {
            Image(
                painter = painterResource(R.drawable.youtube_background),
                contentDescription = null,
                contentScale = ContentScale.Crop,
                modifier = Modifier.fillMaxSize(),
            )
            Box(Modifier.fillMaxSize().background(Color.Black.copy(alpha = 0.58f)))
            Column(
                Modifier.align(Alignment.Center).widthIn(max = 920.mpx).padding(40.mpx),
                horizontalAlignment = Alignment.CenterHorizontally,
            ) {
                Text(
                    stringResource(R.string.youtube_page_title),
                    style = stageText(40, 800),
                    color = StageColors.Text,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                )
                Text(
                    stringResource(R.string.youtube_dialog_body),
                    style = stageText(20, 500),
                    color = StageColors.Muted,
                    textAlign = TextAlign.Center,
                    modifier = Modifier.padding(top = 16.mpx),
                )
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
                Row(
                    Modifier.padding(top = 34.mpx),
                    horizontalArrangement = Arrangement.spacedBy(16.mpx),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    StageButton(
                        stringResource(R.string.common_cancel),
                        onClick = { if (!busy) onDismiss() },
                    )
                    StageButton(
                        stringResource(R.string.youtube_dialog_download),
                        onClick = { downloadLatest() },
                        modifier = Modifier.focusRequester(installFocus),
                        tinted = true,
                        icon = StubeboxIcon.DOWNLOADS,
                    )
                }
            }
        }
    }
}
