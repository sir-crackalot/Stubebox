package de.stubebox.tv.features.kodi

import java.time.LocalDateTime
import java.time.format.DateTimeFormatter
import java.util.ArrayDeque
import java.util.Locale

/**
 * Bounded ring of Kodi diagnostics lines (plugin logs, notifications, errors), kept in memory
 * for the playback-report export. Callers must redact URLs before logging; [event] itself
 * only stamps and stores the line.
 */
object KodiDiagnosticsLog {
    private const val MAX_EVENTS = 1000
    private val ring = ArrayDeque<String>()
    private val lock = Any()
    private val timeFmt = DateTimeFormatter.ofPattern("MM-dd HH:mm:ss.SSS", Locale.US)

    fun event(message: String) {
        val line = timeFmt.format(LocalDateTime.now()) + " " + message
        synchronized(lock) {
            ring.addLast(line)
            while (ring.size > MAX_EVENTS) ring.pollFirst()
        }
    }

    fun snapshot(): String = synchronized(lock) { ring.joinToString("\n") }
}
