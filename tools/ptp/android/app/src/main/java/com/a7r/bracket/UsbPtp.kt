package com.a7r.bracket

import android.content.Context
import android.hardware.usb.UsbConstants
import android.hardware.usb.UsbDevice
import android.hardware.usb.UsbDeviceConnection
import android.hardware.usb.UsbEndpoint
import android.hardware.usb.UsbInterface
import android.hardware.usb.UsbManager
import java.nio.ByteBuffer
import java.nio.ByteOrder

/**
 * Synchronous PTP-over-USB control client (camera in PC Remote mode, phone as USB host).
 * Container framing per prism-research PtpContainer: 12-byte LE header (length, type, code, tid).
 * bulk OUT 0x02 commands/data, bulk IN 0x81 data/response, int IN 0x83 events (unused here).
 * Control-only: no liveview pipeline. Save-completion via ObjectInMemory polling.
 */
class UsbPtp(private val ctx: Context) : Link {
    companion object {
        const val SONY_VID = 0x054C
        const val PCREMOTE_PID = 0x0CAA
        const val TYPE_COMMAND = 1; const val TYPE_DATA = 2; const val TYPE_RESPONSE = 3
    }

    private var conn: UsbDeviceConnection? = null
    private var iface: UsbInterface? = null
    private var epIn: UsbEndpoint? = null
    private var epOut: UsbEndpoint? = null
    private var tid = 0

    private fun findDevice(): UsbDevice? {
        val mgr = ctx.getSystemService(Context.USB_SERVICE) as UsbManager
        return mgr.deviceList.values.firstOrNull { it.vendorId == SONY_VID }
    }

    fun connect(): String {
        val mgr = ctx.getSystemService(Context.USB_SERVICE) as UsbManager
        val dev = findDevice() ?: throw IllegalStateException("no Sony USB device (set camera PC Remote + OTG)")
        if (!mgr.hasPermission(dev)) {
            val pi = android.app.PendingIntent.getBroadcast(
                ctx, 0, android.content.Intent("com.a7r.bracket.USB_PERMISSION"),
                android.app.PendingIntent.FLAG_IMMUTABLE
            )
            mgr.requestPermission(dev, pi)
            throw IllegalStateException("USB permission requested; tap Allow then Start again")
        }
        val intf = (0 until dev.interfaceCount).map { dev.getInterface(it) }
            .firstOrNull { it.interfaceClass == UsbConstants.USB_CLASS_STILL_IMAGE }
            ?: dev.getInterface(0)
        val c = mgr.openDevice(dev) ?: throw IllegalStateException("openDevice failed")
        // Android does not auto-configure; send standard SET_CONFIGURATION(1)
        try { c.controlTransfer(0x00, 0x09, 1, 0, null, 0, 1000) } catch (_: Exception) {}
        if (!c.claimInterface(intf, true)) { c.close(); throw IllegalStateException("claimInterface failed") }
        var inn: UsbEndpoint? = null; var out: UsbEndpoint? = null
        for (i in 0 until intf.endpointCount) {
            val e = intf.getEndpoint(i)
            if (e.type == UsbConstants.USB_ENDPOINT_XFER_BULK) {
                if (e.direction == UsbConstants.USB_DIR_IN) inn = e else out = e
            }
        }
        if (inn == null || out == null) { c.close(); throw IllegalStateException("bulk endpoints missing") }
        conn = c; iface = intf; epIn = inn; epOut = out
        clearHalts()
        Thread.sleep(500)
        var rc = op(PtpIpClient.OP_OPENSESSION, intArrayOf(1)).first
        if (rc != PtpIpClient.RESP_OK && rc != 0x201E)
            throw IllegalStateException("OpenSession 0x${rc.toString(16)}")
        op(0x1001)  // GetDeviceInfo (data-IN)
        for ((o, p) in listOf(
            PtpIpClient.OP_SDIOCONNECT to intArrayOf(1, 0, 0),
            PtpIpClient.OP_SDIOCONNECT to intArrayOf(2, 0, 0),
            PtpIpClient.OP_SDIOGETEXTDEVINFO to intArrayOf(0x12C, 0, 0),
            PtpIpClient.OP_SDIOCONNECT to intArrayOf(3, 0, 0),
        )) if (op(o, p).first != PtpIpClient.RESP_OK) throw IllegalStateException("SDIO init failed")
        return "USB ${dev.deviceName}"
    }

    private fun clearHalts() {
        val c = conn ?: return
        // standard CLEAR_FEATURE(ENDPOINT_HALT) on both bulk endpoints + SET_INTERFACE
        for (ep in listOf(epIn, epOut)) {
            if (ep != null) {
                try { c.controlTransfer(0x02, 0x01, 0, ep.address, null, 0, 1000) } catch (_: Exception) {}
            }
        }
        try { iface?.let { c.controlTransfer(0x01, 0x0B, 0, it.id, null, 0, 1000) } } catch (_: Exception) {}
    }

