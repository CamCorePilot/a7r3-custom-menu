package com.a7r.bracket

import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test

class BracketTest {
    private lateinit var sim: SimCamera
    private lateinit var c: PtpIpClient

    @Before fun setUp() {
        sim = SimCamera()
        val port = sim.start()
        c = PtpIpClient("127.0.0.1", port, timeoutMs = 3000)
    }

    @After fun tearDown() { c.close(); sim.stop() }

    @Test fun handshake() {
        assertEquals("ILCE-7RM3-SIM", c.connect())
        assertEquals(1, c.connId)
    }

    @Test fun mfStepCaptureSignal() {
        c.connect()
        assertTrue(c.setFocusMode(true))
        assertEquals(4, sim.focusMode)
        assertTrue(c.focusStep(3))
        assertEquals(listOf(3), sim.steps)
        assertTrue(c.capture())
        assertEquals(1, sim.captures)
        assertEquals(listOf(0x00010001), c.waitObjectAdded(3000).toList())
        assertEquals(0, c.objectInMemory())
    }

    @Test fun bracketLoop() {
        c.connect()
        Bracket.run(c, 3, 3, settleMs = 0, af = false)
        assertEquals(3, sim.captures)
        assertEquals(listOf(3, 3), sim.steps)
    }

    @Test fun dryRunNoShutter() {
        c.connect()
        Bracket.run(c, 4, 3, settleMs = 0, dryRun = true, af = false)
        assertEquals(0, sim.captures)
        assertEquals(29, sim.focusDist)
    }

    @Test fun rewindReturnsToStart() {
        c.connect()
        Bracket.run(c, 4, 3, settleMs = 0, rewind = true, af = false)
        assertEquals(4, sim.captures)
        assertEquals(20, sim.focusDist)
        assertEquals(listOf(3, 3, 3, -3, -3, -3), sim.steps)
    }

    @Test fun stopNochangeAtLimit() {
        c.connect()
        sim.focusDist = 98
        Bracket.run(c, 20, 7, settleMs = 0, stopNochange = true, af = false)
        assertTrue(sim.captures < 20)
        assertEquals(100, sim.focusDist)
    }

    @Test fun symmetricOrder() {
        c.connect()
        Bracket.run(c, 0, 3, settleMs = 0, af = false, symmetricK = 2)
        assertEquals(5, sim.captures)
        // center, near x2, return x2 (no shot), far x2, return x2 (no shot)
        assertEquals(listOf(-3, -3, 3, 3, 3, 3, -3, -3), sim.steps)
        assertEquals(20, sim.focusDist)
    }

    @Test fun negativeStep() {
        c.connect()
        assertTrue(c.focusStep(-7))
        assertEquals(listOf(-7), sim.steps)
    }
}
