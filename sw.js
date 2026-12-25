// Erst Netz (damit neue Versionen ankommen), sonst der Zwischenspeicher.
const CACHE = 'tatenburg-5';
const FILES = ['./', 'index.html', 'style.css', 'manifest.webmanifest', 'icon-180.png', 'icon-512.png', 'src/ui.js', 'src/game.js', 'src/turm.js', 'src/tiefe.js', 'src/data.js', 'src/art.js'];
const reihe = (n, k) => Array.from({ length: k }, (_, i) => `${n}-${i + 1}`);
FILES.push(...['karte', ...reihe('ebene', 8), 'buehne', 'geruest', ...['burg', 'mine', 'halle', 'wald', 'hof', 'kaserne'].flatMap(b => reihe(b, 4)), ...reihe('gegner', 12),
  ...['frida', 'bodo', 'selma', 'anton', 'yara', 'theo'].map(h => `held-${h}`),
  ...['gold', 'holz', 'korn', 'siegel', 'speer', 'bogen', 'reiter', 'bewegung', 'kontakt', 'haushalt', 'draussen', 'ruhe', 'taten', 'sanduhr'].map(i => `i-${i}`)].map(n => `bilder/${n}.webp`));
self.addEventListener('install', e => e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES)).then(() => self.skipWaiting())));
self.addEventListener('activate', e => e.waitUntil(caches.keys().then(k => Promise.all(k.filter(n => n.startsWith('tatenburg-') && n !== CACHE).map(n => caches.delete(n)))).then(() => self.clients.claim())));
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET') return;
  e.respondWith((async () => {
    const c = await caches.open(CACHE);
    try {
      const r = await fetch(e.request, { signal: AbortSignal.timeout(4000) });
      if (r.ok || r.type === 'opaque') e.waitUntil(c.put(e.request, r.clone()));
      return r;
    } catch { return (await c.match(e.request, { ignoreSearch: e.request.mode === 'navigate' })) ?? Response.error(); }
  })());
});
