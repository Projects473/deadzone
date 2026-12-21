#!/usr/bin/env python3
"""Cut the sprites the game uses out of two free Craftpix packs into one atlas.

    python3 tools/build_pack.py <main-characters-home .../Tiled_files> <Cursed-Land .../Tiled_files> [guns icon dir] [melee icon dir] [Iconset10.png]

Writes assets/pack/atlas.png and assets/pack/atlas.json. The game loads them when
present and falls back to its own code-drawn pixel art when they are missing, so the
Craftpix images never need to be committed to a public repository.

Packs (Craftpix freebies, see https://craftpix.net/file-licenses/):
  - Main Character's Home: free top-down pixel art asset
  - Free Cursed Land top-down pixel art tileset
  - Free Guns Icon 32x32 Pixel Pack, Free Melee Weapon Pixel Icons, Free Protective Suit Pixel Art Icons (optional)
"""
import json, os, sys
from PIL import Image

if len(sys.argv) < 3:
    sys.exit(__doc__)
HOME, CURSED = sys.argv[1], sys.argv[2]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'assets', 'pack')

def load(d, f): return Image.open(os.path.join(d, f)).convert('RGBA')
S = {
    'E': load(HOME, 'exterior.png'), 'I': load(HOME, 'Interior.png'), 'WF': load(HOME, 'walls_floor.png'),
    'HD': load(HOME, 'house_details.png'), 'DW': load(HOME, 'Doors_windows_animation.png'),
    'GG': load(HOME, 'ground_grass_details.png'),
    'CG': load(CURSED, 'Ground.png'), 'CD': load(CURSED, 'details.png'), 'CS': load(CURSED, 'spots.png'), 'CO': load(CURSED, 'Objects.png'), 'CW': load(CURSED, 'water_detilazation.png'),
}

sprites = {}
def tile(name, sh, tx, ty, w=1, h=1):
    sprites[name] = S[sh].crop((tx * 16, ty * 16, (tx + w) * 16, (ty + h) * 16))
def obj(name, sh, x0, y0, x1, y1, pad=0):
    im = S[sh].crop((x0 - pad, y0 - pad, x1 + pad, y1 + pad)); bb = im.getbbox()
    sprites[name] = im.crop(bb) if bb else im

# ---- ground (16x16 tiles)
for j, ty in enumerate((17, 18, 19)):           # grass over dirt, 3x3 autotile
    for i, tx in enumerate((1, 2, 3)): tile(f'grass{i}{j}', 'E', tx, ty)
tile('grassB', 'E', 2, 15)
for j, ty in enumerate((20, 21, 22)):
    for i, tx in enumerate((1, 2, 3)): tile(f'dirt{i}{j}', 'E', tx, ty)
for j, ty in enumerate((10, 11, 12)):           # cobblestone square, 3x3
    for i, tx in enumerate((1, 2, 3)): tile(f'cob{i}{j}', 'E', tx, ty)
for j, ty in enumerate((6, 7, 8)):              # paving plates
    for i, tx in enumerate((13, 14, 15)): tile(f'plate{i}{j}', 'E', tx, ty)
tile('wood0', 'WF', 4, 9); tile('wood1', 'WF', 5, 9); tile('wood2', 'WF', 4, 10); tile('wood3', 'WF', 5, 10)
tile('stoneWall', 'WF', 1, 9, 1, 2)             # 16x32 wall with trim
tile('stoneTop', 'WF', 1, 12)                   # dark wall top
tile('cursed0', 'CG', 3, 30); tile('cursed1', 'CG', 18, 51); tile('cursed2', 'CG', 3, 2)
tile('water', 'CW', 36, 0)
for k, (tx, ty) in enumerate([(3, 3), (4, 4), (8, 3), (1, 5), (8, 5), (0, 6), (2, 0), (8, 2), (9, 6), (4, 7), (4, 5), (7, 5)]): tile(f'cdet{k}', 'CD', tx, ty)
for k, (tx, ty) in enumerate([(1, 4), (3, 2), (7, 6), (9, 4), (10, 1), (12, 2), (15, 1), (19, 6), (5, 7), (2, 8)]): tile(f'cspot{k}', 'CS', tx, ty)
tile('redGrass0', 'CG', 3, 4); tile('redGrass1', 'CG', 8, 4); tile('redGrass2', 'CG', 3, 3)
# grass detail overlays (leaves) and flowers
for k, (tx, ty) in enumerate([(13, 8), (14, 9), (15, 10), (9, 14), (13, 12), (14, 11), (10, 15), (13, 9)]): tile(f'leaf{k}', 'GG', tx, ty)
for k, (tx, ty) in enumerate([(4, 54), (5, 54), (6, 54), (7, 54), (9, 54), (10, 54), (11, 54), (13, 52), (1, 54), (3, 55)]): tile(f'flower{k}', 'E', tx, ty)
# ---- fences
tile('fenceH', 'E', 12, 2); tile('fenceV', 'E', 11, 3)

