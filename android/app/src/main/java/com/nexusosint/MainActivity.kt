package com.nexusosint

import android.app.Activity
import android.os.Bundle
import android.graphics.Color
import android.graphics.Typeface
import android.view.Gravity
import android.widget.*
import android.text.InputType
import com.chaquo.python.Python
import com.chaquo.python.android.AndroidPlatform
import org.json.JSONObject
import java.util.concurrent.Executors

class MainActivity : Activity() {
    private val executor = Executors.newSingleThreadExecutor()
    private lateinit var username: EditText
    private lateinit var searchButton: Button
    private lateinit var status: TextView
    private lateinit var results: LinearLayout
    private val bg = Color.rgb(8, 13, 24)
    private val panel = Color.rgb(17, 26, 43)
    private val accent = Color.rgb(71, 221, 184)
    private val white = Color.rgb(235, 243, 255)
    private val muted = Color.rgb(145, 163, 187)

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        if (!Python.isStarted()) Python.start(AndroidPlatform(this))
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(20), dp(26), dp(20), dp(18))
            setBackgroundColor(bg)
        }
        val scroll = ScrollView(this)
        val content = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        scroll.addView(content)
        content.addView(label("NEXUS / INTEL", 22, accent, true))
        content.addView(label("PUBLIC-SOURCE USERNAME SEARCH", 11, muted, true).apply {
            setPadding(0, dp(8), 0, dp(24))
        })
        content.addView(label("Search the open web.", 25, white, true))
        content.addView(label("Sherlock runs locally on this Android device. Matches are public profile leads only.", 14, muted, false).apply {
            setPadding(0, dp(8), 0, dp(22))
        })
        username = EditText(this).apply {
            hint = "enter_username"
            setHintTextColor(muted)
            setTextColor(white)
            textSize = 16f
            singleLine = true
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_VISIBLE_PASSWORD
            setPadding(dp(14), dp(12), dp(14), dp(12))
            setBackgroundColor(panel)
        }
        content.addView(username, LinearLayout.LayoutParams(-1, dp(54)))
        searchButton = Button(this).apply {
            text = "SEARCH WITH SHERLOCK"
            setTextColor(bg)
            setBackgroundColor(accent)
            isAllCaps = false
            setOnClickListener { startSearch() }
        }
        content.addView(searchButton, LinearLayout.LayoutParams(-1, dp(52)).apply {
            topMargin = dp(12); bottomMargin = dp(18)
        })
        status = label("Ready. Enter a username to begin.", 14, muted, false).apply {
            setPadding(dp(14), dp(14), dp(14), dp(14))
            setBackgroundColor(panel)
        }
        content.addView(status)
        content.addView(label("RESULTS", 12, accent, true).apply {
            setPadding(0, dp(24), 0, dp(10))
        })
        results = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        content.addView(results)
        content.addView(label("NEXUS OSINT · ON-DEVICE SEARCH · PUBLIC SOURCES ONLY", 10, muted, false).apply {
            setPadding(0, dp(28), 0, dp(10))
        })
        root.addView(scroll, LinearLayout.LayoutParams(-1, 0, 1f))
        setContentView(root)
    }

    private fun startSearch() {
        val name = username.text.toString().trim().removePrefix("@")
        if (!name.matches(Regex("[A-Za-z0-9._-]{1,64}"))) {
            status.text = "Invalid username. Use letters, numbers, dots, underscores or hyphens."
            return
        }
        searchButton.isEnabled = false
        searchButton.text = "SEARCHING…"
        status.text = "Sherlock is checking public profile pages. This may take a few minutes."
        results.removeAllViews()
        executor.execute {
            try {
                val module = Python.getInstance().getModule("nexus_engine")
                val data = JSONObject(module.callAttr("search", name).toString())
                val rows = data.getJSONArray("results")
                runOnUiThread {
                    status.text = "${data.optInt("count")} possible public profiles found for ${data.optString("username")}."
                    for (i in 0 until rows.length()) {
                        val item = rows.getJSONObject(i)
                        val card = LinearLayout(this).apply {
                            orientation = LinearLayout.VERTICAL
                            setPadding(dp(14), dp(12), dp(14), dp(12))
                            setBackgroundColor(panel)
                        }
                        card.addView(label(item.optString("site"), 15, white, true))
                        val link = label(item.optString("url"), 12, accent, false).apply {
                            setPadding(0, dp(6), 0, 0)
                            setOnClickListener {
                                startActivity(android.content.Intent(android.content.Intent.ACTION_VIEW,
                                    android.net.Uri.parse(item.optString("url"))))
                            }
                        }
                        card.addView(link)
                        results.addView(card, LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = dp(8) })
                    }
                    if (rows.length() == 0) status.append("\nNo confirmed public matches. Some sites may block automated checks.")
                    status.append("\nA match is not proof of identity.")
                    searchButton.isEnabled = true
                    searchButton.text = "SEARCH WITH SHERLOCK"
                }
            } catch (e: Exception) {
                runOnUiThread {
                    status.text = "Search failed: ${e.message ?: "Unknown error"}"
                    searchButton.isEnabled = true
                    searchButton.text = "SEARCH WITH SHERLOCK"
                }
            }
        }
    }

    private fun label(value: String, size: Int, color: Int, bold: Boolean) = TextView(this).apply {
        text = value
        textSize = size.toFloat()
        setTextColor(color)
        gravity = Gravity.START
        if (bold) typeface = Typeface.DEFAULT_BOLD
    }

    private fun dp(value: Int) = (value * resources.displayMetrics.density).toInt()
    override fun onDestroy() {
        executor.shutdown()
        super.onDestroy()
    }
}
