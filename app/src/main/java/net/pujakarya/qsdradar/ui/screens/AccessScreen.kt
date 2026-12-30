@file:OptIn(ExperimentalLayoutApi::class)

package net.pujakarya.qsdradar.ui.screens

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.selection.SelectionContainer
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.Checkbox
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.unit.dp
import net.pujakarya.qsdradar.AccessDraft
import net.pujakarya.qsdradar.AppViewModel
import net.pujakarya.qsdradar.NewCode
import net.pujakarya.qsdradar.UiState
import net.pujakarya.qsdradar.data.Access
import net.pujakarya.qsdradar.ui.Fmt
import net.pujakarya.qsdradar.ui.Links
import net.pujakarya.qsdradar.ui.LocalLang
import net.pujakarya.qsdradar.ui.Words
import net.pujakarya.qsdradar.ui.components.Choice
import net.pujakarya.qsdradar.ui.components.Note
import net.pujakarya.qsdradar.ui.components.Pill
import net.pujakarya.qsdradar.ui.components.ScreenHeader
import net.pujakarya.qsdradar.ui.components.SectionCard
import net.pujakarya.qsdradar.ui.components.SectionTitle
import net.pujakarya.qsdradar.ui.components.TwoPane
import net.pujakarya.qsdradar.ui.theme.Ink
import net.pujakarya.qsdradar.ui.tr

@Composable
fun AccessScreen(state: UiState, vm: AppViewModel, expanded: Boolean) {
    val draft = state.draft
    Column(Modifier.fillMaxSize().imePadding()) {
        val editing = draft != null && !expanded
        ScreenHeader(
            if (editing) (if (draft!!.id.isEmpty()) tr("New Access", "Akses Baru", "新建访问权限") else draft.name) else tr("Access", "Akses", "访问权限"),
            if (editing) null else tr("Each person has a passcode for the sections you choose.", "Setiap orang punya kode untuk bagian yang Anda pilih.", "每人一个通行码，可访问的栏目由您决定。"),
            vm::setLang, onBack = if (editing) vm::closeDraft else null,
        )
        val pane = Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(bottom = 20.dp)
        when {
            expanded -> TwoPane(Modifier.fillMaxSize().padding(horizontal = 16.dp), left = { Column(pane) { People(state, vm) } }, right = {
                Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(bottom = 20.dp)) {
                    if (draft != null) Editor(draft, state, vm) else Note(tr("Choose a person to edit, or tap New Access.", "Pilih orang untuk diedit, atau ketuk Akses Baru.", "选择人员进行编辑，或点击“新建访问权限”。"))
                }
            })
            draft != null -> Column(pane.padding(horizontal = 16.dp)) { Editor(draft, state, vm) }
            else -> Column(pane.padding(horizontal = 16.dp)) { People(state, vm) }
        }
    }
}

@Composable
private fun People(state: UiState, vm: AppViewModel) = Stack {
    val list = state.admin?.access
    Button({ vm.edit(AccessDraft()) }, Modifier.fillMaxWidth(), shape = RoundedCornerShape(10.dp)) { Text(tr("New Access", "Akses Baru", "新建访问权限")) }
    if (list == null) Note(tr("Loading…", "Memuat…", "加载中…"))
    list.orEmpty().forEach { PersonCard(it, it.id == state.home?.me?.id, state.saving, vm) }
}

