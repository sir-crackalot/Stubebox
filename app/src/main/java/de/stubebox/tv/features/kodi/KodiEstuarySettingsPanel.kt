package de.stubebox.tv.features.kodi

import android.content.Context
import android.graphics.BitmapFactory
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.focus.FocusRequester
import androidx.compose.ui.focus.focusRequester
import androidx.compose.ui.focus.onFocusChanged
import androidx.compose.ui.graphics.BlendMode
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.ColorFilter
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.Shadow
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.painter.BitmapPainter
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.window.Dialog
import androidx.compose.ui.window.DialogProperties
import androidx.tv.material3.Text
import de.stubebox.tv.R
import de.stubebox.tv.ui.theme.LocalMainFontFamily
import de.stubebox.tv.ui.theme.mpx
import de.stubebox.tv.ui.theme.mpxSp
import kotlinx.coroutines.delay
import org.xmlpull.v1.XmlPullParser
import org.xmlpull.v1.XmlPullParserFactory
import java.util.Locale

/** Estuary palette + raw textures read from the shipped skin assets. */
private class EstuarySkin(
    private val colors: Map<String, Color>,
    private val textures: Map<String, ImageBitmap>,
) {
    fun color(name: String, fallback: Long): Color = colors[name] ?: Color(fallback)
    fun bitmap(path: String): ImageBitmap? = textures[path]

    companion object {
        private const val PREFIX = "estuary/"

        fun load(context: Context): EstuarySkin {
            val colors = LinkedHashMap<String, Color>()
            runCatching {
                context.assets.open(PREFIX + "colors/defaults.xml").use { stream ->
                    val parser = XmlPullParserFactory.newInstance().newPullParser()
                    parser.setInput(stream, "UTF-8")
                    var event = parser.eventType
                    while (event != XmlPullParser.END_DOCUMENT) {
                        if (event == XmlPullParser.START_TAG && parser.name == "color") {
                            val name = parser.getAttributeValue(null, "name")
                            val argb = parser.nextText().trim().toLongOrNull(16)
                            if (!name.isNullOrBlank() && argb != null) colors[name] = Color(argb)
                        }
                        event = parser.next()
                    }
                }
            }
            val paths = listOf(
                "textures/colors/white.png",
                "textures/colors/white70.png",
                "textures/colors/black.png",
                "textures/lists/focus.png",
                "textures/buttons/dialogbutton-nofo.png",
                "textures/buttons/dialogbutton-fo.png",
                "textures/dialogs/separator-grey.png",
                "textures/icons/settings.png",
            )
            val textures = LinkedHashMap<String, ImageBitmap>()
            for (path in paths) {
                runCatching {
                    context.assets.open(PREFIX + path).use { BitmapFactory.decodeStream(it)?.asImageBitmap() }
                }.getOrNull()?.let { textures[path] = it }
            }
            return EstuarySkin(colors, textures)
        }
    }
}

@Composable
private fun EstuaryTexture(
    bitmap: ImageBitmap?,
    modifier: Modifier = Modifier,
    tint: Color? = null,
    alpha: Float = 1f,
    contentScale: ContentScale = ContentScale.FillBounds,
) {
    if (bitmap == null) return
    Image(
        painter = BitmapPainter(bitmap),
        contentDescription = null,
        modifier = modifier,
        contentScale = contentScale,
        alpha = alpha,
        colorFilter = tint?.let { ColorFilter.tint(it, BlendMode.SrcIn) },
    )
}

/** Appends the nearest group/category or the raw setting ID when an addon reuses a label. */
internal fun kodiSettingDisambiguatedLabels(entries: List<KodiSettingEntry>, separator: String): Map<String, String> {
    val editable = entries.filter { it.type != KodiAddonSettings.TYPE_LSEP && it.type != KodiAddonSettings.TYPE_INFO }
    val duplicates = editable
        .groupBy { it.label.trim().lowercase(Locale.ROOT) }
        .filter { it.value.size > 1 }
    val out = LinkedHashMap<String, String>()
    for (entry in editable) {
        val peers = duplicates[entry.label.trim().lowercase(Locale.ROOT)].orEmpty()
        if (peers.size <= 1) {
            out[entry.id] = entry.label
            continue
        }
        val suffix = entry.group.takeIf { it.isNotBlank() }
            ?: entry.category.takeIf { it.isNotBlank() }
            ?: entry.id
        val distinct = peers.count {
            (it.group.takeIf { g -> g.isNotBlank() }
                ?: it.category.takeIf { c -> c.isNotBlank() }
                ?: it.id) == suffix
        } == 1
        out[entry.id] = if (suffix.isNotBlank() && distinct) {
            entry.label + separator + suffix
        } else {
            entry.label + separator + entry.id
        }
    }
    return out
}

