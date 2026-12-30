package net.pujakarya.qsdradar

import android.app.Application
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import kotlinx.serialization.json.JsonObjectBuilder
import kotlinx.serialization.json.add
import kotlinx.serialization.json.put
import kotlinx.serialization.json.putJsonArray
import net.pujakarya.qsdradar.data.Access
import net.pujakarya.qsdradar.data.AdminState
import net.pujakarya.qsdradar.data.AppJson
import net.pujakarya.qsdradar.data.BRANDS
import net.pujakarya.qsdradar.data.CodeAnswer
import net.pujakarya.qsdradar.data.DiskCache
import net.pujakarya.qsdradar.data.Engine
import net.pujakarya.qsdradar.data.EngineException
import net.pujakarya.qsdradar.data.Home
import net.pujakarya.qsdradar.data.Prefs
import net.pujakarya.qsdradar.data.Section
import net.pujakarya.qsdradar.data.SectionAnswer
import net.pujakarya.qsdradar.data.SignInAnswer
import net.pujakarya.qsdradar.data.Story
import net.pujakarya.qsdradar.data.UpdateInfo
import net.pujakarya.qsdradar.data.Updater
import net.pujakarya.qsdradar.ui.Lang
import net.pujakarya.qsdradar.ui.pick
import java.io.File
import java.io.IOException

enum class Tab { OVERVIEW, NEWS, ACCESS, CONTROL }

/** Indonesia first; the reader changes the place at the top of the news. */
data class NewsFilter(val query: String = "", val region: String = "id", val mood: Int? = null, val status: String = "")

/** The form behind "New Access" and "Edit". An empty id means a new person. */
data class AccessDraft(val id: String = "", val name: String = "", val company: String = "", val role: String = "Client", val sections: Set<String> = setOf("snapdragon", "reports"), val expires: String = "")

data class NewCode(val name: String, val code: String)

data class UpdateUi(val checking: Boolean = false, val info: UpdateInfo? = null, val progress: Float? = null, val file: File? = null, val error: String? = null)

data class UiState(
    val signedIn: Boolean = false,
    val lang: Lang = Lang.EN,
    val engineUrl: String = "",
    val signingIn: Boolean = false,
    val signInError: String? = null,
    val tab: Tab = Tab.OVERVIEW,
    val home: Home? = null,
    val loading: Boolean = false,
    val error: String? = null,
    val brand: String = BRANDS.first(),
    val sections: Map<String, Section> = emptyMap(),
    val filter: NewsFilter = NewsFilter(),
    val correcting: String? = null,
    val admin: AdminState? = null,
    val draft: AccessDraft? = null,
    val newCode: NewCode? = null,
    val saving: Boolean = false,
    val notify: Boolean = true,
    val message: String? = null,
    val update: UpdateUi = UpdateUi(),
)

class AppViewModel(app: Application) : AndroidViewModel(app) {
    private val prefs = Prefs(app)
    private val cache = DiskCache(app)
    private val engine = Engine(prefs)
    private val updater = Updater(app)
    private val _state = MutableStateFlow(UiState(signedIn = prefs.token.isNotBlank(), lang = Lang.of(prefs.lang), engineUrl = prefs.engineUrl, notify = prefs.notify))
    val state: StateFlow<UiState> = _state.asStateFlow()
    private var loadedAt = 0L

    init {
        if (prefs.token.isNotBlank()) {
            // The saved copy first, so the app opens at once and also works without a connection.
            _state.update { s ->
                s.copy(
                    home = cache.read("home", Home.serializer()), admin = cache.read("admin", AdminState.serializer()),
                    sections = BRANDS.mapNotNull { b -> cache.read("section_$b", SectionAnswer.serializer())?.data?.let { b to it } }.toMap(),
                )
            }
            AlertWorker.schedule(app, prefs.notify)
        }
    }

    private fun t(en: String, id: String, zh: String) = _state.value.lang.pick(en, id, zh)
    private fun say(text: String) = _state.update { it.copy(message = text) }
    fun messageShown() = _state.update { it.copy(message = null) }

