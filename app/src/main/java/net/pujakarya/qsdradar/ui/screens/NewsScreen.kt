@file:OptIn(ExperimentalLayoutApi::class)

package net.pujakarya.qsdradar.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import net.pujakarya.qsdradar.AppViewModel
import net.pujakarya.qsdradar.NewsFilter
import net.pujakarya.qsdradar.UiState
import net.pujakarya.qsdradar.data.BRANDS
import net.pujakarya.qsdradar.data.Section
import net.pujakarya.qsdradar.data.Share
import net.pujakarya.qsdradar.data.Story
import net.pujakarya.qsdradar.ui.Fmt
import net.pujakarya.qsdradar.ui.Links
import net.pujakarya.qsdradar.ui.LocalLang
import net.pujakarya.qsdradar.ui.Words
import net.pujakarya.qsdradar.ui.components.Choice
import net.pujakarya.qsdradar.ui.components.Dot
import net.pujakarya.qsdradar.ui.components.Dropdown
import net.pujakarya.qsdradar.ui.components.FitText
import net.pujakarya.qsdradar.ui.components.MoodBar
import net.pujakarya.qsdradar.ui.components.Note
import net.pujakarya.qsdradar.ui.components.Pill
import net.pujakarya.qsdradar.ui.components.ScreenHeader
import net.pujakarya.qsdradar.ui.components.SectionCard
import net.pujakarya.qsdradar.ui.components.SectionTitle
import net.pujakarya.qsdradar.ui.components.TwoPane
import net.pujakarya.qsdradar.ui.exact
import net.pujakarya.qsdradar.ui.languageName
import net.pujakarya.qsdradar.ui.text
import net.pujakarya.qsdradar.ui.theme.Ink
import net.pujakarya.qsdradar.ui.theme.hue
import net.pujakarya.qsdradar.ui.tr

@Composable
private fun moodName(v: Int?) = when (v) {
    1 -> tr("Good", "Positif", "正面")
    0 -> tr("Neutral", "Netral", "中性")
    -1 -> tr("Bad", "Negatif", "负面")
    else -> tr("All Sentiment", "Semua Sentimen", "全部情绪")
}

@Composable
fun NewsScreen(state: UiState, vm: AppViewModel, expanded: Boolean) {
    val lang = LocalLang.current
    val sec = state.sections[state.brand]
    val f = state.filter
    val hits = remember(sec, f) {
        (if (f.region == "asia") sec?.asia?.news else sec?.news).orEmpty().filter { a ->
            (f.region.isEmpty() || a.r == f.region) && (f.mood == null || a.sn == f.mood) && (f.status.isEmpty() || a.st == f.status) &&
                (f.query.isBlank() || (a.t + " " + a.s + " " + (a.tt?.en ?: "") + (a.tt?.id ?: "") + (a.tt?.zh ?: "")).contains(f.query.trim(), ignoreCase = true))
        }
    }
    Column(Modifier.fillMaxSize()) {
        ScreenHeader(tr("News And Sentiment", "Berita Dan Sentimen", "新闻与情绪"), tr("Tap a headline to read it. Correct the sentiment when it is wrong.", "Ketuk judul untuk membaca. Koreksi sentimennya bila keliru.", "点击标题阅读原文，情绪有误时可更正。"), vm::setLang)
        BrandTabs(state.brand, Modifier.padding(horizontal = 16.dp).padding(bottom = 12.dp), vm::openBrand)
        if (expanded) TwoPane(
            Modifier.fillMaxSize().padding(horizontal = 16.dp),
            left = { Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(bottom = 20.dp)) { Stack { if (sec == null) Note(tr("Loading…", "Memuat…", "加载中…")) else Summary(state.brand, sec) } } },
            right = { StoryList(state, vm, hits, null) },
        ) else StoryList(state, vm, hits, sec, Modifier.padding(horizontal = 16.dp))
    }
}

