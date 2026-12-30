@file:OptIn(ExperimentalLayoutApi::class)

package net.pujakarya.qsdradar.ui.screens

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.unit.dp
import net.pujakarya.qsdradar.AppViewModel
import net.pujakarya.qsdradar.UiState
import net.pujakarya.qsdradar.alerts
import net.pujakarya.qsdradar.data.BRANDS
import net.pujakarya.qsdradar.data.BrandHome
import net.pujakarya.qsdradar.ui.Fmt
import net.pujakarya.qsdradar.ui.Links
import net.pujakarya.qsdradar.ui.LocalLang
import net.pujakarya.qsdradar.ui.Words
import net.pujakarya.qsdradar.ui.components.Dot
import net.pujakarya.qsdradar.ui.components.FitText
import net.pujakarya.qsdradar.ui.components.MoodBar
import net.pujakarya.qsdradar.ui.components.Note
import net.pujakarya.qsdradar.ui.components.ScreenHeader
import net.pujakarya.qsdradar.ui.components.SectionCard
import net.pujakarya.qsdradar.ui.components.SectionTitle
import net.pujakarya.qsdradar.ui.components.TwoPane
import net.pujakarya.qsdradar.ui.exact
import net.pujakarya.qsdradar.ui.text
import net.pujakarya.qsdradar.ui.theme.Ink
import net.pujakarya.qsdradar.ui.theme.hue
import net.pujakarya.qsdradar.ui.theme.logo
import net.pujakarya.qsdradar.ui.tr

@Composable
fun OverviewScreen(state: UiState, vm: AppViewModel, expanded: Boolean) {
    val lang = LocalLang.current
    val home = state.home
    Column(Modifier.fillMaxSize()) {
        ScreenHeader("QSD Radar", home?.meta?.at?.takeIf { it.isNotBlank() }?.let { tr("Updated ", "Diperbarui ", "更新于 ") + Fmt.stamp(it, lang) }, vm::setLang, onRefresh = { vm.refresh() }, busy = state.loading)
        Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(horizontal = 16.dp).padding(bottom = 20.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
            state.error?.let { Note(it, warn = true) }
            if (state.admin?.crawler == false) Note(tr("The crawler is stopped. Nothing new is collected until you switch it on in Control.", "Crawler berhenti. Tidak ada berita baru sampai diaktifkan lagi di Kendali.", "爬虫已停止。在“控制”中重新开启前不会收集新内容。"), warn = true)
            if (home == null) {
                if (state.error == null) Note(tr("Loading the radar…", "Memuat radar…", "正在加载雷达…"))
                return@Column
            }
            if (home.brands.isEmpty() || home.meta == null) Note(tr("No data yet. The first crawl fills this page.", "Belum ada data. Crawl pertama akan mengisi halaman ini.", "暂无数据，首次抓取后显示。"))
            val cards = BRANDS.mapNotNull { b -> home.brands[b]?.let { b to it } }
            if (expanded) TwoPane(
                left = { Stack { cards.take(2).forEach { (b, x) -> BrandCard(b, x) { vm.openBrand(b) } } } },
                right = { Stack { cards.drop(2).forEach { (b, x) -> BrandCard(b, x) { vm.openBrand(b) } }; AlertsCard(state); DatesCard(state); SiteCard(state) } },
            ) else Stack { AlertsCard(state); cards.forEach { (b, x) -> BrandCard(b, x) { vm.openBrand(b) } }; DatesCard(state); SiteCard(state) }
        }
    }
}

@Composable
fun Stack(content: @Composable () -> Unit) = Column(verticalArrangement = Arrangement.spacedBy(14.dp)) { content() }

