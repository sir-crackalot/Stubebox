package de.stubebox.tv.ui.components

import android.content.Context
import androidx.compose.runtime.Composable
import androidx.compose.ui.platform.LocalResources
import de.stubebox.tv.core.sync.SyncContentTypes
import de.stubebox.tv.core.sync.SyncCounts
import de.stubebox.tv.core.sync.SyncProgressCounts
import de.stubebox.tv.core.sync.SyncProgressDisplay
import de.stubebox.tv.core.sync.SyncWarning
import de.stubebox.tv.core.sync.breakdownText
import de.stubebox.tv.core.sync.compactCount
import de.stubebox.tv.core.sync.detailText
import de.stubebox.tv.core.sync.displayText
import de.stubebox.tv.core.sync.labelText
import de.stubebox.tv.core.sync.primaryText
import de.stubebox.tv.core.sync.remainderText
import de.stubebox.tv.core.sync.summaryText
import de.stubebox.tv.core.sync.warningText

/**
 * Import counts at the Compose presentation boundary. The sentences themselves are core's, shared
 * with the mobile app; these are only the composable wrappers that reach for the resources.
 */

@Composable
fun SyncCounts.breakdownText(includeEpg: Boolean = false): String =
    breakdownText(LocalResources.current, includeEpg)

@Composable
fun SyncCounts.summaryText(includeEpg: Boolean = false): String =
    summaryText(LocalResources.current, includeEpg)

@Composable
fun SyncProgressCounts.displayText(): String = displayText(LocalResources.current)

internal fun compactCount(context: Context, value: Int): String = compactCount(context.resources, value)

@Composable
fun SyncProgressDisplay.primaryText(): String = primaryText(LocalResources.current)

@Composable
fun SyncProgressDisplay.detailText(): String = detailText(LocalResources.current)

@Composable
fun SyncWarning.labelText(): String = labelText(LocalResources.current)

@Composable
fun List<SyncWarning>.warningText(): String? = warningText(LocalResources.current)

@Composable
fun SyncContentTypes.remainderText(): String? = remainderText(LocalResources.current)
