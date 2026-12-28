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

/**
 * One interactive text-input request (xbmc.Keyboard / Dialog.input):
 * the Python thread blocks in [KodiTextRequest.awaitResult] while the
 * Kodi page renders [pendingText] as a text dialog and answers it.
 */
class KodiTextRequest(
    val heading: String,
    val defaultText: String,
) {
    private val latch = CountDownLatch(1)
    @Volatile private var text: String = String()
    @Volatile private var confirmed: Boolean = false

    fun answer(value: String, wasConfirmed: Boolean) {
        text = value
        confirmed = wasConfirmed
        latch.countDown()
    }

    fun awaitResult(): Pair<String, Boolean> {
        runCatching { latch.await(100, TimeUnit.SECONDS) }
        return Pair(text, confirmed)
    }
}

/**
 * One Dialog.multiselect request: the Python thread blocks in
 * [KodiMultiSelectRequest.awaitResult] while the Kodi page renders
 * [KodiDialogBridge.pendingMulti] with checkboxes and answers it.
 */
class KodiMultiSelectRequest(
    val heading: String,
    val options: List<String>,
    val preselect: List<Int>,
) {
    private val latch = CountDownLatch(1)
    @Volatile private var result: List<Int> = emptyList()

    fun answer(value: List<Int>) {
        result = value
        latch.countDown()
    }

    fun awaitResult(): List<Int> {
        runCatching { latch.await(100, TimeUnit.SECONDS) }
        return result
    }
}

object KodiDialogBridge {

    val pending = MutableStateFlow<KodiSelectRequest?>(null)

    val pendingText = MutableStateFlow<KodiTextRequest?>(null)

    val pendingMulti = MutableStateFlow<KodiMultiSelectRequest?>(null)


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

    fun showText(heading: String, defaultText: String): Pair<String, Boolean> {
        val request = KodiTextRequest(heading, defaultText)
        pendingText.value = request
        val result = request.awaitResult()
        if (pendingText.value === request) pendingText.value = null
        return result
    }

    fun answerText(request: KodiTextRequest, value: String, wasConfirmed: Boolean) {
        if (pendingText.value === request) pendingText.value = null
        request.answer(value, wasConfirmed)
    }

    fun showMultiSelect(heading: String, options: List<String>, preselect: List<Int>): List<Int> {
        val request = KodiMultiSelectRequest(heading, options, preselect)
        pendingMulti.value = request
        val chosen = request.awaitResult()
        if (pendingMulti.value === request) pendingMulti.value = null
        return chosen
    }

    fun answerMulti(request: KodiMultiSelectRequest, value: List<Int>) {
        if (pendingMulti.value === request) pendingMulti.value = null
        request.answer(value)
    }
}