    private fun container(type: Int, code: Int, id: Int, payload: ByteArray): ByteArray {
        val b = ByteBuffer.allocate(12 + payload.size).order(ByteOrder.LITTLE_ENDIAN)
        b.putInt(12 + payload.size).putShort(type.toShort()).putShort(code.toShort()).putInt(id)
        b.put(payload)
        return b.array()
    }

    private fun write(buf: ByteArray) {
        val c = conn ?: throw IllegalStateException("not connected")
        var off = 0
        while (off < buf.size) {
            val n = c.bulkTransfer(epOut, buf, off, buf.size - off, 2000)
            if (n > 0) { off += n; continue }
            // fallback: async UsbRequest queue
            val req = android.hardware.usb.UsbRequest()
            req.initialize(c, epOut)
            val bb = java.nio.ByteBuffer.wrap(buf, off, buf.size - off)
            req.queue(bb, buf.size - off)
            val done = c.requestWait()
            req.close()
            if (done == null || done.endpoint != epOut) throw IllegalStateException("bulk OUT failed n=$n async=null ep=0x${epOut?.address?.toString(16)}")
            off += buf.size - off
        }
    }

    private fun readExact(n: Int): ByteArray {
        val c = conn ?: throw IllegalStateException("not connected")
        val b = ByteArray(n); var off = 0
        while (off < n) {
            val r = c.bulkTransfer(epIn, b, off, minOf(n - off, 1 shl 20), 20000)
            if (r < 0) throw java.util.concurrent.TimeoutException("bulk IN timeout")
            if (r == 0) continue
            off += r
        }
        return b
    }

    private fun readContainer(): Triple<Int, Int, ByteArray> {
        val h = ByteBuffer.wrap(readExact(12)).order(ByteOrder.LITTLE_ENDIAN)
        val len = h.int; val type = h.short.toInt() and 0xFFFF; val code = h.short.toInt() and 0xFFFF
        h.int // tid
        val payload = if (len > 12) readExact(len - 12) else ByteArray(0)
        return Triple(type, code, payload)
    }

    fun op(opcode: Int, params: IntArray = intArrayOf(), payload: ByteArray? = null): Pair<Int, ByteArray> {
        tid += 1; val id = tid
        val pb = ByteBuffer.allocate(params.size * 4).order(ByteOrder.LITTLE_ENDIAN)
        for (p in params) pb.putInt(p)
        write(container(TYPE_COMMAND, opcode, id, pb.array()))
        if (payload != null) write(container(TYPE_DATA, 0, id, payload))
        var data = ByteArray(0)
        while (true) {
            val (type, code, body) = readContainer()
            when (type) {
                TYPE_DATA -> data += body
                TYPE_RESPONSE -> return code to data
                else -> {}
            }
        }
    }

    override fun close() {
        try { iface?.let { conn?.releaseInterface(it) } } catch (_: Exception) {}
        try { conn?.close() } catch (_: Exception) {}
        conn = null; iface = null; epIn = null; epOut = null
    }

    override fun reconnect(tries: Int): String {
        close()
        var last: Exception? = null
        for (i in 1..tries) {
            try { return connect() } catch (e: Exception) { last = e; if (i < tries) Thread.sleep(800L * i) }
        }
        throw last ?: IllegalStateException("reconnect failed")
    }

    private fun le16(v: Int) = ByteBuffer.allocate(2).order(ByteOrder.LITTLE_ENDIAN).putShort(v.toShort()).array()
    private fun le32(v: Int) = ByteBuffer.allocate(4).order(ByteOrder.LITTLE_ENDIAN).putInt(v).array()

    override fun setFocusMode(mf: Boolean) =
        op(PtpIpClient.OP_SETCONTROLDEVICEB, intArrayOf(0xD2D2), byteArrayOf(if (mf) 2 else 1, 0)).first == PtpIpClient.RESP_OK
    override fun afHalfPress() {
        op(PtpIpClient.OP_SETCONTROLDEVICEB, intArrayOf(0xD2C1), byteArrayOf(2, 0))
        Thread.sleep(1400)
        op(PtpIpClient.OP_SETCONTROLDEVICEB, intArrayOf(0xD2C1), byteArrayOf(1, 0))
    }
    override fun focusStep(step: Int) = op(PtpIpClient.OP_SETCONTROLDEVICEB, intArrayOf(PtpIpClient.PROP_MANUALFOCUSSTEP), le16(step)).first == PtpIpClient.RESP_OK
    override fun capture(): Boolean {
        val press = op(PtpIpClient.OP_SETCONTROLDEVICEB, intArrayOf(PtpIpClient.PROP_CAPTURE), byteArrayOf(2, 0)).first == PtpIpClient.RESP_OK
        Thread.sleep(250)
        op(PtpIpClient.OP_SETCONTROLDEVICEB, intArrayOf(PtpIpClient.PROP_CAPTURE), byteArrayOf(1, 0))
        return press
    }
    override fun objectInMemory(): Int? = null   // property reads stall on this body
    override fun focusDistance(): Int? = null
    override fun waitObjectAdded(timeoutMs: Long): IntArray {
        return intArrayOf(1)   // fixed settle happens in Bracket
    }

