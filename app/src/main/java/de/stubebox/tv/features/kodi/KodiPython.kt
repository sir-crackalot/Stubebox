package de.stubebox.tv.features.kodi

import android.content.Context
import com.chaquo.python.Python
import com.chaquo.python.android.AndroidPlatform

/**
 * Lazy Chaquopy startup for Kodi-Light (Phase 1b). Python only starts when
 * the Kodi page first asks for it, so the rest of the app pays nothing.
 */
object KodiPython {

    fun ensureStarted(context: Context) {
        if (!Python.isStarted()) {
            Python.start(AndroidPlatform(context.applicationContext))
        }
    }

    /** Smoke test for the runtime integration: version of the embedded CPython. */
    fun version(context: Context): String {
        ensureStarted(context)
        return Python.getInstance().getModule("kodi_smoke").callAttr("version").toString()
    }
}
