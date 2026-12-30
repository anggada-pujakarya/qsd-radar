@file:OptIn(ExperimentalLayoutApi::class)

package net.pujakarya.qsdradar.ui.components

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.ArrowDropDown
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.LocalTextStyle
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.role
import androidx.compose.ui.semantics.selected
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.TextLayoutResult
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import net.pujakarya.qsdradar.data.Mood
import net.pujakarya.qsdradar.ui.Fmt
import net.pujakarya.qsdradar.ui.Lang
import net.pujakarya.qsdradar.ui.LocalLang
import net.pujakarya.qsdradar.ui.theme.Ink
import net.pujakarya.qsdradar.ui.tr

/** Text for narrow places. It may wrap between words, but a word wider than the space gets smaller instead of being cut. */
@Composable
fun FitText(text: String, modifier: Modifier = Modifier, style: TextStyle = LocalTextStyle.current, color: Color = Color.Unspecified, textAlign: TextAlign? = null) {
    var scale by remember(text, style) { mutableFloatStateOf(1f) }
    Text(text, modifier, style = style, color = color, textAlign = textAlign, fontSize = style.fontSize * scale, onTextLayout = { if (scale > 0.6f && it.splitsWord()) scale *= 0.94f })
}

private fun TextLayoutResult.splitsWord(): Boolean {
    val t = layoutInput.text.text
    return (0 until lineCount - 1).any { i -> getLineEnd(i).let { it in 1 until t.length && t[it - 1].code < 0x2E80 && !t[it - 1].isWhitespace() && !t[it].isWhitespace() && t[it - 1] !in "-/·&" } }
}

@Composable
fun SectionCard(modifier: Modifier = Modifier, content: @Composable ColumnScope.() -> Unit) {
    Card(modifier.fillMaxWidth(), shape = RoundedCornerShape(16.dp), colors = CardDefaults.cardColors(containerColor = Ink.Surface), border = BorderStroke(1.dp, Ink.Border)) {
        Column(Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(12.dp), content = content)
    }
}

@Composable
fun SectionTitle(title: String, note: String? = null, trailing: (@Composable () -> Unit)? = null) {
    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
        Column(Modifier.weight(1f)) {
            Text(title, style = MaterialTheme.typography.titleMedium, color = Ink.Text)
            if (note != null) Text(note, style = MaterialTheme.typography.bodySmall, color = Ink.Soft)
        }
        trailing?.invoke()
    }
}

/** A card that stays closed until it is needed. */
@Composable
fun FoldCard(title: String, note: String? = null, content: @Composable ColumnScope.() -> Unit) {
    var open by rememberSaveable(title) { mutableStateOf(false) }
    SectionCard {
        Row(Modifier.fillMaxWidth().clip(RoundedCornerShape(8.dp)).clickable { open = !open }, verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Text(title, style = MaterialTheme.typography.titleMedium, color = Ink.Text)
                if (note != null) Text(note, style = MaterialTheme.typography.bodySmall, color = Ink.Soft)
            }
            Text(if (open) tr("Hide", "Tutup", "收起") else tr("Show", "Buka", "展开"), Modifier.padding(start = 12.dp, top = 8.dp, bottom = 8.dp), style = MaterialTheme.typography.labelLarge, color = Ink.Second)
        }
        if (open) content()
    }
}

@Composable
fun Pill(text: String, back: Color = Ink.Quiet, fore: Color = Ink.Second) {
    Text(text, Modifier.clip(RoundedCornerShape(50)).background(back).padding(horizontal = 9.dp, vertical = 3.dp), style = MaterialTheme.typography.labelMedium, color = fore)
}

@Composable
fun Dot(color: Color, size: Int = 9) = Box(Modifier.size(size.dp).clip(CircleShape).background(color))

/** A message in a card: plain, or a warning that asks for attention. */
@Composable
fun Note(text: String, warn: Boolean = false) {
    Text(
        text, Modifier.fillMaxWidth().clip(RoundedCornerShape(10.dp)).background(if (warn) Ink.WarnBack else Ink.Quiet).padding(horizontal = 12.dp, vertical = 10.dp),
        style = MaterialTheme.typography.bodySmall, color = if (warn) Ink.BadText else Ink.Second,
    )
}

