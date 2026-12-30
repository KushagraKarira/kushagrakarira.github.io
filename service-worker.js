const CACHE_NAME = 'site-cache-v9';
const STATIC_EXTENSIONS = /\.(?:css|js|csv|svg|png|jpg|jpeg|gif|webp|ico|woff2?|webmanifest)$/i;
const TRUSTED_CDNS = new Set(['cdn.jsdelivr.net', 'cdnjs.cloudflare.com']);

const PRECACHE_URLS = [
  '/',
  '/index.html',
  '/Tools',
  '/Tools/home',
  '/Tools/MD',
  '/Tools/PDF',
  '/Tools/balance-sheet',
  '/Tools/new',
  '/Tools/stoks',
  '/Tools/moni',
  '/Tools/UPI',
  '/Tools/ChatLinker',
  '/Tools/icao.csv',
  '/about',
  '/Blog',
  '/Gallery',
  '/style.css',
  '/header.js',
  '/images/favicon.svg',
  '/images/icon.svg',
  '/images/icon-192.png',
  '/images/icon.png',
  '/images/apple-touch-icon.png',
  '/manifest.webmanifest',
  '/images/icons/home.svg',
  '/images/icons/pen.svg',
  '/images/icons/tools.svg',
  '/images/icons/grid.svg',
  '/images/icons/mail.svg',
  '/images/icons/github.svg',
  '/images/icons/mastodon.svg',
  '/images/icons/calendar.svg',
  '/images/icons/monero.svg',
  '/images/icons/lock.svg'
];

const CDN_PRECACHE_URLS = [
  'https://cdn.jsdelivr.net/npm/pdf-lib@1.17.1/dist/pdf-lib.min.js',
  'https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.min.js',
  'https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js',
  'https://cdnjs.cloudflare.com/ajax/libs/marked/4.3.0/marked.min.js',
  'https://cdnjs.cloudflare.com/ajax/libs/dompurify/3.1.6/purify.min.js',
  'https://cdnjs.cloudflare.com/ajax/libs/html2pdf.js/0.10.1/html2pdf.bundle.min.js',
  'https://cdn.jsdelivr.net/npm/easyqrcodejs@4.4.0/dist/easy.qrcode.min.js'
];

// Cache entries in CacheStorage have no expiry TTL, so once saved they persist
// indefinitely for offline / unreachable fallback until replaced by a newer response.
async function networkFirst(request, { cacheKey = request, fetchInit = null, fallbackUrl = null } = {}) {
  try {
    const networkResponse = fetchInit ? await fetch(request, fetchInit) : await fetch(request);
    if (networkResponse.ok) {
      if (!networkResponse.redirected) {
        const cloned = networkResponse.clone();
        const cache = await caches.open(CACHE_NAME);
        await cache.put(cacheKey, cloned);
      }
      return networkResponse;
    }
    // On server outage (5xx), prefer the last good cached copy if available.
    if (networkResponse.status >= 500) {
      const cached =
        (await caches.match(cacheKey, { ignoreSearch: true })) ||
        (fallbackUrl ? await caches.match(fallbackUrl) : null);
      if (cached) return cached;
    }
    return networkResponse;
  } catch {
    return (
      (await caches.match(cacheKey, { ignoreSearch: true })) ||
      (fallbackUrl ? await caches.match(fallbackUrl) : null) ||
      Response.error()
    );
  }
}

self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then(cache => Promise.allSettled([
        // Bypass 1-year HTTP cache headers so newly installed SW always caches fresh files.
        ...PRECACHE_URLS.map(url => cache.add(new Request(url, { cache: 'no-cache' }))),
        ...CDN_PRECACHE_URLS.map(url => cache.add(new Request(url, { mode: 'cors' })))
      ]))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys.filter(key => key !== CACHE_NAME).map(key => caches.delete(key))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', event => {
  const { request } = event;
  if (request.method !== 'GET') return;
  if (request.cache === 'only-if-cached' && request.mode !== 'same-origin') return;

  const url = new URL(request.url);

  // Cache-first for immutable, version-pinned CDN libraries used by /Tools/MD, /Tools/PDF, and /Tools/UPI
  if (TRUSTED_CDNS.has(url.hostname)) {
    event.respondWith(
      caches.match(request).then(cached => {
        if (cached) return cached;
        return fetch(request).then(networkResponse => {
          if (networkResponse.ok) {
            const cloned = networkResponse.clone();
            event.waitUntil(caches.open(CACHE_NAME).then(cache => cache.put(request, cloned)));
          }
          return networkResponse;
        });
      })
    );
    return;
  }

  if (url.origin !== self.location.origin) return;

  const isHtml = request.mode === 'navigate' || (request.headers.get('accept') || '').includes('text/html');
  const isStaticAsset = STATIC_EXTENSIONS.test(url.pathname);

  // Online-first for all same-origin HTML pages, with persistent offline fallback.
  if (isHtml) {
    // Store clean path without query string so /Tools/PDF?from=md caches cleanly under /Tools/PDF
    const cacheKey = url.search ? new Request(url.origin + url.pathname) : request;
    event.respondWith(
      networkFirst(request, {
        cacheKey,
        fetchInit: { cache: 'no-cache' },
        fallbackUrl: '/'
      })
    );
    return;
  }

  // Online-first for same-origin static assets (CSS, JS, SVG, PNG, manifest) so updates
  // apply immediately online while still keeping the last good copy indefinitely offline.
  if (isStaticAsset) {
    event.respondWith(
      networkFirst(request, {
        cacheKey: request,
        fetchInit: { cache: 'no-cache', credentials: 'same-origin' }
      })
    );
  }
});
