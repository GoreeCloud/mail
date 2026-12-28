// Keeps the app itself, so that it opens without a connection. SPDX-License-Identifier: Apache-2.0
//
// Only the files of the app are kept. Mail, codes, names, sign-in pages and every answer of the service always come from the server and
// are never put here. All files of one version come together or not at all, and an older version is gone when a new one starts.
const VERSION = 'BUILD', FILES = LIST, NAME = `mail-${VERSION}`;

self.addEventListener('install', (e) => e.waitUntil(caches.open(NAME).then((c) => c.addAll(FILES.map((f) => new Request(f, { cache: 'reload', credentials: 'omit' }))))));
self.addEventListener('activate', (e) => e.waitUntil(caches.keys().then((all) => Promise.all(all.filter((n) => n !== NAME).map((n) => caches.delete(n)))).then(() => self.clients.claim())));
self.addEventListener('message', (e) => { if (e.data === 'go') self.skipWaiting(); });
self.addEventListener('fetch', (e) => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.origin !== location.origin) return;
  if (FILES.includes(u.pathname) && u.pathname !== '/') { e.respondWith(caches.open(NAME).then((c) => c.match(u.pathname)).then((r) => r || fetch(e.request))); return; }
  // Pages of the app are all the same file. The ways in and out belong to the server.
  if (e.request.mode === 'navigate' && !/^\/(api|in|out|signed-in|ended|health|\.well-known)(\/|$)/.test(u.pathname)) e.respondWith(caches.open(NAME).then((c) => c.match('/')).then((r) => r || fetch(e.request)));
});
