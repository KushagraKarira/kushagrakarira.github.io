const CACHE_NAME = 'site-cache-v12';
const STATIC_EXTENSIONS = /\.(?:css|js|csv|json|svg|png|jpg|jpeg|gif|webp|ico|woff2?|webmanifest)$/i;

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
  '/Tools/fx-rates.json',
  '/Tools/metar.json',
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
  '/images/icons/lock.svg',
  '/vendor/fonts/inter-latin.woff2',
  '/vendor/fonts/inter-latin-ext.woff2',
  '/vendor/pdf-lib.min.js',
  '/vendor/pdf.min.js',
  '/vendor/pdf.worker.min.js',
  '/vendor/marked.min.js',
  '/vendor/purify.min.js',
  '/vendor/qrcode.min.js'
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
      .then(cache => Promise.allSettled(
        // Bypass 1-year HTTP cache headers so newly installed SW always caches fresh files.
        PRECACHE_URLS.map(url => cache.add(new Request(url, { cache: 'no-cache' })))
      ))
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
  if (url.origin !== self.location.origin) return;

  // Cache-first for version-pinned self-hosted libraries in /vendor/
  if (url.pathname.startsWith('/vendor/')) {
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
