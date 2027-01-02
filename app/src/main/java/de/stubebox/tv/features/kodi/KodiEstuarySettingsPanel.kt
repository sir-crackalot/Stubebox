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
import androidx.compose.foundation.layout.widthIn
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
import androidx.compose.ui.draw.scale
import androidx.compose.ui.focus.FocusRequester
import androidx.compose.ui.focus.focusRequester
import androidx.compose.ui.focus.onFocusChanged
import androidx.compose.ui.graphics.BlendMode
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.ColorFilter
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.Shadow
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.input.key.onKeyEvent
import androidx.compose.ui.graphics.painter.BitmapPainter
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.TextUnit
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
                "textures/overlays/arrowdown.png",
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

/** Estuary UpDownArrows: down (next) and up (previous) chevrons for spinner settings. */
@Composable
private fun EstuarySpinner(
    skin: EstuarySkin,
    scale: Float,
    focused: Boolean,
    enabled: Boolean,
    onPrevious: () -> Unit,
    onNext: () -> Unit,
) {
    fun s(v: Number): Dp = (v.toFloat() * scale).mpx
    val tint = if (focused) skin.color("button_focus", 0xFF12A0C7L) else skin.color("grey", 0xFFA0A0A0L)
    val alpha = if (enabled) 1f else 0.4f
    Row(verticalAlignment = Alignment.CenterVertically) {
        Box(
            Modifier.size(width = s(42), height = s(28))
                .clickable(enabled = enabled, indication = null, interactionSource = remember { MutableInteractionSource() }) { onNext() },
        ) {
            EstuaryTexture(
                skin.bitmap("textures/overlays/arrowdown.png"),
                Modifier.fillMaxSize(),
                tint,
                alpha,
                ContentScale.Fit,
            )
        }
        Box(
            Modifier.size(width = s(42), height = s(28))
                .clickable(enabled = enabled, indication = null, interactionSource = remember { MutableInteractionSource() }) { onPrevious() },
        ) {
            EstuaryTexture(
                skin.bitmap("textures/overlays/arrowdown.png"),
                Modifier.fillMaxSize().scale(scaleX = 1f, scaleY = -1f),
                tint,
                alpha,
                ContentScale.Fit,
            )
        }
    }
}

