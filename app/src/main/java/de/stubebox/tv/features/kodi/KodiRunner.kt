package de.stubebox.tv.features.kodi

import android.content.Context
import com.chaquo.python.Python
import de.stubebox.tv.R
import de.stubebox.tv.core.network.StreamHeaders
import java.io.File
import java.net.URLDecoder
import java.util.concurrent.Callable
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit
import java.util.concurrent.TimeoutException
import java.util.concurrent.atomic.AtomicInteger
import org.json.JSONArray
import org.json.JSONObject

/** A playable target handed from the Kodi runner to the shell player. */
data class KodiPlayTarget(
    val url: String,
    val title: String? = null,
    val userAgent: String? = null,
    val httpHeaders: String? = null,
    val manifestType: String? = null,
)

/** One item of a plugin directory listing, as produced by the xbmc shim. */
data class KodiDirItem(
    val url: String,
    val label: String,
    val label2: String,
    val isFolder: Boolean,
    val thumb: String?,
    val fanart: String?,
    val plot: String?,
)

data class KodiRunOutcome(
    val items: List<KodiDirItem> = emptyList(),
    val playTarget: KodiPlayTarget? = null,
    val errorLine: String? = null,
    val endedEmpty: Boolean = false,
    val note: String? = null,
    val openSettingsId: String? = null,
)

/**
 * Runs Kodi plugins through the embedded CPython (Phase 1b). Each call
 * executes the addon entry point with Kodi-style argv and returns the
 * recorded directory listing or resolved stream as structured data.
 */
object KodiRunner {

    private val handleCounter = AtomicInteger(1)

    private const val RUN_TIMEOUT_SEC = 120L
    private const val ABORT_GRACE_SEC = 15L

    fun settingsOverrides(context: Context, addonId: String): Map<String, String> {
        val raw = prefs(context, addonId).getString(KEY_VALUES, null) ?: return emptyMap()
        return runCatching {
            val obj = JSONObject(raw)
            val out = LinkedHashMap<String, String>()
            for (key in obj.keys()) out[key] = obj.optString(key)
            out
        }.getOrDefault(emptyMap())
    }

    fun saveSettings(context: Context, addonId: String, values: Map<String, String>) {
        val merged = LinkedHashMap(settingsOverrides(context, addonId))
        merged.putAll(values)
        val obj = JSONObject()
        for ((key, value) in merged) obj.put(key, value)
        prefs(context, addonId).edit().putString(KEY_VALUES, obj.toString()).apply()
    }

    private fun prefs(context: Context, addonId: String) =
        context.getSharedPreferences(PREFS_PREFIX + addonId, Context.MODE_PRIVATE)

