// RoadGuard service worker: keeps the app usable offline.
const APP = 'pr-app-v25', TILES = 'pr-tiles-v3', SAVED = 'pr-saved-v1', MAX_TILES = 1500;
// TILES = pieces you happened to look at (oldest trimmed past 1500, about 90 MB)
// SAVED = pieces from "Save map" / "Save whole district" (never trimmed; written by the page)
const SHELL = ['./', './index.html', './manifest.json', './icon-192.png', './icon-512.png', './icon-180.png', './base-data.js',
  'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css',
  'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(APP).then(c => Promise.all(SHELL.map(u => c.add(u).catch(() => null)))).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => e.waitUntil(   // drop old caches (v1 tiles may carry the CARTO watermark)
  caches.keys().then(ks => Promise.all(ks.filter(k => k !== APP && k !== TILES && k !== SAVED).map(k => caches.delete(k)))).then(() => self.clients.claim())));

async function trimTiles(){
  const c = await caches.open(TILES), keys = await c.keys();
  for(let i = 0; i < keys.length - MAX_TILES; i++) await c.delete(keys[i]);
}

self.addEventListener('fetch', e => {
  const url = e.request.url;
  if(e.request.method !== 'GET') return;
  // Map tiles: saved as you view them, then served from the phone when offline.
  if(url.includes('tile.openstreetmap.org') || url.includes('basemaps.cartocdn.com') || url.includes('arcgisonline.com')){
    // network first (fresh, and never stuck on a bad saved copy); saved copy only when offline
    const browsing = e.request.destination === 'image';   // map shown on screen; "Save" downloads store themselves in SAVED
    e.respondWith(fetch(e.request).then(r => {
      if(r.ok && browsing){ const copy = r.clone();   // copy now, before the page reads the original
        e.waitUntil(caches.open(TILES).then(c => c.put(e.request, copy)).then(trimTiles).catch(() => {})); }
      return r;
    }).catch(async () => {
      for(const name of [SAVED, TILES]){ const hit = await (await caches.open(name)).match(e.request.url, {ignoreVary:true, ignoreSearch:false}); if(hit) return hit; }
      return Response.error();
    }));
    return;
  }
  // App files: network first, fall back to the saved copy when offline.
  e.respondWith(fetch(e.request).then(r => {
    if(r.ok && (url.startsWith(self.location.origin) || url.includes('cdnjs'))){ const copy = r.clone(); e.waitUntil(caches.open(APP).then(c => c.put(e.request, copy)).catch(() => {})); }
    return r;
  }).catch(() => caches.match(e.request)));
});
