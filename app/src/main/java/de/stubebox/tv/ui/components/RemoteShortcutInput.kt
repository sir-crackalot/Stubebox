package de.stubebox.tv.ui.components

import androidx.compose.runtime.staticCompositionLocalOf
import de.stubebox.tv.core.settings.RemoteShortcutAction
import de.stubebox.tv.core.settings.RemoteShortcutBinding

data class RemoteShortcutEnvironment(
    val enabled: Boolean = false,
    val bindings: List<RemoteShortcutBinding> = emptyList(),
    val dispatch: (RemoteShortcutAction) -> Unit = {},
)

val LocalRemoteShortcuts = staticCompositionLocalOf { RemoteShortcutEnvironment() }