    fun run(context: Context, addon: KodiInstalledAddon, pluginUrl: String, query: String, repoBases: List<String> = emptyList()): KodiRunOutcome {
        KodiPython.ensureStarted(context)
        val depReport = runCatching { KodiStore.ensureDependencies(context, addon, repoBases) }.getOrDefault(emptyList())
        val depNote = depReport.joinToString(" · ").ifBlank { null }
        if (depNote != null) KodiDiagnosticsLog.event(addon.id + " deps: " + depNote)
        val root = KodiStore.rootDir(context)
        val tempDir = File(context.cacheDir, "kodi/temp").apply { mkdirs() }
        val userdataDir = File(root, "userdata").apply { mkdirs() }
        val fallbackBase = "plugin://" + addon.id + "/"
        val normalizedPluginUrl = when {
            pluginUrl.isBlank() -> fallbackBase
            pluginUrl.startsWith("?") -> fallbackBase + pluginUrl.trimStart('?')
            pluginUrl.startsWith("/") -> "plugin://" + addon.id + pluginUrl
            else -> pluginUrl
        }
        val baseUrl = normalizedPluginUrl.substringBefore("?")
        val effectiveQuery = query.ifBlank { normalizedPluginUrl.substringAfter("?", "").let { if (it.isEmpty()) "" else "?" + it } }
        val config = JSONObject()
        config.put("addons_dir", KodiStore.addonsDir(context).absolutePath)
        config.put("temp_dir", tempDir.absolutePath)
        config.put("userdata_dir", userdataDir.absolutePath)
        config.put("home_dir", File(root, "home").absolutePath)
        config.put("root_dir", root.absolutePath)
        config.put("language", context.resources.configuration.locales[0].language)
        val modulePaths = JSONArray()
        for (path in KodiStore.modulePathsFor(context, addon)) modulePaths.put(path)
        config.put("module_paths", modulePaths)
        val repoBasesJson = JSONArray()
        for (base in repoBases) repoBasesJson.put(base)
        config.put("repo_bases", repoBasesJson)
        val settings = JSONObject()
        for ((key, value) in settingsOverrides(context, addon.id)) settings.put(key, value)
        config.put("settings", settings)
        val module = Python.getInstance().getModule("kodi_runner")
        module.callAttr("configure", config.toString())
        val stopSelectWatcher = java.util.concurrent.atomic.AtomicBoolean(false)
        val selectWatcher = Thread {
            while (!stopSelectWatcher.get()) {
                val taken = runCatching { module.callAttr("take_pending_select").toString() }.getOrDefault(String())
                if (taken.isNotBlank()) {
                    val chosen = runCatching {
                        val req = JSONObject(taken)
                        val optionsArray = req.optJSONArray("options") ?: JSONArray()
                        val options = List(optionsArray.length()) { index -> optionsArray.optString(index) }
                        KodiDialogBridge.showSelect(cleanMarkup(req.optString("heading")), options.map { cleanMarkup(it) }, req.optInt("preselect", -1))
                    }.getOrDefault(-1)
                    runCatching { module.callAttr("give_select_answer", chosen) }
                } else {
                    val takenText = runCatching { module.callAttr("take_pending_text").toString() }.getOrDefault(String())
                    if (takenText.isNotBlank()) {
                        val answer = runCatching {
                            val req = JSONObject(takenText)
                            KodiDialogBridge.showText(cleanMarkup(req.optString("heading")), cleanMarkup(req.optString("default")))
                        }.getOrDefault(Pair(String(), false))
                        runCatching { module.callAttr("give_text_answer", answer.first, if (answer.second) 1 else 0) }
                    } else {
                        val takenMulti = runCatching { module.callAttr("take_pending_multiselect").toString() }.getOrDefault(String())
                        if (takenMulti.isNotBlank()) {
                            val chosenMulti = runCatching {
                                val req = JSONObject(takenMulti)
                                val optionsArray = req.optJSONArray("options") ?: JSONArray()
                                val options = List(optionsArray.length()) { index -> optionsArray.optString(index) }
                                val preselectArray = req.optJSONArray("preselect") ?: JSONArray()
                                val preselect = List(preselectArray.length()) { index -> preselectArray.optInt(index) }
                                KodiDialogBridge.showMultiSelect(cleanMarkup(req.optString("heading")), options.map { cleanMarkup(it) }, preselect)
                            }.getOrDefault(emptyList<Int>())
                            runCatching { module.callAttr("give_multiselect_answer", chosenMulti.joinToString(",")) }
                        } else {
                            Thread.sleep(150)
                        }
                    }
                }
            }
        }
        selectWatcher.isDaemon = true
        selectWatcher.start()
        KodiDiagnosticsLog.event(addon.id + " start: " + redact(baseUrl + effectiveQuery))
        val handle = handleCounter.getAndIncrement()
        val executor = Executors.newSingleThreadExecutor { runnable -> Thread(runnable).apply { isDaemon = true } }
        try {
            val future = executor.submit(Callable {
                module.callAttr(
                    "run_plugin",
                    addon.folder.absolutePath,
                    addon.library.ifBlank { "default.py" },
                    baseUrl,
                    handle,
                    effectiveQuery,
                ).toString()
            })
            val raw = try {
                future.get(RUN_TIMEOUT_SEC, TimeUnit.SECONDS)
            } catch (timedOut: TimeoutException) {
                runCatching { module.callAttr("request_abort") }
                val lateRaw = runCatching { future.get(ABORT_GRACE_SEC, TimeUnit.SECONDS) }.getOrNull()
                val lateNote = lateRaw?.let { rawText ->
                    val lateObj = JSONObject(rawText)
                    lastArrayText(lateObj.optJSONArray("notifications")) ?: lastArrayText(lateObj.optJSONArray("logs"))
                }
                if (lateRaw != null) runCatching { logResult(addon.id, JSONObject(lateRaw)) }
                KodiDiagnosticsLog.event(addon.id + " timeout")
                return KodiRunOutcome(errorLine = context.getString(R.string.kodi_timeout), endedEmpty = true, note = listOfNotNull(lateNote, depNote).distinct().joinToString(" · ").ifBlank { null })
            }
            val rootObj = JSONObject(raw)
            logResult(addon.id, rootObj)
        val openSettingsId = openSettingsIdFrom(rootObj.optJSONArray("builtins"))
        val changed = rootObj.optJSONObject("settingsChanged")
        if (changed != null && changed.length() > 0) {
            val values = LinkedHashMap<String, String>()
            for (key in changed.keys()) values[key] = changed.optString(key)
            saveSettings(context, addon.id, values)
        }
        val resolved = rootObj.optJSONObject("resolved")
        if (resolved != null) {
            val item = resolved.optJSONObject("item")
            val target = playTargetFrom(item?.optString("path").orEmpty(), item, addon.name)
            if (target != null) return KodiRunOutcome(playTarget = target)
        }
        val playRequest = rootObj.optJSONObject("playRequest")
        if (playRequest != null) {
            val item = playRequest.optJSONObject("item")
            val url = playRequest.optString("url").ifBlank { item?.optString("path").orEmpty() }
            val target = playTargetFrom(url, item, addon.name)
            if (target != null) return KodiRunOutcome(playTarget = target)
        }
        val pluginNote = lastArrayText(rootObj.optJSONArray("notifications")) ?: lastArrayText(rootObj.optJSONArray("logs"))
        val note = listOfNotNull(pluginNote, depNote).distinct().joinToString(" · ").ifBlank { null }
        val items = parseItems(rootObj)
        if (items.isNotEmpty() || rootObj.optBoolean("ended")) {
            return KodiRunOutcome(items = items, endedEmpty = items.isEmpty(), note = note, openSettingsId = openSettingsId)
        }
        val error = if (rootObj.isNull("error")) null else rootObj.optString("error").ifBlank { null }
            return KodiRunOutcome(errorLine = error?.let { lastNonBlankLine(it) }, endedEmpty = true, note = note, openSettingsId = openSettingsId)
        } finally {
            stopSelectWatcher.set(true)
            executor.shutdownNow()
        }
    }

