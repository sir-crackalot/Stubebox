package de.stubebox.tv.features.setup

import androidx.compose.runtime.Composable
import androidx.compose.ui.platform.LocalResources
import de.stubebox.tv.core.setup.SourceImporter
import de.stubebox.tv.core.setup.displayText

/** Words a semantic onboarding failure at the Compose boundary; the sentences are core's. */
@Composable
fun SourceImporter.SetupFailure.displayText(): String = displayText(LocalResources.current)
