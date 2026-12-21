#!/usr/bin/env python3
"""
Dead Zone: Haven — single-file HTML builder.

Packs the whole game (code, styles, DLC and the realistic human models) into ONE .html file
that runs by just opening it — no server, no internet. Character models are stored as a
gzip archive inside the page and unpacked by the browser at start-up.

Usage:  python3 tools/build_demo.py [out.html] [--tex 512]
Requires: Pillow.
"""
import base64, gzip, io, json, os, re, sys
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
args = [a for a in sys.argv[1:] if not a.startswith('--')]
OUT = args[0] if args else os.path.join(ROOT, 'dead-zone-haven-demo.html')
TEX = int(sys.argv[sys.argv.index('--tex') + 1]) if '--tex' in sys.argv else 512
HUM = os.path.join(ROOT, 'assets', 'humans')

def read(p): return open(os.path.join(ROOT, p), encoding='utf-8').read()

# ---- 1. asset archive (index + concatenated files), gzip, base64
files = []
files.append(('humans.json', open(os.path.join(HUM, 'humans.json'), 'rb').read(), 'application/json'))
for fn in sorted(os.listdir(HUM)):
    if fn.endswith('.glb'): files.append((fn, open(os.path.join(HUM, fn), 'rb').read(), 'model/gltf-binary'))
for fn in sorted(os.listdir(os.path.join(HUM, 'tex'))):
    path = os.path.join(HUM, 'tex', fn); im = Image.open(path)
    limit = TEX * 2 if fn.startswith('skin_') else (TEX // 2 if '_normal' in fn else TEX)  # faces keep more detail
    if max(im.size) > limit: im = im.resize((limit, limit), Image.LANCZOS)
    buf = io.BytesIO()
    if fn.endswith('.png'): im.save(buf, 'PNG', optimize=True); mime = 'image/png'
    else: im.convert('RGB').save(buf, 'JPEG', quality=80, optimize=True); mime = 'image/jpeg'
    files.append(('tex/' + fn, buf.getvalue(), mime))
index, blob, off = [], bytearray(), 0
PACK = os.path.join(ROOT, 'assets', 'pack')  # optional sprite pack (private builds only)
if os.path.exists(os.path.join(PACK, 'atlas.png')) and '--no-pack' not in sys.argv:
    files.append(('pack/atlas.json', open(os.path.join(PACK, 'atlas.json'), 'rb').read(), 'application/json'))
    files.append(('pack/atlas.png', open(os.path.join(PACK, 'atlas.png'), 'rb').read(), 'image/png'))
    if os.path.exists(os.path.join(PACK, 'chars.png')):
        files.append(('pack/chars.json', open(os.path.join(PACK, 'chars.json'), 'rb').read(), 'application/json'))
        files.append(('pack/chars.png', open(os.path.join(PACK, 'chars.png'), 'rb').read(), 'image/png'))
for name, data, mime in files:
    index.append([name, off, len(data), mime]); blob += data; off += len(data)
packed = base64.b64encode(gzip.compress(bytes(blob), 9)).decode()

loader = """<script>
window.DZ_SINGLE_FILE = true;
window.DZ_ASSETS_READY = (async () => {
  try {
    if (document.readyState === 'loading') await new Promise((r) => document.addEventListener('DOMContentLoaded', r, { once: true }));
    if (!('DecompressionStream' in window)) throw new Error('no DecompressionStream');
    const el = document.getElementById('dzpack'); const b64 = el.textContent; el.textContent = '';
    const bin = Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));
    const buf = await new Response(new Blob([bin]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
    const idx = JSON.parse(document.getElementById('dzindex').textContent); const out = {};
    for (const [name, off, len, mime] of idx) out[name] = URL.createObjectURL(new Blob([new Uint8Array(buf, off, len)], { type: mime }));
    window.DZ_BLOBS = out;
  } catch (e) { console.warn('Realistic characters unavailable in this browser; using simple models.', e); window.DZ_BLOBS = {}; throw e; }
})();
window.DZ_ASSETS_READY.catch(() => {});
</script>"""

# ---- 2. page: inline CSS, scripts and the DLC pack
html = read('index.html')
html = re.sub(r'<link rel="manifest"[^>]*>\s*', '', html)
html = re.sub(r'<link rel="apple-touch-icon"[^>]*>\s*', '', html)
icon = base64.b64encode(read('icons/icon.svg').encode()).decode()
html = html.replace('href="icons/icon.svg"', f'href="data:image/svg+xml;base64,{icon}"')
html = html.replace('<link rel="stylesheet" href="css/style.css">', '<style>\n' + read('css/style.css') + '\n</style>')
def inline(m):
    src = m.group(1)
    if src.startswith('assets/'): return ''  # assets come from the packed archive
    src = src; code = read(src).replace('</script', '<\\/script')
    extra = ''
    if src == 'js/dlc.js':
        for f in sorted(os.listdir(os.path.join(ROOT, 'dlc'))):
            if f.endswith('.js'): extra += '\n<script>\n' + read('dlc/' + f).replace('</script', '<\\/script') + '\n</script>'
    return '<script>\n' + code + '\n</script>' + extra
html = re.sub(r'<script src="assets/[^"]+"[^>]*></script>\s*', '', html)  # packed assets load from the archive
html = re.sub(r'<script src="([^"]+)"></script>', inline, html)
first = html.index('<script>')
html = html[:first] + loader + '\n' + html[first:]
html = html.replace('</body>', f'<script id="dzindex" type="application/json">{json.dumps(index)}</script>\n<script id="dzpack" type="application/octet-stream">{packed}</script>\n</body>')
open(OUT, 'w', encoding='utf-8').write(html)
print(f'{OUT}: {os.path.getsize(OUT) / 1e6:.1f} MB ({len(files)} assets)')
