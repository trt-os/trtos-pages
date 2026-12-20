// GitHub Pages cannot send the cross-origin isolation headers the kernel needs, so this worker adds them to every
// same-origin response and answers the site root with the unmodified boot/index.html.
const ROOT = self.registration.scope, BOOT = new URL('boot/index.html', ROOT).href;

self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));

self.addEventListener('fetch', e => {
  const req = e.request, url = new URL(req.url), page = url.origin + url.pathname;
  if (url.origin !== location.origin) return;
  if (req.cache === 'only-if-cached' && req.mode !== 'same-origin') return;
  const home = req.mode === 'navigate' && (page === ROOT || page === ROOT + 'index.html');
  e.respondWith((async () => {
    const res = await fetch(home ? BOOT : req);
    if (res.status === 0 || res.type === 'opaqueredirect') return res;
    const headers = new Headers(res.headers);
    headers.set('Cross-Origin-Opener-Policy', 'same-origin');
    headers.set('Cross-Origin-Embedder-Policy', 'require-corp');
    return new Response(res.body, { status: res.status, statusText: res.statusText, headers });
  })());
});
