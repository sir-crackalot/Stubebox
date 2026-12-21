package de.stubebox.tv.features.kodi

import android.content.Context
import java.io.File
import javax.xml.parsers.DocumentBuilderFactory
import org.w3c.dom.Element
import org.w3c.dom.Node

/** One editable entry parsed from an addon settings.xml file. */
data class KodiSettingEntry(
    val id: String,
    val label: String,
    val type: String,
    val category: String,
    val defaultValue: String,
    val enumLabels: List<String>,
    val enumValues: List<String>,
    val minimum: Double,
    val maximum: Double,
    val step: Double,
    val integer: Boolean,
    val actionUrl: String,
)

/**
 * Reads and writes Kodi addon settings natively (Phase 1c):
 * entries come from the addon resources settings.xml in both the old
 * category format and the newer section/group format. Current values
 * merge the profile settings.xml written by addons that manage their
 * own file with the simulator preference overrides. Writes go to both
 * stores so shim based addons and file based addons see the same value.
 */
object KodiAddonSettings {

    const val TYPE_BOOL = "bool"
    const val TYPE_ENUM = "enum"
    const val TYPE_SLIDER = "slider"
    const val TYPE_NUMBER = "number"
    const val TYPE_STRING = "string"
    const val TYPE_ACTION = "action"
    const val TYPE_LSEP = "lsep"
    const val TYPE_INFO = "info"

    fun load(context: Context, addon: KodiInstalledAddon): Pair<List<KodiSettingEntry>, Map<String, String>> {
        val entries = parseEntries(addon)
        val values = LinkedHashMap<String, String>()
        for (entry in entries) {
            if (entry.id.isNotBlank()) values[entry.id] = entry.defaultValue
        }
        values.putAll(profileValues(context, addon.id))
        values.putAll(KodiRunner.settingsOverrides(context, addon.id))
        return Pair(entries, values)
    }

    fun saveValue(context: Context, addon: KodiInstalledAddon, settingId: String, value: String) {
        KodiRunner.saveSettings(context, addon.id, mapOf(settingId to value))
        val profile = profileValues(context, addon.id).toMutableMap()
        profile[settingId] = value
        writeProfile(context, addon.id, profile)
    }

    private fun profileFile(context: Context, addonId: String): File {
        val dir = File(File(File(KodiStore.rootDir(context), "userdata"), "addon_data"), addonId)
        return File(dir, "settings.xml")
    }

    private fun profileValues(context: Context, addonId: String): Map<String, String> {
        val file = profileFile(context, addonId)
        if (!file.isFile) return emptyMap()
        val root = parseDocument(file) ?: return emptyMap()
        val out = LinkedHashMap<String, String>()
        val nodes = root.getElementsByTagName("setting")
        for (i in 0 until nodes.length) {
            val element = nodes.item(i) as? Element ?: continue
            val settingId = element.getAttribute("id").trim()
            if (settingId.isBlank()) continue
            val attrValue = element.getAttribute("value")
            val text = (element.textContent ?: "").trim()
            val value = attrValue.ifBlank { text }
            if (attrValue.isBlank() && text.isBlank()) continue
            out[settingId] = value
        }
        return out
    }

    private fun writeProfile(context: Context, addonId: String, values: Map<String, String>) {
        val file = profileFile(context, addonId)
        file.parentFile?.mkdirs()
        val out = StringBuilder()
        out.append("<settings version=\"2\">\n")
        for ((settingId, value) in values) {
            out.append("<setting id=\"")
            out.append(escapeAttr(settingId))
            out.append("\">")
            out.append(escapeText(value))
            out.append("</setting>\n")
        }
        out.append("</settings>\n")
        runCatching { file.writeText(out.toString()) }
    }

    private fun escapeText(text: String): String =
        text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    private fun escapeAttr(text: String): String =
        escapeText(text).replace("\"", "&quot;")

    private fun parseDocument(file: File): Element? = runCatching {
        DocumentBuilderFactory.newInstance().newDocumentBuilder().parse(file).documentElement
    }.getOrNull()