    private fun errorText(e: Throwable): String = when ((e as? EngineException)?.code) {
        null -> if (e is IOException) t("No connection. The last saved data is shown.", "Tidak ada koneksi. Data terakhir yang tersimpan ditampilkan.", "无网络连接，显示的是上次保存的数据。") else t("Something went wrong. Please try again.", "Terjadi kesalahan. Silakan coba lagi.", "出错了，请重试。")
        "WRONG_CODE" -> t("That passcode was not recognized. Please check it and try again.", "Kode akses tidak dikenali. Periksa lalu coba lagi.", "无法识别该通行码，请检查后重试。")
        "ADMIN_ONLY" -> t("This app is for admins. Please use the website with this passcode.", "Aplikasi ini untuk admin. Gunakan kode ini di website.", "本应用仅供管理员使用，请用此通行码登录网站。")
        "EXPIRED" -> t("This passcode has expired.", "Kode akses ini sudah kedaluwarsa.", "该通行码已过期。")
        "SWITCHED_OFF" -> t("This passcode has been switched off.", "Kode akses ini sudah dinonaktifkan.", "该通行码已停用。")
        "SIGN_IN" -> t("Please sign in again.", "Silakan masuk lagi.", "请重新登录。")
        "BAD_URL", "NOT_JSON" -> t("The engine address does not work. It must start with https://script.google.com and end with /exec.", "Alamat engine tidak berfungsi. Alamat harus diawali https://script.google.com dan diakhiri /exec.", "引擎地址无效。地址须以 https://script.google.com 开头并以 /exec 结尾。")
        "NAME_NEEDED" -> t("Please type a name.", "Isi namanya dulu.", "请填写姓名。")
        "SECTION_NEEDED" -> t("Choose at least one section.", "Pilih minimal satu bagian.", "请至少选择一个栏目。")
        "BAD_DATE" -> t("The date must look like 2027-06-30.", "Tanggal harus seperti 2027-06-30.", "日期格式须为 2027-06-30。")
        "OWN_ACCESS" -> t("You cannot switch off or limit your own access.", "Anda tidak bisa mematikan atau membatasi akses sendiri.", "您不能停用或限制自己的访问权限。")
        "BAD_LINK" -> t("The link must start with https://", "Tautan harus diawali https://", "链接须以 https:// 开头。")
        "TEXT_NEEDED" -> t("Please describe the post.", "Isi ringkasan posnya dulu.", "请填写帖子内容。")
        "NOT_FOUND" -> t("This item is no longer in the Sheet.", "Data ini sudah tidak ada di Sheet.", "表格中已无此条目。")
        else -> t("The engine reported a problem. Check the Log in the Sheet.", "Engine melaporkan masalah. Periksa tab Log di Sheet.", "引擎报告了问题，请查看表格中的日志。")
    }

    /** Runs one request. A passcode that no longer works leads back to the sign-in screen. */
    private fun work(saving: Boolean = true, block: suspend () -> Unit) = viewModelScope.launch {
        if (saving) _state.update { it.copy(saving = true) }
        try {
            block()
        } catch (e: CancellationException) {
            throw e
        } catch (e: Throwable) {
            if ((e as? EngineException)?.code in setOf("SIGN_IN", "EXPIRED", "SWITCHED_OFF", "ADMIN_ONLY")) leave(errorText(e)) else say(errorText(e))
        } finally {
            _state.update { it.copy(saving = false, correcting = null) }
        }
    }

    fun setLang(l: Lang) { prefs.lang = l.name; _state.update { it.copy(lang = l) } }

    fun selectTab(t: Tab) {
        _state.update { it.copy(tab = t, draft = if (t == Tab.ACCESS) it.draft else null) }
        if (t == Tab.NEWS && _state.value.brand !in _state.value.sections) loadSection(_state.value.brand)
    }

    /* ---------------- Sign in ---------------- */

    fun signIn(url: String, code: String) = viewModelScope.launch {
        _state.update { it.copy(signingIn = true, signInError = null) }
        try {
            val a = engine.call(SignInAnswer.serializer(), "signin", url) { put("code", code.trim()) }
            if (a.me.role != "Admin") throw EngineException("ADMIN_ONLY")
            prefs.engineUrl = url
            prefs.token = a.token
            AlertWorker.schedule(getApplication(), prefs.notify)
            _state.update { it.copy(signedIn = true, engineUrl = prefs.engineUrl) }
            refresh()
        } catch (e: CancellationException) {
            throw e
        } catch (e: Throwable) {
            _state.update { it.copy(signInError = if (e is EngineException || e !is IOException) errorText(e) else t("No connection. Please try again.", "Tidak ada koneksi. Coba lagi.", "无网络连接，请重试。")) }
        } finally {
            _state.update { it.copy(signingIn = false) }
        }
    }