# ---- objects (trimmed to their pixels)
E = {'bushA': (193, 352, 224, 383), 'appleBush': (225, 342, 255, 382), 'appleTree': (17, 372, 78, 445), 'oak': (81, 368, 143, 446),
     'appleTree2': (151, 384, 202, 448), 'bushDark': (214, 390, 250, 427), 'shrub0': (66, 450, 93, 477), 'shrub1': (102, 455, 123, 474),
     'shrub2': (133, 453, 158, 475), 'fern': (214, 439, 250, 473), 'rocks0': (23, 473, 57, 505), 'rocks1': (167, 457, 201, 489),
     'rocks2': (134, 489, 156, 507), 'rocks3': (209, 483, 239, 511), 'pebble0': (20, 518, 42, 538), 'pebble1': (51, 521, 77, 541),
     'pebble2': (85, 520, 104, 536), 'well': (17, 546, 52, 587), 'crates': (120, 544, 145, 581), 'bigTree': (171, 547, 243, 625),
     'scarecrow': (20, 595, 73, 652), 'mushBig': (80, 596, 112, 637), 'box': (120, 596, 133, 613), 'mush0': (70, 646, 88, 670),
     'mush1': (100, 643, 123, 668), 'log': (171, 624, 187, 648), 'bushRound': (204, 625, 245, 667), 'pineBush': (19, 658, 62, 701),
     'pineBush2': (65, 674, 94, 701), 'fallenLog': (104, 678, 140, 700), 'bigTree2': (195, 686, 252, 751), 'boulder0': (83, 704, 123, 751),
     'boulder1': (135, 710, 167, 744), 'stump0': (192, 758, 221, 780), 'deadTree': (229, 753, 252, 783), 'boulder2': (84, 768, 122, 813),
     'stump1': (213, 795, 250, 823), 'stump2': (177, 803, 206, 831), 'greyRock0': (21, 838, 42, 855), 'greyRock1': (51, 834, 76, 858), 'greyRock2': (114, 825, 143, 855)}
for k, r in E.items(): obj(k, 'E', *r)
obj('treeTall', 'E', 192, 224, 256, 290); obj('treeTall2', 'E', 200, 290, 256, 352)
I = {'bed': (67, 16, 90, 55), 'wardrobe': (102, 18, 121, 45), 'nightstand': (139, 23, 152, 42), 'barrel': (173, 18, 189, 42), 'smallBox': (194, 23, 207, 40),
     'potionTable': (100, 52, 126, 90), 'pantry': (22, 101, 73, 156), 'cupboard': (81, 101, 127, 153), 'shelfEmpty': (131, 97, 173, 141),
     'bookshelf': (179, 97, 205, 141), 'armchair': (27, 165, 45, 201), 'diningSet': (136, 146, 200, 202), 'loom': (52, 168, 76, 200),
     'weaponRack': (82, 168, 116, 200), 'roundTable': (21, 208, 60, 243), 'onions': (189, 204, 203, 244), 'herbs': (147, 218, 169, 249)}
