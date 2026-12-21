#!/usr/bin/env python3
"""
Dead Zone: Haven — realistic human asset builder.

Builds skinned, game-ready GLB parts (bodies, hair, outfits, shoes) and web textures from the
CC0 MakeHuman data distributed in the `ara3d-data` npm package (see assets/humans/LICENSE.txt).

Usage:
  npm pack ara3d-data && tar xzf ara3d-data-*.tgz        # gives ./package/assets
  python3 tools/build_humans.py ./package/assets assets/humans

Requires: numpy, Pillow.
"""
import gzip, json, os, struct, sys
import numpy as np
from PIL import Image

SRC = sys.argv[1] if len(sys.argv) > 1 else 'package/assets'
OUT = sys.argv[2] if len(sys.argv) > 2 else 'assets/humans'
os.makedirs(OUT + '/tex', exist_ok=True)

DT = {'Float32Array': np.float32, 'Uint32Array': np.uint32, 'Uint8Array': np.uint8, 'Uint16Array': np.uint16, 'Int16Array': np.int16, 'Int8Array': np.int8}

def read_pack(path):
    b = gzip.decompress(open(path, 'rb').read())
    assert b[:4] == b'MHP1', path
    n = struct.unpack('<I', b[4:8])[0]
    head = json.loads(b[8:8 + n]); body = b[8 + n:]
    arrs = {a['name']: np.frombuffer(body, dtype=DT[a['type']], count=a['length'], offset=a['offset']) for a in head['arrays']}
    return head['meta'], arrs

cat = json.load(open(f'{SRC}/catalog.json'))
base_meta, base = read_pack(f'{SRC}/base.pack')
P0 = base['positions'].reshape(-1, 3).astype(np.float64)
NV = P0.shape[0]
tmeta, targ = read_pack(f'{SRC}/targets.pack')
TARGETS = tmeta['targets']
t_idx = targ['idx'].astype(np.int64)
def dec(lo, hi):
    v = (targ[hi].astype(np.int32) << 8) | targ[lo].astype(np.int32)
    return np.where(v >= 32768, v - 65536, v).astype(np.float64)
TX, TY, TZ = dec('xlo', 'xhi'), dec('ylo', 'yhi'), dec('zlo', 'zhi')

def apply_target(P, name, w):
    if w == 0 or name not in TARGETS: return
    s, c, sc = TARGETS[name]
    idx = np.cumsum(t_idx[s:s + c])  # indices are delta-encoded
    raw = np.cumsum(np.stack([TX[s:s + c], TY[s:s + c], TZ[s:s + c]], 1).astype(np.int64), 0) % 65536  # values are delta-encoded int16
    d = np.where(raw >= 32768, raw - 65536, raw).astype(np.float64) * sc * w
    np.add.at(P, idx, d)

def tri(v):  # value 0..1 -> weights for (min, average, max)
    if v < 0.5: return [('min', (0.5 - v) * 2), ('average', 1 - (0.5 - v) * 2)]
    return [('average', 1 - (v - 0.5) * 2), ('max', (v - 0.5) * 2)]

def macro_body(gender, muscle, weight, height=0.5, prop=0.5, ethnic=None, extra=None):
    """MakeHuman 1.1 macro modifier blend (young adult)."""
    ethnic = ethnic or {'african': 1 / 3, 'asian': 1 / 3, 'caucasian': 1 / 3}
    P = P0.copy()
    G = [('female', 1 - gender), ('male', gender)]
    for e, ew in ethnic.items():
        for g, gw in G: apply_target(P, f'macrodetails/{e}-{g}-young', ew * gw)
    for g, gw in G:
        for mn, mw in tri(muscle):
            for wn, ww in tri(weight):
                w = gw * mw * ww
                apply_target(P, f'macrodetails/universal-{g}-young-{mn}muscle-{wn}weight', w)
                if height != 0.5:
                    hn = 'max' if height > 0.5 else 'min'
                    apply_target(P, f'macrodetails/height/{g}-young-{mn}muscle-{wn}weight-{hn}height', w * abs(height - 0.5) * 2)
                if prop > 0.5:
                    apply_target(P, f'macrodetails/proportions/{g}-young-{mn}muscle-{wn}weight-idealproportions', w * (prop - 0.5) * 2)
    for name, w in (extra or {}).items():
        for side in (('l', 'r') if '{s}' in name else ('',)):
            apply_target(P, name.replace('{s}', side), w)
    return P

