package de.stubebox.tv.features.shell.components

import de.stubebox.tv.ui.theme.mpx

import androidx.compose.foundation.background
import androidx.compose.foundation.focusGroup
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.runtime.withFrameNanos
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.focus.FocusRequester
import androidx.compose.ui.focus.focusRequester
import androidx.compose.ui.res.stringResource
import androidx.tv.material3.Text
import de.stubebox.tv.ui.components.longPressMenuGuard
import de.stubebox.tv.ui.components.StubeboxIcon
import de.stubebox.tv.ui.components.StubeboxPopup
import de.stubebox.tv.ui.components.trapAllFocusExit

/**
 * Long-press quick actions for a category (move / hide / lock / restore). Lock with PIN or Remove lock
 * is offered when [locked] is set, saying which of the two the category is. Restore is offered when
 * [resetLabel] is set and asks first, in a popup of its own listing [resetLines] (null while they are
 * still being worked out, empty when there is nothing to undo) — it has no undo of its own.
 */
@Composable
fun CategoryContextMenu(
    categoryName: String,
    canHide: Boolean,
    canMove: Boolean = true,
    onHide: () -> Unit,
    onMove: () -> Unit,
    onDismiss: () -> Unit,
    resetLabel: String? = null,
    resetLines: List<String>? = null,
    onReset: () -> Unit = {},
    locked: Boolean? = null,
    onToggleLock: () -> Unit = {},
) {
    val focus = remember { FocusRequester() }
    var confirmingReset by remember { mutableStateOf(false) }
    // Every entry here organises the list, so each asks for the Settings PIN first when its
    // long-press switch is on.
    val gate: de.stubebox.tv.features.settings.lock.MenuChangeGate = org.koin.compose.koinInject()
    // The menu steps aside while the confirmation is up, and takes focus back when it returns.
    if (!confirmingReset) {
    LaunchedEffect(Unit) { runCatching { focus.requestFocus() } }
    androidx.activity.compose.BackHandler { onDismiss() }
    // The long-press menu look, as the channel and settings-row menus draw it.
    de.stubebox.tv.ui.components.StubeboxPopup(onDismissRequest = onDismiss, stageLayout = true) {
        androidx.compose.foundation.layout.Box(
            Modifier.fillMaxSize().background(de.stubebox.tv.ui.theme.StageColors.Scrim).longPressMenuGuard(),
            contentAlignment = Alignment.Center,
        ) {
            de.stubebox.tv.ui.stage.StageMenu(Modifier.width(520.mpx).trapAllFocusExit().focusGroup()) {
                de.stubebox.tv.ui.stage.StageMenuHeader(title = categoryName, subtitle = null)
                if (canMove) {
                    de.stubebox.tv.ui.stage.StageMenuItem(
                        stringResource(de.stubebox.tv.R.string.content_move), onClick = { gate.run(onMove) },
                        icon = StubeboxIcon.MOVE, modifier = Modifier.focusRequester(focus),
                    )
                }
                if (canHide) {
                    de.stubebox.tv.ui.stage.StageMenuItem(
                        stringResource(de.stubebox.tv.R.string.common_hide), onClick = { gate.run(onHide) },
                        icon = StubeboxIcon.EYE_OFF, modifier = if (!canMove) Modifier.focusRequester(focus) else Modifier,
                    )
                }
                if (locked != null) {
                    de.stubebox.tv.ui.stage.StageMenuItem(
                        stringResource(if (locked) de.stubebox.tv.R.string.settings_customize_remove_lock else de.stubebox.tv.R.string.content_category_lock),
                        onClick = { gate.run(onToggleLock) }, icon = StubeboxIcon.LOCK,
                        modifier = if (!canMove && !canHide) Modifier.focusRequester(focus) else Modifier,
                    )
                }
                if (resetLabel != null) {
                    de.stubebox.tv.ui.stage.StageMenuItem(
                        resetLabel, onClick = { gate.run { confirmingReset = true } },
                        icon = StubeboxIcon.REFRESH,
                        modifier = if (!canMove && !canHide && locked == null) Modifier.focusRequester(focus) else Modifier,
                    )
                }
                de.stubebox.tv.ui.stage.StageMenuItem(stringResource(de.stubebox.tv.R.string.common_cancel), onClick = onDismiss, icon = StubeboxIcon.CLOSE)
            }
        }
    }
    }
    if (confirmingReset) {
        RestoreConfirmPopup(
            categoryName = categoryName,
            restoreLabel = resetLabel,
            lines = resetLines,
            onRestore = onReset,
            onDismiss = { confirmingReset = false },
        )
    }
}

