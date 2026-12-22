const CACHE_NAME = 'site-cache-v5';
const STATIC_EXTENSIONS = /\.(?:css|js|svg|png|jpg|jpeg|gif|webp|ico|woff2?|webmanifest)$/i;
const PRECACHE_URLS = [
  '/',
  '/index.html',
  '/about',
  '/Blog',
  '/Poems',
  '/Gallery',
  '/ragnarok',
  '/style.css',
  '/header.js',
  '/favicon.svg',
  '/icon.png',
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

self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then(cache => Promise.allSettled(PRECACHE_URLS.map(url => cache.add(url))))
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
  if (url.origin !== self.location.origin) return;

  const isHtml = request.mode === 'navigate' || (request.headers.get('accept') || '').includes('text/html');
  const isStaticAsset = STATIC_EXTENSIONS.test(url.pathname);

  if (isHtml) {
    event.respondWith(
      fetch(request)
        .then(networkResponse => {
          if (networkResponse.ok) {
            const cloned = networkResponse.clone();
            event.waitUntil(caches.open(CACHE_NAME).then(cache => cache.put(request, cloned)));
          }
          return networkResponse;
        })
        .catch(async () => (await caches.match(request)) || (await caches.match('/')))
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
