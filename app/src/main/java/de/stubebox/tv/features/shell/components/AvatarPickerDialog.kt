package de.stubebox.tv.features.shell.components

import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.border
import de.stubebox.tv.ui.theme.stageAccent
import de.stubebox.tv.ui.theme.stageText
import de.stubebox.tv.ui.theme.StageColors
import de.stubebox.tv.ui.theme.mpx
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.focus.FocusRequester
import androidx.compose.ui.focus.focusRequester
import androidx.compose.ui.res.stringResource
import androidx.tv.material3.Text
import de.stubebox.tv.R
import de.stubebox.tv.ui.components.StubeboxAvatar
import de.stubebox.tv.ui.components.ProfileIcon
import de.stubebox.tv.ui.components.StubeboxAvatars
import de.stubebox.tv.ui.components.longPressMenuGuard

/** Full-screen avatar picker: a grid of the preset cartoon avatars. Picking one applies & closes. */
@Composable
fun AvatarPickerDialog(
    selectedId: Int,
    onSelect: (Int) -> Unit,
    // A picture of the user's own, when this profile has one — it takes the place of the drawn tile
    // wherever the avatar appears. Blank means none, and the two callbacks below are absent when the
    // host has nowhere to pick a picture from.
    customPath: String = "",
    onPickCustom: (() -> Unit)? = null,
    onClearCustom: (() -> Unit)? = null,
    onDismiss: () -> Unit,
) {
    val selectedFocus = remember { FocusRequester() }
    LaunchedEffect(Unit) { runCatching { selectedFocus.requestFocus() } }

    de.stubebox.tv.ui.stage.StagePopup(
        onDismiss = onDismiss,
        title = stringResource(R.string.content_avatar_picker_title),
        width = 760.mpx,
        modifier = Modifier.longPressMenuGuard(),
    ) {
        Column(verticalArrangement = Arrangement.spacedBy(16.mpx)) {
            // The "no avatar" option showing the Rank 1 ProfileIcon (ID -1)
            AvatarTile(selected = selectedId == -1, onClick = { onSelect(-1); onDismiss() }, focus = selectedFocus.takeIf { selectedId == -1 }) {
                ProfileIcon(color = stageAccent.accent, modifier = Modifier.size(56.mpx))
            }

            // A picture of your own, alongside the drawn set. Same two ways in as the background
            // image — a file on this device, or a photo sent from a phone — so there is one idea to
            // learn rather than two; the host supplies that chooser.
            if (onPickCustom != null) {
                Row(horizontalArrangement = Arrangement.spacedBy(18.mpx), verticalAlignment = Alignment.CenterVertically) {
                    AvatarTile(selected = customPath.isNotBlank(), onClick = onPickCustom) {
                        if (customPath.isNotBlank()) {
                            StubeboxAvatar(avatarId = selectedId, imagePath = customPath, modifier = Modifier.size(90.mpx))
                        } else {
                            ProfileIcon(color = StageColors.Muted, modifier = Modifier.size(56.mpx))
                        }
                    }
                    Text(
                        text = stringResource(R.string.profiles_avatar_own_picture),
                        style = stageText(19, 600),
                        color = StageColors.Muted,
                        modifier = Modifier.weight(1f),
                    )
                    if (customPath.isNotBlank() && onClearCustom != null) {
                        de.stubebox.tv.ui.stage.StagePopupButton(
                            stringResource(R.string.common_clear),
                            onClick = onClearCustom,
                            primary = false,
                        )
                    }
                }
            }

            (0 until StubeboxAvatars.COUNT).toList().chunked(5).forEach { rowIds ->
                Row(horizontalArrangement = Arrangement.spacedBy(16.mpx)) {
                    rowIds.forEach { id ->
                        val isSelected = id == selectedId
                        AvatarTile(selected = isSelected, onClick = { onSelect(id); onDismiss() }, focus = selectedFocus.takeIf { isSelected }) {
                            StubeboxAvatar(avatarId = id, modifier = Modifier.size(90.mpx))
                        }
                    }
                }
            }
        }
    }
}

/** One choice: a 120 px Stage tile, ringed in accent while it is the current avatar. */
@Composable
private fun AvatarTile(selected: Boolean, onClick: () -> Unit, focus: FocusRequester? = null, content: @Composable () -> Unit) {
    val accent = stageAccent.accent
    de.stubebox.tv.ui.stage.StageSurface(
        onClick = onClick,
        radius = 28.mpx,
        modifier = (focus?.let { Modifier.focusRequester(it) } ?: Modifier).size(120.mpx),
        focusStyle = de.stubebox.tv.ui.stage.StageFocus.FX,
        idle = Modifier
            .background(StageColors.ControlFill, RoundedCornerShape(28.mpx))
            .then(if (selected) Modifier.border(3.mpx, accent, RoundedCornerShape(28.mpx)) else Modifier),
        contentAlignment = Alignment.Center,
    ) { content() }
}
