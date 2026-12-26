package com.a7r.bracket

import java.io.InputStream
import java.io.OutputStream
import java.net.InetSocketAddress
import java.net.Socket
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.util.UUID

/** PTP/IP client (wire format per alpha-fairy / prism-research). Two TCP sockets: command + event. */
class PtpIpClient(
    val host: String,
    val port: Int = 15740,
    val name: String = "a7r-bracket",
    val timeoutMs: Int = 5000,
) : Link {
    companion object {
        const val T_INITCMDREQ = 1; const val T_INITCMDACK = 2
        const val T_INITEVENTREQ = 3; const val T_INITEVENTACK = 4
        const val T_OPERREQ = 6; const val T_OPERRESP = 7; const val T_EVENT = 8
        const val T_STARTDATA = 9; const val T_DATA = 10; const val T_ENDDATA = 12
        const val OP_OPENSESSION = 0x1002
        const val OP_GETDEVPROPVALUE = 0x1015
        const val OP_SETDEVPROPVALUE = 0x1016
        const val OP_SDIOCONNECT = 0x9201
        const val OP_SDIOGETEXTDEVINFO = 0x9202
        const val OP_SETCONTROLDEVICEB = 0x9207
        const val PROP_FOCUSMODE = 0x500A
        const val PROP_MANUALFOCUSSTEP = 0xD2D1
        const val PROP_MANUALFOCUSDIST = 0xD24C
        const val PROP_CAPTURE = 0xD2C2
        const val PROP_OBJECTINMEMORY = 0xD215
        const val EV_OBJECTADDED = 0xC201
        const val RESP_OK = 0x2001
    }

    private var main: Socket? = null
    private var evt: Socket? = null
    private var tid = 0
    var connId = 0
    var cameraName = ""

    private fun sock(): Socket {
        val s = Socket()
        s.connect(InetSocketAddress(host, port), timeoutMs)
        s.soTimeout = timeoutMs
        s.tcpNoDelay = true
        return s
    }

    private fun InputStream.readFully(n: Int): ByteArray {
        val b = ByteArray(n); var off = 0
        while (off < n) {
            val r = read(b, off, n - off)
            if (r < 0) throw java.io.EOFException("peer closed")
            off += r
        }
        return b
    }

    private fun readPacket(inp: InputStream): Pair<Int, ByteArray> {
        val h = ByteBuffer.wrap(inp.readFully(8)).order(ByteOrder.LITTLE_ENDIAN)
        val len = h.int; val type = h.int
        return type to if (len > 8) inp.readFully(len - 8) else ByteArray(0)
    }

    private fun hdr(len: Int, type: Int): ByteArray =
        ByteBuffer.allocate(8).order(ByteOrder.LITTLE_ENDIAN).putInt(len).putInt(type).array()

    private fun utf16Name(s: String): ByteArray {
        val b = s.toByteArray(Charsets.UTF_16LE)
        val out = ByteArray(256 * 2)
        System.arraycopy(b, 0, out, 0, minOf(b.size, out.size))
        return out
    }

    fun connect(): String {
        val m = sock(); main = m
        val guid = ByteBuffer.allocate(16).order(ByteOrder.LITTLE_ENDIAN)
        val u = UUID.randomUUID()
        guid.putLong(u.leastSignificantBits).putLong(u.mostSignificantBits)
        val body = guid.array() + utf16Name(name)
        m.getOutputStream().write(hdr(8 + body.size, T_INITCMDREQ) + body)
        var (t, b) = readPacket(m.getInputStream())
        if (t != T_INITCMDACK) throw java.io.IOException("init cmd ack expected, got $t")
        connId = ByteBuffer.wrap(b).order(ByteOrder.LITTLE_ENDIAN).int
        cameraName = String(b, 20, b.size - 20, Charsets.UTF_16LE).trimEnd('\u0000')
        val e = sock(); evt = e
        e.getOutputStream().write(hdr(12, T_INITEVENTREQ) +
            ByteBuffer.allocate(4).order(ByteOrder.LITTLE_ENDIAN).putInt(connId).array())
        val (t2, _) = readPacket(e.getInputStream())
        if (t2 != T_INITEVENTACK) throw java.io.IOException("init event ack expected, got $t2")
        if (op(OP_OPENSESSION, intArrayOf(1)).first != RESP_OK) throw java.io.IOException("OpenSession failed")
        for ((o, p) in listOf(
            OP_SDIOCONNECT to intArrayOf(1, 0, 0),
            OP_SDIOCONNECT to intArrayOf(2, 0, 0),
            OP_SDIOGETEXTDEVINFO to intArrayOf(0x12C, 0, 0),
            OP_SDIOCONNECT to intArrayOf(3, 0, 0),
            OP_SDIOGETEXTDEVINFO to intArrayOf(0x12C, 0, 0),
        )) if (op(o, p).first != RESP_OK) throw java.io.IOException("SDIO init failed")
        return cameraName
    }

    /** Send operation; return (respCode, responseData). */
    fun op(opcode: Int, params: IntArray = intArrayOf(), payload: ByteArray? = null): Pair<Int, ByteArray> {
        val m = main ?: throw java.io.IOException("not connected")
        tid += 1; val id = tid
        val bb = ByteBuffer.allocate(10 + params.size * 4).order(ByteOrder.LITTLE_ENDIAN)
        bb.putInt(if (payload != null) 1 else 0).putShort(opcode.toShort()).putInt(id)
        for (p in params) bb.putInt(p)
        val out: OutputStream = m.getOutputStream()
        out.write(hdr(8 + bb.array().size, T_OPERREQ) + bb.array())
        if (payload != null) {
            out.write(hdr(20, T_STARTDATA) + ByteBuffer.allocate(12).order(ByteOrder.LITTLE_ENDIAN)
                .putInt(id).putInt(payload.size).putInt(0).array())
            out.write(hdr(12 + payload.size, T_DATA) +
                ByteBuffer.allocate(4).order(ByteOrder.LITTLE_ENDIAN).putInt(id).array() + payload)
            out.write(hdr(12, T_ENDDATA) + ByteBuffer.allocate(4).order(ByteOrder.LITTLE_ENDIAN).putInt(id).array())
        }
        var data = ByteArray(0)
        while (true) {
            val (t, b) = readPacket(m.getInputStream())
            when (t) {
                T_OPERRESP -> return ByteBuffer.wrap(b).order(ByteOrder.LITTLE_ENDIAN).short.toInt() and 0xFFFF to data
                T_STARTDATA -> data = ByteArray(0)
                T_DATA -> data += b.copyOfRange(4, b.size)
                T_ENDDATA -> {}
                else -> {}
            }
        }
    }

    fun events(timeoutMs: Int = 300): List<Pair<Int, IntArray>> {
        val e = evt ?: return emptyList()
        val out = mutableListOf<Pair<Int, IntArray>>()
        e.soTimeout = if (out.isEmpty()) timeoutMs else 1
        while (true) {
            try {
                val (t, b) = readPacket(e.getInputStream())
                if (t == T_EVENT) {
                    val bb = ByteBuffer.wrap(b).order(ByteOrder.LITTLE_ENDIAN)
                    val code = bb.short.toInt() and 0xFFFF
                    val ps = mutableListOf<Int>()
                    while (bb.remaining() >= 4) ps.add(bb.int)
                    out.add(code to ps.toIntArray())
                }
            } catch (ex: java.net.SocketTimeoutException) {
                break
            }
            e.soTimeout = 1
        }
        return out
    }

    override fun waitObjectAdded(timeoutMs: Long): IntArray {
        val end = System.currentTimeMillis() + timeoutMs
        while (System.currentTimeMillis() < end) {
            for ((c, p) in events(200)) if (c == EV_OBJECTADDED) return p
        }
        throw java.util.concurrent.TimeoutException("no ObjectAdded")
    }

    override fun close() {
        for (s in listOf(main, evt)) try { s?.close() } catch (_: Exception) {}
        main = null; evt = null
    }

    override fun reconnect(tries: Int): String {
        close()
        var last: Exception? = null
        for (i in 1..tries) {
            try { return connect() } catch (e: Exception) {
                last = e
                if (i < tries) Thread.sleep(1000L * i)
            }
        }
        throw last ?: java.io.IOException("reconnect failed")
    }

    private fun le16(v: Int) = ByteBuffer.allocate(2).order(ByteOrder.LITTLE_ENDIAN).putShort(v.toShort()).array()
    private fun le32(v: Int) = ByteBuffer.allocate(4).order(ByteOrder.LITTLE_ENDIAN).putInt(v).array()

    override fun setFocusMode(mf: Boolean) = op(OP_SETDEVPROPVALUE, intArrayOf(PROP_FOCUSMODE), le16(if (mf) 4 else 1)).first == RESP_OK
    override fun focusStep(step: Int) = op(OP_SETCONTROLDEVICEB, intArrayOf(PROP_MANUALFOCUSSTEP), le16(step)).first == RESP_OK
    override fun capture() = op(OP_SETCONTROLDEVICEB, intArrayOf(PROP_CAPTURE), byteArrayOf(2, 0)).first == RESP_OK
    fun shutterRelease() = op(OP_SETCONTROLDEVICEB, intArrayOf(PROP_CAPTURE), byteArrayOf(1, 0)).first == RESP_OK
    override fun objectInMemory(): Int? {
        val (c, d) = op(OP_GETDEVPROPVALUE, intArrayOf(PROP_OBJECTINMEMORY))
        return if (c == RESP_OK && d.size >= 4) ByteBuffer.wrap(d).order(ByteOrder.LITTLE_ENDIAN).int else null
    }
    override fun focusDistance(): Int? {
        val (c, d) = op(OP_GETDEVPROPVALUE, intArrayOf(PROP_MANUALFOCUSDIST))
        return if (c == RESP_OK && d.size >= 4) ByteBuffer.wrap(d).order(ByteOrder.LITTLE_ENDIAN).int else null
    }
}