@Composable
private fun BrandTabs(brand: String, modifier: Modifier, onPick: (String) -> Unit) {
    val lang = LocalLang.current
    Row(modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        BRANDS.forEach { b ->
            val on = b == brand
            Box(Modifier.weight(1f).clip(RoundedCornerShape(10.dp)).background(if (on) hue(b) else Ink.Surface).clickable { onPick(b) }.padding(horizontal = 6.dp, vertical = 12.dp), contentAlignment = Alignment.Center) {
                FitText(Words.of(b, lang), style = MaterialTheme.typography.labelLarge, color = if (on) Color.White else hue(b))
            }
        }
    }
}

@Composable
private fun StoryList(state: UiState, vm: AppViewModel, hits: List<Story>, summary: Section?, modifier: Modifier = Modifier) {
    val lang = LocalLang.current
    val f = state.filter
    LazyColumn(modifier.fillMaxSize(), contentPadding = PaddingValues(bottom = 20.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        if (summary != null) item("summary") { Stack { Summary(state.brand, summary) } }
        item("filters") {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedTextField(f.query, { vm.setFilter(f.copy(query = it)) }, Modifier.fillMaxWidth(), placeholder = { Text(tr("Search Headlines", "Cari Judul Berita", "搜索标题")) }, singleLine = true, shape = RoundedCornerShape(10.dp))
                FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    val any = tr("All Regions", "Semua Wilayah", "全部地区")
                    Dropdown(if (f.region.isEmpty()) any else Words.of(f.region, lang), listOf("" to any, "id" to Words.of("id", lang), "global" to Words.of("global", lang), "asia" to Words.of("asia", lang)), { vm.setFilter(f.copy(region = it)) })
                    Dropdown(moodName(f.mood), listOf(null, 1, 0, -1).map { it to moodName(it) }, { vm.setFilter(f.copy(mood = it)) })
                    val all = tr("All Status", "Semua Status", "全部状态")
                    Dropdown(if (f.status.isEmpty()) all else Words.of(f.status, lang), listOf("" to all) + listOf("confirmed", "reported", "rumour", "official").map { it to Words.of(it, lang) }, { vm.setFilter(f.copy(status = it)) })
                }
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text(tr("${Fmt.num(hits.size, lang)} stories, newest first", "${Fmt.num(hits.size, lang)} berita, terbaru lebih dulu", "共 ${hits.size} 条，按时间倒序"), style = MaterialTheme.typography.bodySmall, color = Ink.Soft)
                    if (f != NewsFilter()) TextButton({ vm.setFilter(NewsFilter()) }) { Text(tr("Clear", "Reset", "清除")) }
                }
            }
        }
        items(hits, key = { it.id }) { StoryCard(it, state.correcting, vm) }
    }
}

@Composable
private fun StoryCard(a: Story, busy: String?, vm: AppViewModel) {
    val lang = LocalLang.current
    val ctx = LocalContext.current
    var open by rememberSaveable(a.id) { mutableStateOf(false) }
    val own = a.tt.exact(lang)
    val foreign = a.l.isNotBlank() && a.l != lang.key
    SectionCard {
        FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            Pill(moodName(a.sn), if (a.sn > 0) Color(0xFFDDF3EF) else if (a.sn < 0) Ink.WarnBack else Ink.Quiet, if (a.sn > 0) Ink.GoodText else if (a.sn < 0) Ink.BadText else Ink.Second)
            Text(listOf(a.st, a.tp, if (a.r == "asia") a.mk else a.r).filter { it.isNotBlank() }.joinToString(" · ") { Words.of(it, lang) }, Modifier.padding(top = 2.dp), style = MaterialTheme.typography.bodySmall, color = Ink.Soft)
        }
        Column(Modifier.fillMaxWidth().clip(RoundedCornerShape(6.dp)).clickable { Links.open(ctx, a.u) }, verticalArrangement = Arrangement.spacedBy(4.dp)) {
            Text(own ?: a.t, style = MaterialTheme.typography.titleSmall, color = Ink.Text)
            if (own != null && foreign) Text(tr("Original", "Asli", "原文") + " (${languageName(a.l, lang)}): ${a.t}", style = MaterialTheme.typography.bodySmall, color = Ink.Soft)
        }
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
            Text(
                listOfNotNull(a.s, Fmt.ago(a.d, lang), if (a.n > 1) tr("In ${a.n} Media", "Di ${a.n} Media", "${a.n} 家媒体") else null, if (a.by == "admin") tr("Checked By Admin", "Dicek Admin", "管理员已核对") else null).joinToString(" · "),
                Modifier.weight(1f), style = MaterialTheme.typography.bodySmall, color = Ink.Soft,
            )
            if (own == null && foreign) TextButton({ Links.translate(ctx, a.t, lang) }) { Text(tr("Translate", "Terjemahkan", "翻译")) }
            TextButton({ open = !open }) { Text(if (open) tr("Close", "Tutup", "关闭") else tr("Correct", "Koreksi", "更正")) }
        }
        if (open) Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            Choice(listOf(1, 0, -1).map { it to moodName(it) }, a.sn, enabled = busy == null) { vm.correct(a, it) }
            if (busy == a.id) CircularProgressIndicator(Modifier.size(18.dp), strokeWidth = 2.dp)
        }
    }
}