@Composable
private fun BrandCard(brand: String, x: BrandHome, onOpen: () -> Unit) {
    val lang = LocalLang.current
    Card(Modifier.fillMaxWidth(), shape = RoundedCornerShape(16.dp), colors = CardDefaults.cardColors(containerColor = Ink.Surface), border = BorderStroke(1.dp, Ink.Border)) {
        Column(Modifier.fillMaxWidth().background(hue(brand)).padding(18.dp), verticalArrangement = Arrangement.spacedBy(16.dp)) {
            Image(painterResource(logo(brand)), Words.of(brand, lang), Modifier.height(if (brand == "dragonwing") 32.dp else 28.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                listOf(
                    Fmt.pct(x.sov["id"]?.of(brand), lang) to tr("Share Of Voice, Indonesia", "Share Of Voice, Indonesia", "印尼声量份额"),
                    Fmt.num(x.kpi.regions["id"]?.mentions, lang) to tr("Mentions, Indonesia", "Penyebutan, Indonesia", "印尼提及"),
                    Fmt.num(x.kpi.regions["global"]?.mentions, lang) to tr("Mentions, Global", "Penyebutan, Global", "全球提及"),
                ).forEach { (v, name) ->
                    Column(Modifier.weight(1f)) {
                        FitText(v, style = MaterialTheme.typography.titleLarge, color = Color.White)
                        FitText(name, style = MaterialTheme.typography.labelSmall, color = Color.White)
                    }
                }
            }
        }
        Column(Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            val b = x.bulletin?.text?.get(lang.key)
            Text(tr("Weekly Bulletin", "Buletin Pekanan", "每周简报"), style = MaterialTheme.typography.labelMedium, color = Ink.Soft)
            if (b != null) {
                Text(b.headline, style = MaterialTheme.typography.titleMedium, color = Ink.Text)
                b.points.forEach { p ->
                    Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                        Column(Modifier.padding(top = 7.dp)) { Dot(hue(brand), 6) }
                        Text(p, style = MaterialTheme.typography.bodyMedium, color = Ink.Second)
                    }
                }
                if (b.watch.isNotBlank()) Text(b.watch, style = MaterialTheme.typography.bodyMedium, color = Ink.Text)
            }
            MoodBar(x.kpi.all)
            x.top.firstOrNull()?.why?.let { w ->
                Column(Modifier.fillMaxWidth().clip(RoundedCornerShape(10.dp)).background(Ink.Quiet).padding(12.dp)) {
                    Text(tr("Why It Matters", "Mengapa Ini Penting", "为何重要"), style = MaterialTheme.typography.labelMedium, color = Ink.Text)
                    Text(w.text(lang), style = MaterialTheme.typography.bodyMedium, color = Ink.Second)
                }
            }
            Button(onOpen, Modifier.fillMaxWidth(), shape = RoundedCornerShape(10.dp), colors = ButtonDefaults.buttonColors(containerColor = hue(brand), contentColor = Color.White)) { Text(tr("Open ", "Buka ", "打开 ") + Words.of(brand, lang)) }
        }
    }
}

@Composable
private fun AlertsCard(state: UiState) {
    val lang = LocalLang.current
    val ctx = LocalContext.current
    val list = state.home?.alerts().orEmpty().take(6)
    SectionCard {
        SectionTitle(tr("Alerts", "Peringatan", "提醒"))
        if (list.isEmpty()) Text(tr("Nothing unusual right now.", "Tidak ada yang tidak biasa saat ini.", "目前没有异常情况。"), style = MaterialTheme.typography.bodyMedium, color = Ink.Soft)
        list.forEachIndexed { i, a ->
            if (i > 0) HorizontalDivider(color = Ink.Border)
            Row(Modifier.fillMaxWidth().clickable(enabled = a.url.isNotBlank()) { Links.open(ctx, a.url) }, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                Column(Modifier.padding(top = 6.dp)) { Dot(hue(a.b)) }
                Column {
                    Text(a.title.text(lang), style = MaterialTheme.typography.titleSmall, color = Ink.Text)
                    if (a.text.isNotBlank()) Text(a.tt.exact(lang) ?: a.text, style = MaterialTheme.typography.bodyMedium, color = Ink.Second)
                    Text(Fmt.ago(a.at, lang), style = MaterialTheme.typography.bodySmall, color = Ink.Soft)
                }
            }
        }
    }
}

@Composable
private fun DatesCard(state: UiState) {
    val lang = LocalLang.current
    val ctx = LocalContext.current
    val today = Fmt.today().toString()
    val list = state.home?.events.orEmpty().filter { it.ends.ifBlank { it.starts } >= today.take(it.ends.ifBlank { it.starts }.length) }.sortedBy { it.starts }.take(5)
    if (list.isEmpty()) return
    SectionCard {
        SectionTitle(tr("Next Dates", "Agenda Berikutnya", "近期日程"))
        list.forEachIndexed { i, e ->
            if (i > 0) HorizontalDivider(color = Ink.Border)
            Row(Modifier.fillMaxWidth().clickable(enabled = e.link.isNotBlank()) { Links.open(ctx, e.link) }) {
                Text(Fmt.date(e.starts, lang), Modifier.width(106.dp), style = MaterialTheme.typography.labelMedium, color = Ink.Text)
                Column(Modifier.weight(1f)) {
                    Text(e.name, style = MaterialTheme.typography.titleSmall, color = Ink.Text)
                    if (e.place.isNotBlank()) Text(e.place, style = MaterialTheme.typography.bodySmall, color = Ink.Soft)
                }
            }
        }
    }
}

@Composable
private fun SiteCard(state: UiState) {
    val ctx = LocalContext.current
    val url = state.admin?.portal.orEmpty()
    SectionCard {
        SectionTitle(tr("Full Website", "Website Lengkap", "完整网站"), tr("Competitors, partners, Indonesia market, calendar, videos and the weekly PDF.", "Pesaing, mitra, pasar Indonesia, agenda, video, dan PDF pekanan.", "竞品、合作伙伴、印尼市场、日程、视频和每周 PDF。"))
        if (url.isBlank()) Text(tr("Add PORTAL_URL in the Control tab of the Sheet to see the button here.", "Isi PORTAL_URL di tab Control pada Sheet agar tombolnya muncul di sini.", "在表格的 Control 页填写 PORTAL_URL 后，此处会显示按钮。"), style = MaterialTheme.typography.bodySmall, color = Ink.Soft)
        else OutlinedButton({ Links.open(ctx, url) }, shape = RoundedCornerShape(10.dp)) { Text(tr("Open Website", "Buka Website", "打开网站")) }
    }
}
