package de.stubebox.tv.ui.components

import androidx.compose.runtime.Composable
import androidx.compose.ui.res.stringResource
import de.stubebox.tv.player.PlayerFailureReason

/** Resolves a semantic playback diagnosis only where it is rendered by Compose. */
@Composable
fun PlayerFailureReason.displayText(): String = stringResource(messageRes)
