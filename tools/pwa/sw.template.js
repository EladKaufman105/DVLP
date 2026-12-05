/* DVLP service worker. __VERSION__ and __FILES__ are filled in by tools/build-pwa.sh. */
const VERSION = '__VERSION__';
const CACHE = 'dvlp-' + VERSION;
const SHARE = 'dvlp-share';
const FILES = __FILES__;

self.addEventListener('install', (e) => {
  e.waitUntil((async () => {
    const c = await caches.open(CACHE);
    await c.addAll(FILES.map((f) => new Request(f, { cache: 'reload' })));
    await self.skipWaiting();
  })());
});

self.addEventListener('activate', (e) => {
  e.waitUntil((async () => {
    for (const k of await caches.keys()) if (k.startsWith('dvlp-') && k !== CACHE && k !== SHARE) await caches.delete(k);
    await self.clients.claim();
  })());
});

const IMG = /\.(jpe?g|png|webp|heic|heif|dng|cr2|cr3|nef|arw|raf|orf|rw2)$/i;

async function handleShare(req) {
  const home = new URL('./', self.registration.scope);
  try {
    const fd = await req.formData();
    const files = fd.getAll('photos').filter((f) => f && typeof f !== 'string' && f.size > 0);
    const c = await caches.open(SHARE);
    for (const k of await c.keys()) await c.delete(k);
    let i = 0;
    for (const f of files.slice(0, 12)) {
      const name = f.name || ('photo-' + (i + 1));
      await c.put(new Request(new URL('f/' + String(i++).padStart(3, '0'), home).href), new Response(f, {
        headers: { 'content-type': f.type || (IMG.test(name) ? 'application/octet-stream' : 'image/jpeg'), 'x-name': encodeURIComponent(name) },
      }));
    }
    home.search = files.length ? '?shared=1' : '';
  } catch (err) { /* fall through: just open the app */ }
  return Response.redirect(home.href, 303);
}

self.addEventListener('fetch', (e) => {
  const req = e.request, url = new URL(req.url);
  if (url.origin !== location.origin) return;
  if (req.method === 'POST' && url.pathname === new URL('share-target', self.registration.scope).pathname) {
    e.respondWith(handleShare(req)); return;
  }
  if (req.method !== 'GET') return;
  e.respondWith((async () => {
    const hit = await caches.match(req, { ignoreSearch: req.mode === 'navigate' });
    if (hit) return hit;
    if (req.mode === 'navigate') {
      const home = await caches.match(new URL('./', self.registration.scope).href, { ignoreSearch: true });
      if (home) return home;
    }
    try { return await fetch(req); } catch (err) { return new Response('offline', { status: 503, statusText: 'offline' }); }
  })());
});
