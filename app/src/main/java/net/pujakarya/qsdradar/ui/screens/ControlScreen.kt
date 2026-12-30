@file:OptIn(ExperimentalLayoutApi::class)

package net.pujakarya.qsdradar.ui.screens

import android.Manifest
import android.content.pm.PackageManager
import android.os.Build
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.core.content.ContextCompat
import net.pujakarya.qsdradar.AppViewModel
import net.pujakarya.qsdradar.BuildConfig
import net.pujakarya.qsdradar.UiState
import net.pujakarya.qsdradar.data.BRANDS
import net.pujakarya.qsdradar.ui.Links
import net.pujakarya.qsdradar.ui.LocalLang
import net.pujakarya.qsdradar.ui.Words
import net.pujakarya.qsdradar.ui.components.Choice
import net.pujakarya.qsdradar.ui.components.FoldCard
import net.pujakarya.qsdradar.ui.components.Note
import net.pujakarya.qsdradar.ui.components.ScreenHeader
import net.pujakarya.qsdradar.ui.components.SectionCard
import net.pujakarya.qsdradar.ui.components.SectionTitle
import net.pujakarya.qsdradar.ui.components.TwoPane
import net.pujakarya.qsdradar.ui.theme.Ink
import net.pujakarya.qsdradar.ui.tr

@Composable
fun ControlScreen(state: UiState, vm: AppViewModel, expanded: Boolean) {
    Column(Modifier.fillMaxSize().imePadding()) {
        ScreenHeader(tr("Control", "Kendali", "控制"), null, vm::setLang, onRefresh = { vm.refresh() }, busy = state.loading)
        Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(horizontal = 16.dp).padding(bottom = 20.dp)) {
            val left: @Composable () -> Unit = { CrawlerCard(state, vm); AlertsCard(state, vm); PostCard(state, vm) }
            val right: @Composable () -> Unit = { SourcesCard(state); LogCard(state); UpdateCard(state, vm); AccountCard(state, vm) }
            if (expanded) TwoPane(left = { Stack(left) }, right = { Stack(right) }) else Stack { left(); right() }
        }
    }
}

@Composable
private fun CrawlerCard(state: UiState, vm: AppViewModel) {
    val on = state.admin?.crawler
    var ask by rememberSaveable { mutableStateOf(false) }
    SectionCard {
        SectionTitle(
            tr("Crawler", "Crawler", "爬虫"),
            when (on) {
                null -> tr("Loading…", "Memuat…", "加载中…")
                true -> tr("On. It collects news about every three hours.", "Aktif. Mengumpulkan berita sekitar tiap tiga jam.", "已开启，约每三小时收集一次新闻。")
                false -> tr("Stopped. The site keeps the last data.", "Berhenti. Website tetap menampilkan data terakhir.", "已停止，网站保留最后的数据。")
            },
        ) { Switch(on == true, { if (it) vm.setCrawler(true) else ask = true }, enabled = on != null && !state.saving) }
        Text(tr("To also stop the schedule itself, open the repository on GitHub: Actions, Crawl, the three dots, Disable Workflow.", "Untuk mematikan jadwalnya juga, buka repositori di GitHub: Actions, Crawl, titik tiga, Disable Workflow.", "如需同时停用定时任务，请在 GitHub 仓库中打开 Actions、Crawl、三点菜单、Disable Workflow。"), style = MaterialTheme.typography.bodySmall, color = Ink.Soft)
    }
    if (ask) AlertDialog(
        { ask = false }, containerColor = Ink.Surface,
        title = { Text(tr("Stop The Crawler?", "Hentikan Crawler?", "停止爬虫？")) },
        text = { Text(tr("No news, alerts or weekly reports are made until you switch it on again. Nothing is deleted.", "Tidak ada berita, peringatan, atau laporan pekanan sampai diaktifkan lagi. Tidak ada yang dihapus.", "重新开启前不会生成新闻、提醒或每周报告。不会删除任何数据。")) },
        confirmButton = { Button({ ask = false; vm.setCrawler(false) }) { Text(tr("Stop Crawler", "Hentikan Crawler", "停止爬虫")) } },
        dismissButton = { TextButton({ ask = false }) { Text(tr("Cancel", "Batal", "取消")) } },
    )
}

