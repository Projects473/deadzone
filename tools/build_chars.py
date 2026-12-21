#!/usr/bin/env python3
"""Turn the Adventurer and Pixel Crawler character sheets into one character atlas.

    python3 tools/build_chars.py "<FREE_Adventurer 2D Pixel Art>" "<Pixel Crawler - Free Pack>"

Writes assets/pack/chars.png + chars.json. Every frame is re-centred on the character's
feet so all animations of a character share one cell size and anchor.
Pixel Crawler's skeletons and orcs are recoloured into rotting zombie variants.
"""
import json, os, sys
import numpy as np
from PIL import Image, ImageOps

if len(sys.argv) < 3: sys.exit(__doc__)
ADV, PC = sys.argv[1], sys.argv[2]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'assets', 'pack')

def frames(path, cw=None):
    im = Image.open(path).convert('RGBA'); ch = im.height; cw = cw or ch
    return [im.crop((i * cw, 0, i * cw + cw, ch)) for i in range(im.width // cw)]
def nonempty(fr): return [f for f in fr if f.getbbox()]

def zombify(im, tint=(118, 150, 92), amt=0.38, dark=0.88, blood=True, seed=0):
    a = np.array(im).astype(np.float32); rgb = a[..., :3]; al = a[..., 3:]
    g = rgb.mean(axis=2, keepdims=True); rgb = rgb * 0.45 + g * 0.55            # wash out
    rgb = rgb * (1 - amt) + np.array(tint, np.float32) * amt * (g / 160.0)       # sickly tint, keeps shading
    rgb *= dark
    if blood:  # a few dark red pixels on the body
        rng = np.random.default_rng(seed); ys, xs = np.where(al[..., 0] > 0)
        if len(ys):
            idx = rng.choice(len(ys), size=max(1, len(ys) // 40), replace=False)
            rgb[ys[idx], xs[idx]] = (110, 18, 22)
    return Image.fromarray(np.concatenate([np.clip(rgb, 0, 255), al], axis=2).astype(np.uint8))

def recolor(im, mul):
    a = np.array(im).astype(np.float32); a[..., :3] *= np.array(mul, np.float32)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

def anchor(f):
    a = np.array(f)[..., 3] > 0; ys, xs = np.where(a)
    bottom = ys.max(); lower = a[(ys.min() + bottom) // 2: bottom + 1]
    ly, lx = np.where(lower); fx = int(round(lx.mean())) if len(lx) else int(xs.mean())
    return fx, bottom, (xs.min(), ys.min(), xs.max(), ys.max())

CH = {}
def add(cid, anims, dirs, name, kind):
    """anims: {anim: [frames for dir0, dir1, ...]} with dirs = 4 (down,left,right,up) or 1 (facing right)."""
    info = []
    for an, rows in anims.items():
        for fr in rows:
            for f in fr: info.append((f, anchor(f)))
    L = max(fx - bb[0] for f, (fx, fy, bb) in info); R = max(bb[2] - fx for f, (fx, fy, bb) in info)
    T = max(fy - bb[1] for f, (fx, fy, bb) in info)
    CH[cid] = {'name': name, 'kind': kind, 'dirs': dirs, 'w': int(L + R + 1), 'h': int(T + 2), 'ax': int(L), 'ay': int(T), 'anims': anims}

# ---- Adventurer (4 directions)
S = os.path.join(ADV, 'Sprites')
D4 = ['down', 'left', 'right', 'up']
add('adventurer', {
    'walk': [nonempty(frames(os.path.join(S, 'RUN', f'run_{d}.png'), 96)) for d in D4],
    'idle': [nonempty(frames(os.path.join(S, 'IDLE', f'idle_{d}.png'), 96)) for d in D4],
    'attack': [nonempty(frames(os.path.join(S, 'ATTACK 1', f'attack1_{d}.png'), 96)) for d in D4],
}, 4, 'Adventurer', 'hero')

# ---- Pixel Crawler (side view, facing right; left is mirrored in game)
E = os.path.join(PC, 'Entities')
def side(folder, walk='Run/Run-Sheet.png', idle='Idle/Idle-Sheet.png', death='Death/Death-Sheet.png', fx=None):
    def ld(p):
        if not p: return None
        fp = os.path.join(folder, p)
        if not os.path.exists(fp): return None
        fr = nonempty(frames(fp)); return [fx(f) for f in fr] if fx else fr
    out = {'walk': [ld(walk)], 'idle': [ld(idle)]}
    d = ld(death)
    if d: out['death'] = [d]
    return out
NPC = os.path.join(E, "Npc's")
add('knight', side(os.path.join(NPC, 'Knight')), 1, 'Knight', 'hero')
add('rogue', side(os.path.join(NPC, 'Rogue')), 1, 'Rogue', 'hero')
add('wizard', side(os.path.join(NPC, 'Wizzard')), 1, 'Wizard', 'hero')
add('peasant', side(os.path.join(NPC, 'Citizen_F', 'Peasant_A'), walk='Walk/Walk-Sheet.png', death=None), 1, 'Peasant', 'hero')
# raiders: red-cloaked rogue
add('raider', side(os.path.join(NPC, 'Rogue'), fx=lambda f: recolor(f, (1.25, 0.72, 0.68))), 1, 'Raider', 'npc')

# zombies from the mob crews
SK, OR = os.path.join(E, 'Mobs', 'Skeleton Crew'), os.path.join(E, 'Mobs', 'Orc Crew')
Z = [('zSkel', os.path.join(SK, 'Skeleton - Base'), (120, 140, 96), 'Rotter'),
     ('zSkelR', os.path.join(SK, 'Skeleton - Rogue'), (120, 140, 96), 'Lurker'),
     ('zSkelW', os.path.join(SK, 'Skeleton - Warrior'), (110, 130, 100), 'Shambler'),
     ('zSkelM', os.path.join(SK, 'Skeleton - Mage'), (150, 120, 170), 'Screamer'),
     ('zOrc', os.path.join(OR, 'Orc'), (110, 150, 80), 'Walker'),
     ('zOrcR', os.path.join(OR, 'Orc - Rogue'), (140, 120, 80), 'Feral'),
     ('zOrcS', os.path.join(OR, 'Orc - Shaman'), (170, 170, 70), 'Bloater'),
     ('zOrcW', os.path.join(OR, 'Orc - Warrior'), (90, 80, 80), 'Juggernaut')]
for i, (cid, folder, tint, name) in enumerate(Z):
    add(cid, side(folder, fx=lambda f, t=tint, s=i: zombify(f, t, seed=s)), 1, name, 'zombie')

# ---- pack every row into one sheet
rows = []
for cid, c in CH.items():
    c['rows'] = {}
    for an, dirs in c['anims'].items():
        c['rows'][an] = {'n': len(dirs[0]), 'y': []}
        for fr in dirs: rows.append((cid, an, fr))
W = max(len(fr) * CH[cid]['w'] for cid, an, fr in rows); H = sum(CH[cid]['h'] for cid, an, fr in rows)
sheet = Image.new('RGBA', (W, H)); y = 0
for cid, an, fr in rows:
    c = CH[cid]; c['rows'][an]['y'].append(y)
    for i, f in enumerate(fr):
        fx, fy, bb = anchor(f); cr = f.crop((bb[0], bb[1], bb[2] + 1, bb[3] + 1)); sheet.alpha_composite(cr, (int(i * c['w'] + c['ax'] - (fx - bb[0])), int(y + c['ay'] - (fy - bb[1]))))
    y += c['h']
meta = {cid: {k: v for k, v in c.items() if k != 'anims'} for cid, c in CH.items()}
os.makedirs(OUT, exist_ok=True)
sheet.save(os.path.join(OUT, 'chars.png'))
json.dump({'v': 1, 'chars': meta}, open(os.path.join(OUT, 'chars.json'), 'w'), separators=(',', ':'))
print(f'{len(CH)} characters -> {W}x{H}')
for cid, c in CH.items(): print(' ', cid, c['w'], 'x', c['h'], {a: r['n'] for a, r in c['rows'].items()})
