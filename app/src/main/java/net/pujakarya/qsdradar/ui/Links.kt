package net.pujakarya.qsdradar.ui

import android.content.ActivityNotFoundException
import android.content.ClipData
import android.content.ClipDescription
import android.content.ClipboardManager
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.Build
import android.os.PersistableBundle

object Links {
    /** Only secure web addresses are opened; anything else that slipped into the Sheet is ignored. */
    fun open(context: Context, url: String) {
        if (!url.startsWith("https://")) return
        try { context.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)) } catch (_: ActivityNotFoundException) { /* no browser */ }
    }

    fun share(context: Context, text: String) =
        context.startActivity(Intent.createChooser(Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, text), null).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))

    /** Copies a passcode and marks it as private, so newer phones hide it in the clipboard preview. */
    fun copySecret(context: Context, text: String) {
        val clip = ClipData.newPlainText("QSD Radar", text)
        if (Build.VERSION.SDK_INT >= 33) clip.description.extras = PersistableBundle().apply { putBoolean(ClipDescription.EXTRA_IS_SENSITIVE, true) }
        context.getSystemService(ClipboardManager::class.java).setPrimaryClip(clip)
    }
}
