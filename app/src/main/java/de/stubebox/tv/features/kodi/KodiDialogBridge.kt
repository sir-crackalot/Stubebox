package de.stubebox.tv.features.kodi

import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicInteger
import kotlinx.coroutines.flow.MutableStateFlow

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

