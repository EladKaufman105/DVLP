package com.eladkaufman.dvlp

import android.Manifest
import android.annotation.SuppressLint
import android.content.ClipData
import android.content.ClipboardManager
import android.content.ContentUris
import android.content.ContentValues
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Color
import android.media.MediaScannerConnection
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.Environment
import android.os.Handler
import android.os.Looper
import android.os.VibrationAttributes
import android.os.VibrationEffect
import android.os.Vibrator
import android.os.VibratorManager
import android.provider.MediaStore
import android.provider.OpenableColumns
import android.provider.Settings
import android.util.Base64
import android.util.Log
import android.view.HapticFeedbackConstants
import android.view.ViewGroup
import android.webkit.JavascriptInterface
import android.webkit.ValueCallback
import android.webkit.WebChromeClient
import android.webkit.WebResourceRequest
import android.webkit.WebResourceResponse
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.FrameLayout
import androidx.activity.ComponentActivity
import androidx.activity.OnBackPressedCallback
import androidx.activity.result.PickVisualMediaRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.core.splashscreen.SplashScreen.Companion.installSplashScreen
import androidx.core.content.IntentCompat
import androidx.core.view.ViewCompat
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import androidx.webkit.WebViewAssetLoader
import androidx.webkit.WebViewCompat
import androidx.webkit.WebViewFeature
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.io.FileOutputStream
import java.io.InputStream
import java.io.OutputStream
import java.util.UUID
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicBoolean
import java.util.concurrent.atomic.AtomicReference

class MainActivity : ComponentActivity() {

    private lateinit var root: FrameLayout
    private lateinit var webView: WebView
    private lateinit var assetLoader: WebViewAssetLoader

    @Volatile private var pageReady = false
    @Volatile private var insetsJson = """{"t":0,"r":0,"b":0,"l":0}"""

    private val backCallback = object : OnBackPressedCallback(false) {
        override fun handleOnBackPressed() {
            if (webView.canGoBack()) webView.goBack() else { isEnabled = false; onBackPressedDispatcher.onBackPressed() }
        }
    }

    private var fileCallback: ValueCallback<Array<Uri>>? = null

    private class SharedItem(val uri: Uri, val name: String, val mime: String)
    private val sharedLock = Any()
    private val sharedItems = ArrayList<SharedItem>()
    private val pending = ArrayList<Int>()