@Composable
private fun AlertsCard(state: UiState, vm: AppViewModel) {
    val ctx = LocalContext.current
    val ask = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { vm.setNotify(it) }
    SectionCard {
        SectionTitle(tr("Alerts On This Phone", "Peringatan Di Ponsel Ini", "本机提醒"), tr("A notification when bad news rises fast, a large story breaks or a new certificate appears.", "Notifikasi saat berita negatif naik cepat, ada berita besar, atau sertifikat baru muncul.", "负面新闻激增、重大新闻或出现新认证时发送通知。")) {
            Switch(state.notify, { on ->
                if (on && Build.VERSION.SDK_INT >= 33 && ContextCompat.checkSelfPermission(ctx, Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) ask.launch(Manifest.permission.POST_NOTIFICATIONS) else vm.setNotify(on)
            })
        }
        state.admin?.let { a ->
            Text(
                if (a.alertEmail) tr("Important alerts are also mailed to the owner of the Sheet. Change ALERT_EMAIL in the Control tab to stop that.", "Peringatan penting juga dikirim ke email pemilik Sheet. Ubah ALERT_EMAIL di tab Control untuk menghentikannya.", "重要提醒也会发送至表格所有者的邮箱。可在 Control 页修改 ALERT_EMAIL 以停止。")
                else tr("Alert e-mails are off. Change ALERT_EMAIL in the Control tab to get them.", "Email peringatan nonaktif. Ubah ALERT_EMAIL di tab Control untuk mengaktifkannya.", "提醒邮件已关闭。可在 Control 页修改 ALERT_EMAIL 以开启。"),
                style = MaterialTheme.typography.bodySmall, color = Ink.Soft,
            )
        }
    }
}

@Composable
private fun PostCard(state: UiState, vm: AppViewModel) {
    val lang = LocalLang.current
    var brand by rememberSaveable { mutableStateOf("snapdragon") }
    var channel by rememberSaveable { mutableStateOf("Instagram") }
    var account by rememberSaveable { mutableStateOf("snapdragon_id") }
    var text by rememberSaveable { mutableStateOf("") }
    var link by rememberSaveable { mutableStateOf("") }
    FoldCard(tr("Log A Social Post", "Catat Pos Media Sosial", "记录社媒帖子"), tr("Instagram, TikTok and X cannot be read for free, so add important posts here.", "Instagram, TikTok, dan X tidak bisa dibaca gratis, jadi catat pos penting di sini.", "Instagram、TikTok 与 X 无法免费读取，请在此添加重要帖子。")) {
        Choice(BRANDS.map { it to Words.of(it, lang) }, brand) { brand = it }
        Choice(listOf("Instagram", "TikTok", "X", "Facebook", "Threads").map { it to it }, channel) { channel = it }
        OutlinedTextField(account, { account = it }, Modifier.fillMaxWidth(), label = { Text(tr("Official Account", "Akun Resmi", "官方账号")) }, singleLine = true)
        OutlinedTextField(text, { text = it }, Modifier.fillMaxWidth(), label = { Text(tr("What The Post Says", "Isi Pos", "帖子内容")) }, minLines = 2)
        OutlinedTextField(link, { link = it }, Modifier.fillMaxWidth(), label = { Text(tr("Link", "Tautan", "链接")) }, singleLine = true)
        Button({ vm.addPost(brand, channel, account.trim().removePrefix("@"), text.trim(), link) { text = ""; link = "" } }, enabled = !state.saving && text.isNotBlank(), shape = RoundedCornerShape(10.dp)) { Text(tr("Add Post", "Tambah Pos", "添加帖子")) }
    }
}

@Composable
private fun SourcesCard(state: UiState) {
    val list = state.admin?.sources.orEmpty()
    val bad = list.count { it.active && it.result.isNotBlank() && !it.result.startsWith("OK") }
    FoldCard(tr("Sources", "Sumber", "来源"), if (list.isEmpty()) tr("Shown after the first crawl.", "Muncul setelah crawl pertama.", "首次抓取后显示。") else tr("${list.size} sources, $bad with a problem in the last run", "${list.size} sumber, $bad bermasalah pada crawl terakhir", "共 ${list.size} 个来源，上次有 $bad 个异常")) {
        list.sortedBy { it.result.startsWith("OK") }.forEachIndexed { i, s ->
            if (i > 0) HorizontalDivider(color = Ink.Border)
            Column {
                Text(s.name, style = MaterialTheme.typography.titleSmall, color = Ink.Text)
                Text(if (!s.active) tr("Switched off in the Sheet", "Dinonaktifkan di Sheet", "已在表格中停用") else listOfNotNull(s.result.ifBlank { "–" }, s.items?.content?.takeIf { it.isNotBlank() }?.let { tr("$it items", "$it item", "$it 条") }, s.checked.ifBlank { null }).joinToString(" · "), style = MaterialTheme.typography.bodySmall, color = if (s.active && s.result.isNotBlank() && !s.result.startsWith("OK")) Ink.BadText else Ink.Soft)
            }
        }
        Text(tr("Switch a source off with No in the Active column of the Sources tab.", "Matikan sumber dengan mengisi No di kolom Active pada tab Sources.", "在 Sources 页的 Active 列填写 No 即可停用来源。"), style = MaterialTheme.typography.bodySmall, color = Ink.Soft)
    }
}

@Composable
private fun LogCard(state: UiState) {
    val list = state.admin?.log.orEmpty()
    FoldCard(tr("Log", "Log", "日志"), list.firstOrNull()?.let { "${it.at} · ${it.what}" } ?: tr("Nothing yet.", "Belum ada.", "暂无。")) {
        list.forEachIndexed { i, l ->
            if (i > 0) HorizontalDivider(color = Ink.Border)
            Column {
                Text("${l.what}: ${l.result}", style = MaterialTheme.typography.titleSmall, color = Ink.Text)
                Text(listOf(l.at, l.details).filter { it.isNotBlank() }.joinToString(" · "), style = MaterialTheme.typography.bodySmall, color = Ink.Soft)
            }
        }
    }
}

@Composable
private fun UpdateCard(state: UiState, vm: AppViewModel) {
    val u = state.update
    SectionCard {
        SectionTitle(tr("App Update", "Pembaruan Aplikasi", "应用更新"), tr("Installed: ", "Terpasang: ", "当前版本：") + BuildConfig.VERSION_NAME)
        when {
            u.progress != null -> LinearProgressIndicator({ u.progress }, Modifier.fillMaxWidth())
            u.info != null -> {
                Text(tr("Version ${u.info.version} is ready.", "Versi ${u.info.version} tersedia.", "版本 ${u.info.version} 可用。"), style = MaterialTheme.typography.titleSmall, color = Ink.Text)
                if (u.info.notes.isNotBlank()) Text(u.info.notes.take(800), style = MaterialTheme.typography.bodySmall, color = Ink.Second)
                Button({ if (u.file != null) vm.installUpdate() else vm.downloadUpdate() }, shape = RoundedCornerShape(10.dp)) { Text(if (u.file != null) tr("Install", "Instal", "安装") else tr("Download And Install", "Unduh Dan Instal", "下载并安装")) }
            }
            else -> OutlinedButton({ vm.checkUpdate(manual = true) }, enabled = !u.checking, shape = RoundedCornerShape(10.dp)) { Text(if (u.checking) tr("Checking…", "Memeriksa…", "检查中…") else tr("Check For Updates", "Cek Pembaruan", "检查更新")) }
        }
        u.error?.let { Note(it, warn = true) }
    }
}

@Composable
private fun AccountCard(state: UiState, vm: AppViewModel) {
    val ctx = LocalContext.current
    val a = state.admin
    SectionCard {
        SectionTitle(state.home?.me?.name ?: "Admin", a?.let { tr("Connected to engine ", "Terhubung ke engine ", "已连接引擎 ") + it.engine })
        FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            if (!a?.sheet.isNullOrBlank()) OutlinedButton({ Links.open(ctx, a!!.sheet) }, shape = RoundedCornerShape(10.dp)) { Text(tr("Open Sheet", "Buka Sheet", "打开表格")) }
            if (!a?.portal.isNullOrBlank()) OutlinedButton({ Links.open(ctx, a!!.portal) }, shape = RoundedCornerShape(10.dp)) { Text(tr("Open Website", "Buka Website", "打开网站")) }
            TextButton(vm::signOut) { Text(tr("Sign Out", "Keluar", "退出登录")) }
        }
        Text("QSD Radar ${BuildConfig.VERSION_NAME} · PUJAKARYA", style = MaterialTheme.typography.bodySmall, color = Ink.Soft)
    }
}
