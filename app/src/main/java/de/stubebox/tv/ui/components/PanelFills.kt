package de.stubebox.tv.ui.components

import androidx.compose.runtime.Composable
import androidx.compose.runtime.ReadOnlyComposable
import androidx.compose.ui.graphics.Color
import de.stubebox.tv.core.theme.StubeboxPalette

// Per-region colours of the browse layout, as the panel-width diagrams draw it. The values are core's,
// because the mobile app paints the same regions.
val ContentPanelFill: Color
    @Composable @ReadOnlyComposable get() =
        Color(if (de.stubebox.tv.ui.theme.LocalStagePalette.current.isLight) StubeboxPalette.LightContentPanel else StubeboxPalette.DarkContentPanel)

val PreviewPanelFill: Color
    @Composable @ReadOnlyComposable get() =
        Color(if (de.stubebox.tv.ui.theme.LocalStagePalette.current.isLight) StubeboxPalette.LightPreviewPanel else StubeboxPalette.DarkPreviewPanel)