    fun directTarget(url: String, title: String?): KodiPlayTarget =
        playTargetFrom(url, null, title) ?: KodiPlayTarget(url = url, title = title)

    private fun parseItems(rootObj: JSONObject): List<KodiDirItem> {
        val arr = rootObj.optJSONArray("items") ?: return emptyList()
        val out = ArrayList<KodiDirItem>()
        for (i in 0 until arr.length()) {
            val entry = arr.optJSONObject(i) ?: continue
            val item = entry.optJSONObject("item")
            val art = item?.optJSONObject("art")
            val info = item?.optJSONObject("info")
            val url = entry.optString("url").ifBlank { item?.optString("path").orEmpty() }
            if (url.isEmpty()) continue
            out.add(
                KodiDirItem(
                    url = url,
                    label = cleanMarkup(firstNonBlank(info?.optString("title"), item?.optString("label"), url)),
                    label2 = cleanMarkup(item?.optString("label2").orEmpty()),
                    isFolder = entry.optBoolean("isFolder"),
                    thumb = art?.optString("thumb")?.ifBlank { null },
                    fanart = art?.optString("fanart")?.ifBlank { null },
                    plot = info?.optString("plot")?.ifBlank { null }?.let { cleanMarkup(it) },
                ),
            )
        }
        return out
    }

