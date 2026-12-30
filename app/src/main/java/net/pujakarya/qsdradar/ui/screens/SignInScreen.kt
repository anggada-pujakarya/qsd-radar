package net.pujakarya.qsdradar.ui.screens

import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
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
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardCapitalization
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import net.pujakarya.qsdradar.AppViewModel
import net.pujakarya.qsdradar.R
import net.pujakarya.qsdradar.UiState
import net.pujakarya.qsdradar.ui.Lang
import net.pujakarya.qsdradar.ui.LocalLang
import net.pujakarya.qsdradar.ui.components.Choice
import net.pujakarya.qsdradar.ui.components.Note
import net.pujakarya.qsdradar.ui.components.SectionCard
import net.pujakarya.qsdradar.ui.theme.Ink
import net.pujakarya.qsdradar.ui.tr

@Composable
fun SignInScreen(state: UiState, vm: AppViewModel) {
    var url by rememberSaveable { mutableStateOf(state.engineUrl) }
    var code by remember { mutableStateOf("") }
    var address by rememberSaveable { mutableStateOf(state.engineUrl.isBlank()) }
    val go = { if (url.isNotBlank() && code.isNotBlank() && !state.signingIn) vm.signIn(url, code) }
    Box(Modifier.fillMaxSize().safeDrawingPadding().imePadding(), contentAlignment = Alignment.Center) {
        Column(Modifier.widthIn(max = 460.dp).fillMaxWidth().verticalScroll(rememberScrollState()).padding(20.dp), horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(16.dp)) {
            Image(painterResource(R.drawable.ic_launcher_foreground), null, Modifier.size(84.dp).clip(CircleShape).background(Ink.Text))
            Text("QSD Radar", style = MaterialTheme.typography.headlineSmall, color = Ink.Text)
            Text(tr("Admin app for the Snapdragon, Qualcomm and Dragonwing radar.", "Aplikasi admin untuk radar Snapdragon, Qualcomm, dan Dragonwing.", "Snapdragon、Qualcomm 与 Dragonwing 雷达的管理应用。"), style = MaterialTheme.typography.bodyMedium, color = Ink.Second, textAlign = TextAlign.Center)
            SectionCard {
                if (address) OutlinedTextField(url, { url = it }, Modifier.fillMaxWidth(), label = { Text(tr("Engine Address", "Alamat Engine", "引擎地址")) }, singleLine = true, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Uri, imeAction = ImeAction.Next))
                OutlinedTextField(
                    code, { code = it.uppercase() }, Modifier.fillMaxWidth(), label = { Text(tr("Admin Passcode", "Kode Admin", "管理员通行码")) }, placeholder = { Text("QSD-XXXX-XXXX-XXXX") }, singleLine = true,
                    keyboardOptions = KeyboardOptions(capitalization = KeyboardCapitalization.Characters, autoCorrectEnabled = false, imeAction = ImeAction.Go), keyboardActions = KeyboardActions(onGo = { go() }),
                )
                state.signInError?.let { Note(it, warn = true) }
                Button({ go() }, Modifier.fillMaxWidth(), enabled = url.isNotBlank() && code.isNotBlank() && !state.signingIn) { Text(if (state.signingIn) tr("Signing In…", "Memproses…", "正在登录…") else tr("Sign In", "Masuk", "登录")) }
                if (!address) TextButton({ address = true }) { Text(tr("Use Another Engine Address", "Pakai Alamat Engine Lain", "使用其他引擎地址")) }
            }
            Choice(Lang.entries.map { it to it.label }, LocalLang.current, onPick = vm::setLang)
        }
    }
}
