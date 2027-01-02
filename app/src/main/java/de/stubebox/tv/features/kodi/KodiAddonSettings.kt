package de.stubebox.tv.features.kodi

import android.content.Context
import java.io.File
import java.util.Locale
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
    /** Nearest preceding lsep heading, for disambiguating repeated labels. */
    val group: String = "",
    /** Optional help text from help="" or <help>. */
    val help: String = "",
    /** option="hidden": mask the value on screen (API keys, passwords). */
    val hidden: Boolean = false,
    /** enable="false": show greyed out and ignore edits. */
    val enabled: Boolean = true,
    /** <control><multiselect>true</multiselect> / option="multiselect": list picker. */
    val multiple: Boolean = false,
    /** <control><heading> title used by the list picker dialog. */
    val heading: String = "",
    /** Kodi settings level: 0 Basic, 1 Standard, 2 Advanced, 3 Expert (4 Internal is hidden). */
    val level: Int = 0,
)

/**
 * Reads and writes Kodi addon settings natively (Phase 1c):
 * entries come from the addon settings.xml (resources/settings.xml or root settings.xml)
 * in both the old category format and the newer section/group format. Labels are
 * localized from the installed strings.po files matching the app language, with
 * English (msgid) and then any language as fallback. Current values merge the
 * profile settings.xml written by addons with the simulator preference overrides.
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
        val entries = parseEntries(context, addon)
        val values = LinkedHashMap<String, String>()
        for (entry in entries) {
            if (entry.id.isNotBlank()) values[entry.id] = entry.defaultValue
        }
        // Empty strings in a saved profile/override must not shadow a settings.xml default
        // (Kodi addons such as ARDundZDF call int(getSetting(...)) on those keys).
        for ((key, value) in profileValues(context, addon.id)) {
            if (value.isNotEmpty()) values[key] = value
        }
        for ((key, value) in KodiRunner.settingsOverrides(context, addon.id)) {
            if (value.isNotEmpty()) values[key] = value
        }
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

    /** Resolves a settings.xml action (<data>/action="") to a plugin URL for this addon. */
    fun actionPluginUrl(raw: String, addonId: String): String {
        val trimmed = raw.trim()
        if (trimmed.isEmpty()) return ""
        val builtin = Regex("""(?i)^(?:RunPlugin|Container\.(?:Refresh|Update))\((.*)\)$""")
            .find(trimmed)?.groupValues?.get(1)?.trim()?.trim('"', '\'') ?: trimmed.trim('"', '\'')
        val expanded = builtin.replace("plugin://\$ID", "plugin://" + addonId)
            .replace("\$ID", addonId).trim()
        val at = expanded.indexOf("plugin://")
        val url = if (at >= 0) {
            expanded.substring(at).substringBefore(')').trim().trim('"', '\'')
        } else if (expanded.startsWith("?")) {
            "plugin://" + addonId + "/" + expanded
        } else if (expanded.isEmpty()) {
            "plugin://" + addonId + "/"
        } else if (expanded.startsWith(addonId + "?")) {
            "plugin://" + expanded
        } else {
            expanded
        }
        return url
    }

    private fun parseDocument(file: File): Element? = runCatching {
        DocumentBuilderFactory.newInstance().newDocumentBuilder().parse(file).documentElement
    }.getOrNull()

    private fun decodeXml(raw: ByteArray): String = when {
        raw.size >= 3 && raw[0] == 0xEF.toByte() && raw[1] == 0xBB.toByte() && raw[2] == 0xBF.toByte() ->
            raw.copyOfRange(3, raw.size).toString(Charsets.UTF_8)
        raw.size >= 2 && ((raw[0] == 0xFF.toByte() && raw[1] == 0xFE.toByte()) ||
                (raw[0] == 0xFE.toByte() && raw[1] == 0xFF.toByte())) ->
            raw.toString(Charsets.UTF_16)
        else -> raw.toString(Charsets.UTF_8)
    }

    private fun parseDocumentText(text: String): Element? = runCatching {
        val clean = text
            .replace(Regex("""(?i)<\?xml[^>]*\?>"""), "")
            .replace(Regex("""(?i)<!DOCTYPE[^>]*>"""), "")
            .trimStart('\uFEFF')
            .replace(Regex("""&(?!(?:#\d+|#x[0-9a-fA-F]+|[A-Za-z][A-Za-z0-9]+);)"""), "&amp;")
        val factory = DocumentBuilderFactory.newInstance().apply { isNamespaceAware = true }
        factory.newDocumentBuilder().parse(org.xml.sax.InputSource(java.io.StringReader(clean))).documentElement
    }.getOrNull()

    /** Parses settings.xml tolerantly: bad entities, BOM/UTF-16, namespaces, or bare & are recovered. */
    private fun readSettingsRoot(file: File): Element? {
        val text = decodeXml(runCatching { file.readBytes() }.getOrNull() ?: return null)
        val direct = parseDocumentText(text)
        if (direct != null && direct.getElementsByTagNameNS("*", "setting").length > 0) return direct
        // Regex recovery: rebuild a clean document from the individual <setting ...> tags.
        val recovered = StringBuilder("<settings>")
        val tagRegex = Regex("""<setting\b[^>]*/?>""", RegexOption.IGNORE_CASE)
        val hasId = Regex("""\bid\s*=""", RegexOption.IGNORE_CASE)
        for (match in tagRegex.findAll(text)) {
            val tag = match.value
            if (!hasId.containsMatchIn(tag)) continue
            recovered.append(tag)
            if (!tag.trimEnd().endsWith("/>")) recovered.append("</setting>")
        }
        recovered.append("</settings>")
        return parseDocumentText(recovered.toString())
    }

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

    private fun localName(element: Element): String = element.tagName.substringAfter(':')

    private fun directChild(element: Element?, tag: String): Element? {
        if (element == null) return null
        for (child in childElements(element)) {
            if (localName(child) == tag) return child
        }
        return null
    }

    private fun childText(element: Element?, tag: String): String? {
        val child = directChild(element, tag) ?: return null
        return (child.textContent ?: "").trim().ifBlank { null }
    }

    private fun parseEntries(context: Context, addon: KodiInstalledAddon): List<KodiSettingEntry> {
        val candidates = listOf(
            File(File(addon.folder, "resources"), "settings.xml"),
            File(addon.folder, "settings.xml"),
        ).filter { it.isFile }
        if (candidates.isEmpty()) return emptyList()
        val language = runCatching {
            context.resources.configuration.locales[0].language
        }.getOrDefault(Locale.getDefault().language)
        val localize = loadLocalize(addon, language)
        var best = emptyList<KodiSettingEntry>()
        for (file in candidates) {
            val root = readSettingsRoot(file) ?: continue
            val parsed = ArrayList<KodiSettingEntry>()
            walk(root, "", localize, parsed)
            if (parsed.size > best.size) best = parsed
        }
        return best
    }

    private fun walk(element: Element, category: String, localize: Map<String, String>, out: MutableList<KodiSettingEntry>, inheritedGroup: String = "") {
        var group = inheritedGroup
        for (child in childElements(element)) {
            when (localName(child)) {
                "category" -> {
                    if (isHiddenElement(child)) continue
                    val rawLabel = child.getAttribute("label").ifBlank { childText(child, "label").orEmpty() }
                    val label = resolveLabel(rawLabel, localize)
                    walk(child, label.ifBlank { category }, localize, out)
                    group = ""
                }
                "group" -> {
                    if (isHiddenElement(child)) continue
                    val rawLabel = child.getAttribute("label").ifBlank { childText(child, "label").orEmpty() }
                    val groupLabel = cleanLabel(resolveLabel(rawLabel, localize), "")
                    if (groupLabel.isNotBlank()) {
                        out.add(
                            KodiSettingEntry(
                                id = "",
                                label = groupLabel,
                                type = TYPE_LSEP,
                                category = category,
                                defaultValue = "",
                                enumLabels = emptyList(),
                                enumValues = emptyList(),
                                minimum = 0.0,
                                maximum = 0.0,
                                step = 1.0,
                                integer = false,
                                actionUrl = "",
                                group = group,
                            ),
                        )
                    }
                    walk(child, category, localize, out, groupLabel.ifBlank { group })
                }
                "setting" -> {
                    val parsed = parseSetting(child, category, group, localize) ?: continue
                    out.add(parsed)
                    if (parsed.type == TYPE_LSEP) group = parsed.label
                }
                else -> walk(child, category, localize, out, group)
            }
        }
    }

    private fun parseSetting(element: Element, category: String, group: String, localize: Map<String, String>): KodiSettingEntry? {
        if (isHiddenElement(element)) return null
        val settingId = element.getAttribute("id").trim()
        val rawType = element.getAttribute("type").trim().lowercase()
        val meta = directChild(element, "meta")
        val metaType = childText(meta, "type")?.lowercase().orEmpty()
        val rawLabel = element.getAttribute("label").ifBlank { childText(element, "label").orEmpty() }
        val label = cleanLabel(resolveLabel(rawLabel, localize), settingId).ifBlank { settingId }
        val control = directChild(element, "control")
        val constraints = directChild(element, "constraints") ?: directChild(meta, "constraints")
        val optionsElement = directChild(element, "options") ?: directChild(meta, "options")
            ?: directChild(constraints, "options")
        val entries = element.getAttribute("entries").split("|").map { it.trim() }
        val enumLabels = ArrayList<String>()
        val enumValues = ArrayList<String>()
        val enumLabelTokens = ArrayList<String>()
        if (optionsElement != null) {
            for ((index, option) in childElements(optionsElement).withIndex()) {
                if (localName(option) != "option") continue
                val optionText = (option.textContent ?: "").trim()
                val optionLabelRaw = option.getAttribute("label").ifBlank { childText(option, "label").orEmpty() }
                val stored = entries.getOrNull(index).takeUnless { it.isNullOrEmpty() }
                    ?: optionText.ifBlank { resolveLabel(optionLabelRaw, localize) }
                val optionLabel = cleanLabel(resolveLabel(optionLabelRaw, localize), stored).ifBlank { stored }
                enumLabels.add(optionLabel)
                enumValues.add(stored)
                enumLabelTokens.add(optionLabelRaw)
            }
        }
        if (enumValues.isEmpty()) {
            val valuesAttr = element.getAttribute("values")
            val lvaluesAttr = element.getAttribute("lvalues")
            // Kodi: lvalues is a '|' list of localization IDs; values is a '|' list of literal
            // labels; entries overrides the stored value at each index.
            val localized = lvaluesAttr.isNotBlank()
            val rawOptions = (if (localized) lvaluesAttr else valuesAttr)
                .split("|").map { it.trim() }.filter { it.isNotEmpty() }
            for ((index, token) in rawOptions.withIndex()) {
                val cleanedLabel = cleanLabel(resolveLabel(token, localize), token)
                enumLabels.add(cleanedLabel)
                val stored = entries.getOrNull(index).takeUnless { it.isNullOrEmpty() } ?: when {
                    localized && rawType == "labelenum" -> cleanedLabel
                    localized -> index.toString()
                    rawType == "select" || rawType == "labelenum" -> token
                    else -> index.toString()
                }
                enumValues.add(stored)
                enumLabelTokens.add(token)
            }
        }
        var defaultValue = element.getAttribute("default")
            .ifBlank { childText(element, "default").orEmpty() }
            .ifBlank { childText(meta, "default").orEmpty() }
            .ifBlank { enumValues.firstOrNull().orEmpty() }
        // Kodi addons sometimes default a spinner to a localization ID instead of its stored value.
        if (defaultValue.isNotBlank() && enumValues.isNotEmpty() && defaultValue !in enumValues) {
            val match = enumLabelTokens.indexOf(defaultValue).takeIf { it >= 0 }
                ?: enumLabels.indexOf(defaultValue)
            if (match >= 0) defaultValue = enumValues[match]
        }
        var minimum = childText(constraints, "minimum")?.toDoubleOrNull()
            ?: childText(meta, "minimum")?.toDoubleOrNull() ?: 0.0
        var maximum = childText(constraints, "maximum")?.toDoubleOrNull()
            ?: childText(meta, "maximum")?.toDoubleOrNull() ?: Double.MAX_VALUE
        var step = childText(constraints, "step")?.toDoubleOrNull()
            ?: childText(constraints, "stepsize")?.toDoubleOrNull()
            ?: childText(meta, "stepsize")?.toDoubleOrNull()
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
        val optionTokens = element.getAttribute("option").trim().split("|").map { it.trim() }
        val integer = optionTokens.any { it.equals("int", true) } ||
            rawType == "integer" || rawType == "int" || metaType == "integer" || metaType == "int"
        val hidden = optionTokens.any { it.equals("hidden", true) } || metaType == "hidden"
        val enabled = element.getAttribute("enable").ifBlank { element.getAttribute("enabled") }
            .ifBlank { childText(element, "enable").orEmpty() }
            .ifBlank { childText(element, "enabled").orEmpty() }
            .trim().equals("false", true).not()
        val rawHelp = element.getAttribute("help").ifBlank { childText(element, "help").orEmpty() }
        val help = cleanLabel(resolveLabel(rawHelp, localize), "")
        val rawAction = element.getAttribute("action")
            .ifBlank { childText(element, "data").orEmpty() }
            .ifBlank { childText(element, "action").orEmpty() }
        val actionAt = rawAction.indexOf("plugin://")
        val actionUrl = if (actionAt >= 0) {
            rawAction.substring(actionAt).substringBefore(')').trim().trimEnd('"', '\'')
        } else {
            rawAction.trim()
        }
        val controlType = control?.getAttribute("type")?.trim()?.lowercase().orEmpty()
        val multiple = optionTokens.any { it.equals("multiselect", true) } ||
            childText(constraints, "allowmultiple")?.equals("true", true) == true ||
            childText(constraints, "multiselect")?.equals("true", true) == true ||
            childText(control, "multiselect")?.equals("true", true) == true ||
            childText(element, "multiselect")?.equals("true", true) == true
        val heading = cleanLabel(resolveLabel(childText(control, "heading").orEmpty(), localize), "")
        val level = childText(element, "level")?.toIntOrNull()
            ?: element.getAttribute("level").trim().toIntOrNull() ?: 0
        val baseType = rawType.ifBlank { metaType }
        val type = when {
            baseType == "lsep" -> TYPE_LSEP
            baseType == "action" -> TYPE_ACTION
            baseType == "bool" || baseType == "boolean" || baseType == "toggle" -> TYPE_BOOL
            baseType == "enum" || baseType == "labelenum" || baseType == "select" ||
                controlType == "spinner" || enumValues.isNotEmpty() -> TYPE_ENUM
            baseType == "slider" || controlType == "slider" -> TYPE_SLIDER
            baseType == "number" || baseType == "integer" || baseType == "int" || baseType == "float" -> TYPE_NUMBER
            baseType == "label" -> TYPE_INFO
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
            group = group,
            help = help,
            hidden = hidden,
            enabled = enabled,
            multiple = multiple,
            heading = heading,
            level = level,
        )
    }

    /** Kodi hides settings, groups and categories via visible="false", <visible>false</visible> or level >= 4. */
    private fun isHiddenElement(element: Element): Boolean {
        if (element.getAttribute("visible").trim().equals("false", true)) return true
        if (childText(element, "visible")?.equals("false", true) == true) return true
        val level = childText(element, "level")?.toIntOrNull()
            ?: element.getAttribute("level").trim().toIntOrNull()
        return level != null && level >= 4
    }

    private fun cleanLabel(text: String, fallback: String): String =
        cleanMarkup(text).trim().ifBlank { fallback }

    private fun resolveLabel(raw: String, localize: Map<String, String>): String {
        val trimmed = raw.trim()
        if (trimmed.startsWith("\$LOCALIZE[") && trimmed.endsWith("]")) {
            val number = trimmed.removePrefix("\$LOCALIZE[").removeSuffix("]").trim().trim('#')
            if (number.isNotEmpty() && number.all { it.isDigit() }) {
                return localize[number] ?: trimmed
            }
        }
        val plain = trimmed.trim('#')
        if (plain.isNotEmpty() && plain.all { it.isDigit() }) {
            return localize[plain] ?: trimmed
        }
        return trimmed
    }

    /** Language code of the PO folder (resource.language.de_de, English, de, values-de, ...). */
    private fun poLanguage(file: File): String {
        val folder = file.parentFile?.name?.lowercase(Locale.ROOT).orEmpty()
        val match = Regex("""(?:^|[._-])([a-z]{2})(?:[_-][a-z]{2,4})?$""").find(folder)
        return match?.groupValues?.getOrNull(1).orEmpty()
    }

    /** Loads all strings.po files: current language first, English (msgid) next, then others. */
    private fun loadLocalize(addon: KodiInstalledAddon, preferredLanguage: String): Map<String, String> {
        val langRoot = File(File(addon.folder, "resources"), "language")
        if (!langRoot.isDirectory) return emptyMap()
        val files = langRoot.walkTopDown().filter { it.isFile && it.name.equals("strings.po", true) }.toList()
        if (files.isEmpty()) return emptyMap()
        val desired = preferredLanguage.lowercase(Locale.ROOT).take(2).ifBlank { "de" }
        val ranked = files.sortedWith(
            compareBy<File>(
                {
                    when (poLanguage(it)) {
                        desired -> 0
                        "en" -> 1
                        else -> 2
                    }
                },
                { it.path.lowercase(Locale.ROOT) },
            ),
        )
        val out = LinkedHashMap<String, String>()
        for (file in ranked) {
            for ((id, value) in parsePo(file)) {
                if (value.isNotBlank() && !out.containsKey(id)) out[id] = value
            }
        }
        return out
    }

    /** Parses gettext PO with multiline msgctxt/msgid/msgstr; falls back to msgid for en_gb files. */
    private fun parsePo(file: File): Map<String, String> {
        val out = LinkedHashMap<String, String>()
        val msgctxt = StringBuilder()
        val msgid = StringBuilder()
        val msgstr = StringBuilder()
        var field = ""
        fun flush() {
            val id = msgctxt.toString().trim().trim('#')
            if (id.isNotEmpty()) {
                val msgstrText = msgstr.toString()
                val raw = if (msgstrText.isNotBlank()) msgstrText else msgid.toString()
                val value = unescapePo(raw).trim()
                if (value.isNotEmpty()) out.putIfAbsent(id, value)
            }
            msgctxt.setLength(0)
            msgid.setLength(0)
            msgstr.setLength(0)
        }
        for (line in runCatching { file.readLines() }.getOrDefault(emptyList())) {
            val trimmed = line.trim()
            when {
                trimmed.isEmpty() -> flush().also { field = "" }
                trimmed.startsWith("#") -> Unit
                trimmed.startsWith("msgctxt") -> {
                    flush()
                    field = "msgctxt"
                    msgctxt.append(quotedPart(trimmed))
                }
                trimmed.startsWith("msgid_plural") -> field = "msgid_plural"
                trimmed.startsWith("msgid") -> {
                    field = "msgid"
                    msgid.append(quotedPart(trimmed))
                }
                trimmed.startsWith("msgstr") -> {
                    field = "msgstr"
                    msgstr.append(quotedPart(trimmed))
                }
                trimmed.startsWith("\"") -> when (field) {
                    "msgctxt" -> msgctxt.append(quotedPart(trimmed))
                    "msgid" -> msgid.append(quotedPart(trimmed))
                    "msgstr" -> msgstr.append(quotedPart(trimmed))
                    else -> Unit
                }
            }
        }
        flush()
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