@Composable
private fun Summary(brand: String, s: Section) {
    val lang = LocalLang.current
    SectionCard {
        SectionTitle(tr("Last 7 Days", "7 Hari Terakhir", "过去 7 天"))
        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            listOf(
                tr("Mentions, Indonesia", "Penyebutan, Indonesia", "印尼提及") to Fmt.num(s.kpi.regions["id"]?.mentions, lang), tr("Mentions, Global", "Penyebutan, Global", "全球提及") to Fmt.num(s.kpi.regions["global"]?.mentions, lang),
                tr("Net Sentiment", "Sentimen Bersih", "净情绪值") to Fmt.signed(s.kpi.all.net, lang), tr("Rumors", "Rumor", "传闻") to Fmt.num(s.kpi.rumours, lang),
            ).forEach { (name, v) ->
                Column(Modifier.weight(1f)) {
                    FitText(v, style = MaterialTheme.typography.titleLarge, color = Ink.Text)
                    FitText(name, style = MaterialTheme.typography.labelSmall, color = Ink.Soft)
                }
            }
        }
        MoodBar(s.kpi.all)
    }
    SectionCard {
        SectionTitle(tr("Share Of Voice", "Share Of Voice", "声量份额"), tr("Estimate from news headlines, last 7 days.", "Perkiraan dari judul berita, 7 hari terakhir.", "基于新闻标题的估算，过去 7 天。"))
        Bars(Words.of("id", lang), s.sov.id.d7, brand)
        Bars(Words.of("global", lang), s.sov.global.d7, brand)
    }
}

@Composable
private fun Bars(title: String, x: Share, brand: String) {
    val lang = LocalLang.current
    Column(verticalArrangement = Arrangement.spacedBy(5.dp)) {
        Text(title, style = MaterialTheme.typography.titleSmall, color = Ink.Text)
        if (x.total == 0) Text(tr("Not enough data yet.", "Data belum cukup.", "数据尚不足。"), style = MaterialTheme.typography.bodySmall, color = Ink.Soft)
        else {
            val rows = x.rows.sortedByDescending { it.share }
            val top = rows.first().share.coerceAtLeast(0.1)
            rows.forEach { r ->
                val own = r.k == brand
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text(r.name, Modifier.width(108.dp), style = if (own) MaterialTheme.typography.labelMedium else MaterialTheme.typography.bodySmall, color = if (own) Ink.Text else Ink.Second)
                    Box(Modifier.weight(1f)) { Box(Modifier.fillMaxWidth((r.share / top).toFloat().coerceIn(0.01f, 1f)).height(12.dp).clip(RoundedCornerShape(topEnd = 4.dp, bottomEnd = 4.dp)).background(if (own) hue(brand) else Ink.Bar)) }
                    Text(Fmt.pct(r.share, lang), Modifier.width(56.dp), style = MaterialTheme.typography.labelMedium, color = Ink.Text, textAlign = androidx.compose.ui.text.style.TextAlign.End)
                }
            }
        }
    }
}
