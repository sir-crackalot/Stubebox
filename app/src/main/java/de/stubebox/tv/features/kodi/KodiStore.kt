package de.stubebox.tv.features.kodi

import android.content.Context
import android.net.Uri
import java.io.File
import java.io.InputStream
import java.net.HttpURLConnection
import java.net.URL
import java.util.zip.GZIPInputStream
import java.util.zip.ZipFile
import org.xmlpull.v1.XmlPullParser
import org.xmlpull.v1.XmlPullParserFactory

private const val SLASH = '/'
private const val PLUGIN_POINT = "xbmc.python.pluginsource"
private const val PREFS_NAME = "kodi_light"
private const val PREFS_ENABLED = "enabled"
private const val ADDON_XML_LEN = 9

/** An addon already unpacked under the app files directory. */
data class KodiInstalledAddon(
    val id: String,
    val name: String,
    val version: String,
    val library: String,
    val iconFile: File?,
    val fanartFile: File?,
    val folder: File,
)

/** One pluginsource entry of a repository index (addons.xml). */
data class KodiRepoAddon(
    val id: String,
    val name: String,
    val version: String,
    val library: String,
    val iconUrl: String?,
    val fanartUrl: String?,
)

private fun cleanMarkup(text: String): String {
    val out = StringBuilder()
    var inTag = false
    for (ch in text) {
        when {
            ch == '[' -> inTag = true
            ch == ']' -> inTag = false
            else -> if (!inTag) out.append(ch)
        }
    }
    return out.toString()
}

/** Where installed addons live and how their addon.xml is read. */
object KodiStore {

    fun rootDir(context: Context): File = File(context.filesDir, "kodi")

    fun addonsDir(context: Context): File = File(rootDir(context), "addons")

    fun installed(context: Context): List<KodiInstalledAddon> {
        val folders = addonsDir(context).listFiles()?.filter { it.isDirectory } ?: return emptyList()
        return folders.mapNotNull { folder -> parseInstalled(folder) }.sortedBy { it.name }
    }

    fun clearInstalled(context: Context) {
        addonsDir(context).deleteRecursively()
    }

    fun parseInstalled(folder: File): KodiInstalledAddon? {
        val xml = File(folder, "addon.xml")
        if (!xml.isFile) return null
        var id = ""
        var name = ""
        var version = ""
        var library = ""
        var isPlugin = false
        var iconFile: File? = null
        var fanartFile: File? = null
        var inAddon = false
        val parser = XmlPullParserFactory.newInstance().newPullParser()
        xml.inputStream().use { input ->
            parser.setInput(input, null)
            var event = parser.eventType
            while (event != XmlPullParser.END_DOCUMENT) {
                if (event == XmlPullParser.START_TAG) {
                    val tag = parser.name
                    if (tag == "addon") {
                        inAddon = true
                        id = parser.getAttributeValue(null, "id").orEmpty()
                        name = parser.getAttributeValue(null, "name").orEmpty()
                        version = parser.getAttributeValue(null, "version").orEmpty()
                    } else if (inAddon && tag == "extension") {
                        if (parser.getAttributeValue(null, "point") == PLUGIN_POINT) {
                            isPlugin = true
                            library = parser.getAttributeValue(null, "library").orEmpty()
                        }
                    } else if (inAddon && tag == "asset") {
                        val key = parser.getAttributeValue(null, "key").orEmpty()
                        val text = parser.nextText().orEmpty()
                        if (text.isNotBlank()) {
                            val file = File(folder, text)
                            if (key == "icon" && file.isFile) iconFile = file else if (key == "fanart" && file.isFile) fanartFile = file
                        }
                    }
                } else if (event == XmlPullParser.END_TAG && parser.name == "addon") {
                    inAddon = false
                }
                event = parser.next()
            }
        }
        if (iconFile == null) {
            iconFile = listOf(File(folder, "icon.png"), File(folder, "icon.jpg")).firstOrNull { it.isFile }
        }
        if (fanartFile == null) {
            fanartFile = listOf(File(folder, "fanart.jpg"), File(folder, "fanart.png")).firstOrNull { it.isFile }
        }
        if (id.isBlank()) return null
        return KodiInstalledAddon(
            id = id,
            name = cleanMarkup(name).ifBlank { id },
            version = version,
            library = if (isPlugin) library else "",
            iconFile = iconFile,
            fanartFile = fanartFile,
            folder = folder,
        )
    }
}

/** Reads a Kodi repository index (addons.xml.gz) and keeps the pluginsource entries. */
object KodiRepository {

    fun fetchIndex(baseUrl: String): List<KodiRepoAddon> {
        val url = URL(baseUrl.trimEnd(SLASH) + SLASH + "addons.xml.gz")
        val conn = (url.openConnection() as HttpURLConnection).apply {
            connectTimeout = 20000
            readTimeout = 60000
        }
        try {
            GZIPInputStream(conn.inputStream).use { input -> return parseIndex(input) }
        } finally {
            conn.disconnect()
        }
    }

