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
private const val SCRIPT_POINT = "xbmc.python.script"
private const val CONTEXT_PREFIX = "xbmc.context."
private const val PREFS_NAME = "kodi_light"
private const val PREFS_ENABLED = "enabled"
private const val PREFS_REPOS = "repositories"
private const val PREFS_HIDDEN_ADDONS = "hidden_addons"
private const val PREFS_ADDON_ORDER = "addon_order"
private const val REPO_POINT = "xbmc.addon.repository"
private const val MODULE_POINT = "xbmc.python.module"
private const val NEWLINE = '\n'
private const val ADDON_XML_LEN = 9

/** An addon already unpacked under the app files directory. */
data class KodiInstalledAddon(
    val id: String,
    val name: String,
    val version: String,
    val library: String,
    val isPlugin: Boolean,
    val isAvPlugin: Boolean = false,
    val iconFile: File?,
    val fanartFile: File?,
    val repoBaseUrl: String? = null,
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
    val isRepository: Boolean = false,
    val repoBaseUrl: String? = null,
    val sourceBaseUrl: String = "",
    val isModule: Boolean = false,
)

fun cleanMarkup(text: String): String { // also used for runner notes (1b.7)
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

    private fun findArtwork(folder: File, prefix: String): File? =
        folder.walkTopDown().maxDepth(3)
            .filter { it.isFile && it.name.lowercase().startsWith(prefix) && !it.name.lowercase().endsWith(".xml") }
            .minByOrNull { it.path.length }

    fun parseInstalled(folder: File): KodiInstalledAddon? {
        val xml = File(folder, "addon.xml")
        if (!xml.isFile) return null
        var id = ""
        var name = ""
        var version = ""
        var library = ""
        var isPlugin = false
        var isPluginSource = false
        var inPluginSource = false
        var provides = ""
        var iconFile: File? = null
        var fanartFile: File? = null
        var isRepository = false
        var repoInfo = ""
        var repoDatadir = ""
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
                        val point = parser.getAttributeValue(null, "point").orEmpty()
                        inPluginSource = point == PLUGIN_POINT
                        if (point == PLUGIN_POINT) isPluginSource = true
                        if (point == PLUGIN_POINT || point == SCRIPT_POINT || point.startsWith(CONTEXT_PREFIX)) {
                            isPlugin = true
                            // An addon can declare both pluginsource and script (e.g. TMDb Helper);
                            // the pluginsource library is the one Kodi opens from the Videos menu.
                            if (point == PLUGIN_POINT || library.isBlank()) {
                                library = parser.getAttributeValue(null, "library").orEmpty()
                            }
                        } else if (point == REPO_POINT) {
                            isRepository = true
                        }
                    } else if (inAddon && inPluginSource && tag == "provides") {
                        provides = parser.nextText().orEmpty().trim()
                    } else if (inAddon && tag == "asset") {
                        val key = parser.getAttributeValue(null, "key").orEmpty()
                        val text = parser.nextText().orEmpty()
                        if (text.isNotBlank()) {
                            val direct = File(folder, text)
                            val file = if (direct.isFile) direct else folder.walkTopDown().maxDepth(3).firstOrNull { it.isFile && it.name == text.substringAfterLast(SLASH) }
                            if (key == "icon") iconFile = file else if (key == "fanart") fanartFile = file
                        }
                    } else if (inAddon && tag == "info") {
                        repoInfo = parser.nextText().orEmpty()
                    } else if (inAddon && tag == "datadir") {
                        repoDatadir = parser.nextText().orEmpty()
                    }
                } else if (event == XmlPullParser.END_TAG && parser.name == "addon") {
                    inAddon = false
                    inPluginSource = false
                }
                event = parser.next()
            }
        }
        if (iconFile == null) iconFile = findArtwork(folder, "icon")
        if (fanartFile == null) fanartFile = findArtwork(folder, "fanart")
        if (id.isBlank()) return null
        return KodiInstalledAddon(
            id = id,
            name = cleanMarkup(name).ifBlank { id },
            version = version,
            library = if (isPlugin) library else "",
            isPlugin = isPlugin,
            isAvPlugin = isPluginSource && !id.startsWith("inputstream.") && !id.startsWith("script.module.") && (provides.isBlank() || provides.contains("video") || provides.contains("audio")),
            iconFile = iconFile,
            fanartFile = fanartFile,
            repoBaseUrl = if (isRepository) KodiRepository.normalizeBase(repoDatadir.ifBlank { repoInfo }).ifBlank { null } else null,
            folder = folder,
        )
    }

    /** Dependency addon ids declared via requires/import elements in this addon's addon.xml. */
    fun requiresOf(folder: File): List<String> = requiresWithOptional(folder).map { it.first }

    /** Dependency ids declared optional=true: install when available, never report missing. */
    fun optionalRequiresOf(folder: File): Set<String> =
        requiresWithOptional(folder).filter { it.second }.map { it.first }.toSet()

    private fun requiresWithOptional(folder: File): List<Pair<String, Boolean>> {
        val xml = File(folder, "addon.xml")
        if (!xml.isFile) return emptyList()
        val result = mutableListOf<Pair<String, Boolean>>()
        var inRequires = false
        val parser = XmlPullParserFactory.newInstance().newPullParser()
        xml.inputStream().use { input ->
            parser.setInput(input, null)
            var event = parser.eventType
            while (event != XmlPullParser.END_DOCUMENT) {
                if (event == XmlPullParser.START_TAG) {
                    val tag = parser.name
                    if (tag == "requires") {
                        inRequires = true
                    } else if (inRequires && tag == "import") {
                        val depId = parser.getAttributeValue(null, "addon").orEmpty()
                        val optional = parser.getAttributeValue(null, "optional")
                        if (depId.isNotBlank()) result.add(Pair(depId, optional.equals("true", ignoreCase = true)))
                    }
                } else if (event == XmlPullParser.END_TAG && parser.name == "requires") {
                    inRequires = false
                }
                event = parser.next()
            }
        }
        return result
    }

    /** Directory to put on the python path so this addon's module can be imported. */
    fun moduleLibraryDir(addon: KodiInstalledAddon): String {
        val xml = File(addon.folder, "addon.xml")
        var library = ""
        if (xml.isFile) {
            val parser = XmlPullParserFactory.newInstance().newPullParser()
            xml.inputStream().use { input ->
                parser.setInput(input, null)
                var event = parser.eventType
                while (event != XmlPullParser.END_DOCUMENT && library.isEmpty()) {
                    if (event == XmlPullParser.START_TAG && parser.name == "extension" && parser.getAttributeValue(null, "point") == MODULE_POINT) {
                        library = parser.getAttributeValue(null, "library").orEmpty()
                    }
                    event = parser.next()
                }
            }
        }
        if (library.isBlank()) return addon.folder.absolutePath
        val libFile = File(addon.folder, library)
        return when {
            libFile.isDirectory -> libFile.absolutePath
            libFile.isFile -> libFile.parentFile?.absolutePath ?: addon.folder.absolutePath
            else -> addon.folder.absolutePath
        }
    }

    /** Transitive module library dirs of everything this addon depends on (installed ones). */
    fun modulePathsFor(context: Context, addon: KodiInstalledAddon): List<String> {
        val byId = installed(context).associateBy { it.id }
        val out = LinkedHashSet<String>()
        val visited = mutableSetOf(addon.id)
        fun visit(current: KodiInstalledAddon) {
            for (depId in requiresOf(current.folder)) {
                if (!visited.add(depId)) continue
                val dep = byId[depId] ?: continue
                out.add(moduleLibraryDir(dep))
                visit(dep)
            }
        }
        visit(addon)
        return out.toList()
    }

    /**
     * Installs missing dependency addons declared via requires elements
     * from the given repository bases (Kodi behaviour), recursively,
     * depth-limited. Core addons (xbmc.*) and binary addons
     * (inputstream.*, visualization.*) are skipped - the shim and the
     * player provide those. Returns a short report of every dependency
     * that could not be satisfied, for the on-screen status line.
     */
    fun ensureDependencies(context: Context, addon: KodiInstalledAddon, bases: List<String>): List<String> {
        val report = mutableListOf<String>()
        if (bases.isEmpty()) return report
        val visited = mutableSetOf(addon.id)
        var installedMap = installed(context).associateBy { it.id }
        var index: List<KodiRepoAddon>? = null
        fun repoIndex(): List<KodiRepoAddon> {
            if (index == null) {
                index = bases.flatMap { base ->
                    runCatching { KodiRepository.fetchIndex(base) }.getOrElse { failure ->
                        report.add("repository index failed: " + base + " - " + (failure.message ?: failure.javaClass.simpleName))
                        emptyList()
                    }
                }
            }
            return index ?: emptyList()
        }
        fun resolve(current: KodiInstalledAddon, depth: Int) {
            if (depth > 4) return
            val deps = requiresOf(current.folder)
            val optionalDeps = optionalRequiresOf(current.folder)
            if (depth == 0 && deps.isEmpty()) {
                report.add("no declared dependencies: " + current.id)
            }
            for (depId in deps) {
                if (depId.startsWith("xbmc.")) continue
                if (depId.startsWith("inputstream.")) continue
                if (depId.startsWith("visualization.")) continue
                if (!visited.add(depId)) continue
                val installedDep = installedMap[depId]
                if (installedDep != null) {
                    resolve(installedDep, depth + 1)
                    continue
                }
                val entry = repoIndex().firstOrNull { it.id == depId }
                if (entry == null) {
                    if (depId !in optionalDeps) report.add("missing: " + depId + ": not in repositories")
                    continue
                }
                val base = entry.sourceBaseUrl.ifBlank { bases.firstOrNull().orEmpty() }
                if (base.isBlank()) continue
                val installResult = runCatching { KodiInstaller.install(context, entry, base) }
                installResult.onFailure { failure ->
                    report.add("install failed: " + depId + " - " + (failure.message ?: failure.javaClass.simpleName))
                }
                if (installResult.isSuccess) {
                    installedMap = installed(context).associateBy { it.id }
                }
                installedMap[depId]?.let { resolve(it, depth + 1) }
            }
        }
        resolve(addon, 0)
        return report
    }
}

