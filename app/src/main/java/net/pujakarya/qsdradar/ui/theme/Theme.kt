@file:OptIn(ExperimentalTextApi::class)

package net.pujakarya.qsdradar.ui.theme

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Typography
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.ExperimentalTextApi
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontVariation
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.TextUnit
import androidx.compose.ui.unit.sp
import net.pujakarya.qsdradar.R

/** The same colors as the website (portal/app.css). */
object Ink {
    val Canvas = Color(0xFFF3F7FC)
    val Surface = Color(0xFFFFFFFF)
    val Border = Color(0xFFDCE5F1)
    val Quiet = Color(0xFFEAF0F8)
    val Text = Color(0xFF0B1B3A)
    val Second = Color(0xFF44546F)
    val Soft = Color(0xFF5F6F8A)
    val Bar = Color(0xFFA9B6CB)
    val Good = Color(0xFF0B8F7D)
    val Neutral = Color(0xFFCBD6E6)
    val Bad = Color(0xFFD9730D)
    val GoodText = Color(0xFF087363)
    val BadText = Color(0xFFA95200)
    val WarnBack = Color(0xFFFFF1DC)
}

fun hue(brand: String): Color = when (brand) {
    "snapdragon" -> Color(0xFFE71324)
    "qualcomm" -> Color(0xFF3253DC)
    "dragonwing" -> Color(0xFF31017D)
    else -> Ink.Text
}

fun logo(brand: String): Int = when (brand) {
    "snapdragon" -> R.drawable.logo_snapdragon
    "qualcomm" -> R.drawable.logo_qualcomm
    else -> R.drawable.logo_dragonwing
}

private fun cut(w: Int) = Font(R.font.jakarta, FontWeight(w), variationSettings = FontVariation.Settings(FontVariation.weight(w)))
private val Jakarta = FontFamily(cut(400), cut(500), cut(600), cut(700))
private fun style(size: TextUnit, line: TextUnit, weight: Int = 400) = TextStyle(fontFamily = Jakarta, fontSize = size, lineHeight = line, fontWeight = FontWeight(weight))

private val Type = Typography(
    headlineSmall = style(23.sp, 29.sp, 700), titleLarge = style(21.sp, 27.sp, 700), titleMedium = style(17.sp, 23.sp, 700), titleSmall = style(15.sp, 21.sp, 600),
    bodyLarge = style(16.sp, 24.sp), bodyMedium = style(14.sp, 21.sp), bodySmall = style(12.5.sp, 18.sp), labelLarge = style(14.sp, 20.sp, 600), labelMedium = style(12.5.sp, 17.sp, 600), labelSmall = style(11.5.sp, 15.sp, 600),
)

private val Colors = lightColorScheme(
    primary = Ink.Text, onPrimary = Color.White, primaryContainer = Ink.Quiet, onPrimaryContainer = Ink.Text, secondary = Ink.Second, onSecondary = Color.White,
    secondaryContainer = Ink.Quiet, onSecondaryContainer = Ink.Text, background = Ink.Canvas, onBackground = Ink.Text, surface = Ink.Surface, onSurface = Ink.Text,
    surfaceVariant = Ink.Quiet, onSurfaceVariant = Ink.Second, surfaceContainer = Ink.Surface, surfaceContainerLow = Ink.Canvas, surfaceContainerHigh = Ink.Surface, surfaceContainerHighest = Ink.Quiet,
    outline = Color(0xFFB4C1D5), outlineVariant = Ink.Border, error = Color(0xFFB42318),
)

@Composable
fun QsdTheme(content: @Composable () -> Unit) = MaterialTheme(colorScheme = Colors, typography = Type, content = content)