# ---------- skeleton (reduced to animation bones) ----------
BONES = base_meta['bones']; BIDX = {b['name']: i for i, b in enumerate(BONES)}
KEEP = ['root', 'spine05', 'spine04', 'spine03', 'spine02', 'spine01', 'neck01', 'neck02', 'neck03', 'head']
for s in ('L', 'R'):
    KEEP += [f'clavicle.{s}', f'shoulder01.{s}', f'upperarm01.{s}', f'upperarm02.{s}', f'lowerarm01.{s}', f'lowerarm02.{s}', f'wrist.{s}',
             f'pelvis.{s}', f'upperleg01.{s}', f'upperleg02.{s}', f'lowerleg01.{s}', f'lowerleg02.{s}', f'foot.{s}']
KI = {n: i for i, n in enumerate(KEEP)}
def kept_ancestor(name):
    while name is not None and name not in KI:
        name = BONES[BIDX[name]]['parent']
    return name
REMAP = np.array([KI[kept_ancestor(b['name'])] for b in BONES], dtype=np.int32)
KPARENT = [(-1 if BONES[BIDX[n]]['parent'] is None else KI[kept_ancestor(BONES[BIDX[n]]['parent'])]) for n in KEEP]

# base skin weights (sparse) -> dense on reduced bones
wOff, wBone, wVal = base['wOff'], base['wBone'], base['wVal']
WB = np.zeros((NV, len(KEEP)), dtype=np.float32)
for v in range(NV):
    a, b = int(wOff[v]), int(wOff[v + 1])
    for k in range(a, b): WB[v, REMAP[wBone[k]]] += wVal[k]

def joint_pos(P, jn): return P[np.array(base_meta['joints'][jn])].mean(0)

# ---------- proxy fitting ----------
def fit_proxy(meta, A, P):
    n = meta['vertexCount']
    refs = A['refs'].reshape(n, 3).astype(np.int64); w = A['weights'].reshape(n, 3).astype(np.float64); off = A['offsets'].reshape(n, 3).astype(np.float64)
    scale = np.ones(3)
    for ax, (a, b, s) in enumerate(meta['scale']): scale[ax] = abs(P[a, ax] - P[b, ax]) / s
    pos = (P[refs] * w[..., None]).sum(1) + off * scale
    sw = (WB[refs] * w[..., None]).sum(1)
    bad = np.where((refs == 0).all(1) & (np.abs(off).sum(1) == 0))[0]
    if len(bad):  # placeholder entries in the source data: rebuild from mesh neighbours
        fv = A['faceVerts'].astype(np.int64); sizes = A['faceSizes'].astype(np.int64); starts = np.concatenate([[0], np.cumsum(sizes)[:-1]])
        nb = {int(b): set() for b in bad}
        for st, sz in zip(starts, sizes):
            f = fv[st:st + sz]
            if any(int(v) in nb for v in f):
                for v in f:
                    if int(v) in nb: nb[int(v)].update(int(x) for x in f if int(x) not in nb)
        for v, ns in nb.items():
            if ns: ns = list(ns); pos[v] = pos[ns].mean(0); sw[v] = sw[ns].mean(0)
    return pos, sw

def build_mesh(meta, A, pos, sw, morphs=()):
    sizes = A['faceSizes'].astype(np.int64); fv = A['faceVerts'].astype(np.int64); fu = A['faceUVs'].astype(np.int64)
    uv = A['uvs'].reshape(-1, 2)
    # smooth normals on the welded mesh
    nrm = np.zeros_like(pos); o = 0; tris = []
    for s in sizes:
        f = list(range(o, o + s)); o += s
        for k in range(1, s - 1): tris.append((f[0], f[k], f[k + 1]))
    tris = np.array(tris, dtype=np.int64)
    a, b, c = fv[tris[:, 0]], fv[tris[:, 1]], fv[tris[:, 2]]
    fn = np.cross(pos[b] - pos[a], pos[c] - pos[a])
    for i in (a, b, c): np.add.at(nrm, i, fn)
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-9)
    # unweld by (vertex, uv)
    keys = fv * (uv.shape[0] + 1) + fu
    uniq, inv = np.unique(keys, return_inverse=True)
    vi = uniq // (uv.shape[0] + 1); ui = uniq % (uv.shape[0] + 1)
    out_pos = pos[vi]; out_n = nrm[vi]; out_uv = uv[ui].copy(); out_uv[:, 1] = 1 - out_uv[:, 1]
    # top-4 skin weights
    W = sw[vi]; J = np.argsort(-W, axis=1)[:, :4]; Wt = np.take_along_axis(W, J, 1)
    Wt = Wt / np.maximum(Wt.sum(1, keepdims=True), 1e-9)
    idx = inv[tris.reshape(-1)].reshape(-1, 3)
    return dict(pos=out_pos.astype(np.float32), nrm=out_n.astype(np.float32), uv=out_uv.astype(np.float32), j=J.astype(np.uint8), w=Wt.astype(np.float32), idx=idx.astype(np.uint32),
                morphs=[(m[vi] - pos[vi]).astype(np.float32) for m in morphs])