/** Reads a Kodi repository index (addons.xml.gz) and keeps the pluginsource entries. */
object KodiRepository {

    private const val INDEX_TTL_MS = 600_000L

    private val indexCache = java.util.concurrent.ConcurrentHashMap<String, Pair<Long, List<KodiRepoAddon>>>()

    fun normalizeBase(url: String): String {
        var out = url.trim().trimEnd(SLASH)
        val marker = "/addons.xml"
        val markerIndex = out.indexOf(marker)
        if (markerIndex >= 0) out = out.substring(0, markerIndex)
        if (out.endsWith("/zip")) out = out.substring(0, out.length - 4)
        return out.trimEnd(SLASH)
    }

    fun fetchIndex(baseUrl: String): List<KodiRepoAddon> {
        val now = System.currentTimeMillis()
        val hit = indexCache[baseUrl]
        if (hit != null && now - hit.first < INDEX_TTL_MS) return hit.second
        val fetched = fetchIndexUncached(baseUrl)
        indexCache[baseUrl] = now to fetched
        return fetched
    }

    private fun fetchIndexUncached(baseUrl: String): List<KodiRepoAddon> {
        val base = baseUrl.trimEnd(SLASH)
        try {
            try {
                return fetchCompressed(base + SLASH + "addons.xml.gz", baseUrl)
            } catch (failure: Exception) {
                return fetchPlain(base + SLASH + "addons.xml", baseUrl)
            }
        } catch (failure: Exception) {
            // Some repositories keep their index one level above the zip
            // datadir (e.g. a zips folder). Walk up like Kodi separate
            // info and datadir handling, but keep zip downloads on baseUrl.
            val parent = base.substringBeforeLast(SLASH)
            if (parent == base || parent.isBlank() || !parent.contains(SLASH)) throw failure
            return fetchIndex(parent).map { it.copy(sourceBaseUrl = baseUrl) }
        }
    }

