package net.pujakarya.qsdradar.data

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonPrimitive

/** Unknown fields are ignored and missing ones get defaults, because the engine and the app are never updated at the same moment. */
val AppJson = Json { ignoreUnknownKeys = true; coerceInputValues = true; isLenient = true }

val BRANDS = listOf("snapdragon", "qualcomm", "dragonwing")

/** One text in English, Indonesian and Simplified Chinese. */
@Serializable data class Tri(val en: String = "", val id: String = "", val zh: String = "")

@Serializable data class Me(val id: String = "", val name: String = "", val role: String = "", val sections: List<String> = emptyList())
@Serializable data class SignInAnswer(val token: String = "", val me: Me = Me())

/** Indonesia ("id") and other countries ("global") are told apart everywhere and never added together. */
val PLACES = listOf("id", "global")
/** A percentage or a score needs enough headlines behind it. Same limits as crawler/config.py and portal/core.js. */
const val MIN_SHARE = 50
const val MIN_MOOD = 10

@Serializable data class RegionCount(
    val mentions: Int? = null, val before: Int? = null, val n: Int = 0, val pos: Int = 0, val neu: Int = 0, val neg: Int = 0, val net: Int? = null,
    @SerialName("prev_net") val prevNet: Int? = null, val rumours: Int? = null, val sources: Int? = null,
) {
    val mood get() = Mood(n, pos, neu, neg, net)
    val fair get() = net.takeIf { n >= MIN_MOOD }
}
@Serializable data class Mood(val n: Int = 0, val pos: Int = 0, val neu: Int = 0, val neg: Int = 0, val net: Int? = null)
@Serializable data class Kpi(val regions: Map<String, RegionCount> = emptyMap(), val all: Mood = Mood(), @SerialName("prev_net") val prevNet: Int? = null, val rumours: Int = 0, val sources: Int = 0)

@Serializable data class ShareRow(val k: String = "", val name: String = "", val n: Int = 0, val share: Double = 0.0)
@Serializable data class Share(val total: Int = 0, val rows: List<ShareRow> = emptyList()) {
    val enough get() = total >= MIN_SHARE
    fun of(brand: String): Double? = if (enough) rows.firstOrNull { it.k == brand }?.share else null
}
@Serializable data class ShareSpan(val d7: Share = Share())
@Serializable data class SectionShare(val id: ShareSpan = ShareSpan(), val global: ShareSpan = ShareSpan()) {
    fun of(place: String): Share = (if (place == "id") id else global).d7
}

@Serializable data class Story(
    val id: String = "", val t: String = "", val u: String = "", val s: String = "", val d: String = "", val r: String = "", val l: String = "",
    val st: String = "", val tp: String = "", val n: Int = 1, val k: String = "news", val sn: Int = 0, val by: String? = null, val tt: Tri? = null, val why: Tri? = null,
    val mk: String = "",
)
@Serializable data class AsiaWatch(val news: List<Story> = emptyList())
@Serializable data class Alert(val id: String = "", val at: String = "", val b: String = "", val level: String = "", val title: Tri = Tri(), val text: String = "", val url: String = "", val tt: Tri? = null, val r: String = "") {
    /** Older alerts carry the place only as a word. */
    fun place(): String = when { r in PLACES -> r; text == "Indonesia" -> "id"; text == "Global" || text == "Other Countries" -> "global"; else -> "" }
}
@Serializable data class BulletinText(val headline: String = "", val points: List<String> = emptyList(), val watch: String = "")
@Serializable data class Bulletin(val at: String = "", val by: String = "", val text: Map<String, BulletinText> = emptyMap())

@Serializable data class Place(val top: List<Story> = emptyList(), val bulletin: Bulletin? = null)
@Serializable data class BrandHome(val kpi: Kpi = Kpi(), val top: List<Story> = emptyList(), val alerts: List<Alert> = emptyList(), val bulletin: Bulletin? = null, val sov: Map<String, Share> = emptyMap(), val places: Map<String, Place> = emptyMap())
@Serializable data class Meta(val at: String = "", val ai: Boolean = false, val stories: Int = 0)
@Serializable data class Event(
    @SerialName("Event") val name: String = "", @SerialName("Brand") val brand: String = "", @SerialName("Starts") val starts: String = "", @SerialName("Ends") val ends: String = "",
    @SerialName("Place") val place: String = "", @SerialName("Link") val link: String = "", @SerialName("Status") val status: String = "",
)
@Serializable data class Home(val me: Me = Me(), val meta: Meta? = null, val brands: Map<String, BrandHome?> = emptyMap(), val events: List<Event> = emptyList())
@Serializable data class Section(val kpi: Kpi = Kpi(), val sov: SectionShare = SectionShare(), val news: List<Story> = emptyList(), val asia: AsiaWatch? = null, val places: Map<String, Place> = emptyMap())
@Serializable data class SectionAnswer(val data: Section? = null)

@Serializable data class Access(
    val id: String = "", val name: String = "", val company: String = "", val role: String = "Client", val sections: List<String> = emptyList(), val expires: String = "",
    val state: String = "", val created: String = "", val seen: String = "", val visits: Int = 0, val ends: String = "",
)
@Serializable data class LogLine(val at: String = "", val what: String = "", val result: String = "", val details: String = "")
@Serializable data class SourceLine(val name: String = "", val active: Boolean = true, val result: String = "", val items: JsonPrimitive? = null, val checked: String = "")
@Serializable data class AdminState(
    val engine: String = "", val crawler: Boolean = true, val alertEmail: Boolean = true, val portal: String = "", val sheet: String = "", val sections: Map<String, String> = emptyMap(),
    val access: List<Access> = emptyList(), val log: List<LogLine> = emptyList(), val sources: List<SourceLine> = emptyList(),
)
@Serializable data class CodeAnswer(val id: String = "", val code: String = "")

@Serializable data class GhAsset(val name: String = "", @SerialName("browser_download_url") val url: String = "", val size: Long = 0)
@Serializable data class GhRelease(@SerialName("tag_name") val tag: String = "", val body: String? = null, val assets: List<GhAsset> = emptyList())