    fun signOut() = leave(null)

    private fun leave(why: String?) {
        prefs.token = ""
        prefs.seenAlerts = emptySet()
        cache.clear()
        AlertWorker.schedule(getApplication(), false)
        _state.update { UiState(lang = it.lang, engineUrl = it.engineUrl, notify = it.notify, signInError = why, update = it.update) }
    }

    /* ---------------- Reading ---------------- */

    fun onResume() {
        if (_state.value.signedIn && System.currentTimeMillis() - loadedAt > 10 * 60_000) refresh()
        if (System.currentTimeMillis() - prefs.lastUpdateCheck > 20 * 3600_000L) checkUpdate(manual = false)
    }

    fun refresh() = viewModelScope.launch {
        if (_state.value.loading) return@launch
        _state.update { it.copy(loading = true, error = null) }
        loadedAt = System.currentTimeMillis()
        try {
            val text = engine.raw("home")
            val home = AppJson.decodeFromString(Home.serializer(), text)
            cache.write("home", text)
            prefs.seenAlerts = home.alerts().map { it.id }.toSet() // what is on screen needs no notification
            _state.update { it.copy(home = home) }
            readAdmin()
            readSection(_state.value.brand)
        } catch (e: CancellationException) {
            throw e
        } catch (e: Throwable) {
            loadedAt = 0
            if ((e as? EngineException)?.code in setOf("SIGN_IN", "EXPIRED", "SWITCHED_OFF", "ADMIN_ONLY")) leave(errorText(e)) else _state.update { it.copy(error = errorText(e)) }
        } finally {
            _state.update { it.copy(loading = false) }
        }
    }

    private suspend fun readAdmin() {
        val text = engine.raw("admin_state")
        val a = AppJson.decodeFromString(AdminState.serializer(), text)
        cache.write("admin", text)
        _state.update { it.copy(admin = a) }
    }

    private suspend fun readSection(brand: String) {
        val text = engine.raw("section") { put("name", brand) }
        val s = AppJson.decodeFromString(SectionAnswer.serializer(), text).data ?: return
        cache.write("section_$brand", text)
        _state.update { it.copy(sections = it.sections + (brand to s)) }
    }

    private fun loadSection(brand: String) = work(saving = false) { readSection(brand) }

    fun openBrand(brand: String, place: String? = null) {
        _state.update { it.copy(tab = Tab.NEWS, brand = brand, filter = NewsFilter(region = place ?: it.filter.region)) }
        loadSection(brand)
    }

    fun setFilter(f: NewsFilter) = _state.update { it.copy(filter = f) }

    /* ---------------- Admin actions ---------------- */

    /** Your reading of a headline always wins over the rules and the AI. The totals follow with the next crawl. */
    fun correct(story: Story, value: Int) {
        val brand = _state.value.brand
        _state.update { it.copy(correcting = story.id) }
        work(saving = false) {
            engine.raw("correct") { put("article", story.id); put("brand", brand); put("value", value) }
            _state.update { s ->
                val sec = s.sections[brand] ?: return@update s
                val fix = { a: Story -> if (a.id == story.id) a.copy(sn = value, by = "admin") else a }
                s.copy(sections = s.sections + (brand to sec.copy(news = sec.news.map(fix), asia = sec.asia?.let { a -> a.copy(news = a.news.map(fix)) })))
            }
            say(t("Saved. The totals follow with the next crawl.", "Tersimpan. Totalnya ikut berubah pada crawl berikutnya.", "已保存，下次抓取时更新总数。"))
        }
    }

    fun setCrawler(on: Boolean) = work {
        engine.raw("crawler") { put("on", on) }
        _state.update { it.copy(admin = it.admin?.copy(crawler = on)) }
        say(if (on) t("The crawler is on again.", "Crawler aktif lagi.", "爬虫已重新开启。") else t("The crawler is stopped. The site keeps the last data.", "Crawler dihentikan. Website tetap menampilkan data terakhir.", "爬虫已停止，网站保留最后的数据。"))
        readAdmin()
    }

    fun edit(d: AccessDraft) = _state.update { it.copy(draft = d) }
    fun closeDraft() = _state.update { it.copy(draft = null) }
    fun edit(a: Access) = edit(AccessDraft(a.id, a.name, a.company, a.role, a.sections.toSet(), a.expires))
    fun codeSeen() = _state.update { it.copy(newCode = null) }