    private fun fetchCompressed(urlText: String, sourceBase: String): List<KodiRepoAddon> {
        val conn = (URL(urlText).openConnection() as HttpURLConnection).apply {
            connectTimeout = 20000
            readTimeout = 60000
        }
        try {
            GZIPInputStream(conn.inputStream).use { input -> return parseIndex(input, sourceBase) }
        } finally {
            conn.disconnect()
        }
    }

    private fun fetchPlain(urlText: String, sourceBase: String): List<KodiRepoAddon> {
        val conn = (URL(urlText).openConnection() as HttpURLConnection).apply {
            connectTimeout = 20000
            readTimeout = 60000
        }
        try {
            return conn.inputStream.use { input -> parseIndex(input, sourceBase) }
        } finally {
            conn.disconnect()
        }
    }

    private fun parseIndex(input: InputStream, sourceBase: String): List<KodiRepoAddon> {
        val result = mutableListOf<KodiRepoAddon>()
        var id = ""
        var name = ""
        var version = ""
        var library = ""
        var isPlugin = false
        var isModule = false
        var iconUrl: String? = null
        var fanartUrl: String? = null
        var isRepository = false
        var repoInfo = ""
        var repoDatadir = ""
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
                    isModule = false
                    library = ""
                    iconUrl = null
                    fanartUrl = null
                    isRepository = false
                    repoInfo = ""
                    repoDatadir = ""
                    id = parser.getAttributeValue(null, "id").orEmpty()
                    name = parser.getAttributeValue(null, "name").orEmpty()
                    version = parser.getAttributeValue(null, "version").orEmpty()
                } else if (inAddon && tag == "extension") {
                    val point = parser.getAttributeValue(null, "point").orEmpty()
                    if (point == PLUGIN_POINT || point == SCRIPT_POINT || point.startsWith(CONTEXT_PREFIX)) {
                        isPlugin = true
                        library = parser.getAttributeValue(null, "library").orEmpty()
                    } else if (point == MODULE_POINT) {
                        isModule = true
                    } else if (point == REPO_POINT) {
                        isRepository = true
                    }
                } else if (inAddon && tag == "asset") {
                    val key = parser.getAttributeValue(null, "key").orEmpty()
                    val text = parser.nextText().orEmpty()
                    if (key == "icon") iconUrl = text
                    if (key == "fanart") fanartUrl = text
                } else if (inAddon && tag == "info") {
                    repoInfo = parser.nextText().orEmpty()
                } else if (inAddon && tag == "datadir") {
                    repoDatadir = parser.nextText().orEmpty()
                }
            } else if (event == XmlPullParser.END_TAG && parser.name == "addon") {
                if (inAddon && isPlugin && id.isNotBlank()) {
                    result.add(KodiRepoAddon(id, cleanMarkup(name).ifBlank { id }, version, library, iconUrl, fanartUrl, sourceBaseUrl = sourceBase))
                } else if (inAddon && isModule && id.isNotBlank()) {
                    result.add(
                        KodiRepoAddon(
                            id, cleanMarkup(name).ifBlank { id }, version, library, iconUrl, fanartUrl,
                            isModule = true,
                            sourceBaseUrl = sourceBase,
                        ),
                    )
                } else if (inAddon && isRepository && id.isNotBlank()) {
                    result.add(
                        KodiRepoAddon(
                            id, cleanMarkup(name).ifBlank { id }, version, library, iconUrl, fanartUrl,
                            isRepository = true,
                            repoBaseUrl = KodiRepository.normalizeBase(repoDatadir.ifBlank { repoInfo }).ifBlank { null },
                            sourceBaseUrl = sourceBase,
                        ),
                    )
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
        KodiStore.rootDir(context).mkdirs()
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
        target.mkdirs()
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

    fun repositories(context: Context): List<String> =
        context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE).getString(PREFS_REPOS, null)
            ?.split(NEWLINE)?.map { it.trim() }?.filter { it.isNotBlank() }?.distinct() ?: emptyList()

    fun setRepositories(context: Context, urls: List<String>) {
        context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE).edit()
            .putString(PREFS_REPOS, urls.joinToString(NEWLINE.toString())).apply()
    }

    fun hiddenAddons(context: Context): List<String> =
        context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE).getString(PREFS_HIDDEN_ADDONS, null)
            ?.split(NEWLINE)?.map { it.trim() }?.filter { it.isNotBlank() }?.distinct() ?: emptyList()

    fun setHiddenAddons(context: Context, ids: List<String>) {
        context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE).edit()
            .putString(PREFS_HIDDEN_ADDONS, ids.joinToString(NEWLINE.toString())).apply()
    }

    fun addonOrder(context: Context): List<String> =
        context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE).getString(PREFS_ADDON_ORDER, null)
            ?.split(NEWLINE)?.map { it.trim() }?.filter { it.isNotBlank() }?.distinct() ?: emptyList()

    fun setAddonOrder(context: Context, ids: List<String>) {
        context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE).edit()
            .putString(PREFS_ADDON_ORDER, ids.joinToString(NEWLINE.toString())).apply()
    }
}