/** Estuary's DefaultDialogSelectLayout (1220x750) used for multiselect list settings. */
@Composable
private fun EstuaryMultiSelectDialog(
    skin: EstuarySkin,
    fontFamily: FontFamily?,
    title: String,
    options: List<String>,
    values: List<String>,
    selected: Set<String>,
    okText: String,
    cancelText: String,
    entriesText: String,
    onConfirm: (Set<String>) -> Unit,
    onDismiss: () -> Unit,
) {
    val density = LocalDensity.current
    Dialog(
        onDismissRequest = onDismiss,
        properties = DialogProperties(dismissOnBackPress = true, dismissOnClickOutside = false, usePlatformDefaultWidth = false),
    ) {
        BoxWithConstraints(Modifier.fillMaxSize().background(skin.color("black", 0xFF000000L).copy(alpha = 0.5f))) {
            val scale = minOf(maxWidth / 1220.mpx, maxHeight / 750.mpx).coerceIn(0.22f, 1f)
            fun s(v: Number): Dp = (v.toFloat() * scale).mpx
            fun f(v: Number): TextUnit = v.mpxSp
            fun estuaryStyle(size: Number, weight: FontWeight = FontWeight.Normal) = TextStyle(
                fontFamily = fontFamily,
                fontSize = f(size),
                fontWeight = weight,
            )
            fun minH(size: Number, factor: Float, designHeight: Number): Dp =
                maxOf(s(designHeight), with(density) { f(size).toDp() } * factor)
            val rowH = minH(22, 1.45f, 70)
            val buttonH = minH(24, 1.5f, 100)
            val buttonStep = buttonH - s(10)
            var chosen by remember(title) { mutableStateOf(selected) }
            var focused by remember(title) { mutableStateOf(0) }
            val listFocus = remember { FocusRequester() }
            LaunchedEffect(title) {
                delay(30)
                runCatching { listFocus.requestFocus() }
            }
            fun toggle(index: Int) {
                if (index < 0 || index >= options.size) return
                focused = index
                val value = values.getOrNull(index) ?: options[index]
                chosen = if (value in chosen) chosen - value else chosen + value
            }
            Box(
                Modifier.width(s(1220)).height(s(750)).align(Alignment.Center)
                    .clip(RoundedCornerShape(s(12)))
                    .background(skin.color("dialog_tint", 0xFF1A2123L)),
            ) {
                EstuaryTexture(skin.bitmap("textures/colors/white.png"), Modifier.fillMaxSize(), skin.color("dialog_tint", 0xFF1A2123L))
                Box(Modifier.fillMaxWidth().height(s(70)).background(skin.color("button_focus", 0xFF12A0C7L).copy(alpha = 0.18f))) {
                    EstuaryTexture(skin.bitmap("textures/colors/white70.png"), Modifier.fillMaxSize(), skin.color("button_focus", 0xFF12A0C7L))
                }
                Row(
                    Modifier.fillMaxWidth().height(s(70)).padding(start = s(40), end = s(40)),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Text(
                        title,
                        style = estuaryStyle(32, FontWeight.Bold),
                        color = skin.color("white", 0xFFF0F0F0L),
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                        modifier = Modifier.weight(1f),
                    )
                    EstuaryTexture(skin.bitmap("textures/icons/settings.png"), Modifier.size(s(32)), skin.color("white", 0xFFF0F0F0L))
                }
                Box(Modifier.offset(x = s(0), y = s(80)).width(s(920)).height(s(668))) {
                    EstuaryTexture(skin.bitmap("textures/buttons/dialogbutton-nofo.png"), Modifier.fillMaxSize(), skin.color("dialog_tint", 0xFF1A2123L))
                }
                Box(
                    Modifier.offset(x = s(20), y = s(100)).width(s(880)).height(s(630))
                        .focusRequester(listFocus)
                        .onKeyEvent { keyEvent ->
                            when (keyEvent.nativeKeyEvent.keyCode) {
                                android.view.KeyEvent.KEYCODE_DPAD_DOWN -> {
                                    focused = (focused + 1).coerceAtMost(options.lastIndex)
                                    true
                                }
                                android.view.KeyEvent.KEYCODE_DPAD_UP -> {
                                    focused = (focused - 1).coerceAtLeast(0)
                                    true
                                }
                                android.view.KeyEvent.KEYCODE_DPAD_CENTER, android.view.KeyEvent.KEYCODE_ENTER -> {
                                    toggle(focused)
                                    true
                                }
                                else -> false
                            }
                        },
                ) {
                    LazyColumn(Modifier.fillMaxSize()) {
                        itemsIndexed(options) { index, option ->
                            val isFocused = index == focused
                            val isSelected = (values.getOrNull(index) ?: option) in chosen
                            Box(
                                Modifier.fillMaxWidth().height(rowH)
                                    .clickable(interactionSource = remember { MutableInteractionSource() }, indication = null) {
                                        toggle(index)
                                    },
                            ) {
                                EstuaryTexture(
                                    skin.bitmap(if (isFocused) "textures/lists/focus.png" else "textures/colors/white.png"),
                                    Modifier.fillMaxSize(),
                                    skin.color(if (isFocused) "button_focus" else "dialog_tint", if (isFocused) 0xFF12A0C7L else 0xFF1A2123L),
                                    alpha = if (isFocused) 1f else 0.85f,
                                )
                                Row(
                                    Modifier.fillMaxSize().padding(start = s(40), end = s(40)),
                                    verticalAlignment = Alignment.CenterVertically,
                                ) {
                                    Text(
                                        option,
                                        style = estuaryStyle(24),
                                        color = if (isFocused) skin.color("white", 0xFFF0F0F0L) else skin.color("grey", 0xFFA0A0A0L),
                                        maxLines = 1,
                                        overflow = TextOverflow.Ellipsis,
                                        modifier = Modifier.weight(1f),
                                    )
                                    if (isSelected) {
                                        Box(
                                            Modifier.size(s(18)).clip(RoundedCornerShape(50))
                                                .background(skin.color("button_focus", 0xFF12A0C7L)),
                                        )
                                    }
                                }
                            }
                        }
                    }
                }
                Box(
                    Modifier.offset(x = s(910), y = s(100)).width(s(12)).height(s(630))
                        .background(skin.color("border_alpha", 0x60FFFFFFL), RoundedCornerShape(s(6))),
                )
                val perPage = with(density) { (s(630).toPx() / rowH.toPx()).toInt() }.coerceAtLeast(1)
                val page = focused / perPage + 1
                val pages = (options.size + perPage - 1) / perPage
                Text(
                    options.size.toString() + " " + entriesText + "  " + page.toString() + "/" + pages.toString(),
                    style = estuaryStyle(18),
                    color = skin.color("grey", 0xFFA0A0A0L),
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                    textAlign = TextAlign.Right,
                    modifier = Modifier.offset(x = s(925), y = s(710)).width(s(275)).height(s(35)),
                )
                Column(
                    Modifier.offset(x = s(920), y = s(80)).width(s(280)),
                    verticalArrangement = Arrangement.spacedBy(buttonStep - buttonH),
                ) {
                    listOf(
                        okText to { onConfirm(chosen) },
                        cancelText to onDismiss,
                    ).forEach { (label, action) ->
                        val interaction = remember { MutableInteractionSource() }
                        var hasFocus by remember { mutableStateOf(false) }
                        Box(
                            Modifier.fillMaxWidth().height(buttonH)
                                .clip(RoundedCornerShape(s(8)))
                                .background(if (hasFocus) skin.color("button_focus", 0xFF12A0C7L) else skin.color("dialog_tint", 0xFF1A2123L))
                                .clickable(interactionSource = interaction, indication = null, onClick = action)
                                .onFocusChanged { hasFocus = it.isFocused },
                        ) {
                            EstuaryTexture(
                                skin.bitmap(if (hasFocus) "textures/buttons/dialogbutton-fo.png" else "textures/buttons/dialogbutton-nofo.png"),
                                Modifier.fillMaxSize(),
                                if (hasFocus) skin.color("button_focus", 0xFF12A0C7L) else skin.color("dialog_tint", 0xFF1A2123L),
                                alpha = 0.5f,
                            )
                            Text(
                                label,
                                style = estuaryStyle(24, FontWeight.Bold),
                                color = skin.color("white", 0xFFF0F0F0L),
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis,
                                textAlign = TextAlign.Center,
                                modifier = Modifier.fillMaxSize().padding(start = s(10), end = s(10)),
                            )
                        }
                    }
                }
            }
        }
    }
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

@Composable
private fun EstuaryToggle(
    checked: Boolean,
    skin: EstuarySkin,
    modifier: Modifier,
) {
    val track = if (checked) skin.color("button_focus", 0xFF12A0C7L) else skin.color("grey", 0xFF6A6A6AL)
    Box(
        modifier.clip(RoundedCornerShape(50)),
    ) {
        Box(Modifier.fillMaxSize().background(track.copy(alpha = 0.85f)))
        Box(
            Modifier.align(if (checked) Alignment.CenterEnd else Alignment.CenterStart)
                .padding(horizontal = 2.mpx)
                .size(20.mpx)
                .clip(RoundedCornerShape(50))
                .background(skin.color("white", 0xFFF0F0F0L)),
        )
    }
}

/**
 * Estuary's DialogAddonSettings.xml rendered natively at its exact 1820x900 proportions
 * (categories rail, Standard level button, control area, OK/Cancel/Default buttons,
 * scrollbar and description area), using the shipped Estuary palette/textures and the
 * APK's font family / font size setting (Darstellung > Schriften & Textgroesse).
 * Typography uses mpxSp so the user's font settings apply; row and button heights grow
 * with the font so bigger text never clips or overlaps.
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
    val context = LocalContext.current
    val density = LocalDensity.current
    val fontFamily = LocalMainFontFamily.current
    val skin = remember(context) { EstuarySkin.load(context) }
    val separatorText = stringResource(R.string.kodi_estuary_context_separator)
    val maskedText = stringResource(R.string.kodi_estuary_masked_value)
    val titleText = stringResource(R.string.kodi_estuary_settings_for, addon.name)
    val okText = stringResource(R.string.kodi_estuary_ok)
    val cancelText = stringResource(R.string.kodi_estuary_cancel)
    val entriesText = stringResource(R.string.kodi_estuary_entries)
    val defaultsText = stringResource(R.string.kodi_estuary_defaults)
    val levelNames = listOf(
        stringResource(R.string.kodi_estuary_level_basic),
        stringResource(R.string.kodi_estuary_default),
        stringResource(R.string.kodi_estuary_level_advanced),
        stringResource(R.string.kodi_estuary_level_expert),
    )
    val restartText = stringResource(R.string.kodi_estuary_restart_required)
    val labels = remember(entries, separatorText) { kodiSettingDisambiguatedLabels(entries, separatorText) }
    val availableLevels = remember(entries) { (0..3).filter { lvl -> entries.any { it.level == lvl } } }
    var settingsLevel by remember(addon.id) {
        mutableStateOf(if (1 in availableLevels) 1 else (availableLevels.firstOrNull() ?: 1))
    }
    val levelText = levelNames[settingsLevel.coerceIn(0, 3)]
    val allowed = remember(entries, settingsLevel) {
        val shown = entries.filter { it.level <= settingsLevel }
        val keepHeadings = HashSet<Int>()
        var pendingHeading: Int? = null
        for ((idx, entry) in shown.withIndex()) {
            if (entry.type == KodiAddonSettings.TYPE_LSEP) {
                pendingHeading = idx
            } else if (entry.type != KodiAddonSettings.TYPE_INFO) {
                pendingHeading?.let { keepHeadings.add(it) }
                pendingHeading = null
            }
        }
        shown.filterIndexed { idx, entry -> entry.type != KodiAddonSettings.TYPE_LSEP || idx in keepHeadings }
    }
    val categories = remember(allowed) { allowed.map { it.category }.distinct() }
    var selectedCategory by remember(addon.id) { mutableStateOf(categories.firstOrNull().orEmpty()) }
    val activeCategory = selectedCategory.takeIf { it in categories }.orEmpty().ifBlank { categories.firstOrNull().orEmpty() }
    val visible = remember(allowed, activeCategory) { allowed.filter { it.category == activeCategory } }
    var focusedIndex by remember(addon.id, selectedCategory) { mutableStateOf(0) }
    var multiSetting by remember(addon.id) { mutableStateOf<KodiSettingEntry?>(null) }

    LaunchedEffect(selectedCategory, visible.size) {
        delay(30)
        runCatching { entry.requestFocus() }
    }

    Dialog(
        onDismissRequest = onBack,
        properties = DialogProperties(dismissOnBackPress = true, dismissOnClickOutside = false, usePlatformDefaultWidth = false),
    ) {
        BoxWithConstraints(Modifier.fillMaxSize().background(skin.color("black", 0xFF000000L).copy(alpha = 0.5f))) {
            val scale = minOf(maxWidth / 1820.mpx, maxHeight / 900.mpx).coerceIn(0.22f, 1f)
            fun s(v: Number): Dp = (v.toFloat() * scale).mpx
            fun f(v: Number): TextUnit = v.mpxSp
            fun estuaryStyle(size: Number, weight: FontWeight = FontWeight.Normal, italic: Boolean = false) = TextStyle(
                fontFamily = fontFamily,
                fontSize = f(size),
                fontWeight = weight,
                fontStyle = if (italic) FontStyle.Italic else FontStyle.Normal,
            )
            fun minH(size: Number, factor: Float, designHeight: Number): Dp =
                maxOf(s(designHeight), with(density) { f(size).toDp() } * factor)

            val catCount = categories.size.coerceAtLeast(1)
            val catGap = s(25)
            val catH = minOf(minH(24, 1.6f, 120), (s(596) + catGap * (catCount - 1)) / catCount)
            val catStep = (catH - catGap).coerceAtLeast(s(60))
            val rowH = minH(26, 1.5f, 70)
            val buttonH = minH(24, 1.5f, 100)
            val buttonStep = buttonH - s(10)

            Box(
                Modifier.width(s(1820)).height(s(900)).align(Alignment.Center)
                    .clip(RoundedCornerShape(s(12)))
                    .background(skin.color("dialog_tint", 0xFF1A2123L)),
            ) {
                // DialogBackgroundCommons: colors/white.png tinted dialog_tint + cyan header bar.
                EstuaryTexture(skin.bitmap("textures/colors/white.png"), Modifier.fillMaxSize(), skin.color("dialog_tint", 0xFF1A2123L))
                Box(Modifier.fillMaxWidth().height(s(70)).background(skin.color("button_focus", 0xFF12A0C7L).copy(alpha = 0.18f))) {
                    EstuaryTexture(skin.bitmap("textures/colors/white70.png"), Modifier.fillMaxSize(), skin.color("button_focus", 0xFF12A0C7L))
                }
                Row(
                    Modifier.fillMaxWidth().height(s(70)).padding(start = s(40), end = s(40)),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Text(
                        titleText,
                        style = estuaryStyle(32, FontWeight.Bold).copy(shadow = Shadow(skin.color("black", 0xFF000000L), androidx.compose.ui.geometry.Offset.Zero, with(density) { s(2).toPx() })),
                        color = skin.color("white", 0xFFF0F0F0L),
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                        modifier = Modifier.weight(1f),
                    )
                    EstuaryTexture(skin.bitmap("textures/icons/settings.png"), Modifier.size(s(32)), skin.color("white", 0xFFF0F0F0L))
                }

                // Categories Area (Estuary XML: left 29, top 80, width 400, height 596, itemgap -25).
                Column(
                    Modifier.offset(x = s(29), y = s(80)).width(s(390)).height(s(596)),
                    verticalArrangement = Arrangement.spacedBy(catStep - catH),
                ) {
                    categories.forEach { category ->
                        val interaction = remember { MutableInteractionSource() }
                        var hasFocus by remember { mutableStateOf(false) }
                        val active = category == selectedCategory || hasFocus
                        Box(
                            Modifier.fillMaxWidth().height(catH)
                                .clip(RoundedCornerShape(s(40)))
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
                                alpha = 0.55f,
                            )
                            Text(
                                category.ifBlank { addon.name },
                                style = estuaryStyle(25, FontWeight.Bold),
                                color = if (active) skin.color("white", 0xFFF0F0F0L) else skin.color("grey", 0xFFA0A0A0L),
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis,
                                modifier = Modifier.fillMaxSize().padding(start = s(20), end = s(20)),
                                textAlign = TextAlign.Center,
                            )
                        }
                    }
                }

                // Standard / settings level button (Estuary XML: left 29, top 700, width 390, height 120).
                // Clicking cycles Basic / Standard / Advanced / Expert like Kodi's settings level selector.
                val levelInteraction = remember { MutableInteractionSource() }
                var levelFocused by remember { mutableStateOf(false) }
                Column(
                    Modifier.offset(x = s(29), y = s(700)).width(s(390))
                        .clip(RoundedCornerShape(s(12)))
                        .background(if (levelFocused) skin.color("button_focus", 0xFF12A0C7L).copy(alpha = 0.35f) else Color.Transparent)
                        .clickable(interactionSource = levelInteraction, indication = null) {
                            if (availableLevels.size > 1) {
                                settingsLevel = availableLevels.firstOrNull { it > settingsLevel }
                                    ?: availableLevels.first()
                                selectedCategory = ""
                                focusedIndex = 0
                            }
                        }
                        .onFocusChanged { levelFocused = it.isFocused },
                ) {
                    Row(
                        Modifier.fillMaxWidth().height(s(110)),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(s(20)),
                    ) {
                        EstuaryTexture(skin.bitmap("textures/icons/settings.png"), Modifier.size(s(40)), skin.color("button_focus", 0xFF12A0C7L))
                        Text(
                            levelText,
                            style = estuaryStyle(25, FontWeight.Bold),
                            color = if (levelFocused) skin.color("white", 0xFFF0F0F0L) else skin.color("grey", 0xFFA0A0A0L),
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis,
                        )
                    }
                    Text(
                        restartText,
                        style = estuaryStyle(18, FontWeight.Normal, italic = true),
                        color = skin.color("button_focus", 0xFF12A0C7L),
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                    )
                }

                // Control area panel (Estuary XML: left 410, top 80, width 1100, height 740).
                Box(Modifier.offset(x = s(410), y = s(80)).width(s(1100)).height(s(740))) {
                    EstuaryTexture(skin.bitmap("textures/buttons/dialogbutton-nofo.png"), Modifier.fillMaxSize(), skin.color("dialog_tint", 0xFF1A2123L))
                }

                // Control area (Estuary XML: left 429, top 100, width 1060, height 700).
                Box(Modifier.offset(x = s(429), y = s(100)).width(s(1060)).height(s(700))) {
                    if (visible.isEmpty()) {
                        Text(
                            emptyText,
                            style = estuaryStyle(25),
                            color = skin.color("grey", 0xFFA0A0A0L),
                            maxLines = 2,
                            overflow = TextOverflow.Ellipsis,
                            modifier = Modifier.padding(start = s(40), top = s(20)),
                        )
                    } else {
                        LazyColumn(Modifier.fillMaxSize()) {
                            itemsIndexed(visible) { index, setting ->
                                when (setting.type) {
                                    KodiAddonSettings.TYPE_LSEP, KodiAddonSettings.TYPE_INFO -> {
                                        Column {
                                            EstuaryTexture(
                                                skin.bitmap("textures/dialogs/separator-grey.png"),
                                                Modifier.fillMaxWidth().height(s(3)),
                                                skin.color("grey", 0xFFA0A0A0L),
                                                alpha = 0.67f,
                                            )
                                            Text(
                                                cleanMarkup(setting.label),
                                                style = estuaryStyle(25, FontWeight.Bold),
                                                color = if (setting.type == KodiAddonSettings.TYPE_LSEP) {
                                                    skin.color("button_focus", 0xFF12A0C7L)
                                                } else {
                                                    skin.color("grey", 0xFFA0A0A0L)
                                                },
                                                maxLines = 1,
                                                overflow = TextOverflow.Ellipsis,
                                                textAlign = TextAlign.Center,
                                                modifier = Modifier.fillMaxWidth().padding(start = s(40), end = s(40), top = s(12), bottom = s(8)),
                                            )
                                        }
                                    }
                                    else -> {
                                        val interaction = remember { MutableInteractionSource() }
                                        var hasFocus by remember { mutableStateOf(false) }
                                        val current = kodiSettingCurrent(setting, values)
                                        val enabled = setting.enabled
                                        val isBool = setting.type == KodiAddonSettings.TYPE_BOOL
                                        val isEnum = setting.type == KodiAddonSettings.TYPE_ENUM
                                        val isMulti = isEnum && setting.multiple
                                        val selectedValues = current.split("|").toSet()
                                        val display = when {
                                            isBool -> if (kodiSettingBool(current)) onText else offText
                                            isMulti -> setting.enumValues.indices
                                                .filter { setting.enumValues[it] in selectedValues }
                                                .mapNotNull { setting.enumLabels.getOrNull(it) ?: setting.enumValues.getOrNull(it) }
                                                .joinToString(", ")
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
                                                .onKeyEvent { keyEvent ->
                                                    if (!enabled) {
                                                        false
                                                    } else if (isMulti && (keyEvent.nativeKeyEvent.keyCode == android.view.KeyEvent.KEYCODE_DPAD_CENTER ||
                                                            keyEvent.nativeKeyEvent.keyCode == android.view.KeyEvent.KEYCODE_ENTER)) {
                                                        multiSetting = setting
                                                        true
                                                    } else if (!isEnum && setting.type != KodiAddonSettings.TYPE_SLIDER && setting.type != KodiAddonSettings.TYPE_NUMBER) {
                                                        false
                                                    } else {
                                                        val dir = when (keyEvent.nativeKeyEvent.keyCode) {
                                                            android.view.KeyEvent.KEYCODE_DPAD_LEFT -> -1
                                                            android.view.KeyEvent.KEYCODE_DPAD_RIGHT -> 1
                                                            else -> 0
                                                        }
                                                        if (dir == 0) {
                                                            false
                                                        } else {
                                                            focusedIndex = index
                                                            onValue(
                                                                setting.id,
                                                                if (isEnum) kodiSettingCycleEnum(setting, current, dir)
                                                                else kodiSettingCycleNumber(setting, current, dir),
                                                            )
                                                            true
                                                        }
                                                    }
                                                }
                                                .clickable(interactionSource = interaction, indication = null) {
                                                    if (!enabled) return@clickable
                                                    focusedIndex = index
                                                    when (setting.type) {
                                                        KodiAddonSettings.TYPE_BOOL -> onValue(setting.id, if (kodiSettingBool(current)) "false" else "true")
                                                        KodiAddonSettings.TYPE_ENUM -> if (setting.multiple) {
                                                            multiSetting = setting
                                                        } else {
                                                            onValue(setting.id, kodiSettingCycleEnum(setting, current, 1))
                                                        }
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
                                                Modifier.fillMaxSize().padding(start = s(40), end = s(40)),
                                                verticalAlignment = Alignment.CenterVertically,
                                            ) {
                                                Text(
                                                    cleanMarkup(setting.label),
                                                    style = estuaryStyle(25),
                                                    color = if (!enabled) {
                                                        skin.color("grey", 0xFFA0A0A0L).copy(alpha = 0.5f)
                                                    } else {
                                                        skin.color("white", 0xFFF0F0F0L)
                                                    },
                                                    maxLines = 1,
                                                    overflow = TextOverflow.Ellipsis,
                                                    modifier = Modifier.weight(1f),
                                                )
                                                if (setting.type != KodiAddonSettings.TYPE_ACTION) {
                                                    if (isBool) {
                                                        EstuaryToggle(
                                                            checked = kodiSettingBool(current),
                                                            skin = skin,
                                                            modifier = Modifier.width(s(60)).height(s(30)),
                                                        )
                                                    } else {
                                                        Row(
                                                            verticalAlignment = Alignment.CenterVertically,
                                                            horizontalArrangement = Arrangement.spacedBy(s(6)),
                                                            modifier = Modifier.padding(start = s(24)),
                                                        ) {
                                                            Text(
                                                                display,
                                                                style = estuaryStyle(25),
                                                                color = if (!enabled) {
                                                                    skin.color("grey", 0xFFA0A0A0L).copy(alpha = 0.5f)
                                                                } else if (hasFocus) {
                                                                    skin.color("white", 0xFFF0F0F0L)
                                                                } else {
                                                                    skin.color("grey", 0xFFA0A0A0L)
                                                                },
                                                                maxLines = 1,
                                                                overflow = TextOverflow.Ellipsis,
                                                                modifier = Modifier.widthIn(max = s(400)),
                                                            )
                                                            if (isEnum) {
                                                                EstuarySpinner(
                                                                    skin = skin,
                                                                    scale = scale,
                                                                    focused = hasFocus,
                                                                    enabled = enabled,
                                                                    onPrevious = if (isMulti) {
                                                                        { multiSetting = setting }
                                                                    } else {
                                                                        { onValue(setting.id, kodiSettingCycleEnum(setting, current, -1)) }
                                                                    },
                                                                    onNext = if (isMulti) {
                                                                        { multiSetting = setting }
                                                                    } else {
                                                                        { onValue(setting.id, kodiSettingCycleEnum(setting, current, 1)) }
                                                                    },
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
                        }
                    }
                }

                // Scrollbar (Estuary XML: left 1489, top 100, width 12, height 700).
                Box(
                    Modifier.offset(x = s(1489), y = s(100)).width(s(12)).height(s(700))
                        .background(skin.color("border_alpha", 0x60FFFFFFL), RoundedCornerShape(s(6))),
                )

                // OK / Abbrechen / Standardwerte buttons (Estuary XML: left 1510, top 92, width 300).
                Column(
                    Modifier.offset(x = s(1510), y = s(92)).width(s(300)),
                    verticalArrangement = Arrangement.spacedBy(buttonStep - buttonH),
                ) {
                    listOf(
                        okText to onBack,
                        cancelText to onBack,
                        defaultsText to {
                            for (setting in entries) {
                                if (setting.type != KodiAddonSettings.TYPE_LSEP &&
                                    setting.type != KodiAddonSettings.TYPE_INFO &&
                                    setting.type != KodiAddonSettings.TYPE_ACTION
                                ) {
                                    onValue(setting.id, setting.defaultValue)
                                }
                            }
                        },
                    ).forEach { (label, action) ->
                        val interaction = remember { MutableInteractionSource() }
                        var hasFocus by remember { mutableStateOf(false) }
                        Box(
                            Modifier.fillMaxWidth().height(buttonH)
                                .clip(RoundedCornerShape(s(8)))
                                .background(if (hasFocus) skin.color("button_focus", 0xFF12A0C7L) else skin.color("dialog_tint", 0xFF1A2123L))
                                .clickable(interactionSource = interaction, indication = null, onClick = action)
                                .onFocusChanged { hasFocus = it.isFocused },
                        ) {
                            EstuaryTexture(
                                skin.bitmap(if (hasFocus) "textures/buttons/dialogbutton-fo.png" else "textures/buttons/dialogbutton-nofo.png"),
                                Modifier.fillMaxSize(),
                                if (hasFocus) skin.color("button_focus", 0xFF12A0C7L) else skin.color("dialog_tint", 0xFF1A2123L),
                                alpha = 0.5f,
                            )
                            Text(
                                label,
                                style = estuaryStyle(24, FontWeight.Bold),
                                color = skin.color("white", 0xFFF0F0F0L),
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis,
                                textAlign = TextAlign.Center,
                                modifier = Modifier.fillMaxSize().padding(start = s(10), end = s(10)),
                            )
                        }
                    }
                }

                // Description area (Estuary XML: left 50, top 815, right 50, height 70, font12, button_focus).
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
                    style = estuaryStyle(22, FontWeight.Normal, italic = true),
                    color = skin.color("button_focus", 0xFF12A0C7L),
                    maxLines = 2,
                    overflow = TextOverflow.Ellipsis,
                    textAlign = TextAlign.Center,
                    modifier = Modifier.offset(x = s(50), y = s(815)).width(s(1720)).height(s(70)),
                )
            }
        }
    }
    val activeMulti = multiSetting
    if (activeMulti != null) {
        val multiOptions = if (activeMulti.enumLabels.isNotEmpty()) activeMulti.enumLabels else activeMulti.enumValues
        if (multiOptions.isNotEmpty()) {
            val stored = values[activeMulti.id].orEmpty().split("|").toSet()
            EstuaryMultiSelectDialog(
                skin = skin,
                fontFamily = fontFamily,
                title = activeMulti.heading.ifBlank { activeMulti.label },
                options = multiOptions,
                values = activeMulti.enumValues.takeIf { it.size == multiOptions.size } ?: multiOptions,
                selected = stored,
                okText = okText,
                cancelText = cancelText,
                entriesText = entriesText,
                onConfirm = { chosen ->
                    onValue(activeMulti.id, chosen.joinToString("|"))
                    multiSetting = null
                },
                onDismiss = { multiSetting = null },
            )
        }
    }
}
