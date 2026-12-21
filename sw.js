// Dead Zone: Haven — offline cache (bump VERSION when you update files)
const VERSION = 'dzh-v12';
const FILES = ['./', './index.html', './css/style.css', './manifest.json', './icons/icon.svg',
  './js/util.js', './js/data.js', './js/audio.js', './js/world.js', './js/entities.js', './js/ai.js', './js/base.js', './js/missions.js', './js/battle.js',
  './js/dlc.js', './js/save.js', './js/input.js', './js/render.js', './js/pixel.js', './js/renderpx.js', './assets/pack/pack-data.js', './js/pack.js', './js/lib/three.min.js', './js/lib/post.js', './js/lib/gltf.js', './js/render3d.js', './js/humans.js', './assets/humans/humans.json', './js/net.js', './js/ui.js', './js/game.js', './js/main.js', './dlc/harbor-outbreak.js'];
self.addEventListener('install', (e) => { e.waitUntil(caches.open(VERSION).then((c) => c.addAll(FILES)).then(() => self.skipWaiting())); });
self.addEventListener('activate', (e) => { e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== VERSION).map((k) => caches.delete(k)))).then(() => self.clients.claim())); });
self.addEventListener('fetch', (e) => {
  if (e.request.method !== 'GET' || new URL(e.request.url).origin !== location.origin) return;
  // network first so updates arrive, cache as fallback for offline play
  e.respondWith(fetch(e.request).then((r) => { const copy = r.clone(); caches.open(VERSION).then((c) => c.put(e.request, copy)); return r; }).catch(() => caches.match(e.request)));
});
