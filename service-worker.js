const CACHE_NAME = 'site-cache-v10';
const STATIC_EXTENSIONS = /\.(?:css|js|svg|png|jpg|jpeg|gif|webp|ico|woff2?|webmanifest)$/i;
const TRUSTED_CDNS = new Set(['cdn.jsdelivr.net', 'cdnjs.cloudflare.com']);

const PRECACHE_URLS = [
  '/',
  '/index.html',
  '/home',
  '/MD',
  '/PDF',
  '/Phinance/',
  '/Phinance/balance-sheet',
  '/Phinance/new',
  '/Phinance/stoks',
  '/Phinance/moni',
  '/Phinance/UPI',
  '/ChatLinker/',
  '/about',
  '/Blog',
  '/Poems',
  '/Gallery',
  '/ragnarok',
  '/style.css',
  '/header.js',
  '/favicon.svg',
  '/icon.svg',
  '/icon.png',
  '/icon-maskable.png',
  '/apple-touch-icon.png',
  '/manifest.webmanifest',
  '/images/icons/home.svg',
  '/images/icons/pen.svg',
  '/images/icons/blog.svg',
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

self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then(cache => Promise.allSettled([
        ...PRECACHE_URLS.map(url => cache.add(url)),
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

  const url = new URL(request.url);

  // Cache-first for version-pinned CDN libraries used by /MD, /PDF, and /Phinance/UPI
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

  if (isHtml) {
    event.respondWith(
      fetch(request)
        .then(networkResponse => {
          if (networkResponse.ok) {
            const cloned = networkResponse.clone();
            // Store clean path without query string so /PDF?from=md caches cleanly under /PDF
            const cacheKey = url.search ? new Request(url.origin + url.pathname) : request;
            event.waitUntil(caches.open(CACHE_NAME).then(cache => cache.put(cacheKey, cloned)));
          }
          return networkResponse;
        })
        .catch(async () =>
          (await caches.match(request, { ignoreSearch: true })) ||
          (await caches.match('/'))
        )
    );
    return;
  }

  if (isStaticAsset) {
    event.respondWith(
      caches.match(request).then(cached => {
        const networkFetch = fetch(request)
          .then(networkResponse => {
            if (networkResponse.ok) {
              const cloned = networkResponse.clone();
              event.waitUntil(caches.open(CACHE_NAME).then(cache => cache.put(request, cloned)));
            }
            return networkResponse;
          })
          .catch(() => cached);
        return cached || networkFetch;
      })
    );
  }
});