    private fun JsonObjectBuilder.fields(d: AccessDraft, own: Boolean) {
        put("name", d.name); put("company", d.company)
        if (own) return
        put("role", d.role); put("expires", d.expires.trim())
        putJsonArray("sections") { d.sections.forEach { add(it) } }
    }

    fun saveAccess(d: AccessDraft) = work {
        if (d.id.isEmpty()) {
            val a = engine.call(CodeAnswer.serializer(), "access_create") { fields(d, false) }
            _state.update { it.copy(draft = null, newCode = NewCode(d.name, a.code)) }
        } else {
            engine.raw("access_update") { put("id", d.id); fields(d, own = d.id == _state.value.home?.me?.id) }
            _state.update { it.copy(draft = null) }
            say(t("Saved.", "Tersimpan.", "已保存。"))
        }
        readAdmin()
    }

    fun setActive(a: Access, on: Boolean) = work {
        engine.raw("access_update") { put("id", a.id); put("active", on) }
        readAdmin()
        say(if (on) t("${a.name} can sign in again.", "${a.name} bisa masuk lagi.", "${a.name} 可再次登录。") else t("${a.name} is signed out within a minute.", "Akses ${a.name} berhenti dalam satu menit.", "${a.name} 将在一分钟内被登出。"))
    }

    fun renewCode(a: Access) = work {
        val c = engine.call(CodeAnswer.serializer(), "access_update") { put("id", a.id); put("newCode", true) }
        _state.update { it.copy(newCode = NewCode(a.name, c.code)) }
        readAdmin()
    }

    fun addPost(brand: String, channel: String, account: String, text: String, link: String, done: () -> Unit) = work {
        engine.raw("social_add") { put("brand", brand); put("channel", channel); put("account", account); put("text", text); put("link", link.trim()); put("date", "") }
        say(t("Added to the Social Log.", "Ditambahkan ke Social Log.", "已添加到社媒日志。"))
        done()
    }

    fun setNotify(on: Boolean) {
        prefs.notify = on
        AlertWorker.schedule(getApplication(), on)
        _state.update { it.copy(notify = on) }
    }

    /** True once, so the phone asks for the notification permission a single time. */
    fun askNotifyOnce(): Boolean = (!prefs.askedNotify).also { prefs.askedNotify = true }

    /* ---------------- App self-update ---------------- */

    fun checkUpdate(manual: Boolean) = viewModelScope.launch {
        _state.update { it.copy(update = it.update.copy(checking = true, error = null)) }
        try {
            val info = updater.latest()
            prefs.lastUpdateCheck = System.currentTimeMillis()
            _state.update { it.copy(update = it.update.copy(checking = false, info = info?.takeIf { i -> i.isNewer })) }
            if (manual && info?.isNewer != true) say(t("The app is up to date.", "Aplikasi sudah versi terbaru.", "应用已是最新版本。"))
        } catch (e: CancellationException) {
            throw e
        } catch (e: Throwable) {
            _state.update { it.copy(update = it.update.copy(checking = false, error = if (manual) t("Could not check for updates.", "Gagal memeriksa pembaruan.", "无法检查更新。") else null)) }
        }
    }

    fun downloadUpdate() {
        val info = _state.value.update.info ?: return
        viewModelScope.launch {
            _state.update { it.copy(update = it.update.copy(progress = 0f, error = null)) }
            try {
                val file = updater.download(info) { p -> _state.update { s -> s.copy(update = s.update.copy(progress = p)) } }
                _state.update { it.copy(update = it.update.copy(progress = null, file = file)) }
                installUpdate()
            } catch (e: CancellationException) {
                throw e
            } catch (e: Throwable) {
                _state.update { it.copy(update = it.update.copy(progress = null, error = t("The download failed. Please try again.", "Unduhan gagal. Coba lagi.", "下载失败，请重试。"))) }
            }
        }
    }

    fun installUpdate() {
        val file = _state.value.update.file ?: return
        if (updater.canInstall()) return updater.install(file)
        say(t("Allow \"Install unknown apps\" for QSD Radar, then tap Install again.", "Izinkan \"Instal aplikasi tidak dikenal\" untuk QSD Radar, lalu ketuk Instal lagi.", "请允许 QSD Radar“安装未知应用”，然后再次点击安装。"))
        updater.openInstallPermissionSettings()
    }
}