/**
 * What restoring a category will change, asked before it does. A popup of its own rather than a swap
 * inside the menu: a freshly opened popup hands focus to its first button before the highlight is
 * listening, which is exactly how the menu itself opens — swapping content in place left the one
 * remaining button focused but not drawn as such.
 */
@Composable
private fun RestoreConfirmPopup(
    categoryName: String,
    restoreLabel: String?,
    lines: List<String>?,
    onRestore: () -> Unit,
    onDismiss: () -> Unit,
) {
    val focus = remember { FocusRequester() }
    val nothing = lines?.isEmpty() == true
    val focusManager = androidx.compose.ui.platform.LocalFocusManager.current
    // Again when the lines arrive: the first button changes from Restore to Cancel (or back).
    LaunchedEffect(lines?.isEmpty()) {
        withFrameNanos { }
        focusManager.clearFocus(force = true)
        withFrameNanos { }
        runCatching { focus.requestFocus() }
    }
    androidx.activity.compose.BackHandler { onDismiss() }
    de.stubebox.tv.ui.components.StubeboxPopup(onDismissRequest = onDismiss, stageLayout = true) {
        androidx.compose.foundation.layout.Box(
            Modifier.fillMaxSize().background(de.stubebox.tv.ui.theme.StageColors.Scrim).longPressMenuGuard(),
            contentAlignment = Alignment.Center,
        ) {
            de.stubebox.tv.ui.stage.StageMenu(Modifier.width(520.mpx).trapAllFocusExit().focusGroup()) {
                de.stubebox.tv.ui.stage.StageMenuHeader(title = categoryName, subtitle = null)
                Text(
                    stringResource(
                        if (nothing) de.stubebox.tv.R.string.content_category_restore_nothing
                        else de.stubebox.tv.R.string.content_category_restore_question,
                    ),
                    style = de.stubebox.tv.ui.theme.stageText(18, 600),
                    color = de.stubebox.tv.ui.theme.StageColors.MenuItemText,
                    modifier = Modifier.padding(start = 14.mpx, end = 14.mpx, top = 8.mpx, bottom = 12.mpx),
                )
                lines?.forEach { line ->
                    androidx.compose.foundation.layout.Row(
                        modifier = Modifier.padding(start = 22.mpx, end = 14.mpx, bottom = 10.mpx),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(12.mpx),
                    ) {
                        androidx.compose.foundation.layout.Box(
                            Modifier.size(6.mpx).clip(CircleShape)
                                .background(de.stubebox.tv.ui.theme.StageColors.Muted),
                        )
                        Text(line, style = de.stubebox.tv.ui.theme.stageText(17, 500), color = de.stubebox.tv.ui.theme.StageColors.Muted)
                    }
                }
                // Room between what will change and what to do about it.
                androidx.compose.foundation.layout.Spacer(Modifier.height(18.mpx))
                // Restore is only offered once the lines are known and there is something to undo.
                if (!lines.isNullOrEmpty()) {
                    de.stubebox.tv.ui.stage.StageMenuItem(
                        restoreLabel ?: stringResource(de.stubebox.tv.R.string.common_reset), onClick = onRestore,
                        icon = StubeboxIcon.REFRESH, modifier = Modifier.focusRequester(focus),
                    )
                }
                de.stubebox.tv.ui.stage.StageMenuItem(
                    stringResource(de.stubebox.tv.R.string.common_cancel), onClick = onDismiss,
                    icon = StubeboxIcon.CLOSE,
                    modifier = if (lines.isNullOrEmpty()) Modifier.focusRequester(focus) else Modifier,
                )
            }
        }
    }
}
