package de.stubebox.tv.features.shell.components

import de.stubebox.tv.ui.components.StubeboxIcon

/** One searchable settings row: its group breadcrumb, title, extra keywords, and action. */
internal class SettingsSearchEntry(
    val group: String,
    val title: String,
    keywords: String,
    val icon: StubeboxIcon,
    val tone: TileTone,
    val chip: String? = null,
    val chipTone: TileTone = TileTone.PRIMARY,
    val showChevron: Boolean = true,
    val onClick: () -> Unit,
)
