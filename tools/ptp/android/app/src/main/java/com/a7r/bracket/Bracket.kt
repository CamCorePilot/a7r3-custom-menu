package com.a7r.bracket

import java.io.File

/** Focus-bracket sequence; mirrors the real-camera-verified Python core (tools/ptp/usb_bracket.py). */
object Bracket {
    fun run(
        c: Link,
        frames: Int,
        step: Int,
        settleMs: Long = 2500,
        intervalMs: Long = 0,
        rewind: Boolean = false,
        dryRun: Boolean = false,
        stopNochange: Boolean = false,
        af: Boolean = true,
        symmetricK: Int = 0,
        downloadDir: File? = null,
        log: (String) -> Unit = {},
    ): Int {
        val stale = c.drainStale(downloadDir)
        if (stale > 0) log("drained $stale stale queued file(s)")
        if (af) {
            c.setFocusMode(false)
            Thread.sleep(600)
            c.afHalfPress()
            Thread.sleep(500)
            log("AF locked at 0")
        }
        if (!c.setFocusMode(true)) throw IllegalStateException("could not set MF")
        log("MF frozen")

        fun shot(pos: Int) {
            if (!dryRun) {
                if (!c.capture()) throw IllegalStateException("capture at $pos rejected")
                if (downloadDir != null) {
                    c.waitReady(90000)
                    for (s in c.downloadAll(downloadDir)) log("  saved $s")
                } else {
                    Thread.sleep(settleMs + intervalMs)
                }
            }
            log("shot at %+d %s".format(pos, if (dryRun) "(dry)" else ""))
        }

        fun move(delta: Int) {
            if (!c.focusStep(delta)) throw IllegalStateException("step rejected")
            Thread.sleep(300)
        }

        var pos = 0
        if (symmetricK > 0) {
            val k = symmetricK
            shot(0)
            repeat(k) { move(-step); pos -= step; shot(pos) }
            repeat(k) { move(step); pos += step }
            repeat(k) { move(step); pos += step; shot(pos) }
            repeat(k) { move(-step); pos -= step }
            log("back at %+d".format(pos))
        } else {
            var stepsDone = 0
            var prev = if (stopNochange) c.focusDistance() else null
            var same = 0
            for (i in 0 until frames) {
                shot(pos)
                if (i + 1 >= frames) break
                if (stopNochange) {
                    val d = c.focusDistance()
                    same = if (d == prev) same + 1 else 0
                    prev = d
                    if (same >= 2) { log("focus unchanged twice -> auto-stop"); break }
                }
                move(step); pos += step; stepsDone++
            }
            if (rewind && stepsDone > 0) {
                repeat(stepsDone) { move(-step) }
                log("rewound $stepsDone steps")
            }
        }
        c.setFocusMode(false)
        log("MF released")
        return pos
    }
}