@Composable
private fun PersonCard(a: Access, own: Boolean, saving: Boolean, vm: AppViewModel) {
    val lang = LocalLang.current
    var ask by rememberSaveable(a.id) { mutableStateOf(false) }
    SectionCard {
        SectionTitle(a.name + if (own) tr(" (You)", " (Anda)", "（您）") else "", a.company.ifBlank { null }) {
            Pill(Words.of(a.state, lang), if (a.state == "Active") Ink.Quiet else Ink.WarnBack, if (a.state == "Active") Ink.GoodText else Ink.BadText)
        }
        Text(if (a.role == "Admin") tr("Admin, sees everything", "Admin, melihat semuanya", "管理员，可查看全部") else a.sections.joinToString(", ") { Words.of(it, lang) }, style = MaterialTheme.typography.bodyMedium, color = Ink.Second)
        Text(
            listOf(
                if (a.expires.isBlank()) tr("No end date", "Tanpa batas waktu", "无截止日期") else tr("Until ", "Sampai ", "有效至 ") + Fmt.date(a.expires, lang),
                if (a.visits == 0) tr("Not used yet", "Belum dipakai", "尚未使用") else tr("${Fmt.num(a.visits, lang)} ${if (a.visits == 1) "visit" else "visits"}, last ${a.seen}", "${Fmt.num(a.visits, lang)} kunjungan, terakhir ${a.seen}", "访问 ${a.visits} 次，最近 ${a.seen}"),
                tr("Code ends in ${a.ends}", "Kode berakhiran ${a.ends}", "通行码尾号 ${a.ends}"),
            ).joinToString(" · "), style = MaterialTheme.typography.bodySmall, color = Ink.Soft,
        )
        FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            OutlinedButton({ vm.edit(a) }, enabled = !saving, shape = RoundedCornerShape(10.dp)) { Text(tr("Edit", "Edit", "编辑")) }
            OutlinedButton({ ask = true }, enabled = !saving, shape = RoundedCornerShape(10.dp)) { Text(tr("New Code", "Kode Baru", "新通行码")) }
            if (!own) TextButton({ vm.setActive(a, a.state == "Off") }, enabled = !saving) { Text(if (a.state == "Off") tr("Switch On", "Aktifkan", "启用") else tr("Switch Off", "Nonaktifkan", "停用")) }
        }
    }
    if (ask) AlertDialog(
        { ask = false }, containerColor = Ink.Surface,
        title = { Text(tr("Make A New Code For ${a.name}?", "Buat Kode Baru Untuk ${a.name}?", "为 ${a.name} 生成新通行码？")) },
        text = { Text(tr("The old code stops working for new sign-ins at once.", "Kode lama langsung tidak bisa dipakai untuk masuk.", "旧通行码将立即无法用于登录。")) },
        confirmButton = { Button({ ask = false; vm.renewCode(a) }) { Text(tr("Make New Code", "Buat Kode Baru", "生成新通行码")) } },
        dismissButton = { TextButton({ ask = false }) { Text(tr("Cancel", "Batal", "取消")) } },
    )
}