# ---------- GLB writer ----------
def write_glb(path, parts, heads):
    """parts: list of (name, mesh dict); heads: world bone heads (K,3) in metres."""
    bin_ = bytearray(); views = []; accs = []
    def add(arr, target=None, comp=None, typ=None, minmax=False):
        nonlocal bin_
        while len(bin_) % 4: bin_.append(0)
        data = np.ascontiguousarray(arr).tobytes(); off = len(bin_); bin_ += data
        v = {'buffer': 0, 'byteOffset': off, 'byteLength': len(data)}
        if target: v['target'] = target
        views.append(v)
        a = {'bufferView': len(views) - 1, 'componentType': comp, 'count': int(arr.shape[0]), 'type': typ}
        if minmax: a['min'] = arr.min(0).tolist(); a['max'] = arr.max(0).tolist()
        accs.append(a); return len(accs) - 1
    K = len(KEEP); nodes = []
    for i, n in enumerate(KEEP):
        p = KPARENT[i]; t = heads[i] - (heads[p] if p >= 0 else 0)
        nodes.append({'name': n, 'translation': [float(x) for x in t]})
    for i, p in enumerate(KPARENT):
        if p >= 0: nodes[p].setdefault('children', []).append(i)
    ibm = np.zeros((K, 16), np.float32)
    for i in range(K):
        m = np.eye(4, dtype=np.float32); m[:3, 3] = -heads[i]; ibm[i] = m.T.reshape(-1)
    ibm_acc = add(ibm, None, 5126, 'MAT4')
    meshes = []; materials = []; mesh_nodes = []
    for name, m in parts:
        big = m['pos'].shape[0] > 65000
        ind = m['idx'].reshape(-1).astype(np.uint32 if big else np.uint16)
        # compact storage (KHR_mesh_quantization): int8 normals, uint16 UVs (when in 0..1), uint8 weights
        nq = np.clip(np.round(m['nrm'] * 127), -127, 127).astype(np.int8); nq = np.concatenate([nq, np.zeros((len(nq), 1), np.int8)], 1)
        an = add(nq, 34962, 5120, 'VEC4'); accs[an]['type'] = 'VEC3'; accs[an]['normalized'] = True; views[accs[an]['bufferView']]['byteStride'] = 4
        if m['uv'].min() >= 0 and m['uv'].max() <= 1:
            au = add(np.round(m['uv'] * 65535).astype(np.uint16), 34962, 5123, 'VEC2'); accs[au]['normalized'] = True
        else: au = add(m['uv'], 34962, 5126, 'VEC2')
        wq = np.round(m['w'] * 255).astype(np.int32); wq[:, 0] += 255 - wq.sum(1); wq = np.clip(wq, 0, 255).astype(np.uint8)
        aw = add(wq, 34962, 5121, 'VEC4'); accs[aw]['normalized'] = True
        attrs = {'POSITION': add(m['pos'], 34962, 5126, 'VEC3', True), 'NORMAL': an, 'TEXCOORD_0': au, 'JOINTS_0': add(m['j'], 34962, 5121, 'VEC4'), 'WEIGHTS_0': aw}
        ia = add(ind, 34963, 5125 if big else 5123, 'SCALAR')
        materials.append({'name': name})
        prim = {'attributes': attrs, 'indices': ia, 'material': len(materials) - 1}; mesh = {'name': name, 'primitives': [prim]}
        if m.get('morphs'):
            tg = []
            for d in m['morphs']:
                q = np.clip(np.round(d * 32767), -32767, 32767).astype(np.int16)
                ai = add(q, 34962, 5122, 'VEC3', True); accs[ai]['normalized'] = True
                accs[ai]['min'] = [float(v) / 32767 for v in q.min(0)]; accs[ai]['max'] = [float(v) / 32767 for v in q.max(0)]; tg.append({'POSITION': ai})
            prim['targets'] = tg; mesh['weights'] = [0.0] * len(tg); mesh['extras'] = {'targetNames': MORPH_NAMES}
        meshes.append(mesh)
        nodes.append({'name': name, 'mesh': len(meshes) - 1, 'skin': 0}); mesh_nodes.append(len(nodes) - 1)
    gl = {'asset': {'version': '2.0', 'generator': 'deadzone build_humans.py (MakeHuman CC0 data)'}, 'scene': 0,
          'scenes': [{'nodes': [0] + mesh_nodes}], 'nodes': nodes, 'meshes': meshes, 'materials': materials,
          'skins': [{'joints': list(range(K)), 'inverseBindMatrices': ibm_acc, 'skeleton': 0}],
          'accessors': accs, 'bufferViews': views, 'buffers': [{'byteLength': len(bin_)}]}
    gl['extensionsUsed'] = ['KHR_mesh_quantization']; gl['extensionsRequired'] = ['KHR_mesh_quantization']
    js = json.dumps(gl, separators=(',', ':')).encode()
    while len(js) % 4: js += b' '
    while len(bin_) % 4: bin_.append(0)
    total = 12 + 8 + len(js) + 8 + len(bin_)
    with open(path, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, total)); f.write(struct.pack('<II', len(js), 0x4E4F534A)); f.write(js)
        f.write(struct.pack('<II', len(bin_), 0x004E4942)); f.write(bin_)
    return os.path.getsize(path)