    private fun childElements(element: Element): List<Element> {
        val out = ArrayList<Element>()
        val nodes = element.childNodes
        for (i in 0 until nodes.length) {
            val node = nodes.item(i)
            if (node.nodeType == Node.ELEMENT_NODE) {
                (node as? Element)?.let { out.add(it) }
            }
        }
        return out
    }

    private fun directChild(element: Element?, tag: String): Element? {
        if (element == null) return null
        for (child in childElements(element)) {
            if (child.tagName == tag) return child
        }
        return null
    }

    private fun childText(element: Element?, tag: String): String? {
        val child = directChild(element, tag) ?: return null
        return (child.textContent ?: "").trim().ifBlank { null }
    }

    private fun parseEntries(addon: KodiInstalledAddon): List<KodiSettingEntry> {
        val file = File(File(addon.folder, "resources"), "settings.xml")
        if (!file.isFile) return emptyList()
        val root = parseDocument(file) ?: return emptyList()
        val localize = loadLocalize(addon)
        val out = ArrayList<KodiSettingEntry>()
        walk(root, "", localize, out)
        return out
    }

    private fun walk(element: Element, category: String, localize: Map<String, String>, out: MutableList<KodiSettingEntry>) {
        for (child in childElements(element)) {
            when (child.tagName) {
                "category" -> {
                    val rawLabel = child.getAttribute("label").ifBlank { childText(child, "label").orEmpty() }
                    val label = resolveLabel(rawLabel, localize)
                    walk(child, label.ifBlank { category }, localize, out)
                }
                "setting" -> parseSetting(child, category, localize)?.let { out.add(it) }
                else -> walk(child, category, localize, out)
            }
        }
    }

    private fun parseSetting(element: Element, category: String, localize: Map<String, String>): KodiSettingEntry? {
        if (element.getAttribute("visible").trim().equals("false", true)) return null
        val settingId = element.getAttribute("id").trim()
        val rawType = element.getAttribute("type").trim().lowercase()
        val meta = directChild(element, "meta")
        val metaType = childText(meta, "type")?.lowercase().orEmpty()
        val rawLabel = element.getAttribute("label").ifBlank { childText(element, "label").orEmpty() }
        val label = cleanLabel(resolveLabel(rawLabel, localize), settingId).ifBlank { settingId }
        val optionsElement = directChild(element, "options") ?: directChild(meta, "options")
        val enumLabels = ArrayList<String>()
        val enumValues = ArrayList<String>()
        if (optionsElement != null) {
            for (option in childElements(optionsElement)) {
                if (option.tagName != "option") continue
                val stored = (option.textContent ?: "").trim()
                val optionLabelRaw = option.getAttribute("label").ifBlank { childText(option, "label").orEmpty() }
                val optionLabel = cleanLabel(resolveLabel(optionLabelRaw, localize), stored).ifBlank { stored }
                enumLabels.add(optionLabel)
                enumValues.add(stored)
            }
        }
        if (enumValues.isEmpty()) {
            val valuesAttr = element.getAttribute("values")
            if (valuesAttr.isNotBlank()) {
                val labels = valuesAttr.split("|").map { it.trim() }.filter { it.isNotEmpty() }
                for ((index, optionLabel) in labels.withIndex()) {
                    val cleanedLabel = cleanLabel(resolveLabel(optionLabel, localize), optionLabel)
                    enumLabels.add(cleanedLabel)
                    enumValues.add(if (rawType == "select") cleanedLabel else index.toString())
                }
            }
        }
        val defaultValue = element.getAttribute("default")
            .ifBlank { childText(element, "default").orEmpty() }
            .ifBlank { childText(meta, "default").orEmpty() }
        var minimum = childText(meta, "minimum")?.toDoubleOrNull() ?: 0.0
        var maximum = childText(meta, "maximum")?.toDoubleOrNull() ?: Double.MAX_VALUE
        var step = childText(meta, "stepsize")?.toDoubleOrNull()
            ?: childText(meta, "step")?.toDoubleOrNull()
            ?: 1.0
        val rangeParts = element.getAttribute("range").split(",").map { it.trim().toDoubleOrNull() }
        if (rangeParts.size >= 3) {
            val lo = rangeParts[0]
            val mid = rangeParts[1]
            val hi = rangeParts[2]
            if (lo != null) minimum = lo
            if (mid != null && mid > 0.0) step = mid
            if (hi != null) maximum = hi
        } else if (rangeParts.size == 2) {
            val lo = rangeParts[0]
            val hi = rangeParts[1]
            if (lo != null) minimum = lo
            if (hi != null) maximum = hi
        }
        if (step <= 0.0) step = 1.0
        val integer = element.getAttribute("option").trim().equals("int", true) ||
            rawType == "integer" || rawType == "int" || metaType == "integer" || metaType == "int"
        val rawAction = element.getAttribute("action")
        val actionAt = rawAction.indexOf("plugin://")
        val actionUrl = if (actionAt >= 0) {
            rawAction.substring(actionAt).trim().trimEnd('"', ')')
        } else {
            rawAction.trim()
        }
        val baseType = rawType.ifBlank { metaType }
        val type = when {
            baseType == "lsep" -> TYPE_LSEP
            baseType == "action" -> TYPE_ACTION
            baseType == "bool" || baseType == "boolean" || baseType == "toggle" -> TYPE_BOOL
            baseType == "enum" -> TYPE_ENUM
            baseType == "slider" -> TYPE_SLIDER
            baseType == "select" -> TYPE_ENUM
            baseType == "number" || baseType == "integer" || baseType == "int" || baseType == "float" -> TYPE_NUMBER
            baseType == "label" -> TYPE_INFO
            enumValues.isNotEmpty() -> TYPE_ENUM
            settingId.isBlank() -> TYPE_INFO
            else -> TYPE_STRING
        }
        return KodiSettingEntry(
            id = settingId,
            label = label,
            type = type,
            category = category,
            defaultValue = defaultValue,
            enumLabels = enumLabels,
            enumValues = enumValues,
            minimum = minimum,
            maximum = maximum,
            step = step,
            integer = integer,
            actionUrl = actionUrl,
        )
    }