    private fun parseIndex(input: InputStream): List<KodiRepoAddon> {
        val result = mutableListOf<KodiRepoAddon>()
        var id = ""
        var name = ""
        var version = ""
        var library = ""
        var isPlugin = false
        var iconUrl: String? = null
        var fanartUrl: String? = null
        var inAddon = false
        val parser = XmlPullParserFactory.newInstance().newPullParser()
        parser.setInput(input, null)
        var event = parser.eventType
        while (event != XmlPullParser.END_DOCUMENT) {
            if (event == XmlPullParser.START_TAG) {
                val tag = parser.name
                if (tag == "addon") {
                    inAddon = true
                    isPlugin = false
                    library = ""
                    iconUrl = null
                    fanartUrl = null
                    id = parser.getAttributeValue(null, "id").orEmpty()
                    name = parser.getAttributeValue(null, "name").orEmpty()
                    version = parser.getAttributeValue(null, "version").orEmpty()
                } else if (inAddon && tag == "extension") {
                    if (parser.getAttributeValue(null, "point") == PLUGIN_POINT) {
                        isPlugin = true
                        library = parser.getAttributeValue(null, "library").orEmpty()
                    }
                } else if (inAddon && tag == "asset") {
                    val key = parser.getAttributeValue(null, "key").orEmpty()
                    val text = parser.nextText().orEmpty()
                    if (key == "icon") iconUrl = text
                    if (key == "fanart") fanartUrl = text
                }
            } else if (event == XmlPullParser.END_TAG && parser.name == "addon") {
                if (inAddon && isPlugin && id.isNotBlank()) {
                    result.add(KodiRepoAddon(id, cleanMarkup(name).ifBlank { id }, version, library, iconUrl, fanartUrl))
                }
                inAddon = false
            }
            event = parser.next()
        }
        return result
    }
}

/** Downloads one repository addon zip and unpacks it into the addon store. */
object KodiInstaller {

    fun install(context: Context, addon: KodiRepoAddon, baseUrl: String) {
        val url = URL(
            baseUrl.trimEnd(SLASH) + SLASH + addon.id + SLASH + addon.id + "-" + addon.version + ".zip",
        )
        val conn = (url.openConnection() as HttpURLConnection).apply {
            connectTimeout = 20000
            readTimeout = 120000
        }
        val tmp = File(KodiStore.rootDir(context), addon.id + ".zip")
        try {
            conn.inputStream.use { input -> tmp.outputStream().use { output -> input.copyTo(output) } }
            unzip(tmp, File(KodiStore.addonsDir(context), addon.id))
        } finally {
            conn.disconnect()
            tmp.delete()
        }
    }

    fun installLocal(context: Context, uri: Uri): String {
        val staging = File(KodiStore.rootDir(context), "staging")
        staging.deleteRecursively()
        val tmp = File(context.cacheDir, "incoming" + ".zip")
        try {
            val input = context.contentResolver.openInputStream(uri) ?: throw IllegalArgumentException()
            input.use { stream -> tmp.outputStream().use { output -> stream.copyTo(output) } }
            unzip(tmp, staging)
            val addon = KodiStore.parseInstalled(staging) ?: throw IllegalArgumentException()
            val target = File(KodiStore.addonsDir(context), addon.id)
            target.deleteRecursively()
            if (!staging.renameTo(target)) {
                staging.copyRecursively(target, overwrite = true)
                staging.deleteRecursively()
            }
            return addon.id
        } finally {
            tmp.delete()
            staging.deleteRecursively()
        }
    }

    private fun unzip(zipFile: File, target: File) {
        val zip = ZipFile(zipFile)
        try {
            val entries = zip.entries().toList()
            val addonEntry = entries.map { it.name }.filter { it.endsWith("addon.xml") }.minByOrNull { it.length }
            val prefix = if (addonEntry == null) "" else addonEntry.substring(0, addonEntry.length - ADDON_XML_LEN)
            val targetPath = target.canonicalPath
            for (entry in entries) {
                var relative = entry.name
                if (prefix.isNotEmpty() && relative.startsWith(prefix)) {
                    relative = relative.substring(prefix.length)
                }
                if (relative.isEmpty()) continue
                val out = File(target, relative)
                val outPath = out.canonicalPath
                if (outPath != targetPath && !outPath.startsWith(targetPath + File.separatorChar)) continue
                if (entry.isDirectory) {
                    out.mkdirs()
                    continue
                }
                out.parentFile?.mkdirs()
                zip.getInputStream(entry).use { input -> out.outputStream().use { output -> input.copyTo(output) } }
            }
        } finally {
            zip.close()
        }
    }
}

/** The Kodi-Light on/off switch of the Kodi page. */
object KodiPrefs {

    fun enabled(context: Context): Boolean =
        context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE).getBoolean(PREFS_ENABLED, false)

    fun setEnabled(context: Context, value: Boolean) {
        context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE).edit().putBoolean(PREFS_ENABLED, value).apply()
    }
}