# ---------- textures ----------
def save_tex(name, size, grey=False):
    src = f'{SRC}/textures/{name}'
    if not os.path.exists(src): return None
    im = Image.open(src)
    has_alpha = im.mode in ('RGBA', 'LA') or (im.mode == 'P' and 'transparency' in im.info)
    im = im.convert(('LA' if has_alpha else 'L') if grey else ('RGBA' if has_alpha else 'RGB'))
    if max(im.size) > size: im = im.resize((size, size), Image.LANCZOS)
    stem = os.path.splitext(name)[0]
    if has_alpha:
        out = f'{stem}.png'; im.save(f'{OUT}/tex/{out}', optimize=True)
    else:
        out = f'{stem}.jpg'; im.save(f'{OUT}/tex/{out}', quality=84, optimize=True)
    return 'tex/' + out

# ---------- build ----------
SHAPES = {
    'm': dict(gender=1.0, muscle=0.62, weight=0.5, height=0.56, prop=0.8),
    'f': dict(gender=0.0, muscle=0.52, weight=0.47, height=0.5, prop=0.8),
}
# body-type morph targets (muscle, weight) — blended at runtime, clothes and gear follow
MORPH_NAMES = ['slim', 'athletic', 'buff', 'heavy']
LIMB = lambda kind, w, parts=('upperarm', 'lowerarm', 'upperleg', 'lowerleg'): {f'armslegs/{{s}}-{p_}-{kind}': w for p_ in parts}
VARIANTS = {
    'slim': (0.38, 0.1, dict({'torso/torso-scale-horiz-decr': 0.45, 'torso/torso-scale-depth-decr': 0.45, 'hip/hip-scale-horiz-decr': 0.3, 'neck/neck-scale-horiz-decr': 0.35,
                              'stomach/stomach-tone-incr': 0.5}, **LIMB('fat-decr', 0.7))),
    'athletic': (0.9, 0.4, dict({'torso/torso-vshape-incr': 0.55, 'torso/torso-muscle-pectoral-incr': 0.45, 'torso/torso-muscle-dorsi-incr': 0.45, 'stomach/stomach-tone-incr': 0.8},
                                **LIMB('muscle-incr', 0.45), **LIMB('shoulder-muscle-incr', 0.45, ('upperarm',)))),
    'buff': (1.0, 0.62, dict({'torso/torso-vshape-incr': 1.0, 'torso/torso-muscle-pectoral-incr': 1.0, 'torso/torso-muscle-dorsi-incr': 1.0, 'torso/torso-scale-horiz-incr': 0.35,
                              'neck/neck-scale-horiz-incr': 0.7, 'neck/neck-scale-depth-incr': 0.4, 'stomach/stomach-tone-incr': 1.0},
                             **LIMB('muscle-incr', 1.0), **LIMB('shoulder-muscle-incr', 1.0, ('upperarm',)), **LIMB('scale-horiz-incr', 0.3, ('upperarm', 'lowerarm')))),
    'heavy': (0.45, 1.0, dict({'stomach/stomach-pregnant-incr': 0.5, 'torso/torso-scale-depth-incr': 0.5, 'torso/torso-scale-horiz-incr': 0.35, 'hip/hip-scale-horiz-incr': 0.4,
                               'hip/hip-scale-depth-incr': 0.4, 'buttocks/buttocks-volume-incr': 0.5, 'neck/neck-double-incr': 0.8, 'neck/neck-scale-horiz-incr': 0.45},
                              **LIMB('fat-incr', 0.85))),
}
HAIR = ['short04', 'short02', 'short01', 'long01', 'rehmanpolanski_hair_bun_brown', 'afro01', 'braid01', None, 'ponytail01', 'bob01']
OUTFITS = ['male_casualsuit01', 'male_casualsuit02', 'male_casualsuit03', 'male_casualsuit04', 'male_casualsuit06', 'male_worksuit01', 'male_elegantsuit01',
           'female_casualsuit01', 'female_sportsuit01', 'toigo_female_double-breasted_suit', 'female_casualsuit02', 'male_casualsuit05']