    private fun cleanLabel(text: String, fallback: String): String =
        cleanMarkup(text).trim().ifBlank { fallback }

    private fun resolveLabel(raw: String, localize: Map<String, String>): String {
        val trimmed = raw.trim()
        if (trimmed.startsWith("\$LOCALIZE[") && trimmed.endsWith("]")) {
            val number = trimmed.removePrefix("\$LOCALIZE[").removeSuffix("]").trim()
            return localize[number] ?: trimmed
        }
        if (trimmed.isNotEmpty() && trimmed.all { it.isDigit() }) {
            return localize[trimmed] ?: trimmed
        }
        return trimmed
    }

    private fun loadLocalize(addon: KodiInstalledAddon): Map<String, String> {
        val langRoot = File(File(addon.folder, "resources"), "language")
        if (!langRoot.isDirectory) return emptyMap()
        val files = langRoot.walkTopDown().filter { it.isFile && it.name == "strings.po" }.toList()
        if (files.isEmpty()) return emptyMap()
        val preferred = files.firstOrNull { it.path.lowercase().contains("de_") || it.path.lowercase().contains("_de") }
            ?: files.first()
        val out = LinkedHashMap<String, String>()
        var currentId = ""
        for (line in preferred.readLines()) {
            val trimmed = line.trim()
            if (trimmed.startsWith("msgctxt")) {
                currentId = quotedPart(trimmed).trim().trim('#')
            } else if (trimmed.startsWith("msgstr") && currentId.isNotEmpty()) {
                val value = unescapePo(quotedPart(trimmed))
                if (value.isNotEmpty()) out[currentId] = value
                currentId = ""
            }
        }
        return out
    }

    private fun quotedPart(line: String): String {
        val first = line.indexOf('"')
        if (first < 0) return ""
        val last = line.lastIndexOf('"')
        if (last <= first) return ""
        return line.substring(first + 1, last)
    }

    private fun unescapePo(text: String): String =
        text.replace("\\n", "\n").replace("\\t", "\t").replace("\\\"", "\"").replace("\\\\", "\\")
}
