package com.a7r.bracket

import java.io.InputStream
import java.net.ServerSocket
import java.net.Socket
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.util.concurrent.LinkedBlockingQueue
import java.util.concurrent.TimeUnit

/** JVM fake Sony PTP/IP camera for unit tests (mirror of tools/ptp/simcamera.py). */
class SimCamera(var saveDelayMs: Long = 50) {
    val steps = mutableListOf<Int>()
    var captures = 0
    var focusMode: Int? = null
    var focusDist = 20
    var saving = 0
    var port = 0
    private val srv = ServerSocket(0)
    private val eq = LinkedBlockingQueue<Pair<Int, IntArray>>()
    @Volatile private var stop = false

    fun start(): Int {
        port = srv.localPort
        Thread { run() }.start()
        return port
    }

    fun stop() { stop = true; try { srv.close() } catch (_: Exception) {} }

    private fun InputStream.readFully(n: Int): ByteArray {
        val b = ByteArray(n); var off = 0
        while (off < n) { val r = read(b, off, n - off); if (r < 0) throw java.io.EOFException(); off += r }
        return b
    }

    private fun read(s: Socket): Pair<Int, ByteArray> {
        val h = ByteBuffer.wrap(s.getInputStream().readFully(8)).order(ByteOrder.LITTLE_ENDIAN)
        val len = h.int; val t = h.int
        return t to if (len > 8) s.getInputStream().readFully(len - 8) else ByteArray(0)
    }

    private fun hdr(len: Int, t: Int) =
        ByteBuffer.allocate(8).order(ByteOrder.LITTLE_ENDIAN).putInt(len).putInt(t).array()

    private fun le32(v: Int) = ByteBuffer.allocate(4).order(ByteOrder.LITTLE_ENDIAN).putInt(v).array()

    private fun run() {
        val main = srv.accept()
        val (t0, _) = read(main)
        if (t0 != PtpIpClient.T_INITCMDREQ) return
        val name = "ILCE-7RM3-SIM".toByteArray(Charsets.UTF_16LE)
        val padded = ByteArray(512); System.arraycopy(name, 0, padded, 0, name.size)
        val body = le32(1) + ByteArray(16) { 0x11 } + padded
        main.getOutputStream().write(hdr(8 + body.size, PtpIpClient.T_INITCMDACK) + body)
        val evt = srv.accept()
        Thread { eventLoop(evt) }.start()
        try { mainLoop(main) } catch (_: Exception) {}
    }

    private fun eventLoop(evt: Socket) {
        val (t, b) = read(evt)
        if (t != PtpIpClient.T_INITEVENTREQ) return
        val conn = ByteBuffer.wrap(b).order(ByteOrder.LITTLE_ENDIAN).int
        evt.getOutputStream().write(hdr(12, PtpIpClient.T_INITEVENTACK) + le32(conn))
        while (!stop) {
            val e = eq.poll(200, TimeUnit.MILLISECONDS) ?: continue
            val body = ByteBuffer.allocate(2 + e.second.size * 4).order(ByteOrder.LITTLE_ENDIAN)
                .putShort(e.first.toShort())
            for (p in e.second) body.putInt(p)
            try { evt.getOutputStream().write(hdr(8 + body.array().size, PtpIpClient.T_EVENT) + body.array()) }
            catch (_: Exception) { return }
        }
    }

    private fun resp(main: Socket, tid: Int, code: Int = PtpIpClient.RESP_OK, data: ByteArray? = null) {
        val out = main.getOutputStream()
        if (data != null) {
            out.write(hdr(20, PtpIpClient.T_STARTDATA) + le32(tid) + le32(data.size) + le32(0))
            out.write(hdr(12 + data.size, PtpIpClient.T_DATA) + le32(tid) + data)
            out.write(hdr(12, PtpIpClient.T_ENDDATA) + le32(tid))
        }
        out.write(hdr(10, PtpIpClient.T_OPERRESP) +
            ByteBuffer.allocate(2).order(ByteOrder.LITTLE_ENDIAN).putShort(code.toShort()).array())
    }

    private fun mainLoop(main: Socket) {
        while (!stop) {
            val (t, b) = read(main)
            if (t != PtpIpClient.T_OPERREQ) continue
            val bb = ByteBuffer.wrap(b).order(ByteOrder.LITTLE_ENDIAN)
            val phase = bb.int; val opcode = bb.short.toInt() and 0xFFFF; val tid = bb.int
            val params = mutableListOf<Int>()
            while (bb.remaining() >= 4) params.add(bb.int)
            var payload = ByteArray(0)
            if (phase == 1) {
                read(main)
                val (_, db) = read(main)
                payload = db.copyOfRange(4, db.size)
                read(main)
            }
            dispatch(main, opcode, tid, params, payload)
        }
    }

    private fun dispatch(main: Socket, opcode: Int, tid: Int, params: List<Int>, payload: ByteArray) {
        when {
            opcode == PtpIpClient.OP_OPENSESSION || opcode == PtpIpClient.OP_SDIOCONNECT ||
                opcode == PtpIpClient.OP_SDIOGETEXTDEVINFO -> resp(main, tid)
            opcode == PtpIpClient.OP_SETDEVPROPVALUE && params.firstOrNull() == PtpIpClient.PROP_FOCUSMODE -> {
                focusMode = ByteBuffer.wrap(payload).order(ByteOrder.LITTLE_ENDIAN).short.toInt()
                resp(main, tid)
            }
            opcode == PtpIpClient.OP_SETCONTROLDEVICEB -> {
                when (params.firstOrNull()) {
                    PtpIpClient.PROP_MANUALFOCUSSTEP -> {
                        val d = ByteBuffer.wrap(payload).order(ByteOrder.LITTLE_ENDIAN).short.toInt()
                        steps.add(d)
                        focusDist = (focusDist + d).coerceIn(0, 100)
                        resp(main, tid)
                    }
                    PtpIpClient.PROP_CAPTURE -> {
                        if (payload.isNotEmpty() && payload[0].toInt() == 2) {
                            captures++; saving = 1
                            Thread { Thread.sleep(saveDelayMs); saving = 0; eq.put(PtpIpClient.EV_OBJECTADDED to intArrayOf(0x00010001)) }.start()
                        }
                        resp(main, tid)
                    }
                    else -> resp(main, tid)
                }
            }
            opcode == PtpIpClient.OP_GETDEVPROPVALUE && params.firstOrNull() == PtpIpClient.PROP_OBJECTINMEMORY ->
                resp(main, tid, data = le32(saving))
            opcode == PtpIpClient.OP_GETDEVPROPVALUE && params.firstOrNull() == PtpIpClient.PROP_MANUALFOCUSDIST ->
                resp(main, tid, data = le32(focusDist))
            else -> resp(main, tid, code = 0x2005)
        }
    }
}