/** One choice out of a few, such as the language or a filter. */
@Composable
fun <T> Choice(options: List<Pair<T, String>>, value: T, enabled: Boolean = true, modifier: Modifier = Modifier, onPick: (T) -> Unit) {
    FlowRow(modifier.clip(RoundedCornerShape(10.dp)).background(Ink.Quiet).padding(3.dp)) {
        options.forEach { (v, label) ->
            val on = v == value
            Box(
                Modifier.heightIn(min = 38.dp).clip(RoundedCornerShape(8.dp)).background(if (on) Ink.Surface else Color.Transparent).clickable(enabled = enabled, role = Role.RadioButton) { onPick(v) }
                    .semantics { selected = on }.padding(horizontal = 12.dp, vertical = 8.dp),
                contentAlignment = Alignment.Center,
            ) { Text(label, style = MaterialTheme.typography.labelMedium, color = if (on) Ink.Text else Ink.Second) }
        }
    }
}

@Composable
fun <T> Dropdown(label: String, options: List<Pair<T, String>>, onPick: (T) -> Unit, modifier: Modifier = Modifier) {
    var open by remember { mutableStateOf(false) }
    Box(modifier) {
        OutlinedButton({ open = true }, shape = RoundedCornerShape(10.dp), contentPadding = PaddingValues(start = 14.dp, end = 6.dp), border = BorderStroke(1.dp, Ink.Border)) {
            Text(label, style = MaterialTheme.typography.labelMedium, color = Ink.Text)
            Icon(Icons.Default.ArrowDropDown, null, tint = Ink.Soft)
        }
        DropdownMenu(open, { open = false }, containerColor = Ink.Surface) { options.forEach { (v, text) -> DropdownMenuItem({ Text(text) }, { open = false; onPick(v) }) } }
    }
}

/** Good, neutral and bad headlines as one bar, with the counts written out. */
@Composable
fun MoodBar(m: Mood) {
    val lang = LocalLang.current
    val words = tr("${Fmt.num(m.pos, lang)} Good · ${Fmt.num(m.neu, lang)} Neutral · ${Fmt.num(m.neg, lang)} Bad", "${Fmt.num(m.pos, lang)} Positif · ${Fmt.num(m.neu, lang)} Netral · ${Fmt.num(m.neg, lang)} Negatif", "${m.pos} 正面 · ${m.neu} 中性 · ${m.neg} 负面")
    Column(Modifier.semantics(mergeDescendants = true) { contentDescription = words }, verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Row(Modifier.fillMaxWidth().height(8.dp).clip(RoundedCornerShape(3.dp)), horizontalArrangement = Arrangement.spacedBy(2.dp)) {
            if (m.n == 0) Box(Modifier.weight(1f).fillMaxHeight().background(Ink.Quiet))
            listOf(m.pos to Ink.Good, m.neu to Ink.Neutral, m.neg to Ink.Bad).forEach { (v, c) -> if (v > 0) Box(Modifier.weight(v.toFloat()).fillMaxHeight().background(c)) }
        }
        Text(words, style = MaterialTheme.typography.bodySmall, color = Ink.Second)
    }
}

/** Title row at the top of every screen, below the status bar. */
@Composable
fun ScreenHeader(title: String, note: String?, onLang: (Lang) -> Unit, onBack: (() -> Unit)? = null, onRefresh: (() -> Unit)? = null, busy: Boolean = false) {
    Row(Modifier.fillMaxWidth().statusBarsPadding().padding(start = if (onBack != null) 4.dp else 18.dp, end = 12.dp, top = 10.dp, bottom = 10.dp), verticalAlignment = Alignment.CenterVertically) {
        if (onBack != null) IconButton(onBack) { Icon(Icons.AutoMirrored.Filled.ArrowBack, tr("Back", "Kembali", "返回"), tint = Ink.Text) }
        Column(Modifier.weight(1f)) {
            FitText(title, style = MaterialTheme.typography.headlineSmall, color = Ink.Text)
            if (note != null) Text(note, style = MaterialTheme.typography.bodySmall, color = Ink.Soft)
        }
        if (onRefresh != null) {
            if (busy) Box(Modifier.size(44.dp), contentAlignment = Alignment.Center) { CircularProgressIndicator(Modifier.size(20.dp), strokeWidth = 2.dp) }
            else IconButton(onRefresh) { Icon(Icons.Default.Refresh, tr("Refresh", "Segarkan", "刷新"), tint = Ink.Second) }
        }
        Choice(Lang.entries.map { it to it.label }, LocalLang.current, modifier = Modifier.width(140.dp), onPick = onLang)
    }
}
