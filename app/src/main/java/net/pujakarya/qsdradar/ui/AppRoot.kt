package net.pujakarya.qsdradar.ui

import android.Manifest
import android.os.Build
import androidx.activity.compose.BackHandler
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.List
import androidx.compose.material.icons.filled.Home
import androidx.compose.material.icons.filled.Person
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material3.Icon
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.NavigationRail
import androidx.compose.material3.NavigationRailItem
import androidx.compose.material3.Scaffold
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import net.pujakarya.qsdradar.AppViewModel
import net.pujakarya.qsdradar.Tab
import net.pujakarya.qsdradar.UiState
import net.pujakarya.qsdradar.data.Tri
import net.pujakarya.qsdradar.ui.components.FitText
import net.pujakarya.qsdradar.ui.screens.AccessScreen
import net.pujakarya.qsdradar.ui.screens.ControlScreen
import net.pujakarya.qsdradar.ui.screens.NewCodeDialog
import net.pujakarya.qsdradar.ui.screens.NewsScreen
import net.pujakarya.qsdradar.ui.screens.OverviewScreen
import net.pujakarya.qsdradar.ui.screens.SignInScreen
import net.pujakarya.qsdradar.ui.theme.Ink

private val NAV = listOf(
    Triple(Tab.OVERVIEW, Icons.Default.Home, Tri("Overview", "Ringkasan", "总览")),
    Triple(Tab.NEWS, Icons.AutoMirrored.Filled.List, Tri("News", "Berita", "新闻")),
    Triple(Tab.ACCESS, Icons.Default.Person, Tri("Access", "Akses", "访问权限")),
    Triple(Tab.CONTROL, Icons.Default.Settings, Tri("Control", "Kendali", "控制")),
)

/** Bottom navigation on the folded phone, a rail and two panes on the unfolded screen. */
@Composable
fun AppRoot(vm: AppViewModel, state: UiState, expanded: Boolean) {
    val lang = LocalLang.current
    val snack = remember { SnackbarHostState() }
    LaunchedEffect(state.message) { state.message?.let { snack.showSnackbar(it); vm.messageShown() } }

    val ask = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { ok -> if (!ok) vm.setNotify(false) }
    LaunchedEffect(state.signedIn) { if (state.signedIn && Build.VERSION.SDK_INT >= 33 && vm.askNotifyOnce()) ask.launch(Manifest.permission.POST_NOTIFICATIONS) }
    BackHandler(state.signedIn && (state.draft != null || state.tab != Tab.OVERVIEW)) { if (state.draft != null) vm.closeDraft() else vm.selectTab(Tab.OVERVIEW) }

    Scaffold(
        containerColor = Ink.Canvas, snackbarHost = { SnackbarHost(snack) }, contentWindowInsets = WindowInsets(0, 0, 0, 0),
        bottomBar = {
            if (state.signedIn && !expanded) NavigationBar(containerColor = Ink.Surface) {
                NAV.forEach { (tab, icon, name) -> NavigationBarItem(state.tab == tab, { vm.selectTab(tab) }, { Icon(icon, null) }, label = { FitText(name.text(lang), textAlign = TextAlign.Center) }) }
            }
        },
    ) { padding ->
        if (!state.signedIn) {
            Box(Modifier.fillMaxSize().padding(padding)) { SignInScreen(state, vm) }
            return@Scaffold
        }
        Row(Modifier.fillMaxSize().padding(padding)) {
            if (expanded) NavigationRail(containerColor = Ink.Surface) {
                Spacer(Modifier.height(12.dp))
                NAV.forEach { (tab, icon, name) -> NavigationRailItem(state.tab == tab, { vm.selectTab(tab) }, { Icon(icon, null) }, label = { FitText(name.text(lang), textAlign = TextAlign.Center) }) }
            }
            Box(Modifier.weight(1f).fillMaxHeight().then(if (expanded) Modifier.navigationBarsPadding() else Modifier)) {
                when (state.tab) {
                    Tab.OVERVIEW -> OverviewScreen(state, vm, expanded)
                    Tab.NEWS -> NewsScreen(state, vm, expanded)
                    Tab.ACCESS -> AccessScreen(state, vm, expanded)
                    Tab.CONTROL -> ControlScreen(state, vm, expanded)
                }
            }
        }
    }
    state.newCode?.let { NewCodeDialog(it, state.admin?.portal.orEmpty(), vm::codeSeen) }
}