@Composable
private fun Editor(first: AccessDraft, state: UiState, vm: AppViewModel) {
    val lang = LocalLang.current
    val own = first.id.isNotEmpty() && first.id == state.home?.me?.id
    var name by rememberSaveable(first.id) { mutableStateOf(first.name) }
    var company by rememberSaveable(first.id) { mutableStateOf(first.company) }
    var role by rememberSaveable(first.id) { mutableStateOf(first.role) }
    var expires by rememberSaveable(first.id) { mutableStateOf(first.expires) }
    var sections by rememberSaveable(first.id) { mutableStateOf(first.sections.toList()) }
    SectionCard {
        SectionTitle(tr("Person And Sections", "Orang Dan Bagian", "人员与栏目"))
        OutlinedTextField(name, { name = it }, Modifier.fillMaxWidth(), label = { Text(tr("Name", "Nama", "姓名")) }, singleLine = true)
        OutlinedTextField(company, { company = it }, Modifier.fillMaxWidth(), label = { Text(tr("Company", "Perusahaan", "公司")) }, singleLine = true)
        if (own) Note(tr("Your own role and sections stay as they are, so you cannot lock yourself out.", "Peran dan bagian Anda sendiri tidak bisa diubah, supaya Anda tidak terkunci.", "您自己的角色与栏目保持不变，以免将自己锁在外面。"))
        else {
            Choice(listOf("Client", "Admin").map { it to Words.of(it, lang) }, role) { role = it }
            if (role == "Client") Column {
                Text(tr("Sections", "Bagian", "可访问栏目"), style = MaterialTheme.typography.labelLarge, color = Ink.Text)
                state.admin?.sections.orEmpty().keys.forEach { k ->
                    val on = k in sections
                    Row(Modifier.fillMaxWidth().toggleable(on, role = Role.Checkbox) { sections = if (it) sections + k else sections - k }.padding(vertical = 8.dp), verticalAlignment = Alignment.CenterVertically) {
                        Checkbox(on, null)
                        Text(Words.of(k, lang), Modifier.padding(start = 10.dp), style = MaterialTheme.typography.bodyMedium, color = Ink.Text)
                    }
                }
            } else Note(tr("Admins see everything and can use this app.", "Admin melihat semuanya dan bisa memakai aplikasi ini.", "管理员可查看全部内容并使用本应用。"))
            OutlinedTextField(expires, { expires = it }, Modifier.fillMaxWidth(), label = { Text(tr("Ends On (Year-Month-Day)", "Berakhir Pada (Tahun-Bulan-Tanggal)", "截止日期（年-月-日）")) }, placeholder = { Text("2027-06-30") }, singleLine = true)
            FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                val today = Fmt.today()
                TextButton({ expires = today.plusMonths(1).toString() }) { Text(tr("1 Month", "1 Bulan", "1 个月")) }
                TextButton({ expires = today.plusMonths(3).toString() }) { Text(tr("3 Months", "3 Bulan", "3 个月")) }
                TextButton({ expires = today.plusYears(1).toString() }) { Text(tr("1 Year", "1 Tahun", "1 年")) }
                TextButton({ expires = "" }) { Text(tr("No End Date", "Tanpa Batas", "无截止日期")) }
            }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Button({ vm.saveAccess(AccessDraft(first.id, name.trim(), company.trim(), role, sections.toSet(), expires.trim())) }, enabled = !state.saving && name.isNotBlank(), shape = RoundedCornerShape(10.dp)) {
                Text(if (state.saving) tr("Saving…", "Menyimpan…", "保存中…") else if (first.id.isEmpty()) tr("Create Code", "Buat Kode", "生成通行码") else tr("Save", "Simpan", "保存"))
            }
            TextButton(vm::closeDraft) { Text(tr("Cancel", "Batal", "取消")) }
        }
    }
}

/** The only moment a passcode is visible: the Sheet keeps just a fingerprint of it. */
@Composable
fun NewCodeDialog(c: NewCode, portal: String, onClose: () -> Unit) {
    val ctx = LocalContext.current
    val message = tr(
        "Hello ${c.name}, here is your access to QSD Radar.\n${portal.ifBlank { "" }}\nPasscode: ${c.code}", "Halo ${c.name}, ini akses Anda ke QSD Radar.\n${portal.ifBlank { "" }}\nKode akses: ${c.code}", "${c.name} 您好，以下是您的 QSD Radar 访问信息。\n${portal.ifBlank { "" }}\n通行码：${c.code}",
    ).replace("\n\n", "\n")
    AlertDialog(
        {}, containerColor = Ink.Surface,
        title = { Text(tr("Passcode For ${c.name}", "Kode Akses Untuk ${c.name}", "${c.name} 的通行码")) },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                SelectionContainer { Text(c.code, style = MaterialTheme.typography.titleLarge, color = Ink.Text) }
                Text(tr("Send it now. It is shown only once and cannot be looked up later.", "Kirim sekarang. Kode hanya tampil sekali dan tidak bisa dilihat lagi.", "请立即发送。通行码仅显示一次，之后无法查看。"), style = MaterialTheme.typography.bodyMedium, color = Ink.Second)
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedButton({ Links.copySecret(ctx, c.code) }) { Text(tr("Copy", "Salin", "复制")) }
                    OutlinedButton({ Links.share(ctx, message) }) { Text(tr("Share", "Bagikan", "分享")) }
                }
            }
        },
        confirmButton = { Button(onClose) { Text(tr("I Have Saved It", "Sudah Disimpan", "已保存")) } },
    )
}
