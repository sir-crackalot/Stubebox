package de.stubebox.tv.ui.theme

import androidx.compose.ui.graphics.Color
import de.stubebox.tv.core.theme.AccentColor
import de.stubebox.tv.core.theme.StubeboxPalette

/**
 * Material 3 tonal palette for Stubebox (teal-seeded). NEUTRAL + secondary/tertiary roles are
 * theme-only; the `primary` roles are seeded per [AccentColor] (default teal == these values).
 *
 * Dark uses a near-black background (#040e0b) so the panel colours pop against
 * the deep dark surface while keeping a subtle green undertone.
 *
 * **The values themselves live in core**, in [StubeboxPalette], because the mobile app renders the
 * same product and a second copy of the hex codes would drift. This file only wraps them in
 * Compose's [Color], which core cannot do — it carries the Compose runtime, not `compose-ui`.
 */

// Brand mark color (the Stubebox play logo) — constant.
val AccentCyan = Color(StubeboxPalette.AccentCyan)

// ---------------- DARK (M3 dark over near-black #040e0b) ----------------
val DarkBackground = Color(StubeboxPalette.DarkBackground) // Option A — nav + inter-panel gap surface
val DarkSurface = Color(StubeboxPalette.DarkSurface)
val DarkSurfaceContainerLowest = Color(StubeboxPalette.DarkSurfaceContainerLowest)
val DarkSurfaceContainerLow = Color(StubeboxPalette.DarkSurfaceContainerLow)
val DarkSurfaceContainer = Color(StubeboxPalette.DarkSurfaceContainer)
val DarkSurfaceContainerHigh = Color(StubeboxPalette.DarkSurfaceContainerHigh)
val DarkSurfaceContainerHighest = Color(StubeboxPalette.DarkSurfaceContainerHighest)
val DarkOnSurface = Color(StubeboxPalette.DarkOnSurface)
val DarkOnSurfaceVariant = Color(StubeboxPalette.DarkOnSurfaceVariant)
val DarkOutline = Color(StubeboxPalette.DarkOutline)
val DarkOutlineVariant = Color(StubeboxPalette.DarkOutlineVariant)
val DarkSecondary = Color(StubeboxPalette.DarkSecondary)
val DarkOnSecondary = Color(StubeboxPalette.DarkOnSecondary)
val DarkSecondaryContainer = Color(StubeboxPalette.DarkSecondaryContainer)
val DarkOnSecondaryContainer = Color(StubeboxPalette.DarkOnSecondaryContainer)
val DarkTertiary = Color(StubeboxPalette.DarkTertiary)
val DarkOnTertiary = Color(StubeboxPalette.DarkOnTertiary)
val DarkTertiaryContainer = Color(StubeboxPalette.DarkTertiaryContainer)
val DarkOnTertiaryContainer = Color(StubeboxPalette.DarkOnTertiaryContainer)
val DarkError = Color(StubeboxPalette.DarkError)

// ---------------- LIGHT (M3 light) ----------------
val LightBackground = Color(StubeboxPalette.LightBackground)
val LightSurface = Color(StubeboxPalette.LightSurface)
val LightSurfaceContainerLowest = Color(StubeboxPalette.LightSurfaceContainerLowest)
val LightSurfaceContainerLow = Color(StubeboxPalette.LightSurfaceContainerLow)
val LightSurfaceContainer = Color(StubeboxPalette.LightSurfaceContainer)
val LightSurfaceContainerHigh = Color(StubeboxPalette.LightSurfaceContainerHigh)
val LightSurfaceContainerHighest = Color(StubeboxPalette.LightSurfaceContainerHighest)
val LightOnSurface = Color(StubeboxPalette.LightOnSurface)
val LightOnSurfaceVariant = Color(StubeboxPalette.LightOnSurfaceVariant)
val LightOutline = Color(StubeboxPalette.LightOutline)
val LightOutlineVariant = Color(StubeboxPalette.LightOutlineVariant)
val LightSecondary = Color(StubeboxPalette.LightSecondary)
val LightOnSecondary = Color(StubeboxPalette.LightOnSecondary)
val LightSecondaryContainer = Color(StubeboxPalette.LightSecondaryContainer)
val LightOnSecondaryContainer = Color(StubeboxPalette.LightOnSecondaryContainer)
val LightTertiary = Color(StubeboxPalette.LightTertiary)
val LightOnTertiary = Color(StubeboxPalette.LightOnTertiary)
val LightTertiaryContainer = Color(StubeboxPalette.LightTertiaryContainer)
val LightOnTertiaryContainer = Color(StubeboxPalette.LightOnTertiaryContainer)
val LightError = Color(StubeboxPalette.LightError)
