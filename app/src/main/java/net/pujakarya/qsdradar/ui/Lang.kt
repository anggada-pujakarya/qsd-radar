package net.pujakarya.qsdradar.ui

import androidx.compose.runtime.Composable
import androidx.compose.runtime.ReadOnlyComposable
import androidx.compose.runtime.staticCompositionLocalOf
import net.pujakarya.qsdradar.data.Tri
import java.text.NumberFormat
import java.time.Duration
import java.time.Instant
import java.time.LocalDate
import java.time.YearMonth
import java.time.ZoneId
import java.time.format.DateTimeFormatter
import java.util.Locale
import kotlin.math.abs

enum class Lang(val key: String, val label: String, val locale: Locale) {
    EN("en", "EN", Locale.US), ID("id", "ID", Locale("in", "ID")), ZH("zh", "中文", Locale.SIMPLIFIED_CHINESE);

    companion object { fun of(name: String) = entries.firstOrNull { it.name == name } ?: EN }
}

fun Lang.pick(en: String, id: String, zh: String): String = when (this) { Lang.EN -> en; Lang.ID -> id; Lang.ZH -> zh }

val LocalLang = staticCompositionLocalOf { Lang.EN }

/** One text in three languages. English is the default. */
@Composable
@ReadOnlyComposable
fun tr(en: String, id: String, zh: String): String = LocalLang.current.pick(en, id, zh)

fun Tri.text(lang: Lang): String = lang.pick(en, id, zh).ifBlank { en }

/** The translation of a text from outside, or null when there is none in this language (yet). */
fun Tri?.exact(lang: Lang): String? = this?.let { lang.pick(it.en, it.id, it.zh) }?.takeIf { it.isNotBlank() }

/** "vi" is Vietnamese, Vietnam or 越南语, depending on the reader's language. */
fun languageName(code: String, lang: Lang): String = Locale.forLanguageTag(code).getDisplayLanguage(Locale.forLanguageTag(lang.key)).replaceFirstChar { it.uppercase() }

/** Fixed words that come from the crawler or the Sheet. */
object Words {
    private val all = mapOf(
        "official" to Tri("Official", "Resmi", "官方"), "confirmed" to Tri("Confirmed", "Terkonfirmasi", "已确认"), "reported" to Tri("Reported", "Dilaporkan", "媒体报道"), "rumour" to Tri("Rumor", "Rumor", "传闻"),
        "launch" to Tri("Launches", "Peluncuran", "新品发布"), "performance" to Tri("Performance", "Performa", "性能"), "price" to Tri("Prices", "Harga", "价格"), "ai" to Tri("AI", "AI", "人工智能"),
        "finance" to Tri("Finance", "Keuangan", "财经"), "legal" to Tri("Legal And Trade", "Hukum Dan Dagang", "法律与贸易"), "security" to Tri("Security", "Keamanan", "安全"), "corporate" to Tri("Company", "Perusahaan", "公司"),
        "general" to Tri("General", "Umum", "综合"), "sponsorship" to Tri("Sponsorship", "Sponsor", "赞助"), "id" to Tri("Indonesia", "Indonesia", "印尼"), "global" to Tri("Other Countries", "Negara Lain", "其他国家和地区"), "asia" to Tri("Asia Watch", "Pantauan Asia", "亚洲观察"),
        "cn" to Tri("China", "Tiongkok", "中国大陆"), "tw" to Tri("Taiwan And Hong Kong", "Taiwan Dan Hong Kong", "港台地区"), "my" to Tri("Malaysia", "Malaysia", "马来西亚"), "vn" to Tri("Vietnam", "Vietnam", "越南"), "in" to Tri("India", "India", "印度"),
        "Active" to Tri("Active", "Aktif", "有效"), "Off" to Tri("Off", "Nonaktif", "已停用"), "Expired" to Tri("Expired", "Kedaluwarsa", "已过期"),
        "Admin" to Tri("Admin", "Admin", "管理员"), "Client" to Tri("Client", "Klien", "客户"),
        "snapdragon" to Tri("Snapdragon", "Snapdragon", "Snapdragon"), "qualcomm" to Tri("Qualcomm", "Qualcomm", "Qualcomm"), "dragonwing" to Tri("Dragonwing", "Dragonwing", "Dragonwing"),
        "competitors" to Tri("Competitors", "Pesaing", "竞品"), "partners" to Tri("Partners And Sponsors", "Mitra Dan Sponsor", "合作伙伴与赞助"), "indonesia" to Tri("Indonesia Market", "Pasar Indonesia", "印尼市场"), "reports" to Tri("Weekly Reports", "Laporan Pekanan", "每周报告"),
    )

    fun of(key: String, lang: Lang): String = all[key]?.text(lang) ?: key.replaceFirstChar { it.uppercase() }
}

/** Numbers and dates the way each language writes them. Missing is a dash, never zero. */
object Fmt {
    private val WIB: ZoneId = ZoneId.of("Asia/Jakarta")

    fun num(v: Int?, lang: Lang): String = v?.let { NumberFormat.getIntegerInstance(lang.locale).format(it) } ?: "–"

    fun signed(v: Int?, lang: Lang): String = v?.let { (if (it > 0) "+" else if (it < 0) "−" else "") + num(abs(it), lang) } ?: "–"

    fun pct(v: Double?, lang: Lang): String = v?.let { NumberFormat.getNumberInstance(lang.locale).apply { maximumFractionDigits = 1 }.format(it) + "%" } ?: "–"

    private fun day(lang: Lang) = DateTimeFormatter.ofPattern(lang.pick("MMM d, yyyy", "d MMM yyyy", "yyyy年M月d日"), lang.locale)

    /** "2027-01-06", "2027-01" or "2027", as typed in the Sheet. */
    fun date(s: String, lang: Lang): String = runCatching {
        when (s.length) {
            4 -> s
            7 -> YearMonth.parse(s).format(DateTimeFormatter.ofPattern(lang.pick("MMM yyyy", "MMM yyyy", "yyyy年M月"), lang.locale))
            else -> LocalDate.parse(s.take(10)).format(day(lang))
        }
    }.getOrDefault(s.ifBlank { "–" })

    fun stamp(iso: String, lang: Lang): String = runCatching {
        val z = Instant.parse(iso).atZone(WIB)
        z.format(day(lang)) + ", " + z.format(DateTimeFormatter.ofPattern(lang.pick("HH:mm", "HH.mm", "HH:mm"))) + " WIB"
    }.getOrDefault("–")

    fun ago(iso: String, lang: Lang): String = runCatching {
        val then = Instant.parse(iso)
        val h = Duration.between(then, Instant.now()).toHours()
        val d = h / 24
        when {
            h < 1 -> lang.pick("Just Now", "Baru Saja", "刚刚")
            h < 24 -> lang.pick("$h h Ago", "$h Jam Lalu", "$h 小时前")
            d == 1L -> lang.pick("Yesterday", "Kemarin", "昨天")
            d < 7 -> lang.pick("$d Days Ago", "$d Hari Lalu", "$d 天前")
            else -> then.atZone(WIB).format(day(lang))
        }
    }.getOrDefault("–")

    fun today(): LocalDate = LocalDate.now(WIB)
}
