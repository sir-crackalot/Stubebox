package de.stubebox.tv.features.settings

import androidx.compose.foundation.layout.size
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource
import de.stubebox.tv.R
import de.stubebox.tv.core.settings.SettingsRepository.NavSize
import de.stubebox.tv.core.settings.SettingsRepository.NavStyle
import de.stubebox.tv.ui.components.StubeboxIcon
import de.stubebox.tv.ui.stage.StagePopupOption
import de.stubebox.tv.ui.theme.StageColors
import de.stubebox.tv.ui.theme.mpx

/**
 * The Navigation popup's Menu labels row. OK steps to the next choice and writes it as the Size and
 * Widen on focus that give it, so the rows below follow straight away.
 */
@Composable
internal fun MenuLabelsOption(
    style: NavStyle,
    size: NavSize,
    widen: NavSize?,
    onSize: (NavSize) -> Unit,
    onWiden: (NavSize?) -> Unit,
) {
    val labels = MenuLabels.of(style, size, widen)
    StagePopupOption(
        title = stringResource(R.string.settings_nav_menu_labels),
        subtitle = stringResource(R.string.settings_nav_menu_labels_desc),
        value = stringResource(labels.labelRes),
        onClick = {
            val rail = MenuLabels.apply(MenuLabels.next(style, labels), style, size, widen)
            // Widen first: Size is what moves the content, so it changes once, with Widen already set.
            onWiden(rail.widen)
            onSize(rail.size)
        },
        leading = { StubeboxIcon(StubeboxIcon.TEXT_SIZE, StageColors.Text, Modifier.size(21.mpx)) },
    )
}

/** "Labels: When focused": the Navigation row's short summary, after the rail style. */
@Composable
internal fun menuLabelsSummary(style: NavStyle, size: NavSize, widen: NavSize?): String =
    stringResource(R.string.settings_nav_menu_labels_summary, stringResource(MenuLabels.of(style, size, widen).labelRes))
