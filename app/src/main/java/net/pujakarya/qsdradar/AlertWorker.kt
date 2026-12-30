package net.pujakarya.qsdradar

import android.Manifest
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat
import androidx.core.content.ContextCompat
import androidx.work.Constraints
import androidx.work.CoroutineWorker
import androidx.work.ExistingPeriodicWorkPolicy
import androidx.work.NetworkType
import androidx.work.PeriodicWorkRequestBuilder
import androidx.work.WorkManager
import androidx.work.WorkerParameters
import net.pujakarya.qsdradar.data.Alert
import net.pujakarya.qsdradar.data.Engine
import net.pujakarya.qsdradar.data.EngineException
import net.pujakarya.qsdradar.data.Home
import net.pujakarya.qsdradar.data.Prefs
import net.pujakarya.qsdradar.ui.Lang
import net.pujakarya.qsdradar.ui.pick
import net.pujakarya.qsdradar.ui.exact
import net.pujakarya.qsdradar.ui.text
import java.util.concurrent.TimeUnit

fun Home.alerts(): List<Alert> = brands.values.filterNotNull().flatMap { it.alerts }.distinctBy { it.id }.sortedByDescending { it.at }

/** Looks for new alerts every three hours, the same rhythm as the crawler, and shows them as notifications. */
class AlertWorker(context: Context, params: WorkerParameters) : CoroutineWorker(context, params) {

    override suspend fun doWork(): Result {
        val prefs = Prefs(applicationContext)
        if (!prefs.notify || prefs.token.isBlank()) return Result.success()
        return try {
            val alerts = Engine(prefs).call(Home.serializer(), "home").alerts()
            val seen = prefs.seenAlerts
            show(alerts.filter { it.id !in seen }.take(4), Lang.of(prefs.lang))
            prefs.seenAlerts = alerts.map { it.id }.toSet()
            Result.success()
        } catch (e: EngineException) {
            Result.success() // signed out or not reachable by design: trying again at once would not help
        } catch (e: Exception) {
            if (runAttemptCount < 2) Result.retry() else Result.success()
        }
    }

    private fun show(alerts: List<Alert>, lang: Lang) {
        val c = applicationContext
        if (alerts.isEmpty() || (android.os.Build.VERSION.SDK_INT >= 33 && ContextCompat.checkSelfPermission(c, Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED)) return
        c.getSystemService(NotificationManager::class.java).createNotificationChannel(NotificationChannel(CHANNEL, lang.pick("Alerts", "Peringatan", "提醒"), NotificationManager.IMPORTANCE_DEFAULT))
        val open = PendingIntent.getActivity(c, 0, Intent(c, MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP), PendingIntent.FLAG_IMMUTABLE)
        alerts.forEach { a ->
            val n = NotificationCompat.Builder(c, CHANNEL).setSmallIcon(R.drawable.ic_alert).setColor(0xFF0B1B3A.toInt()).setContentTitle(a.title.text(lang)).setContentText(a.tt.exact(lang) ?: a.text)
                .setStyle(NotificationCompat.BigTextStyle().bigText(a.tt.exact(lang) ?: a.text)).setContentIntent(open).setAutoCancel(true).build()
            try { NotificationManagerCompat.from(c).notify(a.id.hashCode(), n) } catch (_: SecurityException) { /* permission taken back a moment ago */ }
        }
    }

    companion object {
        private const val CHANNEL = "alerts"

        fun schedule(context: Context, on: Boolean) {
            val w = WorkManager.getInstance(context)
            if (!on) { w.cancelUniqueWork("alerts"); return }
            val job = PeriodicWorkRequestBuilder<AlertWorker>(3, TimeUnit.HOURS).setConstraints(Constraints.Builder().setRequiredNetworkType(NetworkType.CONNECTED).build()).setInitialDelay(1, TimeUnit.HOURS).build()
            w.enqueueUniquePeriodicWork("alerts", ExistingPeriodicWorkPolicy.KEEP, job)
        }
    }
}
