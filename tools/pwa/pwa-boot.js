/* DVLP PWA bootstrap: flag, download-save shim, install prompt capture, service worker, share-target pickup. */
(function () {
  'use strict';
  window.DVLP_PWA = true;

  /* ---- install prompt: keep the event, the page decides when to show the link ---- */
  window.addEventListener('beforeinstallprompt', function (e) {
    e.preventDefault();
    window.__dvlpInstallEvt = e;
    window.dispatchEvent(new Event('dvlp-install-ready'));
  });

  /* ---- saving: normal download (Android Chrome puts it in Downloads) ---- */
  function save(o) {
    return new Promise(function (resolve, reject) {
      try {
        var data = o.data instanceof Blob ? o.data : new Blob([o.data]);
        var url = URL.createObjectURL(data), a = document.createElement('a');
        a.href = url; a.download = o.filename; a.rel = 'noopener'; a.style.display = 'none';
        document.body.appendChild(a); a.click();
        setTimeout(function () { a.remove(); URL.revokeObjectURL(url); }, 60000);
        resolve({ filename: o.filename, where: 'downloads' });
      } catch (e) { reject(e); }
    });
  }
  window.claude = { use: async function (n) { return n === 'downloads' ? { save: save } : null; } };

  /* ---- service worker + update notice ---- */
  function notice(text, btn, fn) {
    var d = document.createElement('div');
    d.setAttribute('role', 'status'); d.dir = (window.FL && FL.lang === 'en') ? 'ltr' : 'rtl';
    d.style.cssText = 'position:fixed;left:12px;right:12px;bottom:calc(14px + env(safe-area-inset-bottom,0px));z-index:99999;display:flex;align-items:center;justify-content:space-between;gap:12px;padding:10px 14px;border-radius:12px;background:#1a1512;color:#f1e8dc;border:1px solid #3a2f28;font:500 14px/1.4 "IBM Plex Sans Hebrew",system-ui,sans-serif;box-shadow:0 6px 24px rgba(0,0,0,.5)';
    var s = document.createElement('span'); s.textContent = text; d.appendChild(s);
    var b = document.createElement('button'); b.type = 'button'; b.textContent = btn;
    b.style.cssText = 'min-height:36px;padding:0 14px;border:0;border-radius:18px;background:#ff5a2e;color:#0d0b0a;font:inherit;font-weight:700';
    b.onclick = fn; d.appendChild(b); document.body.appendChild(d);
  }
  if ('serviceWorker' in navigator) {
    var hadController = !!navigator.serviceWorker.controller, shown = false;
    navigator.serviceWorker.addEventListener('controllerchange', function () {
      // a new version took over: the page in memory is the old one, offer a refresh (never auto-reload mid-edit)
      if (!hadController) { hadController = true; return; }
      if (shown) return; shown = true;
      var T = function (k, d) { return (window.FL && FL.t) ? FL.t(k) : d; };
      notice(T('pwa.update', 'A new version is available'), T('pwa.reload', 'Refresh'), function () { location.reload(); });
    });
    window.addEventListener('load', function () {
      navigator.serviceWorker.register('sw.js', { scope: './' }).catch(function (e) { console.warn('sw register failed', e); });
    });
  }

  /* ---- files shared to the installed app (service worker stored them in the cache) ---- */
  async function pickShared() {
    var q = new URLSearchParams(location.search);
    if (q.get('shared') !== '1') return;
    try { history.replaceState(null, '', location.pathname); } catch (e) {}
    var files = [];
    try {
      var c = await caches.open('dvlp-share'), keys = await c.keys();
      keys.sort(function (a, b) { return a.url < b.url ? -1 : 1; });
      for (var i = 0; i < keys.length; i++) {
        var r = await c.match(keys[i]);
        files.push(new File([await r.blob()], decodeURIComponent(r.headers.get('x-name') || 'photo'), { type: r.headers.get('content-type') || '' }));
        await c.delete(keys[i]);
      }
    } catch (e) { console.warn('share pickup failed', e); }
    if (!files.length) return;
    for (var t = 0; t < 200 && !(window.DVLP_ready && window.DVLP_openFiles); t++) await new Promise(function (r) { setTimeout(r, 100); });
    if (window.DVLP_openFiles) window.DVLP_openFiles(files);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', pickShared); else pickShared();
})();
