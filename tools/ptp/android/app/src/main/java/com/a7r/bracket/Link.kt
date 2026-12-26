package com.a7r.bracket

/** Transport-agnostic link used by Bracket (Wi-Fi PTP/IP or USB PTP). */
interface Link {
    fun setFocusMode(mf: Boolean): Boolean
    fun focusStep(step: Int): Boolean
    fun capture(): Boolean
    fun objectInMemory(): Int?
    fun focusDistance(): Int?
    fun waitObjectAdded(timeoutMs: Long = 15000): IntArray
    fun reconnect(tries: Int = 3): String
    fun close()

    // official PTP2 contents transfer (USB); Wi-Fi link keeps the no-op defaults
    fun shootingFileInfo(): Int = 0
    fun waitReady(timeoutMs: Long = 90000): Int = 0
    fun downloadAll(dir: java.io.File): List<String> = emptyList()
    fun drainStale(dir: java.io.File?): Int = 0
    fun afHalfPress() {}
}
