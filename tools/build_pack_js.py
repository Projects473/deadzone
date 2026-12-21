#!/usr/bin/env python3
"""Wrap assets/pack/*.json/png into assets/pack/pack-data.js so the sprite pack also loads
when index.html is opened straight from disk (file://), where browsers block fetch()."""
import base64, json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = os.path.join(ROOT, 'assets', 'pack')
out = {}
for f in ('atlas.json', 'atlas.png', 'chars.json', 'chars.png'):
    fp = os.path.join(P, f)
    if not os.path.exists(fp): continue
    out[f] = json.load(open(fp)) if f.endswith('.json') else 'data:image/png;base64,' + base64.b64encode(open(fp, 'rb').read()).decode()
open(os.path.join(P, 'pack-data.js'), 'w').write('window.DZ_PACK_DATA=' + json.dumps(out, separators=(',', ':')) + ';\n')
print('pack-data.js', os.path.getsize(os.path.join(P, 'pack-data.js')) // 1024, 'KB')
