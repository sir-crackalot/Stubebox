package de.stubebox.tv.ui.components

import androidx.compose.runtime.Composable
import androidx.compose.ui.platform.LocalResources
import de.stubebox.tv.core.setup.displayText
import de.stubebox.tv.core.util.FriendlySyncFailure

/** Resolve a classified sync failure only at the Compose presentation boundary; the sentences are core's. */
@Composable
fun FriendlySyncFailure.displayText(): String = displayText(LocalResources.current)
