package com.a7r.bracket

import android.app.Activity
import android.os.Bundle
import android.util.Log
import android.widget.Button
import android.widget.CheckBox
import android.widget.EditText
import android.widget.ScrollView
import android.widget.TextView
import kotlin.concurrent.thread

class MainActivity : Activity() {
    private lateinit var logView: TextView
    private lateinit var scroll: ScrollView
    private var client: Link? = null
    @Volatile private var busy = false

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)
        logView = findViewById(R.id.log)
        scroll = findViewById(R.id.scroll)
        val host = findViewById<EditText>(R.id.host)
        val frames = findViewById<EditText>(R.id.frames)
        val step = findViewById<EditText>(R.id.step)
        val interval = findViewById<EditText>(R.id.interval)
        val rewind = findViewById<CheckBox>(R.id.rewind)
        val dry = findViewById<CheckBox>(R.id.dry)
        val stop = findViewById<CheckBox>(R.id.stop)
        val usb = findViewById<CheckBox>(R.id.usb)
        val symm = findViewById<EditText>(R.id.symm)
        val dl = findViewById<CheckBox>(R.id.dl)
        val shotDir = java.io.File(getExternalFilesDir(null), "shots")

        findViewById<Button>(R.id.connect).setOnClickListener {
            thread {
                try {
                    val c: Link = if (usb.isChecked) UsbPtp(this) else PtpIpClient(host.text.toString().trim())
                    val name = if (c is UsbPtp) c.connect() else (c as PtpIpClient).connect()
                    client = c
                    ui { log("connected: $name") }
                } catch (e: Exception) { ui { log("connect failed: ${e.message}") } }
            }
        }
        findViewById<Button>(R.id.start).setOnClickListener {
            if (busy) { log("already running"); return@setOnClickListener }
            val c = client ?: run { log("connect first"); return@setOnClickListener }
            busy = true
            thread {
                try {
                    val n = Bracket.run(
                        c,
                        frames.text.toString().toIntOrNull() ?: 5,
                        step.text.toString().toIntOrNull() ?: 2,
                        settleMs = if (usb.isChecked) 2500 else 300,
                        intervalMs = ((interval.text.toString().toDoubleOrNull() ?: 0.0) * 1000).toLong(),
                        rewind = rewind.isChecked,
                        dryRun = dry.isChecked,
                        stopNochange = stop.isChecked,
                        symmetricK = symm.text.toString().toIntOrNull() ?: 0,
                        downloadDir = if (dl.isChecked) shotDir else null,
                        log = { m -> ui { log(m) } },
                    )
                    ui { log("BRACKET DONE ($n steps)") }
                } catch (e: Exception) {
                    ui { log("error: ${e.message}") }
                } finally { busy = false }
            }
        }
        findViewById<Button>(R.id.close).setOnClickListener {
            client?.close(); client = null; log("closed")
        }
        log("ready. join camera Wi-Fi (Ctrl w/ Smartphone), then Connect.")
        val ex = intent.extras
        if (ex != null && ex.getBoolean("api", false)) {
            val h = ex.getString("host") ?: "192.168.122.1"
            val method = ex.getString("method") ?: "getAvailableApiList"
            thread {
                try {
                    val url = java.net.URL("http://$h:10000/sony/camera")
                    val conn = url.openConnection() as java.net.HttpURLConnection
                    conn.requestMethod = "POST"
                    conn.doOutput = true
                    conn.connectTimeout = 4000; conn.readTimeout = 6000
                    conn.setRequestProperty("Content-Type", "application/json")
                    val body = "{\"method\":\"$method\",\"params\":[],\"id\":1,\"version\":\"1.0\"}"
                    conn.outputStream.write(body.toByteArray())
                    val txt = conn.inputStream.bufferedReader().readText()
                    ui { log("api $method -> ${txt.take(1500)}") }
                } catch (e: Exception) {
                    ui { log("api error: ${e.message}") }
                }
            }
            return
        }
        if (ex != null && ex.getBoolean("scan", false)) {
            val h = ex.getString("host") ?: "192.168.122.1"
            thread {
                for (p in intArrayOf(80, 443, 15740, 5000, 8080, 8000, 9000, 3000, 4000, 10000, 1900, 5353)) {
                    val s = java.net.Socket()
                    val ok = try {
                        s.connect(java.net.InetSocketAddress(h, p), 1200); true
                    } catch (_: Exception) { false } finally { try { s.close() } catch (_: Exception) {} }
                    ui { log("port $p ${if (ok) "OPEN" else "closed"}") }
                }
                ui { log("SCAN DONE") }
            }
            return
        }
        if (ex != null && ex.getBoolean("autostart", false)) {
            val h = ex.getString("host") ?: "192.168.0.1"
            host.setText(h)
            frames.setText(ex.getInt("frames", 3).toString())
            step.setText(ex.getInt("step", 3).toString())
            interval.setText(ex.getDouble("interval", 0.0).toString())
            rewind.isChecked = ex.getBoolean("rewind", false)
            dry.isChecked = ex.getBoolean("dry", false)
            stop.isChecked = ex.getBoolean("stop", false)
            thread {
                try {
                    val c: Link = if (ex.getBoolean("usb", false)) UsbPtp(this) else PtpIpClient(h)
                    val name = if (c is UsbPtp) c.connect() else (c as PtpIpClient).connect()
                    client = c
                    ui { log("connected: $name") }
                    val n = Bracket.run(
                        c,
                        ex.getInt("frames", 5),
                        ex.getInt("step", 2),
                        settleMs = if (ex.getBoolean("usb", false)) 2500 else 300,
                        intervalMs = (ex.getDouble("interval", 0.0) * 1000).toLong(),
                        rewind = rewind.isChecked,
                        dryRun = dry.isChecked,
                        stopNochange = stop.isChecked,
                        symmetricK = ex.getInt("symm", 2),
                        downloadDir = if (ex.getBoolean("download", true)) shotDir else null,
                        log = { m -> ui { log(m) } },
                    )
                    ui { log("BRACKET DONE ($n steps)") }
                } catch (e: Exception) {
                    ui { log("error: ${e.message}") }
                }
            }
        }
    }

    private fun ui(fn: () -> Unit) = runOnUiThread(fn)

    private fun log(msg: String) {
        Log.i("A7rBracket", msg)
        try {
            java.io.File(getExternalFilesDir(null), "bracket.log").appendText(msg + "\n")
        } catch (_: Exception) {}
        logView.append(msg + "\n")
        scroll.post { scroll.fullScroll(ScrollView.FOCUS_DOWN) }
    }
}
