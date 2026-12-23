/* DVLP native shim: runs at document start inside the WebView (origin https://appassets.androidplatform.net). */
(function () {
  if (window.__dvlpShim || typeof DVLPNative === 'undefined') return;
  window.__dvlpShim = true;

  /* Blob.arrayBuffer() is missing before Chromium 76; opening a RAW and writing EXIF both use it */
  if (!Blob.prototype.arrayBuffer) Blob.prototype.arrayBuffer = function () { return new Response(this).arrayBuffer(); };

  /* ---- safe-area insets (CSS px), the page reads --dv-sa-* next to env(safe-area-inset-*) ---- */
  var cur = null;
  function applyInsets() {
    var de = document.documentElement;
    if (!de || !cur) return false;
    var st = de.style;
    st.setProperty('--dv-sa-top', cur[0] + 'px');
    st.setProperty('--dv-sa-right', cur[1] + 'px');
    st.setProperty('--dv-sa-bottom', cur[2] + 'px');
    st.setProperty('--dv-sa-left', cur[3] + 'px');
    return true;
  }
  window.__dvlpInsets = function (t, r, b, l) {
    cur = [t, r, b, l];
    if (!applyInsets()) { // <html> does not exist yet at document start
      var mo = new MutationObserver(function () { if (applyInsets()) mo.disconnect(); });
      mo.observe(document, { childList: true });
    }
  };
  try { var i = JSON.parse(DVLPNative.insets()); window.__dvlpInsets(i.t, i.r, i.b, i.l); } catch (e) {}

  /* ---- saving: window.claude.use('downloads').save({filename, data: Blob}) -> Pictures/DVLP via MediaStore ---- */
  var CHUNK = 3 * 512 * 1024; // 1.5 MB raw -> 2 MB base64 per bridge call
  function readChunk(blob, off) {
    return new Promise(function (res, rej) {
      var fr = new FileReader();
      fr.onload = function () { var s = String(fr.result); res(s.slice(s.indexOf(',') + 1)); };
      fr.onerror = function () { rej(fr.error || new Error('read failed')); };
      fr.readAsDataURL(blob.slice(off, Math.min(off + CHUNK, blob.size)));
    });
  }
  /* Android 8 / 9: the storage permission is asked for the first time a photo is saved. A refusal throws an error with code 'storage' (blocked = the system will not ask again). */
  var asking = null;
  function storage() {
    if (typeof DVLPNative.storageReady !== 'function' || DVLPNative.storageReady()) return Promise.resolve();
    if (!asking) {
      asking = new Promise(function (res, rej) {
        window.__dvlpStorage = function (ok, blocked) {
          asking = null;
          if (ok) { res(); return; }
          var e = new Error('no storage permission'); e.code = 'storage'; e.blocked = !!blocked; rej(e);
        };
      });
      DVLPNative.storageAsk();
    }
    return asking;
  }
  async function save(opts) {
    var filename = opts && opts.filename, data = opts && opts.data;
    if (!filename || !data) throw new Error('bad save arguments');
    if (!(data instanceof Blob)) data = new Blob([data]);
    await storage();
    var id = DVLPNative.saveBegin(String(filename), data.type || '');
    if (!id) throw new Error('save failed: cannot create file');
    try {
      for (var off = 0; off < data.size; off += CHUNK) {
        var b64 = await readChunk(data, off);
        if (!DVLPNative.saveAppend(id, b64)) throw new Error('save failed: write error');
      }
      var uri = DVLPNative.saveCommit(id);
      id = null;
      if (!uri) throw new Error('save failed: commit error');
      return { filename: filename, uri: uri };
    } finally {
      if (id) { try { DVLPNative.saveAbort(id); } catch (e) {} }
    }
  }
  window.claude = {
    use: async function (name) { return name === 'downloads' ? { save: save } : null; }
  };

  /* ---- files shared from other apps: native keeps a list, the page pulls it and opens it ---- */
  var delivering = false;
  window.__dvlpDeliver = async function () {
    if (typeof window.DVLP_openFiles !== 'function') return false;
    if (delivering) return true;
    delivering = true;
    try {
      var j = DVLPNative.takePending();
      if (!j) return true;
      var items = JSON.parse(j), files = [];
      for (var k = 0; k < items.length; k++) {
        try {
          var r = await fetch(items[k].url);
          if (!r.ok) continue;
          var b = await r.blob();
          files.push(new File([b], items[k].name, { type: items[k].type || b.type }));
        } catch (e) { console.warn('shared file failed', e); }
      }
      if (files.length) window.DVLP_openFiles(files);
    } finally { delivering = false; }
    return true;
  };
  var tries = 0;
  (function wait() {
    if (typeof window.DVLP_openFiles === 'function') { window.__dvlpDeliver(); return; }
    if (++tries < 100) setTimeout(wait, 150);
  })();
})();
