package de.stubebox.tv.features.settings

import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.focus.FocusRequester
import androidx.compose.ui.focus.focusRequester
import androidx.compose.ui.res.stringResource
import de.stubebox.tv.R
import de.stubebox.tv.core.metadata.TmdbTitleRules
import de.stubebox.tv.ui.components.StubeboxIcon
import de.stubebox.tv.ui.stage.StageButton
import de.stubebox.tv.ui.stage.StagePopup
import de.stubebox.tv.ui.theme.mpx

@Composable
internal fun TmdbTitleCleanupDialog(
    rules: TmdbTitleRules,
    onSave: (String, String) -> Unit,
    onDismiss: () -> Unit,
) {
    var prefixes by remember(rules) { mutableStateOf(rules.prefixes) }
    var suffixes by remember(rules) { mutableStateOf(rules.suffixes) }
    val first = remember { FocusRequester() }
    LaunchedEffect(Unit) { kotlinx.coroutines.delay(80); runCatching { first.requestFocus() } }
    StagePopup(
        onDismiss = onDismiss,
        title = stringResource(R.string.settings_tmdb_cleanup_title),
        body = stringResource(R.string.settings_tmdb_cleanup_description),
        width = 820.mpx,
        buttons = {
            StageButton(stringResource(R.string.common_cancel), onClick = onDismiss, height = 56.mpx, textSize = 19)
            StageButton(stringResource(R.string.common_save), onClick = { onSave(prefixes, suffixes) }, height = 56.mpx, textSize = 19, tinted = true)
        },
    ) {
        StageFieldRow(
            icon = StubeboxIcon.PENCIL,
            label = stringResource(R.string.settings_tmdb_cleanup_prefix),
            value = prefixes,
            onValueChange = { prefixes = it },
            placeholder = stringResource(R.string.settings_tmdb_cleanup_prefix_example),
            modifier = Modifier.fillMaxWidth().focusRequester(first),
        )
        StageFieldRow(
            icon = StubeboxIcon.PENCIL,
            label = stringResource(R.string.settings_tmdb_cleanup_suffix),
            value = suffixes,
            onValueChange = { suffixes = it },
            placeholder = stringResource(R.string.settings_tmdb_cleanup_suffix_example),
            modifier = Modifier.fillMaxWidth(),
        )
    }
}
