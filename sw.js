// Dead Zone: Haven — offline play.
// The whole game is one file. It is kept on the device and opened from there, so it starts with no signal.
// When there is a connection it checks for a newer version in the background and tells the game when one is saved.
const CACHE = 'dzh-offline-2';
const ROOT = new URL('./', self.location).href, GAME = ROOT + 'index.html', TAG = ROOT + '__tag';
const EXTRA = ['manifest.json', 'heart-180.png', 'heart-192.png', 'heart-512.png', 'heart-mask-512.png'].map((f) => ROOT + f);
const tagOf = (r) => (r.headers.get('etag') || r.headers.get('last-modified') || '').replace(/^W\//, '');
const isGame = (r) => r.ok && /html/.test(r.headers.get('content-type') || '');
const tell = async (m) => (await self.clients.matchAll({ includeUncontrolled: true })).forEach((c) => c.postMessage(m));

self.addEventListener('install', (e) => e.waitUntil((async () => {
  const c = await caches.open(CACHE);
  const r = await fetch(GAME); if (!isGame(r)) throw new Error('game file not found');
  const tag = tagOf(r); await c.put(GAME, r); await c.put(TAG, new Response(tag));
  await Promise.all(EXTRA.map((f) => c.add(f).catch(() => {}))); // a missing icon must not stop offline play
  await self.skipWaiting();
})()));

self.addEventListener('activate', (e) => e.waitUntil((async () => {
  for (const k of await caches.keys()) if (/^dzh-/.test(k) && k !== CACHE) await caches.delete(k);
  await self.clients.claim(); await tell({ dz: 'offline-ready' });
})()));

let busy = null;
const hash = async (b) => Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', b))).join();
async function check() {
  try {
    const c = await caches.open(CACHE), head = await fetch(GAME, { method: 'HEAD', cache: 'no-store' });
    if (!isGame(head)) return;
    const tag = tagOf(head), old = await c.match(TAG), had = await c.match(GAME);
    if (had && old && tag && (await old.text()) === tag) return;
    const r = await fetch(GAME, { cache: 'reload' }); if (!isGame(r)) return;
    const buf = await r.arrayBuffer(); // the full file has to arrive before it replaces the old one
    const same = had && (await hash(buf)) === (await hash(await had.arrayBuffer()));
    if (!same) await c.put(GAME, new Response(buf, { headers: { 'content-type': 'text/html; charset=utf-8' } }));
    await c.put(TAG, new Response(tag));
    if (had && !same) await tell({ dz: 'update-ready' });
  } catch (e) { /* no signal: keep the saved copy */ }
}

self.addEventListener('fetch', (e) => {
  const q = e.request; if (q.method !== 'GET' || !q.url.startsWith(ROOT)) return;
  const url = q.url.split(/[?#]/)[0];
  if (url === ROOT || url === GAME) {
    if (q.mode === 'navigate') e.waitUntil(busy = busy || check().finally(() => { busy = null; }));
    e.respondWith(caches.open(CACHE).then((c) => c.match(GAME)).then((r) => r || fetch(q)));
  } else if (url === EXTRA[0]) e.respondWith(fetch(q).then((r) => { if (r.ok) { const k = r.clone(); caches.open(CACHE).then((c) => c.put(url, k)); } return r; }).catch(() => caches.open(CACHE).then((c) => c.match(url)))); // the app name and icon may change
  else if (EXTRA.includes(url)) e.respondWith(caches.open(CACHE).then((c) => c.match(url)).then((r) => r || fetch(q)));
});