SHOES = ['shoes01', 'shoes02', 'shoes04', 'shoes06']
HATS = ['fedora01']
BYID = {k: {it['id']: it for it in cat[k]} for k in ('hair', 'outfits', 'shoes', 'eyebrows', 'eyelashes', 'eyes', 'skins', 'hats')}
BODY_PROXY = {'m': 'male_generic', 'f': 'female_generic'}
BROWS = {'m': 'eyebrow001', 'f': 'eyebrow010'}
GEAR = ['bandana', 'surgical', 'gasmask', 'balaclava', 'beanie', 'cap', 'helmet', 'gloves', 'vest', 'kneepads']

manifest = {'scale': 0.1, 'bones': KEEP, 'shapes': {}, 'materials': {}, 'skins': [], 'eyes': [], 'hair': HAIR, 'outfits': OUTFITS, 'shoes': SHOES, 'hats': HATS,
            'gear': GEAR, 'morphs': MORPH_NAMES}
def mat_entry(key, m, sizes=(1024, 512)):
    e = {'roughness': m.get('roughness', 0.8), 'alpha': m.get('alpha', 'opaque'), 'doubleSided': m.get('doubleSided', False), 'color': m.get('color', '#ffffff')}
    hair = key.startswith('hair:')
    if m.get('diffuse') and not hair: e['map'] = save_tex(m['diffuse'], sizes[0])
    if m.get('dye'): e['dye'] = save_tex(m['dye'], 1024 if hair else 512, grey=True)
    if m.get('normal'): e['normal'] = save_tex(m['normal'], sizes[1])
    manifest['materials'][key] = e

def gear_mesh(pos, nrm, sw, tris, sel, offset, morphs, centre, vscale=4.0):
    """Conforming shell: body triangles whose verts are all selected, pushed out along the normal, cylindrical UVs.
    Vertices are shared; only triangles that cross the UV seam get their own copies (u + 1)."""
    t = tris[sel[tris].all(1)]
    if len(t) == 0: return None
    P = pos + nrm * offset
    rel = P - centre
    u0 = np.arctan2(rel[:, 0], rel[:, 2]) / (2 * np.pi) + 0.5
    tu = u0[t]; wrap = (tu.max(1) - tu.min(1)) > 0.5
    key = np.where(wrap[:, None] & (tu < 0.5), t + len(pos), t)  # seam copies get their own ids
    uniq, inv = np.unique(key.reshape(-1), return_inverse=True)
    vi = uniq % len(pos); shift = (uniq >= len(pos)).astype(np.float64)
    uv = np.stack([u0[vi] + shift, rel[vi, 1] * vscale + 0.5], 1)
    W = sw[vi]; J = np.argsort(-W, axis=1)[:, :4]; Wt = np.take_along_axis(W, J, 1); Wt = Wt / np.maximum(Wt.sum(1, keepdims=True), 1e-9)
    return dict(pos=P[vi].astype(np.float32), nrm=nrm[vi].astype(np.float32), uv=uv.astype(np.float32), j=J.astype(np.uint8), w=Wt.astype(np.float32),
                idx=inv.reshape(-1, 3).astype(np.uint32), morphs=[(m[vi] - pos[vi]).astype(np.float32) for m in morphs])