/**
 * Estuary's DialogAddonSettings.xml rendered natively: the real Estuary palette, textures and
 * 1820x900 layout proportions, but with responsive spacing and the app's own font family / font
 * size setting (Darstellung > Schriften & Textgroesse). Typography uses mpxSp (so the APK's font
 * size and UI zoom settings apply), and row/button heights derive from those sp sizes so larger
 * fonts never squash or overlap. The bottom description bar shows group/category/ID and <help>
 * so duplicate labels (API-Key etc.) are unambiguous; hidden values are masked.
 */
@Composable
fun KodiEstuarySettingsList(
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
    onBack: () -> Unit,
) {
    val context = androidx.compose.ui.platform.LocalContext.current
    val density = LocalDensity.current
    val fontFamily = LocalMainFontFamily.current
    val skin = remember(context) { EstuarySkin.load(context) }
    val separatorText = stringResource(R.string.kodi_estuary_context_separator)
    val maskedText = stringResource(R.string.kodi_estuary_masked_value)
    val labels = remember(entries, separatorText) { kodiSettingDisambiguatedLabels(entries, separatorText) }
    val categories = remember(entries) { entries.map { it.category }.distinct() }
    var selectedCategory by remember(addon.id) { mutableStateOf(categories.firstOrNull().orEmpty()) }
    val visible = remember(entries, selectedCategory) { entries.filter { it.category == selectedCategory } }
    var focusedIndex by remember(addon.id, selectedCategory) { mutableStateOf(0) }

    LaunchedEffect(selectedCategory, visible.size) {
        delay(30)
        runCatching { entry.requestFocus() }
    }

    fun estuaryStyle(size: Number, weight: FontWeight = FontWeight.Normal) = TextStyle(
        fontFamily = fontFamily,
        fontSize = size.mpxSp,
        fontWeight = weight,
    )

    Dialog(
        onDismissRequest = onBack,
        properties = DialogProperties(dismissOnBackPress = true, dismissOnClickOutside = false, usePlatformDefaultWidth = false),
    ) {
        BoxWithConstraints(Modifier.fillMaxSize().background(skin.color("black", 0xFF000000L).copy(alpha = 0.55f))) {
            val pad = 14.mpx
            val gap = 10.mpx
            val innerW = maxWidth - pad * 2
            val innerH = maxHeight - pad * 2
            val headerH = with(density) { 34.mpxSp.toDp() } + 24.mpx
            val footerH = with(density) { 22.mpxSp.toDp() } + 24.mpx
            val bodyTop = headerH + gap
            val bodyH = (innerH - bodyTop - footerH - gap * 2).coerceAtLeast(60.mpx)
            val railW = (innerW * 0.28f).coerceIn(110.mpx, 300.mpx)
            val panelX = railW + gap
            val panelW = (innerW - panelX).coerceAtLeast(80.mpx)
            val rowH = (with(density) { 28.mpxSp.toDp() } * 1.9f).coerceAtLeast(44.mpx)
            val catH = (with(density) { 24.mpxSp.toDp() } * 2.0f).coerceAtLeast(46.mpx)
            val inner = 10.mpx

            Box(
                Modifier.offset(x = pad, y = pad).width(innerW).height(innerH)
                    .clip(RoundedCornerShape(12.mpx))
                    .background(skin.color("dialog_tint", 0xFF1A2123L)),
            ) {
                // DialogBackgroundCommons: colors/white.png tinted dialog_tint + cyan header bar.
                EstuaryTexture(skin.bitmap("textures/colors/white.png"), Modifier.fillMaxSize(), skin.color("dialog_tint", 0xFF1A2123L))
                Box(Modifier.fillMaxWidth().height(headerH).background(skin.color("button_focus", 0xFF12A0C7L).copy(alpha = 0.18f))) {
                    EstuaryTexture(skin.bitmap("textures/colors/white70.png"), Modifier.fillMaxSize(), skin.color("button_focus", 0xFF12A0C7L))
                }
                Row(
                    Modifier.fillMaxWidth().height(headerH).padding(start = 20.mpx, end = 20.mpx),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(12.mpx),
                ) {
                    EstuaryTexture(skin.bitmap("textures/icons/settings.png"), Modifier.size(28.mpx), skin.color("button_focus", 0xFF12A0C7L))
                    Text(
                        addon.name,
                        style = estuaryStyle(34, FontWeight.Bold).copy(shadow = Shadow(skin.color("black", 0xFF000000L), androidx.compose.ui.geometry.Offset.Zero, with(density) { 2.mpx.toPx() })),
                        color = skin.color("white", 0xFFF0F0F0L),
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                    )
                }

                // Categories Area (Estuary left rail).
                LazyColumn(
                    Modifier.offset(y = bodyTop).width(railW).height(bodyH),
                    verticalArrangement = Arrangement.spacedBy(6.mpx),
                ) {
                    itemsIndexed(categories) { index, category ->
                        val interaction = remember { MutableInteractionSource() }
                        var hasFocus by remember { mutableStateOf(false) }
                        val active = category == selectedCategory || hasFocus
                        Box(
                            Modifier.fillMaxWidth().height(catH)
                                .clip(RoundedCornerShape(10.mpx))
                                .background(if (active) skin.color("button_focus", 0xFF12A0C7L) else skin.color("dialog_tint", 0xFF1A2123L))
                                .clickable(interactionSource = interaction, indication = null) {
                                    selectedCategory = category
                                    focusedIndex = 0
                                }
                                .onFocusChanged { hasFocus = it.isFocused },
                        ) {
                            EstuaryTexture(
                                skin.bitmap(if (active) "textures/buttons/dialogbutton-fo.png" else "textures/buttons/dialogbutton-nofo.png"),
                                Modifier.fillMaxSize(),
                                if (active) skin.color("button_focus", 0xFF12A0C7L) else skin.color("dialog_tint", 0xFF1A2123L),
                                alpha = 0.35f,
                            )
                            Text(
                                category.ifBlank { addon.name },
                                style = estuaryStyle(24, FontWeight.Bold),
                                color = if (active) skin.color("white", 0xFFF0F0F0L) else skin.color("grey", 0xFFA0A0A0L),
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis,
                                modifier = Modifier.fillMaxSize().padding(start = 10.mpx, end = 10.mpx),
                                textAlign = androidx.compose.ui.text.style.TextAlign.Center,
                            )
                        }
                        if (index < categories.lastIndex) {
                            EstuaryTexture(skin.bitmap("textures/dialogs/separator-grey.png"), Modifier.fillMaxWidth().height(2.mpx), skin.color("grey", 0xFFA0A0A0L))
                        }
                    }
                }

                // Control area panel.
                Box(
                    Modifier.offset(x = panelX, y = bodyTop).width(panelW).height(bodyH)
                        .clip(RoundedCornerShape(10.mpx)),
                ) {
                    EstuaryTexture(skin.bitmap("textures/buttons/dialogbutton-nofo.png"), Modifier.fillMaxSize(), skin.color("dialog_tint", 0xFF1A2123L))
                }

                Box(
                    Modifier.offset(x = panelX + inner, y = bodyTop + inner)
                        .width(panelW - inner * 2).height(bodyH - inner * 2),
                ) {
                    if (visible.isEmpty()) {
                        Text(
                            emptyText,
                            style = estuaryStyle(26),
                            color = skin.color("grey", 0xFFA0A0A0L),
                            maxLines = 2,
                            overflow = TextOverflow.Ellipsis,
                            modifier = Modifier.padding(start = 12.mpx, top = 12.mpx),
                        )
                    } else {
                        LazyColumn(Modifier.fillMaxSize(), verticalArrangement = Arrangement.spacedBy(6.mpx)) {
                            itemsIndexed(visible) { index, setting ->
                                when (setting.type) {
                                    KodiAddonSettings.TYPE_LSEP, KodiAddonSettings.TYPE_INFO -> {
                                        Column(Modifier.padding(top = 8.mpx)) {
                                            EstuaryTexture(
                                                skin.bitmap("textures/dialogs/separator-grey.png"),
                                                Modifier.fillMaxWidth().height(2.mpx),
                                                skin.color("grey", 0xFFA0A0A0L),
                                            )
                                            Text(
                                                cleanMarkup(setting.label),
                                                style = estuaryStyle(24, FontWeight.Bold),
                                                color = if (setting.type == KodiAddonSettings.TYPE_LSEP) {
                                                    skin.color("button_focus", 0xFF12A0C7L)
                                                } else {
                                                    skin.color("grey", 0xFFA0A0A0L)
                                                },
                                                maxLines = 1,
                                                overflow = TextOverflow.Ellipsis,
                                                modifier = Modifier.padding(start = 12.mpx, top = 8.mpx, bottom = 4.mpx),
                                            )
                                        }
                                    }
                                    else -> {
                                        val interaction = remember { MutableInteractionSource() }
                                        var hasFocus by remember { mutableStateOf(false) }
                                        val current = kodiSettingCurrent(setting, values)
                                        val display = when {
                                            setting.type == KodiAddonSettings.TYPE_BOOL -> if (kodiSettingBool(current)) onText else offText
                                            setting.type == KodiAddonSettings.TYPE_ENUM -> kodiSettingEnumLabel(setting, current)
                                            setting.hidden && setting.type == KodiAddonSettings.TYPE_STRING -> maskedText
                                            else -> current
                                        }
                                        Box(
                                            Modifier.fillMaxWidth().height(rowH)
                                                .then(if (index == 0) Modifier.focusRequester(entry) else Modifier)
                                                .onFocusChanged {
                                                    hasFocus = it.isFocused
                                                    if (it.isFocused) focusedIndex = index
                                                }
                                                .clickable(interactionSource = interaction, indication = null) {
                                                    focusedIndex = index
                                                    when (setting.type) {
                                                        KodiAddonSettings.TYPE_BOOL -> onValue(setting.id, if (kodiSettingBool(current)) "false" else "true")
                                                        KodiAddonSettings.TYPE_ENUM -> onValue(setting.id, kodiSettingCycleEnum(setting, current, 1))
                                                        KodiAddonSettings.TYPE_SLIDER, KodiAddonSettings.TYPE_NUMBER -> onValue(setting.id, kodiSettingCycleNumber(setting, current, 1))
                                                        KodiAddonSettings.TYPE_STRING -> onEditText(setting)
                                                        KodiAddonSettings.TYPE_ACTION -> onAction(setting)
                                                        else -> Unit
                                                    }
                                                },
                                        ) {
                                            EstuaryTexture(
                                                skin.bitmap(if (hasFocus) "textures/lists/focus.png" else "textures/colors/white.png"),
                                                Modifier.fillMaxSize(),
                                                skin.color(if (hasFocus) "button_focus" else "dialog_tint", if (hasFocus) 0xFF12A0C7L else 0xFF1A2123L),
                                                alpha = if (hasFocus) 1f else 0.85f,
                                            )
                                            Row(
                                                Modifier.fillMaxSize().padding(start = 16.mpx, end = 16.mpx),
                                                verticalAlignment = Alignment.CenterVertically,
                                            ) {
                                                Text(
                                                    labels[setting.id] ?: cleanMarkup(setting.label),
                                                    style = estuaryStyle(28),
                                                    color = skin.color("white", 0xFFF0F0F0L),
                                                    maxLines = 1,
                                                    overflow = TextOverflow.Ellipsis,
                                                    modifier = Modifier.weight(1f),
                                                )
                                                if (setting.type != KodiAddonSettings.TYPE_ACTION) {
                                                    Text(
                                                        display,
                                                        style = estuaryStyle(28),
                                                        color = if (hasFocus) skin.color("white", 0xFFF0F0F0L) else skin.color("grey", 0xFFA0A0A0L),
                                                        maxLines = 1,
                                                        overflow = TextOverflow.Ellipsis,
                                                        modifier = Modifier.padding(start = 12.mpx),
                                                    )
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }

                // Scrollbar.
                Box(
                    Modifier.offset(x = panelX + panelW - 6.mpx, y = bodyTop).width(4.mpx).height(bodyH)
                        .background(skin.color("border_alpha", 0x60FFFFFFL), RoundedCornerShape(2.mpx)),
                )

                // Description area (Estuary font12 / button_focus).
                val described = visible.getOrNull(focusedIndex)
                val description = buildString {
                    if (described != null) {
                        append(listOfNotNull(described.label, described.group, described.category, described.id).joinToString(separatorText))
                        if (described.help.isNotBlank()) {
                            append("\n")
                            append(described.help)
                        }
                    }
                }
                Text(
                    description,
                    style = estuaryStyle(22),
                    color = skin.color("button_focus", 0xFF12A0C7L),
                    maxLines = 2,
                    overflow = TextOverflow.Ellipsis,
                    modifier = Modifier.offset(x = 12.mpx, y = innerH - footerH)
                        .width(innerW - 24.mpx).height(footerH),
                )
            }
        }
    }
}
