package de.stubebox.tv.features.kodi

import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicInteger
import kotlinx.coroutines.flow.MutableStateFlow
import org.json.JSONArray

/**
 * One interactive Dialog.select request from a running Kodi plugin: the
 * Python thread blocks in [KodiSelectRequest.awaitResult] while the
 * Kodi page renders [pending] as a list dialog and answers it.
 */
class KodiSelectRequest(
    val heading: String,
    val options: List<String>,
    val preselect: Int,
) {
    private val latch = CountDownLatch(1)
    private val result = AtomicInteger(-1)

    fun answer(value: Int) {
        result.set(value)
        latch.countDown()
    }

    fun awaitResult(): Int {
        runCatching { latch.await(100, TimeUnit.SECONDS) }
        return result.get()
    }
}

object KodiDialogBridge {

    val pending = MutableStateFlow<KodiSelectRequest?>(null)

    val handler = KodiSelectHandler()

    fun showSelect(heading: String, options: List<String>, preselect: Int): Int {
        val request = KodiSelectRequest(heading, options, preselect)
        pending.value = request
        val chosen = request.awaitResult()
        if (pending.value === request) pending.value = null
        return chosen
    }

    fun answer(request: KodiSelectRequest, value: Int) {
        if (pending.value === request) pending.value = null
        request.answer(value)
    }
}

/** Java handle handed to the Python shim; called from the runner thread. */
class KodiSelectHandler {

    fun showSelect(heading: String, optionsJson: String, preselect: Int): Int {
        val options = runCatching {
            val array = JSONArray(optionsJson)
            List(array.length()) { index -> array.optString(index) }
        }.getOrDefault(emptyList())
        if (options.isEmpty()) return -1
        return KodiDialogBridge.showSelect(heading, options, preselect)
    }
}