for k, r in I.items(): obj(k, 'I', *r)
CO = {'cRock0': (308, 56, 359, 104), 'cRock1': (368, 67, 400, 93), 'cStone0': (209, 162, 238, 191), 'cStone1': (244, 166, 266, 188),
      'pustule0': (167, 220, 199, 250), 'pustule1': (213, 230, 233, 249), 'fleshRock0': (213, 297, 252, 333), 'fleshRock1': (262, 300, 296, 328),
      'maw': (336, 304, 400, 381), 'bones0': (115, 359, 151, 391), 'bones1': (213, 358, 248, 393), 'skulls': (258, 372, 288, 395), 'bone': (294, 372, 314, 395),
      'eyeHeart': (19, 406, 156, 520), 'meatFlower': (274, 453, 334, 509), 'meatFlower1': (357, 469, 398, 507), 'eyeStalk0': (252, 519, 303, 575),
      'eyeStalk1': (316, 517, 355, 574), 'clawPlant': (245, 594, 320, 653), 'clawPlant1': (327, 593, 360, 653), 'tentacle': (215, 691, 266, 747),
      'coral0': (298, 697, 325, 731), 'coral1': (342, 708, 362, 733), 'toothTree': (133, 784, 208, 876), 'toothTree1': (218, 800, 269, 874),
      'eyePod0': (289, 809, 334, 871), 'eyePod1': (336, 820, 368, 876), 'eyePod2': (371, 835, 399, 875), 'deadRoot': (355, 931, 490, 1059), 'deadRoot1': (504, 977, 620, 1047)}
for k, r in CO.items(): obj(k, 'CO', *r)
# house parts
obj('chimney', 'HD', 32, 112, 48, 144)
obj('window', 'HD', 56, 206, 77, 233); obj('window2', 'HD', 125, 206, 145, 233); obj('windowS', 'HD', 15, 244, 32, 265)
obj('door', 'WF', 128, 96, 160, 128)          # arched wooden door with trim, 32x32
obj('eave', 'HD', 16, 56, 144, 64)            # wooden beam with brackets
sprites['roofSwatch'] = S['HD'].crop((96, 160, 128, 176))   # shingles for palette

# ---- item icons (32x32), optional
icons = {}
if len(sys.argv) > 5:
    GUNS, MELEE, SUITS = sys.argv[3], sys.argv[4], Image.open(sys.argv[5]).convert('RGBA')
    g = lambda n: Image.open(os.path.join(GUNS, 'Icon29_%02d.png' % n)).convert('RGBA')
    m = lambda n: Image.open(os.path.join(MELEE, 'Icon28_%02d.png' % n)).convert('RGBA')
    su = lambda c, r: SUITS.crop((c * 32, r * 32, c * 32 + 32, r * 32 + 32))
    icons.update({'w:pistol': g(40), 'w:smg': g(19), 'w:rifle': g(5), 'w:shotgun': g(3), 'w:marksman': g(21), 'w:crossbow': g(24), 'w:lmg': g(1),
                  'm:bat': m(18), 'm:machete': m(16), 'm:crowbar': m(6), 'm:axe': m(38),
                  'g:mask': su(2, 0), 'g:vest': su(0, 1), 'g:backpack': su(9, 3), 'g:gloves': su(0, 3),
                  'c:bandage': su(5, 1), 'c:medkit': su(9, 1), 'c:painkiller': su(6, 1), 'c:antiviral': su(8, 3), 'c:grenade': su(6, 3), 'c:energy': su(7, 1)})
    for k, im in icons.items(): sprites['icon:' + k] = im

# ---- pack into an atlas (shelf packing)
items = sorted(sprites.items(), key=lambda kv: (-kv[1].height, kv[0]))
W = 512; x = y = row = 0; place = {}
for k, im in items:
    if x + im.width > W: x = 0; y += row + 1; row = 0
    place[k] = (x, y, im.width, im.height); x += im.width + 1; row = max(row, im.height)
H = y + row + 1
atlas = Image.new('RGBA', (W, H))
for k, im in items: atlas.paste(im, place[k][:2])
os.makedirs(OUT, exist_ok=True)
atlas.save(os.path.join(OUT, 'atlas.png'))
json.dump({'v': 1, 'size': [W, H], 'sprites': place}, open(os.path.join(OUT, 'atlas.json'), 'w'), separators=(',', ':'))
open(os.path.join(OUT, 'LICENSE.txt'), 'w').write('Sprites cut from Craftpix free packs ("Main Character\'s Home" and "Cursed Land").\nLicense: https://craftpix.net/file-licenses/ - do not redistribute these files on their own.\n')
print(f'{len(place)} sprites -> atlas {W}x{H}')