total = 0
for sk, prm in SHAPES.items():
    S = 0.1
    bp_meta, bp = read_pack(f'{SRC}/proxies/body_{BODY_PROXY[sk]}.pack')
    Ps = {'base': macro_body(**prm)}
    for vn, (mu, we, ex) in VARIANTS.items(): Ps[vn] = macro_body(**dict(prm, muscle=mu, weight=we, extra=ex))
    floors = {k: fit_proxy(bp_meta, bp, P)[0][:, 1].min() for k, P in Ps.items()}
    P = Ps['base']; floor = floors['base']
    def fitted(meta, A):
        out = {}
        for k, Pk in Ps.items():
            pos, sw = fit_proxy(meta, A, Pk); out[k] = ((pos - [0, floors[k], 0]) * S, sw)
        return out
    def M(meta, A):
        f = fitted(meta, A); pos, sw = f['base']
        return build_mesh(meta, A, pos, sw, [f[n][0] for n in MORPH_NAMES])
    heads = np.array([(joint_pos(P, BONES[BIDX[n]]['head']) - [0, floor, 0]) * S for n in KEEP], dtype=np.float32)
    body = M(bp_meta, bp)
    parts = [('body', body)]
    em, ea = read_pack(f"{SRC}/{cat['eyeMesh'].replace('high-poly', 'low-poly')}"); eyes = M(em, ea); parts.append(('eyes', eyes))
    for k, pid in (('eyebrows', BROWS[sk]), ('eyelashes', 'eyelashes01' if sk == 'm' else 'eyelashes02')):
        it = BYID[k][pid]; mm, aa = read_pack(f"{SRC}/{it['file']}"); parts.append((k, M(mm, aa))); mat_entry(f'{k}:{pid}', it['material'], (512, 256))
    sz = write_glb(f'{OUT}/{sk}_body.glb', parts, heads); total += sz
    entry = {'body': f'{sk}_body.glb', 'brows': BROWS[sk], 'lashes': 'eyelashes01' if sk == 'm' else 'eyelashes02', 'hair': {}, 'outfits': {}, 'shoes': {}, 'hats': {}, 'gear': {},
             'height': float(heads[KI['head']][1])}
    for coll, ids in (('hair', HAIR), ('outfits', OUTFITS), ('shoes', SHOES), ('hats', HATS)):
        for pid in ids:
            if pid is None: continue
            it = BYID[coll][pid]; mm, aa = read_pack(f"{SRC}/{it['file']}")
            fn = f'{sk}_{coll}_{pid}.glb'; total += write_glb(f'{OUT}/{fn}', [(f'{coll}:{pid}', M(mm, aa))], heads)
            entry[coll][pid] = fn
            if f'{coll}:{pid}' not in manifest['materials']: mat_entry(f'{coll}:{pid}', it['material'])

    # ---- conforming gear shells generated from the body surface ----
    bf = fitted(bp_meta, bp); bpos, bsw = bf['base']; bmor = [bf[n][0] for n in MORPH_NAMES]
    bn = np.zeros_like(bpos); tw = []
    fvv = bp['faceVerts'].astype(np.int64); o = 0
    for s_ in bp['faceSizes'].astype(np.int64):
        for k in range(1, s_ - 1): tw.append((fvv[o], fvv[o + k], fvv[o + k + 1]))
        o += s_
    tw = np.array(tw, dtype=np.int64)
    fn_ = np.cross(bpos[tw[:, 1]] - bpos[tw[:, 0]], bpos[tw[:, 2]] - bpos[tw[:, 0]])
    for c in range(3): np.add.at(bn, tw[:, c], fn_)
    bn /= np.maximum(np.linalg.norm(bn, axis=1, keepdims=True), 1e-9)
    x, y, z = bpos[:, 0], bpos[:, 1], bpos[:, 2]
    ep = eyes['pos']; Ey = float(ep[:, 1].mean()); Ez = float(ep[:, 2].max())
    W = lambda *names: sum(bsw[:, KI[n]] for n in names)
    headW = W('head'); neckW = W('neck01', 'neck02', 'neck03')
    hc = np.array([0, Ey, Ez - 0.09], np.float32)
    knee = {s_: heads[KI[f'lowerleg01.{s_}']] for s_ in 'LR'}
    sel = {
        'bandana':   (y > Ey - 0.16) & (y < Ey - 0.028) & (headW + neckW > 0.3) & (z > Ez - 0.1),
        'surgical':  (y > Ey - 0.105) & (y < Ey - 0.032) & (headW > 0.5) & (z > Ez - 0.048),
        'gasmask':   (y > Ey - 0.115) & (y < Ey + 0.042) & (headW > 0.5) & (z > Ez - 0.055),
        'balaclava': (headW + neckW > 0.35) & ~((np.abs(y - Ey) < 0.021) & (z > Ez - 0.035) & (np.abs(x) < 0.055)),
        'beanie':    (headW > 0.5) & (y > Ey + 0.03 - 0.035 * np.clip((Ez - 0.06 - z) / 0.08, 0, 1)),
        'cap':       (headW > 0.5) & (y > Ey + 0.045 - 0.02 * np.clip((Ez - 0.06 - z) / 0.08, 0, 1)),
        'helmet':    (headW > 0.5) & (y > Ey + 0.028 - 0.045 * np.clip((Ez - 0.05 - z) / 0.09, 0, 1)),
        'gloves':    W('wrist.L', 'wrist.R') > 0.55,
        'vest':      (W('spine01', 'spine02', 'spine03', 'spine04', 'spine05') > 0.6) & (W('upperarm01.L', 'upperarm01.R', 'upperarm02.L', 'upperarm02.R', 'shoulder01.L', 'shoulder01.R') < 0.12)
                     & (y > heads[KI['spine04']][1] - 0.02) & (y < heads[KI['neck01']][1] - 0.06),
        'kneepads':  np.minimum(np.linalg.norm(bpos - knee['L'], axis=1), np.linalg.norm(bpos - knee['R'], axis=1)) < 0.062,
    }
    off = {'bandana': 0.007, 'surgical': 0.005, 'gasmask': 0.016, 'balaclava': 0.005, 'beanie': 0.012, 'cap': 0.009, 'helmet': 0.022, 'gloves': 0.0035, 'vest': 0.034, 'kneepads': 0.02}
    for g in GEAR:
        centre = hc if g in ('bandana', 'surgical', 'gasmask', 'balaclava', 'beanie', 'cap', 'helmet') else np.array([0, 0, 0.0], np.float32)
        gm = gear_mesh(bpos, bn, bsw, tw, sel[g], off[g], bmor, centre, 6.0 if centre is hc else 2.0)
        if gm is None: print('empty gear', g); continue
        fn = f'{sk}_gear_{g}.glb'; total += write_glb(f'{OUT}/{fn}', [(f'gear:{g}', gm)], heads); entry['gear'][g] = fn
    entry['eye'] = [0.0, Ey, Ez]
    manifest['shapes'][sk] = entry
    print('shape', sk, 'done', round(total / 1e6, 1), 'MB so far', flush=True)

for it in cat['skins']:
    manifest['skins'].append({'id': it['id'], 'tags': it['tags'], 'map': save_tex(it['material']['diffuse'], 1024), 'color': it['material'].get('color', '#ffffff')})
for it in cat['eyes']:
    manifest['eyes'].append({'id': it['id'], 'map': save_tex(it['material']['diffuse'], 256)})
json.dump(manifest, open(f'{OUT}/humans.json', 'w'), indent=1)
lic = open(f'{SRC}/LICENSE.txt').read()
open(f'{OUT}/LICENSE.txt', 'w').write('Human models, skins, hair and clothes in this folder were generated by tools/build_humans.py from the\nCC0 MakeHuman data in the ara3d-data package. Original notice:\n\n' + lic)
print('total glb MB', round(total / 1e6, 2))