    private val pickMultiple =
        registerForActivityResult(ActivityResultContracts.OpenMultipleDocuments()) { uris ->
            finishChooser(uris?.toTypedArray())
        }
    private val pickOne =
        registerForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
            finishChooser(if (uri != null) arrayOf(uri) else null)
        }

    /* the gallery: Android's own photo picker (thumbnails and albums, no permission). The page asks for it with accept="image/*"; a list with file extensions means the file browser. */
    private val galleryOne =
        registerForActivityResult(ActivityResultContracts.PickVisualMedia()) { uri -> finishChooser(if (uri != null) arrayOf(uri) else null) }
    private val galleryMultiple =
        registerForActivityResult(ActivityResultContracts.PickMultipleVisualMedia(GALLERY_MAX)) { uris -> finishChooser(uris.toTypedArray()) }
    /* a phone without the photo picker (old Android): the gallery app itself */
    private val galleryApp =
        registerForActivityResult(ActivityResultContracts.StartActivityForResult()) { r ->
            val out = ArrayList<Uri>()
            if (r.resultCode == RESULT_OK) {
                val clip = r.data?.clipData
                if (clip != null) for (i in 0 until clip.itemCount) clip.getItemAt(i).uri?.let { out.add(it) }
                if (out.isEmpty()) r.data?.data?.let { out.add(it) }
            }
            finishChooser(out.toTypedArray())
        }
    private fun openGallery(multiple: Boolean) {
        val images = PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly)
        if (ActivityResultContracts.PickVisualMedia.isPhotoPickerAvailable(this)) {
            if (multiple) galleryMultiple.launch(images) else galleryOne.launch(images)
            return
        }
        try {
            galleryApp.launch(Intent(Intent.ACTION_PICK, MediaStore.Images.Media.EXTERNAL_CONTENT_URI).putExtra(Intent.EXTRA_ALLOW_MULTIPLE, multiple))
        } catch (e: Exception) {   // no gallery app at all: the file browser
            if (multiple) pickMultiple.launch(arrayOf("image/*")) else pickOne.launch(arrayOf("image/*"))
        }
    }

    /* Android 8 and 9 only: writing to Pictures needs the storage permission, and it has to be asked for at run time (from Android 10 on MediaStore needs none). */
    private val askStorage =
        registerForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
            // refused and the system will not show the dialog again: only the app's settings page can turn it on
            val blocked = !granted && !shouldShowRequestPermissionRationale(Manifest.permission.WRITE_EXTERNAL_STORAGE)
            webView.evaluateJavascript("window.__dvlpStorage&&window.__dvlpStorage($granted,$blocked)", null)
        }
    private fun storageOk() = Build.VERSION.SDK_INT >= 29 ||
        checkSelfPermission(Manifest.permission.WRITE_EXTERNAL_STORAGE) == PackageManager.PERMISSION_GRANTED

    private fun finishChooser(uris: Array<Uri>?) {
        val cb = fileCallback
        fileCallback = null
        cb?.onReceiveValue(uris?.takeIf { it.isNotEmpty() })
    }

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        val splash = installSplashScreen()
        super.onCreate(savedInstanceState)
        splash.setKeepOnScreenCondition { !pageReady }
        Handler(Looper.getMainLooper()).postDelayed({ pageReady = true }, 4000) // never hold the splash forever

        // Remote debugging only in debuggable (debug) builds
        if ((applicationInfo.flags and android.content.pm.ApplicationInfo.FLAG_DEBUGGABLE) != 0) WebView.setWebContentsDebuggingEnabled(true)

        WindowCompat.setDecorFitsSystemWindows(window, false)
        window.setBackgroundDrawable(android.graphics.drawable.ColorDrawable(Color.parseColor("#0d0b0a")))
        if (Build.VERSION.SDK_INT >= 29) {
            window.isNavigationBarContrastEnforced = false
            window.isStatusBarContrastEnforced = false
        }
        WindowCompat.getInsetsController(window, window.decorView).apply {
            isAppearanceLightStatusBars = false
            isAppearanceLightNavigationBars = false
        }

        assetLoader = WebViewAssetLoader.Builder()
            .setDomain(HOST)
            .addPathHandler("/assets/", AppAssetsHandler())
            .addPathHandler("/shared/", SharedHandler())
            .build()

        webView = WebView(this).apply {
            layoutParams = FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT)
            setBackgroundColor(Color.parseColor("#0d0b0a"))
            overScrollMode = WebView.OVER_SCROLL_NEVER
            settings.apply {
                javaScriptEnabled = true
                domStorageEnabled = true
                mediaPlaybackRequiresUserGesture = false
                setSupportZoom(false)
                builtInZoomControls = false
                displayZoomControls = false
                allowFileAccess = false
                allowContentAccess = false
                textZoom = 100
                cacheMode = WebSettings.LOAD_DEFAULT
            }
            webViewClient = object : WebViewClient() {
                override fun shouldInterceptRequest(view: WebView, request: WebResourceRequest): WebResourceResponse? =
                    assetLoader.shouldInterceptRequest(request.url)

                override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                    if (request.url.host == HOST) return false
                    val scheme = request.url.scheme
                    if (scheme != "https" && scheme != "http") return true   // never hand other schemes to the system
                    try { startActivity(Intent(Intent.ACTION_VIEW, request.url)) } catch (e: Exception) {}
                    return true
                }

                // Fallback for an old WebView without document-start scripts. In onPageStarted the script can still land in the previous (blank) document
                // and be lost with it, and then nothing can be saved: so it is given again once the page is there. The script itself runs only once per page.
                private fun lateShim(view: WebView) {
                    if (!WebViewFeature.isFeatureSupported(WebViewFeature.DOCUMENT_START_SCRIPT)) view.evaluateJavascript(shimSource, null)
                }

                override fun onPageStarted(view: WebView, url: String?, favicon: android.graphics.Bitmap?) = lateShim(view)

                override fun onPageCommitVisible(view: WebView, url: String?) = lateShim(view)

                override fun doUpdateVisitedHistory(view: WebView, url: String?, isReload: Boolean) {
                    backCallback.isEnabled = view.canGoBack()   // predictive back: when the page has nothing to go back to, the system handles it (back-to-home animation)
                }

                override fun onPageFinished(view: WebView, url: String?) {
                    pageReady = true
                    lateShim(view)
                    view.evaluateJavascript("window.__dvlpDeliver&&window.__dvlpDeliver()", null)
                }

                override fun onRenderProcessGone(view: WebView, detail: android.webkit.RenderProcessGoneDetail): Boolean {
                    Log.w(TAG, "render process gone")
                    runOnUiThread { recreate() }
                    return true
                }
            }
            webChromeClient = object : WebChromeClient() {
                override fun onShowFileChooser(
                    webView: WebView, callback: ValueCallback<Array<Uri>>, params: FileChooserParams
                ): Boolean {
                    fileCallback?.onReceiveValue(null)
                    fileCallback = callback
                    val accept = params.acceptTypes.map { it.trim() }.filter { it.isNotEmpty() }
                    // RAW files have no reliable mime type: when the page accepts extensions, show everything
                    val mimes = if (accept.isEmpty() || accept.any { it.startsWith(".") || it == "*/*" }) arrayOf("*/*")
                    else accept.toTypedArray()
                    val gallery = accept.isNotEmpty() && accept.all { it == "image/*" }
                    return try {
                        if (gallery) openGallery(params.mode == FileChooserParams.MODE_OPEN_MULTIPLE)
                        else if (params.mode == FileChooserParams.MODE_OPEN_MULTIPLE) pickMultiple.launch(mimes)
                        else pickOne.launch(mimes)
                        true
                    } catch (e: Exception) {
                        finishChooser(null)
                        false
                    }
                }

                override fun onConsoleMessage(m: android.webkit.ConsoleMessage): Boolean {
                    Log.d(TAG, "js: ${m.message()} (${m.sourceId()}:${m.lineNumber()})")
                    return true
                }
            }
            addJavascriptInterface(Bridge(), "DVLPNative")
        }

        if (WebViewFeature.isFeatureSupported(WebViewFeature.DOCUMENT_START_SCRIPT)) {
            WebViewCompat.addDocumentStartJavaScript(webView, shimSource, setOf("https://$HOST"))
        }

        root = FrameLayout(this).apply {
            setBackgroundColor(Color.parseColor("#0d0b0a"))
            addView(webView)
        }
        setContentView(root)

        ViewCompat.setOnApplyWindowInsetsListener(root) { v, insets ->
            val bars = insets.getInsets(WindowInsetsCompat.Type.systemBars() or WindowInsetsCompat.Type.displayCutout())
            val ime = insets.getInsets(WindowInsetsCompat.Type.ime())
            val d = resources.displayMetrics.density
            val imeUp = ime.bottom > bars.bottom
            v.setPadding(0, 0, 0, if (imeUp) ime.bottom else 0)
            val t = bars.top / d
            val r = bars.right / d
            val b = if (imeUp) 0f else bars.bottom / d
            val l = bars.left / d
            insetsJson = """{"t":$t,"r":$r,"b":$b,"l":$l}"""
            webView.evaluateJavascript("window.__dvlpInsets&&window.__dvlpInsets($t,$r,$b,$l)", null)
            insets
        }
        ViewCompat.requestApplyInsets(root)

        onBackPressedDispatcher.addCallback(this, backCallback)

        handleIntent(intent)
        webView.loadUrl("https://$HOST/assets/web/index.html")
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        handleIntent(intent)
        if (pageReady) webView.evaluateJavascript("window.__dvlpDeliver&&window.__dvlpDeliver()", null)
    }

    override fun onDestroy() {
        finishChooser(null)
        (webView.parent as? ViewGroup)?.removeView(webView)
        webView.destroy()
        super.onDestroy()
    }

    /* the page picks its language (Hebrew / English) from this tag; the WebView's navigator.language follows the system too, this just makes it explicit */
    private val shimSource: String by lazy {
        val tag = try { resources.configuration.locales[0].toLanguageTag() } catch (e: Exception) { "" }
        "window.DVLP_SYSTEM_LANG=" + JSONObject.quote(tag) + ";\n" +
            assets.open("dvlp-shim.js").bufferedReader(Charsets.UTF_8).use { it.readText() }
    }

    // ---------------------------------------------------------------- incoming shares

    private fun handleIntent(i: Intent?) {
        i ?: return
        if (i.getBooleanExtra(EXTRA_HANDLED, false)) return
        val uris = ArrayList<Uri>()
        when (i.action) {
            Intent.ACTION_SEND -> IntentCompat.getParcelableExtra(i, Intent.EXTRA_STREAM, Uri::class.java)?.let { uris.add(it) }
            Intent.ACTION_SEND_MULTIPLE ->
                IntentCompat.getParcelableArrayListExtra(i, Intent.EXTRA_STREAM, Uri::class.java)?.let { uris.addAll(it) }
            Intent.ACTION_VIEW -> i.data?.let { uris.add(it) }
            else -> return
        }
        if (uris.isEmpty()) {
            val cd = i.clipData
            if (cd != null) for (k in 0 until cd.itemCount) cd.getItemAt(k).uri?.let { uris.add(it) }
        }
        i.putExtra(EXTRA_HANDLED, true)
        synchronized(sharedLock) {
            for (u in uris) {
                val mime = (try { contentResolver.getType(u) } catch (e: Exception) { null }) ?: ""
                val name = ensureExtension(displayName(u), mime)
                sharedItems.add(SharedItem(u, name, mime))
                pending.add(sharedItems.size - 1)
            }
        }
    }

    private fun displayName(u: Uri): String {
        try {
            contentResolver.query(u, arrayOf(OpenableColumns.DISPLAY_NAME), null, null, null)?.use { c ->
                if (c.moveToFirst()) { val n = c.getString(0); if (!n.isNullOrBlank()) return n }
            }
        } catch (e: Exception) {}
        return u.lastPathSegment?.substringAfterLast('/') ?: "photo"
    }

    private fun ensureExtension(name: String, mime: String): String {
        val safe = name.replace(Regex("[\\\\/\\u0000-\\u001f]"), "_")
        if (Regex("\\.[A-Za-z0-9]{2,5}$").containsMatchIn(safe)) return safe
        val ext = when (mime.lowercase()) {
            "image/jpeg" -> "jpg"; "image/png" -> "png"; "image/webp" -> "webp"
            "image/heic" -> "heic"; "image/heif" -> "heif"
            "image/x-adobe-dng", "image/dng" -> "dng"
            "image/x-canon-cr2" -> "cr2"; "image/x-canon-cr3" -> "cr3"
            "image/x-nikon-nef" -> "nef"; "image/x-sony-arw" -> "arw"
            "image/x-fuji-raf" -> "raf"; "image/x-olympus-orf" -> "orf"
            "image/x-panasonic-rw2" -> "rw2"; "image/x-pentax-pef" -> "pef"
            else -> "jpg"
        }
        return "$safe.$ext"
    }

    /** Serves https://appassets.androidplatform.net/shared/<n>/<name> by streaming the content URI. */
    private inner class SharedHandler : WebViewAssetLoader.PathHandler {
        override fun handle(path: String): WebResourceResponse? {
            val n = path.substringBefore('/').toIntOrNull() ?: return null
            val item = synchronized(sharedLock) { sharedItems.getOrNull(n) } ?: return null
            return try {
                val stream: InputStream = contentResolver.openInputStream(item.uri) ?: return null
                WebResourceResponse(item.mime.ifEmpty { "application/octet-stream" }, null, 200, "OK",
                    mapOf("Cache-Control" to "no-store"), stream)
            } catch (e: Exception) {
                Log.w(TAG, "shared open failed", e)
                null
            }
        }
    }

    /** Serves bundled assets with correct mime types (ES modules, module workers and WASM need them). */
    private inner class AppAssetsHandler : WebViewAssetLoader.PathHandler {
        override fun handle(path: String): WebResourceResponse? {
            if (path.contains("..")) return null
            return try {
                val stream = assets.open(path)
                val ext = path.substringAfterLast('.', "").lowercase()
                val mime = when (ext) {
                    "html" -> "text/html"
                    "js", "mjs" -> "text/javascript"
                    "css" -> "text/css"
                    "json" -> "application/json"
                    "png" -> "image/png"
                    "jpg", "jpeg" -> "image/jpeg"
                    "webp" -> "image/webp"
                    "svg" -> "image/svg+xml"
                    "ttf" -> "font/ttf"
                    "otf" -> "font/otf"
                    "woff2" -> "font/woff2"
                    "wasm" -> "application/wasm"
                    "txt" -> "text/plain"
                    else -> "application/octet-stream"
                }
                val enc = if (mime.startsWith("text/") || mime == "application/json") "utf-8" else null
                WebResourceResponse(mime, enc, stream)
            } catch (e: Exception) {
                null
            }
        }
    }

    // ---------------------------------------------------------------- haptics

    @Volatile private var hapticScale = 0.7f
    @Volatile private var lastTickAt = 0L
    private val vibrator: Vibrator? by lazy { findVibrator() }

    @Suppress("DEPRECATION")
    private fun findVibrator(): Vibrator? = try {
        if (Build.VERSION.SDK_INT >= 31) (getSystemService(VIBRATOR_MANAGER_SERVICE) as? VibratorManager)?.defaultVibrator
        else getSystemService(VIBRATOR_SERVICE) as? Vibrator
    } catch (e: Exception) { null }

    private fun hapticsAllowed(): Boolean = try {
        Settings.System.getInt(contentResolver, Settings.System.HAPTIC_FEEDBACK_ENABLED, 1) == 1
    } catch (e: Exception) { true }

    private fun vibrate(effect: VibrationEffect) {
        val v = vibrator ?: return
        if (Build.VERSION.SDK_INT >= 33) v.vibrate(effect, VibrationAttributes.createForUsage(VibrationAttributes.USAGE_TOUCH))
        else v.vibrate(effect)
    }

    private fun doHaptic(kind: String) {
        if (kind != "tick" && kind != "click" && kind != "detent" && kind != "shutter") return
        val now = android.os.SystemClock.uptimeMillis()
        if (kind == "tick") { if (now - lastTickAt < 35) return; lastTickAt = now }
        val sc = hapticScale
        if (sc <= 0f || !hapticsAllowed()) return
        val v = vibrator
        if (Build.VERSION.SDK_INT >= 30 && v != null && v.hasVibrator()) {
            val tickId = if (v.areAllPrimitivesSupported(VibrationEffect.Composition.PRIMITIVE_LOW_TICK)) VibrationEffect.Composition.PRIMITIVE_LOW_TICK else VibrationEffect.Composition.PRIMITIVE_TICK
            val tickScale = if (tickId == VibrationEffect.Composition.PRIMITIVE_LOW_TICK) 0.45f else 0.35f
            val c = VibrationEffect.startComposition()
            val ok = when (kind) {
                "tick" -> v.areAllPrimitivesSupported(tickId).also { if (it) c.addPrimitive(tickId, (tickScale * sc).coerceAtMost(1f)) }
                "click" -> v.areAllPrimitivesSupported(VibrationEffect.Composition.PRIMITIVE_CLICK).also { if (it) c.addPrimitive(VibrationEffect.Composition.PRIMITIVE_CLICK, (0.35f * sc).coerceAtMost(1f)) }
                "detent" -> v.areAllPrimitivesSupported(VibrationEffect.Composition.PRIMITIVE_TICK).also { if (it) c.addPrimitive(VibrationEffect.Composition.PRIMITIVE_TICK, (0.6f * sc).coerceAtMost(1f)) }
                else -> v.areAllPrimitivesSupported(VibrationEffect.Composition.PRIMITIVE_CLICK, VibrationEffect.Composition.PRIMITIVE_QUICK_FALL).also {
                    if (it) { c.addPrimitive(VibrationEffect.Composition.PRIMITIVE_CLICK, (0.6f * sc).coerceAtMost(1f)); c.addPrimitive(VibrationEffect.Composition.PRIMITIVE_QUICK_FALL, (0.3f * sc).coerceAtMost(1f), 40) }
                }
            }
            if (ok) { vibrate(c.compose()); return }
        }
        if (Build.VERSION.SDK_INT >= 29 && v != null && v.hasVibrator()) {
            vibrate(VibrationEffect.createPredefined(if (kind == "tick") VibrationEffect.EFFECT_TICK else VibrationEffect.EFFECT_CLICK))
            return
        }
        // older Android: the view's own haptics (they follow the system touch-feedback setting)
        val constant = when (kind) {
            "tick" -> HapticFeedbackConstants.CLOCK_TICK
            "shutter" -> if (Build.VERSION.SDK_INT >= 30) HapticFeedbackConstants.CONFIRM else HapticFeedbackConstants.LONG_PRESS
            else -> HapticFeedbackConstants.KEYBOARD_TAP
        }
        runOnUiThread { try { webView.performHapticFeedback(constant) } catch (e: Exception) {} }
    }

    // ---------------------------------------------------------------- JS bridge

    private class SaveSession(val out: OutputStream, val uri: Uri?, val file: File?)
    private val sessions = HashMap<String, SaveSession>()

    private inner class Bridge {
        /* ---- haptics: kinds tick (reel passes a film, slider detent crossed), click (button / chip / toggle), detent (slider at its default), shutter (print) ---- */
        @JavascriptInterface
        fun hapticLevel(scale: Float) {
            hapticScale = scale.coerceIn(0f, 1.5f)
        }

        @JavascriptInterface
        fun haptic(kind: String) {
            try { doHaptic(kind) } catch (e: Exception) { Log.w(TAG, "haptic", e) }
        }

        /* ---- clipboard (the WebView's own clipboard API is often refused) and plain-text share, for look codes ---- */
        @JavascriptInterface
        fun copyText(text: String): Boolean {
            return try {
                val done = CountDownLatch(1)
                val ok = AtomicBoolean(false)
                runOnUiThread {
                    try {
                        val cm = getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
                        cm.setPrimaryClip(ClipData.newPlainText("DVLP", text))
                        ok.set(true)
                    } catch (e: Exception) { Log.w(TAG, "copyText", e) }
                    finally { done.countDown() }
                }
                done.await(2, TimeUnit.SECONDS) && ok.get()
            } catch (e: Exception) { Log.w(TAG, "copyText", e); false }
        }

        @JavascriptInterface
        fun readClipboard(): String {
            return try {
                val done = CountDownLatch(1)
                val res = AtomicReference("")
                runOnUiThread {
                    try {
                        val cm = getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
                        val clip = cm.primaryClip
                        if (clip != null && clip.itemCount > 0) {
                            res.set(clip.getItemAt(0).coerceToText(this@MainActivity)?.toString() ?: "")
                        }
                    } catch (e: Exception) { Log.w(TAG, "readClipboard", e) }
                    finally { done.countDown() }
                }
                done.await(2, TimeUnit.SECONDS)
                res.get() ?: ""
            } catch (e: Exception) { Log.w(TAG, "readClipboard", e); "" }
        }

        @JavascriptInterface
        fun shareText(text: String): Boolean {
            return try {
                val i = Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, text)
                runOnUiThread { try { startActivity(Intent.createChooser(i, null).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)) } catch (e: Exception) { Log.e(TAG, "shareText", e) } }
                true
            } catch (e: Exception) { Log.e(TAG, "shareText", e); false }
        }

        @JavascriptInterface
        fun insets(): String = insetsJson

        @JavascriptInterface
        fun takePending(): String {
            synchronized(sharedLock) {
                if (pending.isEmpty()) return ""
                val arr = JSONArray()
                for (n in pending) {
                    val item = sharedItems[n]
                    arr.put(JSONObject().put("url", "https://$HOST/shared/$n/${Uri.encode(item.name)}")
                        .put("name", item.name).put("type", item.mime))
                }
                pending.clear()
                return arr.toString()
            }
        }

        @JavascriptInterface
        fun storageReady(): Boolean = storageOk()

        /* shows the system dialog; the answer arrives in window.__dvlpStorage(granted, blocked) */
        @JavascriptInterface
        fun storageAsk() {
            runOnUiThread {
                try { askStorage.launch(Manifest.permission.WRITE_EXTERNAL_STORAGE) } catch (e: Exception) {
                    Log.e(TAG, "storageAsk", e)
                    webView.evaluateJavascript("window.__dvlpStorage&&window.__dvlpStorage(${storageOk()},false)", null)
                }
            }
        }

        @JavascriptInterface
        fun openAppSettings() {
            runOnUiThread {
                try { startActivity(Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.fromParts("package", packageName, null))) }
                catch (e: Exception) { Log.e(TAG, "openAppSettings", e) }
            }
        }

        @JavascriptInterface
        fun saveBegin(filename: String, mimeHint: String): String {
            return try {
                val name = filename.replace(Regex("[\\\\/:*?\"<>|\\u0000-\\u001f]"), "_").ifBlank { "dvlp.jpg" }
                val mime = mimeFor(name, mimeHint)
                val s: SaveSession
                if (Build.VERSION.SDK_INT >= 29) {
                    val v = ContentValues().apply {
                        put(MediaStore.Images.Media.DISPLAY_NAME, name)
                        put(MediaStore.Images.Media.MIME_TYPE, mime)
                        put(MediaStore.Images.Media.RELATIVE_PATH, "Pictures/DVLP")
                        put(MediaStore.Images.Media.IS_PENDING, 1)
                    }
                    val uri = contentResolver.insert(MediaStore.Images.Media.getContentUri(MediaStore.VOLUME_EXTERNAL_PRIMARY), v)
                        ?: return ""
                    val out = contentResolver.openOutputStream(uri, "w")
                    if (out == null) { contentResolver.delete(uri, null, null); return "" }
                    s = SaveSession(out, uri, null)
                } else {
                    val dir = File(Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_PICTURES), "DVLP")
                    dir.mkdirs()
                    var f = File(dir, name)
                    var k = 1
                    while (f.exists()) { f = File(dir, name.substringBeforeLast('.') + " ($k)." + name.substringAfterLast('.', "jpg")); k++ }
                    s = SaveSession(FileOutputStream(f), null, f)
                }
                val id = UUID.randomUUID().toString()
                synchronized(sessions) { sessions[id] = s }
                id
            } catch (e: Exception) {
                Log.e(TAG, "saveBegin", e); ""
            }
        }

        @JavascriptInterface
        fun saveAppend(id: String, b64: String): Boolean {
            val s = synchronized(sessions) { sessions[id] } ?: return false
            return try { s.out.write(Base64.decode(b64, Base64.DEFAULT)); true }
            catch (e: Exception) { Log.e(TAG, "saveAppend", e); false }
        }

        @JavascriptInterface
        fun saveCommit(id: String): String {
            val s = synchronized(sessions) { sessions.remove(id) } ?: return ""
            return try {
                s.out.flush(); s.out.close()
                if (s.uri != null) {
                    val v = ContentValues().apply { put(MediaStore.Images.Media.IS_PENDING, 0) }
                    contentResolver.update(s.uri, v, null, null)
                    s.uri.toString()
                } else {
                    // a gallery row of its own gives the content:// address at once (Share and Open need it); the scanner then fills in the size and dates
                    val path = s.file!!.absolutePath
                    val uri = try {
                        contentResolver.insert(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, ContentValues().apply {
                            @Suppress("DEPRECATION") put(MediaStore.Images.Media.DATA, path)
                            put(MediaStore.Images.Media.DISPLAY_NAME, s.file.name)
                            put(MediaStore.Images.Media.MIME_TYPE, mimeFor(s.file.name, ""))
                            put(MediaStore.Images.Media.DATE_ADDED, System.currentTimeMillis() / 1000)
                        })
                    } catch (e: Exception) { Log.w(TAG, "gallery row", e); null }
                    MediaScannerConnection.scanFile(this@MainActivity, arrayOf(path), null, null)
                    uri?.toString() ?: path
                }
            } catch (e: Exception) {
                Log.e(TAG, "saveCommit", e); discard(s); ""
            }
        }

        @JavascriptInterface
        fun saveAbort(id: String) {
            val s = synchronized(sessions) { sessions.remove(id) } ?: return
            discard(s)
        }

        @JavascriptInterface
        fun openSaved(uriStr: String): Boolean {
        return try {
            if (!uriStr.startsWith("content:")) return false   // old Android saved to a plain file: no shareable URI
            val u = Uri.parse(uriStr)
            val i = Intent(Intent.ACTION_VIEW).setDataAndType(u, "image/jpeg")
                .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_ACTIVITY_NEW_TASK)
            runOnUiThread { try { startActivity(i) } catch (e: Exception) { Log.e(TAG, "openSaved", e) } }
            true
        } catch (e: Exception) { Log.e(TAG, "openSaved", e); false }
        }

        @JavascriptInterface
        fun shareSaved(uriStr: String, mime: String): Boolean {
        return try {
            if (!uriStr.startsWith("content:")) return false
            val u = Uri.parse(uriStr)
            val i = Intent(Intent.ACTION_SEND).setType(if (mime.isEmpty()) "image/jpeg" else mime)
                .putExtra(Intent.EXTRA_STREAM, u).addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
            runOnUiThread { try { startActivity(Intent.createChooser(i, null).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)) } catch (e: Exception) { Log.e(TAG, "shareSaved", e) } }
            true
        } catch (e: Exception) { Log.e(TAG, "shareSaved", e); false }
        }

        /* the content:// address of a print saved earlier, for sharing from the roll: the stored one if the file is still there, else (prints made before the address was kept) by name in Pictures/DVLP. "" = gone. */
        @JavascriptInterface
        fun findSaved(uriStr: String, name: String): String {
            return try {
                val col = arrayOf(MediaStore.Images.Media._ID)
                if (uriStr.startsWith("content:")) {
                    val there = contentResolver.query(Uri.parse(uriStr), col, null, null, null)?.use { it.moveToFirst() } ?: false
                    return if (there) uriStr else ""
                }
                if (name.isEmpty() || !storageOk()) return ""
                val base = MediaStore.Images.Media.EXTERNAL_CONTENT_URI
                @Suppress("DEPRECATION")
                val path = if (Build.VERSION.SDK_INT >= 29) MediaStore.Images.Media.RELATIVE_PATH else MediaStore.Images.Media.DATA
                contentResolver.query(base, col, "${MediaStore.Images.Media.DISPLAY_NAME}=? AND $path LIKE ?", arrayOf(name, "%Pictures/DVLP/%"), "${MediaStore.Images.Media.DATE_ADDED} DESC")
                    ?.use { if (it.moveToFirst()) ContentUris.withAppendedId(base, it.getLong(0)).toString() else "" } ?: ""
            } catch (e: Exception) { Log.e(TAG, "findSaved", e); "" }
        }

        /* several slides of one print, as a JSON array of content:// addresses */
        @JavascriptInterface
        fun shareSavedAll(urisJson: String): Boolean {
            return try {
                val a = JSONArray(urisJson)
                val uris = ArrayList<Uri>()
                for (i in 0 until a.length()) a.getString(i).let { if (it.startsWith("content:")) uris.add(Uri.parse(it)) }
                if (uris.isEmpty()) return false
                val clip = ClipData.newRawUri(null, uris[0]).apply { for (u in uris.drop(1)) addItem(ClipData.Item(u)) }
                val i = Intent(Intent.ACTION_SEND_MULTIPLE).setType("image/jpeg").putParcelableArrayListExtra(Intent.EXTRA_STREAM, uris)
                    .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
                i.clipData = clip
                runOnUiThread { try { startActivity(Intent.createChooser(i, null)) } catch (e: Exception) { Log.e(TAG, "shareSavedAll", e) } }
                true
            } catch (e: Exception) { Log.e(TAG, "shareSavedAll", e); false }
        }

        private fun discard(s: SaveSession) {
            try { s.out.close() } catch (e: Exception) {}
            try { if (s.uri != null) contentResolver.delete(s.uri, null, null) else s.file?.delete() } catch (e: Exception) {}
        }

        private fun mimeFor(name: String, hint: String): String = when (name.substringAfterLast('.', "").lowercase()) {
            "jpg", "jpeg" -> "image/jpeg"
            "png" -> "image/png"
            "webp" -> "image/webp"
            else -> if (hint.startsWith("image/")) hint else "image/jpeg"
        }
    }

    companion object {
        private const val TAG = "DVLP"
        private const val GALLERY_MAX = 36   // same as BATCH_MAX in the page
        private const val HOST = "appassets.androidplatform.net"
        private const val EXTRA_HANDLED = "com.eladkaufman.dvlp.HANDLED"
    }
}