    // ---- official PTP2 contents transfer (Camera Control PTP 2 Reference) ----
    override fun shootingFileInfo(): Int {
        val (rc, blob) = op(0x9209)
        if (rc != PtpIpClient.RESP_OK || blob.size < 8) return 0
        val total = ByteBuffer.wrap(blob).order(ByteOrder.LITTLE_ENDIAN).int
        var i = 8; var seen = 0
        while (i + 6 <= blob.size && seen <= total) {
            val bb = ByteBuffer.wrap(blob, i, 4).order(ByteOrder.LITTLE_ENDIAN)
            val prop = bb.short.toInt() and 0xFFFF; val dt = bb.short.toInt() and 0xFFFF
            i += 4
            if (dt == 0 || prop == 0) { i += 4; continue }
            i += 2
            val dsz = when (dt and 0x0F) { 1, 2 -> 1; 3, 4 -> 2; 5, 6 -> 4; 7, 8 -> 8; else -> 16 }
            var value: Int? = null
            if (dt <= 0x0A) {
                i += dsz
                val raw = blob.copyOfRange(i, i + dsz); i += dsz
                var v = 0L
                for (k in raw.indices.reversed()) v = (v shl 8) or (raw[k].toLong() and 0xFF)
                if ((dt and 1) == 1 && dsz < 8 && (v and (1L shl (dsz * 8 - 1))) != 0L) v -= (1L shl (dsz * 8))
                value = v.toInt()
            } else if (dt == 0xFFFF) {
                val n = blob[i].toInt() and 0xFF; i += 1 + n * 2
            } else if (dt and 0x4000 != 0) {
                val n = ByteBuffer.wrap(blob, i, 4).order(ByteOrder.LITTLE_ENDIAN).int; i += 4 + dsz * n
            }
            val form = blob[i].toInt() and 0xFF; i += 1
            if (form == 1) i += 3 * dsz
            else if (form == 2) {
                val n = ByteBuffer.wrap(blob, i, 2).order(ByteOrder.LITTLE_ENDIAN).short.toInt() and 0xFFFF
                i += 2 + n * dsz
            }
            if (prop == 0xD215 && value != null) return value
            seen += 1
        }
        return 0
    }

    override fun waitReady(timeoutMs: Long): Int {
        val end = System.currentTimeMillis() + timeoutMs
        while (System.currentTimeMillis() < end) {
            val v = shootingFileInfo()
            if (v and 0x8000 != 0) return v
            Thread.sleep(1500)
        }
        throw IllegalStateException("no transferable file (0xD215 0x8000 never set)")
    }

    override fun downloadAll(dir: java.io.File): List<String> {
        dir.mkdirs()
        val saved = mutableListOf<String>()
        while (true) {
            val v = shootingFileInfo()
            if (v and 0x8000 == 0) break
            val (_, ib) = op(0x1008, intArrayOf(0xFFFFC001.toInt()))
            var name = "obj_${saved.size}.bin"
            if (ib.size >= 52) {
                val n = ib[52].toInt() and 0xFF
                name = String(ib, 53, n * 2, Charsets.UTF_16LE).split('\u0000')[0].ifEmpty { name }
            }
            val (_, data) = op(0x1009, intArrayOf(0xFFFFC001.toInt()))
            if (data.isNotEmpty()) {
                java.io.File(dir, name).writeBytes(data)
                saved.add("$name ${data.size}")
            }
            if (saved.size > 20) break
            Thread.sleep(500)
        }
        return saved
    }

    override fun drainStale(dir: java.io.File?): Int {
        var n = 0
        while (true) {
            val v = shootingFileInfo()
            if (v and 0x8000 == 0) return n
            val (_, ib) = op(0x1008, intArrayOf(0xFFFFC001.toInt()))
            val (_, data) = op(0x1009, intArrayOf(0xFFFFC001.toInt()))
            if (data.isNotEmpty() && dir != null) {
                dir.mkdirs()
                var name = "stale_$n.bin"
                if (ib.size >= 52) {
                    val k = ib[52].toInt() and 0xFF
                    name = String(ib, 53, k * 2, Charsets.UTF_16LE).split('\u0000')[0].ifEmpty { name }
                }
                java.io.File(dir, name).writeBytes(data)
            }
            n += 1
            if (n > 20) return n
            Thread.sleep(400)
        }
    }
}
