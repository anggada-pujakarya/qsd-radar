package net.pujakarya.qsdradar.data

import android.content.Context
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import kotlinx.serialization.KSerializer
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonObjectBuilder
import kotlinx.serialization.json.booleanOrNull
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.contentOrNull
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import kotlinx.serialization.json.put
import net.pujakarya.qsdradar.BuildConfig
import okhttp3.HttpUrl.Companion.toHttpUrlOrNull
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import java.io.File
import java.io.IOException
import java.util.concurrent.TimeUnit

/** The engine answered, but said no. [code] is one of the words in Code.gs, such as WRONG_CODE. */
class EngineException(val code: String) : IOException(code)

val Http: OkHttpClient by lazy {
    OkHttpClient.Builder().connectTimeout(20, TimeUnit.SECONDS).readTimeout(90, TimeUnit.SECONDS).build()
}

/** Talks to the Apps Script web app. Every request is a POST; Apps Script answers with a redirect that OkHttp follows. */
class Engine(private val prefs: Prefs, private val http: OkHttpClient = Http) {

    suspend fun raw(action: String, url: String = prefs.engineUrl, body: JsonObjectBuilder.() -> Unit = {}): String = withContext(Dispatchers.IO) {
        val address = url.trim().toHttpUrlOrNull() ?: throw EngineException("BAD_URL")
        val json = buildJsonObject { put("action", action); put("token", prefs.token); body() }.toString()
        http.newCall(Request.Builder().url(address).post(json.toRequestBody("text/plain;charset=utf-8".toMediaType())).build()).execute().use { r ->
            if (!r.isSuccessful) throw IOException("HTTP ${r.code}")
            val text = r.body?.string().orEmpty()
            val o = runCatching { AppJson.parseToJsonElement(text).jsonObject }.getOrNull() ?: throw EngineException("NOT_JSON")
            if (o["ok"]?.jsonPrimitive?.booleanOrNull != true) throw EngineException(o["error"]?.jsonPrimitive?.contentOrNull ?: "ENGINE_ERROR")
            text
        }
    }

    suspend fun <T> call(type: KSerializer<T>, action: String, url: String = prefs.engineUrl, body: JsonObjectBuilder.() -> Unit = {}): T =
        AppJson.decodeFromString(type, raw(action, url, body))
}

/** Tiny file cache, so the app opens at once and still shows the last data without a connection. */
class DiskCache(context: Context) {
    private val dir = File(context.filesDir, "cache").apply { mkdirs() }

    fun <T> read(key: String, type: KSerializer<T>): T? = runCatching { AppJson.decodeFromString(type, File(dir, "$key.json").readText()) }.getOrNull()

    fun write(key: String, value: String) {
        runCatching {
            val tmp = File(dir, "$key.tmp")
            tmp.writeText(value)
            tmp.renameTo(File(dir, "$key.json"))
        }
    }

    fun clear() { dir.listFiles()?.forEach { it.delete() } }
}

class Prefs(context: Context) {
    private val sp = context.getSharedPreferences("qsd_prefs", Context.MODE_PRIVATE)
    private fun save(k: String, v: String) = sp.edit().putString(k, v).apply()

    /** The address packed into the APK at release time, unless another one was typed in. */
    var engineUrl: String
        get() = sp.getString("engineUrl", null)?.takeIf { it.isNotBlank() } ?: BuildConfig.ENGINE_URL
        set(v) = save("engineUrl", if (v.trim() == BuildConfig.ENGINE_URL) "" else v.trim())
    var token: String
        get() = sp.getString("token", "").orEmpty()
        set(v) = save("token", v)
    var lang: String
        get() = sp.getString("lang", "EN") ?: "EN"
        set(v) = save("lang", v)
    var notify: Boolean
        get() = sp.getBoolean("notify", true)
        set(v) = sp.edit().putBoolean("notify", v).apply()
    var askedNotify: Boolean
        get() = sp.getBoolean("askedNotify", false)
        set(v) = sp.edit().putBoolean("askedNotify", v).apply()
    var seenAlerts: Set<String>
        get() = sp.getStringSet("seenAlerts", emptySet()).orEmpty().toSet()
        set(v) = sp.edit().putStringSet("seenAlerts", v).apply()
    var lastUpdateCheck: Long
        get() = sp.getLong("lastUpdateCheck", 0L)
        set(v) = sp.edit().putLong("lastUpdateCheck", v).apply()
}