    private fun playTargetFrom(url: String, item: JSONObject?, fallbackTitle: String?): KodiPlayTarget? {
        if (url.isBlank()) return null
        var cleanUrl = url.trim()
        // FFmpeg/mpv protocol lookup is case-sensitive: HTTPS:// fails.
        SCHEME_RE.find(cleanUrl)?.let { m ->
            cleanUrl = m.groupValues[1].lowercase() + cleanUrl.substring(m.groupValues[1].length)
        }
        val headers = LinkedHashMap<String, String>()
        val pipe = cleanUrl.indexOf('|')
        if (pipe > 0) {
            val suffix = cleanUrl.substring(pipe + 1)
            if (suffix.contains('=')) {
                parseHeaderPairs(suffix, headers)
                cleanUrl = cleanUrl.substring(0, pipe)
            }
        }
        val props = item?.optJSONObject("properties")
        val streamHeaders = props?.optString("inputstream.adaptive.stream_headers")?.ifBlank { null }
        if (streamHeaders != null) parseHeaderPairs(streamHeaders, headers)
        val manifestType = props?.optString("inputstream.adaptive.manifest_type")?.ifBlank { null }
            ?: props?.optString("inputstream.manifest_type")?.ifBlank { null }
        val userAgent = props?.optString("User-Agent")?.ifBlank { null } ?: headers[KEY_USER_AGENT]
        val title = item?.optJSONObject("info")?.optString("title")?.ifBlank { null }
            ?: item?.optString("label")?.ifBlank { null }
            ?: fallbackTitle
        val cleanTitle = title?.let { cleanMarkup(it) }
        return KodiPlayTarget(
            url = cleanUrl,
            title = cleanTitle,
            userAgent = userAgent,
            httpHeaders = StreamHeaders.encode(headers),
            manifestType = manifestType,
        )
    }

    private fun parseHeaderPairs(text: String, into: MutableMap<String, String>) {
        for (part in text.split('&')) {
            val eq = part.indexOf('=')
            if (eq > 0) {
                val key = URLDecoder.decode(part.substring(0, eq), "UTF-8")
                val value = URLDecoder.decode(part.substring(eq + 1), "UTF-8")
                into[key] = value
            }
        }
    }

    private fun lastArrayText(array: JSONArray?): String? {
        if (array == null || array.length() == 0) return null
        return cleanMarkup(array.optString(array.length() - 1)).ifBlank { null }
    }

    private fun lastNonBlankLine(text: String): String? =
        text.lineSequence().filter { it.isNotBlank() }.toList().takeLast(3).reversed().joinToString(" · ") { it.trim() }.ifBlank { null }

    private fun firstNonBlank(vararg values: String?): String {
        for (value in values) if (!value.isNullOrBlank()) return value
        return ""
    }

    private fun openSettingsIdFrom(array: JSONArray?): String? {
        if (array == null) return null
        var found: String? = null
        for (i in 0 until array.length()) {
            val text = array.optString(i)
            val at = text.indexOf(OPEN_SETTINGS_PREFIX)
            if (at >= 0) {
                val inner = text.substring(at + OPEN_SETTINGS_PREFIX.length).trim().trimEnd(')')
                val cleaned = inner.trim('"', '\'')
                if (cleaned.isNotBlank()) found = cleaned
            }
        }
        return found
    }

    private fun logResult(addonId: String, obj: JSONObject) {
        logArray(addonId, obj.optJSONArray("logs"), "log")
        logArray(addonId, obj.optJSONArray("notifications"), "notify")
        val error = if (obj.isNull("error")) "" else obj.optString("error")
        if (error.isNotBlank()) {
            for (line in error.lineSequence()) {
                if (line.isNotBlank()) KodiDiagnosticsLog.event(addonId + " error: " + redact(line.trim()))
            }
        }
    }

    private fun logArray(addonId: String, array: JSONArray?, kind: String) {
        if (array == null) return
        for (i in 0 until array.length()) {
            val text = array.optString(i)
            if (text.isNotBlank()) KodiDiagnosticsLog.event(addonId + " " + kind + ": " + redact(cleanMarkup(text)))
        }
    }

    private fun redact(text: String): String =
        text.replace(Regex("https?://\\S+"), "<url>")

    private val SCHEME_RE = Regex("^([A-Za-z][A-Za-z0-9+.-]*)://")
    private const val OPEN_SETTINGS_PREFIX = "Addon.OpenSettings("
    private const val KEY_VALUES = "values"
    private const val KEY_USER_AGENT = "User-Agent"
    private const val PREFS_PREFIX = "kodi_addon_"
}
