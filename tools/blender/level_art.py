"""LVX level art — one script for every overhaul level, themed per world.

Run:  blender -b --factory-startup -P tools/blender/level_art.py -- <key> [out.glb] [preview.png] [fast]
Reads tools/blender/data/lv_<key>.json (LVX.manifest(): pieces, walkable volumes, bounds, theme) and writes
assets/levels/lv_<key>.glb with (game coords x east, y up, z south; Blender = (x, -z, y)):
  LV_Rocks  every static platform as a themed pillar / island / deck / masonry / metal / ice / cloud block,
            one smart-UV 2K texture baked from a procedural shader (strata, cracks, grass/moss/snow/sand caps, AO)
  LV_Back   the floor (river / sand / lava / ice / swamp / pit) + a valley or city that frames the level,
            vertex coloured; kept 25 m away from the path so it never blocks the camera
  LV_Kit    glowing crystals and other unlit extras
  K_Mech / K_Plank / K_Board   loose pieces the game clones for moving parts (top at y=0)
Every walkable top sits exactly at the collider top.
"""
import bpy, bmesh, sys, os, math, random, json, tempfile
from mathutils import Vector, noise

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
KEY = argv[0] if argv else '1-1'
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = next((os.path.abspath(a) for a in argv[1:] if a.endswith('.glb')), os.path.join(ROOT, 'assets', 'levels', 'lv_' + KEY + '.glb'))
PREVIEW = next((a for a in argv[1:] if a.endswith('.png')), None)
FAST = 'fast' in argv
D = json.load(open(os.path.join(HERE, 'data', 'lv_' + KEY + '.json')))
PIECES = D['pieces']; WALK = [dict(x0=w[0], x1=w[1], z0=w[2], z1=w[3], top=w[4], yTop=w[5]) for w in D['walk']]
BD = D['bounds']; THEME = D['theme']
random.seed(hash(KEY) & 0xffff)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
V = Vector
def G(x, y, z): return V((x, -z, y))

# ---------------------------------------------------------------- helpers
def hexc(h): return V(((h >> 16 & 255) / 255, (h >> 8 & 255) / 255, (h & 255) / 255))
def lin(c): return V([x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c])
def sstep(a, b, x): t = max(0., min(1., (x - a) / (b - a))); return t * t * (3 - 2 * t)
def clamp(x, a=0., b=1.): return max(a, min(b, x))
def mix(a, b, t): return a.lerp(b, clamp(t))
def nz(x, y, z, s=1.): return noise.noise(V((x * s, y * s, z * s)))
def fbm(x, y, z, s=1., o=3):
    a = 0; amp = 1; tot = 0; f = s
    for i in range(o): a += noise.noise(V((x * f + i * 17.3, y * f, z * f))) * amp; tot += amp; amp *= .5; f *= 2.03
    return a / tot
def hsh(*k): return (math.sin(sum(v * c for v, c in zip(k, (127.1, 311.7, 74.7, 19.3)))) * 43758.5453) % 1

# ---------------------------------------------------------------- themes (sRGB hex)
# strata: rock layer colours; cap: what grows on top; style: default pillar style; floor: what is below; back: backdrop
THEMES = {
  'jungle':  dict(strata=[0xb89a72, 0xa08b78, 0xc0a47a, 0x9a8b7c, 0xae8668, 0xbcae92], cap='grass', grass=(0x3c6e1e, 0x76a83a), moss=(0x41662a, 0x7c9e3a),
                  wood=[0x8a5a32, 0x9c6838, 0x7c4e2a, 0xa87444], floor='water', water=0x2f6a6a, back='hills', hill=(0x2f5a22, 0x5e8a3a, 0x8aa66a), drop=12),
  'temple':  dict(strata=[0xd8b884, 0xc9a26e, 0xe2c896, 0xb8925e, 0xd4ac78, 0xc49a66], cap='sand', grass=(0x7a8a3a, 0xa8b25a), moss=(0x6a7a3a, 0x9aa25a), sand=(0xd8bc84, 0xf0d8a4),
                  wood=[0x9a7448, 0xa8844e, 0x8a6a40], floor='sand', water=0xd4b47c, back='hills', hill=(0xb8915a, 0xd4ae74, 0xead0a0), drop=10, style='brick'),
  'factory': dict(strata=[0x6a727c, 0x5a626c, 0x7a828a, 0x646a70], cap='metal', grass=(0x7c8790, 0x9aa4ac), moss=(0x5a6066, 0x7a8086),
                  wood=[0x4a5560, 0x56626c, 0x404a54], floor='pit', water=0x1a1612, glow=0xff7a20, back='city', hill=(0x2a2e34, 0x3e444c, 0x5a6068), drop=14, style='metal'),
  'sky':     dict(strata=[0xe0d0b0, 0xd0bc98, 0xe8dcc0, 0xc8b490, 0xdcc8a4], cap='grass', grass=(0x5e9a34, 0x9ac85a), moss=(0x6a9a3a, 0x9ac05a),
                  wood=[0xa8743e, 0xb88448, 0x986a38], floor='none', water=0xffffff, back='islands', hill=(0x9ab0c8, 0xbccce0, 0xdce6f2), drop=0, float=True),
  'core':    dict(strata=[0x3e3640, 0x4a404a, 0x342e36, 0x544850, 0x2e2830], cap='ash', grass=(0x5a4a50, 0x7a6a6a), moss=(0x4a3a40, 0x6a5a5a),
                  wood=[0x4a4a52, 0x56565e, 0x3e3e46], floor='lava', water=0xff5a14, glow=0xff6a20, back='spires', hill=(0x1e181e, 0x2e262e, 0x4a3a40), drop=12, style='rock'),
  'crystal': dict(strata=[0x4a4f7a, 0x3e4268, 0x585e8a, 0x444872, 0x52567e], cap='moss', grass=(0x3a5a6a, 0x5a8a9a), moss=(0x3a5a70, 0x5a8aa0),
                  wood=[0x5a4a3a, 0x6a5a44, 0x4a3e30], floor='pit', water=0x10142a, glow=0x80e8ff, back='cave', hill=(0x1a1c34, 0x2a2e4c, 0x3e4468), drop=14, crystals=(0x80e8ff, 0xc890ff)),
  'frost':   dict(strata=[0x5c6a80, 0x4e5c72, 0x687890, 0x56647a, 0x6e7e94], cap='snow', grass=(0xe8f0fa, 0xffffff), moss=(0xc8d8e8, 0xe8f0fa),
                  wood=[0x7a5a40, 0x8a6a4a, 0x6a4e38], floor='ice', water=0x9ad0e8, back='hills', hill=(0xb8c8dc, 0xdce6f2, 0xf6fafe), drop=12),
  'marsh':   dict(strata=[0x6a6648, 0x5a5a3e, 0x74704e, 0x605c40, 0x6e6a4a], cap='moss', grass=(0x4a6a24, 0x7a9a3a), moss=(0x3e5a20, 0x6a8a30),
                  wood=[0x5a3e24, 0x6a4a2c, 0x4e341e], floor='swamp', water=0x3e4a26, back='hills', hill=(0x2e3a1e, 0x46542a, 0x6a7448), drop=8, style='root'),
  'clock':   dict(strata=[0xa0705a, 0x8a5e4a, 0xb07e64, 0x946652, 0xa87660], cap='tile', grass=(0x8a4a3a, 0xb06a4a), moss=(0x6a6a4a, 0x8a8a5a),
                  wood=[0xc8a050, 0xb89040, 0xd8b060], floor='pit', water=0x2a2420, glow=0xffd070, back='city', hill=(0x4a3a3a, 0x6a5450, 0x8a7068), drop=16, style='brick'),
  'citadel': dict(strata=[0x4a4048, 0x564a52, 0x3e363e, 0x5e5258, 0x463c44], cap='ash', grass=(0x5a4a4a, 0x6e5a5a), moss=(0x4a4040, 0x5e5050),
                  wood=[0x3a3a40, 0x46464c, 0x303036], floor='lava', water=0xff4a30, glow=0xff4060, back='spires', hill=(0x1e181e, 0x2e2428, 0x463a40), drop=12, style='brick'),
}
TH = dict(THEMES.get(THEME, THEMES['jungle']))
TH.update({k: v for k, v in (D.get('dress') or {}).items() if k in ('floor', 'water', 'back', 'drop', 'cap')})
STRATA = [hexc(h) for h in TH['strata']]
FLOAT = TH.get('float', False)
FY = BD['y0'] - TH['drop'] if not FLOAT else BD['y0'] - 40

class MB:
    def __init__(s): s.v = []; s.c = []; s.f = []; s.m = []; s.k = []; s.k2 = []
    def vert(s, p, col, cap=(0, 0, 0), cap2=(0, 0, 0)): s.v.append(V(p)); s.c.append(V(col)); s.k.append(cap); s.k2.append(cap2); return len(s.v) - 1
    def face(s, idx, mat=0): s.f.append(tuple(idx)); s.m.append(mat)

MATS = {}
def kit_mat(name, rough=.9, two=False, emit=None):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Col'
    nt.links.new(vc.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = 0
    if emit is not None:
        nt.links.new(vc.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emit
    m.use_backface_culling = not two
    MATS[name] = m; return m
def flat_mat(name, col, rough=.2, emit=0, metal=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*lin(hexc(col)), 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit: b.inputs['Emission Color'].default_value = (*lin(hexc(col)), 1); b.inputs['Emission Strength'].default_value = emit
    MATS[name] = m; return m

def to_object(name, mb, mats, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata([G(*p) for p in mb.v], [], mb.f)
    for nm in mats: me.materials.append(MATS[nm])
    for i, p in enumerate(me.polygons): p.material_index = mb.m[i] if i < len(mb.m) else 0; p.use_smooth = smooth
    ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    for i, c in enumerate(mb.c): ca.data[i].color = (*lin(c), 1)
    for nm, arr in (('Cap', mb.k), ('Cap2', mb.k2)):
        cp = me.color_attributes.new(nm, 'FLOAT_COLOR', 'POINT')
        for i, k in enumerate(arr): cp.data[i].color = (*k, 1)
    me.color_attributes.active_color = ca
    me.validate(clean_customdata=False)
    ob = bpy.data.objects.new(name, me); scene.collection.objects.link(ob); return ob

def fix_normals(ob):
    bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free()

def cube(mb, x0, x1, y0, y1, z0, z1, col, mat=0, cap2=(1, 0, 0), colfn=None):
    P = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    ix = [mb.vert(p, colfn(V(p)) if colfn else col, (0, 0, 0), cap2) for p in P]
    for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (0, 4, 7, 3)): mb.face([ix[i] for i in f], mat)

def beam(mb, a, b, t, col, cap2=(1, 0, 0)):
    d = b - a; u = d.normalized(); s = u.cross(V((1, 0, 0))).normalized() if abs(u.x) < .9 else u.cross(V((0, 1, 0))).normalized(); w = u.cross(s).normalized()
    rings = [[e + (s * sx + w * sy) * t / 2 for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for e in (a, b)]
    ia = [[mb.vert(p, col * (.85 if k else 1), (0, 0, 0), cap2) for p in ring] for k, ring in enumerate(rings)]
    for i in range(4): j = (i + 1) % 4; mb.face([ia[0][i], ia[0][j], ia[1][j], ia[1][i]])
    mb.face(ia[0][::-1]); mb.face(ia[1])

# ---------------------------------------------------------------- strata colour (shared by every rock)
LH = 3.2
def layer(x, y):
    yy = y + 1.4 * fbm(x * .035, 0, 4.4, 1, 2) + 60; k = math.floor(yy / LH); return k, yy / LH - k
def strata_col(x, y, z=0.):
    k, fr = layer(x, y); P = STRATA
    c = P[int(hsh(k, 2.2) * len(P)) % len(P)].lerp(P[int(hsh(k + 1, 2.2) * len(P)) % len(P)], sstep(.75, 1, fr) * .5)
    c = c * (1.1 if fr > .86 else .72 if fr < .06 else .84 + .2 * sstep(.06, .3, fr))
    vo = noise.voronoi(V((x * .16 + z * .1, y * .07, z * .16)), distance_metric='DISTANCE')[1][0]
    return c * (.93 + .14 * hsh(round(vo.x * 7), round(vo.y * 7)))

# ---------------------------------------------------------------- pillar: a rounded-rect prism with a slab edge, tapering body, lumps
ROCKS = MB(); KIT = MB(); BACK = MB(); GLOW = MB()
CAPS = {'grass': ((1, 0, 0), (0, 0, 0)), 'moss': ((0, 1, 0), (0, 0, 0)), 'snow': ((0, 0, 0), (0, 1, 0)), 'sand': ((0, 0, 0), (0, 0, 1)),
        'metal': ((0, 0, 0), (1, 0, 0)), 'tile': ((0, 0, 0), (1, 0, 0)), 'ash': ((0, 1, 0), (0, 0, 0)), 'none': ((0, 0, 0), (0, 0, 0))}

def rrect(x0, x1, z0, z1, r, step=.5):
    """perimeter of a rounded rectangle with outward normals: list of (x, z, nx, nz)"""
    r = min(r, (x1 - x0) * .45, (z1 - z0) * .45); pts = []
    cs = [(x1 - r, z1 - r, 0.), (x0 + r, z1 - r, math.pi / 2), (x0 + r, z0 + r, math.pi), (x1 - r, z0 + r, 1.5 * math.pi)]
    for q, (cx, cz, a0) in enumerate(cs):
        for i in range(4):
            a = a0 + (math.pi / 2) * i / 3; pts.append((cx + math.cos(a) * r, cz + math.sin(a) * r, math.cos(a), math.sin(a)))
        nx, nzv = math.cos(a0 + math.pi / 2), math.sin(a0 + math.pi / 2)
        ncx, ncz, na = cs[(q + 1) % 4]; ex, ez = pts[-1][0], pts[-1][1]; tx, tz = ncx + math.cos(na) * r, ncz + math.sin(na) * r
        L = math.hypot(tx - ex, tz - ez); n = max(1, int(L / step))
        for j in range(1, n): t = j / n; pts.append((ex + (tx - ex) * t, ez + (tz - ez) * t, nx, nzv))
    return pts

def pillar(mb, a, style, cap, bottom, opts=None):
    """one static platform. style: rock / brick / metal / ice / root / cloud.  bottom: y of the base (FY) or None = floating island"""
    o = opts or {}
    x0, x1, z0, z1, top = a['x0'], a['x1'], a['z0'], a['z1'], a['top']
    W = x1 - x0; Dp = z1 - z0; m = min(W, Dp); sd = (x0 * 1.37 + z0 * .71 + top * .3) % 50
    lumpy = style in ('rock', 'root', 'ice')
    per = rrect(x0, x1, z0, z1, .35 if style != 'metal' else .12, .45)
    slab = .8 if style != 'metal' else .5
    # rings: (depth below top, scale of the lump, inset)
    if bottom is None:
        depth = max(2.6, m * .95 + 1.2); rows = [0, .12, slab * .5, slab]
        k = 5; rows += [slab + (depth - slab) * (i / k) ** .8 for i in range(1, k + 1)]
    else:
        depth = top - bottom; rows = [0, .12, slab * .5, slab]
        d = slab
        while d < depth - .01:
            d = min(depth, d + (.9 if d < 4 else 1.8 if d < 12 else 3.2)); rows.append(d)
    capm, cap2m = CAPS.get(cap, CAPS['none'])
    soft = cap in ('grass', 'moss', 'snow', 'sand') and style not in ('metal', 'ice', 'cloud')
    rings = []
    for ri, dt in enumerate(rows):
        y = top - dt; ring = []
        for (px, pz, nx, nzv) in per:
            if ri == 0: disp = -.02
            elif ri == 1:      # soft caps roll over the edge as a lip (grass tuft / snow cornice) so the edge reads at a glance
                if soft: disp = (.24 if cap == 'snow' else .16) + .05 * fbm(px * .9 + sd, 0, pz * .9, 1, 2)
                else: disp = .05 if style not in ('metal', 'brick') else 0.
            else:
                lump = fbm(px * .4 + sd, y * .35, pz * .4, 1, 3) if lumpy else 0.
                kq, fr = layer(px, y)
                if dt <= slab + .01: disp = (-abs(lump) * .2 - .05) if lumpy else -.04
                else:
                    step = ((hsh(kq, sd) - .5) * .45 - .2 * sstep(.8, .98, fr)) if style == 'rock' else 0
                    disp = lump * .45 + step
                    if bottom is None:
                        t = (dt - slab) / max(.1, depth - slab); disp -= (m * .5) * t ** 1.4
                    else:
                        disp -= min((dt - slab) * .22, m * .22) if style in ('rock', 'root') else min((dt - slab) * .05, .25)
            x = px + nx * disp; z = pz + nzv * disp
            if bottom is None and ri == len(rows) - 1:     # island tip
                x = (x0 + x1) / 2 + (x - (x0 + x1) / 2) * .08; z = (z0 + z1) / 2 + (z - (z0 + z1) / 2) * .08
            c = colour_for(style, x, y, z, dt, sd)
            g = (0, 0, 0); g2 = (1, 0, 0) if style in ('metal',) else (0, 0, 0)
            if ri <= 1: g = capm; g2 = tuple(max(u, v) for u, v in zip(g2, cap2m))
            elif (lumpy or soft) and dt < .25 + (.9 if cap in ('grass', 'moss') else .55) * (fbm(px * 1.2, 0, pz * 1.2, 1, 2) * .5 + .5):
                f = .8; g = tuple(v * f for v in capm); g2 = tuple(max(u, v * f) for u, v in zip(g2, cap2m))
            if style == 'ice': g = (0, 0, 1)
            ring.append(mb.vert((x, y, z), c, g, g2))
        rings.append(ring)
    mat = 1 if style == 'ice' or a.get('slick') else 0
    n = len(per)
    for r in range(len(rings) - 1):
        for i in range(n): j = (i + 1) % n; mb.face([rings[r][i], rings[r][j], rings[r + 1][j], rings[r + 1][i]], mat)
    # top: fan from the centre (flat, exactly at the collider top)
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    ci = mb.vert((cx, top, cz), colour_for(style, cx, top, cz, 0, sd), capm if style != 'ice' else (0, 0, 1), cap2m if style != 'metal' else (1, 0, 0))
    # inner ring for a nicer gradient
    for i in range(n): j = (i + 1) % n; mb.face([ci, rings[0][j], rings[0][i]][::-1] if False else [rings[0][i], rings[0][j], ci], mat)
    if bottom is None:
        tip = mb.vert((cx, top - depth - .6, cz), colour_for(style, cx, top - depth, cz, depth, sd) * .7)
        last = rings[-1]
        for i in range(n): j = (i + 1) % n; mb.face([last[j], last[i], tip], mat)
    return per, [V(mb.v[i]) for i in rings[-1]]

def colour_for(style, x, y, z, dt, sd):
    if style == 'brick':
        row = math.floor((y + 40) / .62); off = .55 if row % 2 else 0; col = math.floor((x + z * .9 + off) / 1.15)
        c = STRATA[int(hsh(row, col) * len(STRATA)) % len(STRATA)] * (.9 + .16 * hsh(col, row, 3))
        fy = ((y + 40) / .62) % 1; fx = ((x + z * .9 + off) / 1.15) % 1
        if fy < .08 or fx < .05: c = c * .62
        return c * (1 - .28 * sstep(2, 14, dt))
    if style == 'metal':
        band = math.floor((y + 40) / 1.2); c = STRATA[band % len(STRATA)] * (.92 + .1 * hsh(band, 1))
        if ((y + 40) / 1.2) % 1 < .07: c = c * .55
        return c * (1 - .3 * sstep(2, 16, dt))
    if style == 'ice':
        return mix(hexc(0xdff4ff), hexc(0x6aa8d8), sstep(0, 5, dt) * .8 + .2 * (fbm(x * .3, y * .3, z * .3) * .5 + .5))
    if style == 'cloud':
        return hexc(0xffffff) * (.88 + .12 * (fbm(x, y, z) * .5 + .5))
    if style == 'root':
        w = TH['wood']; return hexc(w[int(hsh(round(x * 2), round(z * 2)) * len(w)) % len(w)]) * (.85 + .2 * (fbm(x * 2, y * .2, z * 2) * .5 + .5)) * (1 - .3 * sstep(1, 8, dt))
    return strata_col(x, y, z) * (1 - .32 * sstep(1.5, 12, dt))

def deck(mb, a, bottom):
    x0, x1, z0, z1, top = a['x0'], a['x1'], a['z0'], a['z1'], a['top']
    rnd = random.Random(int(x0 * 10 + top * 7 + z0)); W = [hexc(h) for h in TH['wood']]
    along_x = (x1 - x0) >= (z1 - z0)
    # planks run across the travel direction
    if along_x:
        x = x0
        while x < x1 - .05:
            w = rnd.uniform(.3, .4); xe = min(x1, x + w); c = rnd.choice(W) * rnd.uniform(.88, 1.08)
            cube(mb, x + .015, xe - .015, top - .14, top, z0 - rnd.uniform(0, .08), z1 + rnd.uniform(0, .12), c); x = xe
        for zz in (z0 + .45, z1 - .45): cube(mb, x0, x1, top - .42, top - .14, zz - .13, zz + .13, W[2] * .7)
    else:
        z = z0
        while z < z1 - .05:
            w = rnd.uniform(.3, .4); ze = min(z1, z + w); c = rnd.choice(W) * rnd.uniform(.88, 1.08)
            cube(mb, x0 - rnd.uniform(0, .08), x1 + rnd.uniform(0, .12), top - .14, top, z + .015, ze - .015, c); z = ze
        for xx in (x0 + .45, x1 - .45): cube(mb, xx - .13, xx + .13, top - .42, top - .14, z0, z1, W[2] * .7)
    # posts
    pb = bottom if bottom is not None else top - 2.2
    for px in (x0 + .3, x1 - .3):
        for pz in (z0 + .3, z1 - .3):
            cube(mb, px - .17, px + .17, pb, top - .14, pz - .17, pz + .17, W[1] * .75)
    if bottom is not None and top - bottom > 3:
        beam(mb, V((x0 + .3, top - .5, z1 - .3)), V((x1 - .3, top - 3.2, z1 - .3)), .18, W[0] * .7)

def cloud(mb, a):
    x0, x1, z0, z1, top = a['x0'], a['x1'], a['z0'], a['z1'], a['top']
    pillar(mb, a, 'cloud', 'none', None)

def crystals(mb, cx, top, cz, n, rnd, scale=1.):
    cols = TH.get('crystals', (0x80e8ff, 0xc890ff))
    for i in range(n):
        h = rnd.uniform(.6, 1.8) * scale; r = rnd.uniform(.12, .28) * scale
        px = cx + rnd.uniform(-.5, .5) * scale; pz = cz + rnd.uniform(-.5, .5) * scale
        tilt = V((rnd.uniform(-.4, .4), 1, rnd.uniform(-.4, .4))).normalized()
        base = V((px, top - .2, pz)); tipp = base + tilt * h
        c = hexc(cols[i % 2]) * rnd.uniform(.8, 1.1)
        ring = []
        for k in range(6):
            ang = k * math.pi / 3; ring.append(mb.vert(base + V((math.cos(ang) * r, 0, math.sin(ang) * r)), c * .6, (0, 0, 0), (1, 0, 0)))
        mid = [mb.vert(base + tilt * h * .75 + V((math.cos(k * math.pi / 3) * r * 1.05, 0, math.sin(k * math.pi / 3) * r * 1.05)), c, (0, 0, 0), (1, 0, 0)) for k in range(6)]
        tp = mb.vert(tipp, c * 1.3, (0, 0, 0), (1, 0, 0))
        for k in range(6):
            j = (k + 1) % 6; mb.face([ring[k], ring[j], mid[j], mid[k]]); mb.face([mid[k], mid[j], tp])

# ---------------------------------------------------------------- small shapes: blobs (boulders, tree crowns) and cones (icicles, pines)
PHI = (1 + 5 ** .5) / 2
ICO_V = [(-1, PHI, 0), (1, PHI, 0), (-1, -PHI, 0), (1, -PHI, 0), (0, -1, PHI), (0, 1, PHI), (0, -1, -PHI), (0, 1, -PHI), (PHI, 0, -1), (PHI, 0, 1), (-PHI, 0, -1), (-PHI, 0, 1)]
ICO_F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
def blob(mb, c, r, col, sq=1., rough=.2, shade=True, cap2=(0, 0, 0)):
    ix = []
    for v in ICO_V:
        d = V(v).normalized(); k = 1 + rough * nz(c.x * 1.7 + d.x * 2, c.y + d.y * 2, c.z * 1.7 + d.z * 2)
        p = c + V((d.x * r * k, d.y * r * k * sq, d.z * r * k))
        ix.append(mb.vert(p, col * ((.72 + .38 * (d.y * .5 + .5)) if shade else 1), (0, 0, 0), cap2))
    for f in ICO_F: mb.face([ix[i] for i in f])
def cone(mb, base, r, h, col, n=6, tipcol=None, cap2=(0, 0, 0)):
    ring = [mb.vert(base + V((math.cos(k * 2 * math.pi / n) * r, 0, math.sin(k * 2 * math.pi / n) * r)), col, (0, 0, 0), cap2) for k in range(n)]
    tp = mb.vert(base + V((0, h, 0)), tipcol if tipcol is not None else col, (0, 0, 0), cap2)
    for k in range(n): mb.face([ring[k], ring[(k + 1) % n], tp])
    mb.face(ring[::-1])
def quad(mb, a, b, c, d, col, cap2=(0, 0, 0)):
    mb.face([mb.vert(p, col, (0, 0, 0), cap2) for p in (a, b, c, d)])
def quad2(mb, a, b, c, d, col):
    quad(mb, a, b, c, d, col); quad(mb, d, c, b, a, col)

FOAM = MB()
VINE_THEMES = ('jungle', 'marsh')
def edge_dress(a, style, cap, bottom, per, base, rnd):
    """details that hang off a platform's edge: vines, icicles, hazard / brass trims, capstones, shore foam, rubble"""
    x0, x1, z0, z1, top = a['x0'], a['x1'], a['z0'], a['z1'], a['top']
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    height = (top - bottom) if bottom is not None else max(2.6, min(x1 - x0, z1 - z0) * .95 + 1.2)
    # vines: jungle / marsh, on the faces the camera sees (south + the two sides)
    if THEME in VINE_THEMES and style in ('rock', 'root', 'brick') and cap in ('grass', 'moss'):
        gc = [hexc(TH['grass'][0]) * .8, hexc(TH['grass'][1]) * .7, hexc(TH['moss'][0])]
        for (px, pz, nx, nzv) in per[::2]:
            if nzv < .3 and abs(nx) < .7: continue
            if rnd.random() > .34: continue
            L = rnd.uniform(.8, min(3.6, height - .6))
            if L < .6: continue
            p = V((px + nx * .14, top - .08, pz + nzv * .14)); seg = .45; col = rnd.choice(gc)
            ph = rnd.uniform(0, 6)
            for s in range(int(L / seg)):
                q = p + V((math.sin(ph + s * .9) * .06 + nx * .04, -seg, math.cos(ph + s * .7) * .06 + nzv * .04))
                beam(KIT, p, q, .075, col * .8)
                if rnd.random() < .8:      # a leaf: a little two-sided diamond
                    lc = col * rnd.uniform(.9, 1.25); sx = rnd.choice((-1, 1))
                    o = V((nx * .02 + (-nzv) * .14 * sx, -.05, nzv * .02 + nx * .14 * sx))
                    a1 = q + V((0, .06, 0)); b1 = q + o + V((0, .1, 0)); c1 = q + o * 2.2; d1 = q + o + V((0, -.06, 0))
                    quad(KIT, a1, b1, c1, d1, lc); quad(KIT, d1, c1, b1, a1, lc)
                p = q
    # grass tufts + the odd flower just inside the edge (soft caps only; the walkable centre stays clean)
    if cap in ('grass', 'moss') and style not in ('metal', 'ice', 'cloud'):
        gl = [hexc(TH['grass'][1]) * 1.05, hexc(TH['grass'][0]) * 1.2, hexc(TH['moss'][1])]
        fl_cols = [0xffe36a, 0xff8ab0, 0xffffff, 0xb98cff]
        for (px, pz, nx, nzv) in per:
            if rnd.random() > .32: continue
            bx, bz = px - nx * rnd.uniform(.1, .35), pz - nzv * rnd.uniform(.1, .35)
            for k in range(rnd.randint(4, 7)):
                ang = rnd.uniform(0, math.pi); h = rnd.uniform(.18, .46); w = .045
                ox, oz = bx + rnd.uniform(-.15, .15), bz + rnd.uniform(-.15, .15)
                dx, dz = math.cos(ang) * w, math.sin(ang) * w; lean = V((rnd.uniform(-.1, .1), 0, rnd.uniform(-.1, .1)))
                c = rnd.choice(gl) * rnd.uniform(.85, 1.15)
                KIT.face([KIT.vert(V((ox - dx, top - .02, oz - dz)), c * .7), KIT.vert(V((ox + dx, top - .02, oz + dz)), c * .7), KIT.vert(V((ox, top + h, oz)) + lean, c * 1.15)])
            if rnd.random() < .12:
                fc = hexc(rnd.choice(fl_cols)); blob(KIT, V((bx, top + .3, bz)), .07, fc, .6, 0, False)
                beam(KIT, V((bx, top - .02, bz)), V((bx, top + .28, bz)), .02, gl[1] * .7)
    # rock outcrops embedded in tall natural pillars so the silhouette is never a plain prism
    if style in ('rock', 'root') and height > 3.2:
        for k in range(rnd.randint(1, 3) + int(height / 8)):
            px, pz, nx, nzv = rnd.choice(per)
            if nzv < -.5: continue
            y = top - rnd.uniform(1.4, min(height - .8, 14))
            r = rnd.uniform(.5, 1.1)
            c = V((px + nx * r * .25, y, pz + nzv * r * .25))
            blob(KIT, c, r, colour_for(style, c.x, c.y, c.z, top - y, 0) * .95, .65, .3, True, (0, 0, 0))
    # icicles under snow cornices
    if cap == 'snow':
        for (px, pz, nx, nzv) in per:
            if rnd.random() > .42: continue
            L = rnd.uniform(.25, 1.0); r = rnd.uniform(.06, .13)
            b = V((px + nx * .2, top - .14, pz + nzv * .2))
            ring = [KIT.vert(b + V((math.cos(k * 1.2566) * r, 0, math.sin(k * 1.2566) * r)), hexc(0xe6f4ff)) for k in range(5)]
            tp = KIT.vert(b + V((0, -L, 0)), hexc(0x9ccbe8))
            for k in range(5): KIT.face([ring[(k + 1) % 5], ring[k], tp])
    # factory: yellow / black hazard band just under the walkable edge
    if style == 'metal' and THEME in ('factory',):
        acc = 0.
        for i in range(len(per)):
            (pa, za, nxa, nza), (pb, zb, nxb, nzb) = per[i], per[(i + 1) % len(per)]
            Ls = math.hypot(pb - pa, zb - za); stripe = int((acc + Ls * .5) / .55) % 2; acc += Ls
            col = hexc(0xf2c21a) if stripe else hexc(0x26262a)
            o = .045
            quad2(KIT, V((pa + nxa * o, top - .03, za + nza * o)), V((pb + nxb * o, top - .03, zb + nzb * o)),
                 V((pb + nxb * o, top - .24, zb + nzb * o)), V((pa + nxa * o, top - .24, za + nza * o)), col)
    # dark worlds: a thin glowing seam under the edge (ember in the volcano / citadel, faint cyan in the caves)
    if THEME in ('core', 'citadel', 'crystal') and style not in ('ice', 'cloud'):
        gcol = (hexc(0xff8a2a) if THEME != 'crystal' else hexc(TH.get('glow', 0x80e8ff)) * .35)
        for i in range(len(per)):
            (pa, za, nxa, nza), (pb, zb, nxb, nzb) = per[i], per[(i + 1) % len(per)]
            o = .08
            quad(GLOW, V((pa + nxa * o, top - .05, za + nza * o)), V((pb + nxb * o, top - .05, zb + nzb * o)),
                 V((pb + nxb * o, top - .26, zb + nzb * o)), V((pa + nxa * o, top - .26, za + nza * o)), gcol, (1, 0, 0))
    # clock: a brass trim strip; temple: a course of capstones
    if style == 'brick' and THEME == 'clock':
        for i in range(len(per)):
            (pa, za, nxa, nza), (pb, zb, nxb, nzb) = per[i], per[(i + 1) % len(per)]
            o = .04
            quad2(KIT, V((pa + nxa * o, top - .04, za + nza * o)), V((pb + nxb * o, top - .04, zb + nzb * o)),
                 V((pb + nxb * o, top - .17, zb + nzb * o)), V((pa + nxa * o, top - .17, za + nza * o)), hexc(0xd8a848))
    if style == 'brick' and THEME in ('temple', 'citadel'):
        sc = STRATA[2] * 1.1
        for (sa, sb, fixed, axis, sgn) in ((x0, x1, z1, 'x', 1), (x0, x1, z0, 'x', -1), (z0, z1, x0, 'z', -1), (z0, z1, x1, 'z', 1)):
            u = sa + .15
            while u < sb - .3:
                w = min(sb - .15 - u, rnd.uniform(.8, 1.2)); c = sc * rnd.uniform(.85, 1.08)
                lo, hi = (fixed - .1, fixed + .12) if sgn > 0 else (fixed - .12, fixed + .1)
                if axis == 'x': cube(KIT, u + .03, u + w - .03, top - .36, top - .03, lo, hi, c)
                else: cube(KIT, lo, hi, top - .36, top - .03, u + .03, u + w - .03, c)
                u += w
    # where a pillar stands in the floor: foam / glowing rim + a few boulders
    if bottom is not None and abs(bottom - (FY - 1)) < .01 and base:
        fl = TH['floor']
        if fl in ('water', 'swamp', 'lava'):
            inner = hexc(0xeef6f2) if fl == 'water' else hexc(0x9aa86a) if fl == 'swamp' else hexc(0xffc860)
            outer = hexc(TH['water']); tgt = GLOW if fl == 'lava' else FOAM
            ctr = V((cx, 0, cz)); pts = []
            for p in base:
                d = V((p.x - cx, 0, p.z - cz)); d = d.normalized() if d.length > .01 else V((1, 0, 0))
                w = .45 + .55 * (nz(p.x * .8, 0, p.z * .8) * .5 + .5)
                pts.append((V((p.x + d.x * .02, FY - .96, p.z + d.z * .02)), V((p.x + d.x * w, FY - .97, p.z + d.z * w))))
            ii = [(tgt.vert(a1, inner), tgt.vert(b1, outer)) for a1, b1 in pts]
            for k in range(len(ii)):
                j = (k + 1) % len(ii); tgt.face([ii[k][0], ii[j][0], ii[j][1], ii[k][1]])
        if fl != 'none':
            for k in range(rnd.randint(2, 4)):
                p = rnd.choice(base); d = V((p.x - cx, 0, p.z - cz)); d = d.normalized() if d.length > .01 else V((1, 0, 0))
                r = rnd.uniform(.35, 1.0); off = rnd.uniform(.1, .8) + r * .6
                c = V((p.x + d.x * off, FY - 1 + r * .25, p.z + d.z * off))
                blob(KIT, c, r, strata_col(c.x, c.y, c.z) * .8, .7, .25)

# ---------------------------------------------------------------- dispatch the static pieces
STYLE_OF = {'ground': None, 'pad': None, 'ledge': None, 'stone': None, 'brick': 'brick', 'metal': 'metal', 'ice': 'ice', 'cloud': 'cloud', 'root': 'root', 'crystal': 'rock'}
def walk_below(a):
    return [w for w in WALK if w['yTop'] < a['top'] - .5 and w['x1'] > a['x0'] - .3 and w['x0'] < a['x1'] + .3 and w['z1'] > a['z0'] - .3 and w['z0'] < a['z1'] + .3]

rnd = random.Random(7)
for a in PIECES:
    if a['t'] != 'plat': continue
    kind = a.get('kind', 'ledge')
    below = walk_below(a)
    bottom = None if FLOAT else FY - 1
    if below and not FLOAT: bottom = max(w['yTop'] for w in below) + 4.4      # never fill the head room of a walkway below
    if below and bottom is not None and bottom >= a['top'] - 1: bottom = None
    if kind == 'deck':
        deck(KIT, a, bottom); continue
    if kind == 'cloud' or (FLOAT and kind == 'cloud'):
        cloud(ROCKS, a); continue
    style = STYLE_OF.get(kind) or TH.get('style', 'rock')
    if kind in ('ground', 'pad') and style == 'metal': style = 'metal'
    if kind == 'stone' and style in ('brick', 'metal'): style = 'rock'
    cap = 'none' if style in ('ice',) else TH['cap']
    if style == 'brick' and TH['cap'] in ('grass', 'sand', 'moss'): cap = TH['cap']
    if a.get('slick'): style = 'ice'; cap = 'none'
    per, base = pillar(ROCKS, a, style, cap, bottom)
    edge_dress(a, style, cap, bottom, per, base, rnd)
    if (kind == 'crystal' or 'crystals' in TH) and rnd.random() < .7:
        side = rnd.choice((a['x0'] + .6, a['x1'] - .6)); crystals(GLOW, side, a['top'], a['z0'] + .7, rnd.randint(2, 4), rnd, .8)

# ---------------------------------------------------------------- the backdrop: floor + valley / city / spires / islands
WR = [(w['x0'], w['x1'], w['z0'], w['z1']) for w in WALK]
def dist_walk(x, z):
    d = 1e9
    for (x0, x1, z0, z1) in WR:
        dx = max(x0 - x, 0, x - x1); dz = max(z0 - z, 0, z - z1); d = min(d, math.hypot(dx, dz))
    return d

M = 90 if not FAST else 70
X0, X1, Z0, Z1 = BD['x0'] - M, BD['x1'] + M, BD['z0'] - M, BD['z1'] + M * .6
hill = [hexc(h) for h in TH['hill']]
back = TH['back']
TREE_THEMES = ('jungle', 'marsh', 'frost', 'temple', 'crystal'); TREES = []
if back in ('hills', 'cave'):
    st = 3.0 if not FAST else 4.5
    nu = int((X1 - X0) / st); nv = int((Z1 - Z0) / st); ids = {}
    near = 24 if back == 'hills' else 20
    for j in range(nv + 1):
        for i in range(nu + 1):
            x = X0 + (X1 - X0) * i / nu; z = Z0 + (Z1 - Z0) * j / nv; d = dist_walk(x, z)
            h = sstep(near, near + 50, d); n = fbm(x * .018, 3.3, z * .018, 1, 4) * .5 + .5
            hgt = FY - 1.5 + h * (18 + 46 * n) * (1.6 if back == 'cave' else 1) + 2.5 * fbm(x * .07, 1, z * .07)
            if z > BD['z1'] + 10: hgt = min(hgt, FY + 2 + (z - BD['z1']) * .1)       # keep the camera side open
            t = clamp((hgt - FY) / 50); c = mix(hill[0], hill[1], sstep(0, .35, t) + .25 * n) if t < .5 else mix(hill[1], hill[2], (t - .5) * 2)
            if back == 'hills' and TH['cap'] == 'snow' and t > .35: c = mix(c, hexc(0xf4f8fc), .8)
            ids[(i, j)] = BACK.vert((x, hgt, z), c * (.85 + .2 * n))
            if THEME in TREE_THEMES and d > near + 8 and z < BD['z1'] + 4 and t < .55 and hsh(i, j, 9.1) < (.09 if not FAST else .09):
                TREES.append((x + (hsh(i, j, 2) - .5) * st, hgt - .3, z + (hsh(i, j, 3) - .5) * st, 1.5 + 1.4 * hsh(i, j, 4)))
    for j in range(nv):
        for i in range(nu): BACK.face([ids[(i, j)], ids[(i, j + 1)], ids[(i + 1, j + 1)], ids[(i + 1, j)]])
    # tree silhouettes on the hills: round crowns (jungle / marsh) or snowy pines (frost)
    trk = hexc(0x4a3424)
    for (x, y, z, s) in TREES:
        if THEME == 'crystal':
            if hsh(x, z, 5) < .55: crystals(GLOW, x, y + .3, z, 3 + int(hsh(x, z) * 4), random.Random(int(x * 7 + z)), 2.2 * s)
            continue
        if THEME == 'temple':
            k = hsh(x, z, 6)
            if k < .25:      # step pyramid
                for j in range(5):
                    w2 = (5 - j) * 1.6 * s; cube(BACK, x - w2, x + w2, y - 1 + j * 1.4 * s, y + (j + 1) * 1.4 * s, z - w2, z + w2, mix(hill[1], hill[2], j / 5) * .95, 0, (0, 0, 0))
            elif k < .55:    # a row of columns with a lintel
                for j in range(4): beam(BACK, V((x + j * 1.6 * s, y - .5, z)), V((x + j * 1.6 * s, y + 4.5 * s, z)), .6 * s, hill[2] * .95)
                cube(BACK, x - .5 * s, x + 5.3 * s, y + 4.5 * s, y + 5.2 * s, z - .5 * s, z + .5 * s, hill[2], 0, (0, 0, 0))
            elif k < .7:     # obelisk
                prism_ = [BACK.vert(V((x + dx * .7 * s, y - .5, z + dz * .7 * s)), hill[1]) for dx, dz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                top_ = [BACK.vert(V((x + dx * .45 * s, y + 7 * s, z + dz * .45 * s)), hill[2]) for dx, dz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                for j in range(4): BACK.face([prism_[j], prism_[(j + 1) % 4], top_[(j + 1) % 4], top_[j]])
                cone(BACK, V((x, y + 7 * s, z)), .64 * s, 1.2 * s, hexc(0xe8c860), 4)
            else:            # palm
                beam(BACK, V((x, y, z)), V((x + .6 * s, y + 4 * s, z)), .3 * s, hexc(0x8a6a44))
                for j in range(6):
                    t = j * math.pi / 3; tip = V((x + .6 * s + math.cos(t) * 2.4 * s, y + 3.2 * s, z + math.sin(t) * 2.4 * s))
                    quad(BACK, V((x + .6 * s, y + 4.1 * s, z)), V((x + .6 * s, y + 4.1 * s, z)) + V((-math.sin(t) * .5 * s, 0, math.cos(t) * .5 * s)), tip, V((x + .6 * s, y + 4.1 * s, z)) + V((math.sin(t) * .5 * s, 0, -math.cos(t) * .5 * s)), hexc(0x5a8a2a))
            continue
        if THEME == 'frost':
            g = hexc(0x2f4a3e) * (.8 + .3 * hsh(x, z)); sn = hexc(0xeef4fa)
            beam(BACK, V((x, y, z)), V((x, y + 1.2 * s, z)), .3 * s, trk)
            for k, (yy, r, h) in enumerate(((1.0, 1.7, 2.6), (2.4, 1.3, 2.2), (3.6, .9, 1.9))):
                cone(BACK, V((x, y + yy * s, z)), r * s, h * s, g if k < 2 else mix(g, sn, .5), 7, sn)
        else:
            g = (hexc(TH['hill'][0]) if THEME == 'marsh' else hexc(TH['grass'][0])) * (.75 + .35 * hsh(x, z))
            hgt_t = (2.2 if THEME == 'marsh' else 3.0) * s
            beam(BACK, V((x, y, z)), V((x, y + hgt_t, z)), .32 * s, trk)
            blob(BACK, V((x, y + hgt_t + 1.0 * s, z)), 1.9 * s, g, .8, .3)
            blob(BACK, V((x + .9 * s, y + hgt_t + .3 * s, z + .5 * s)), 1.3 * s, g * 1.1, .8, .3)
elif back == 'city' or back == 'spires':
    rr = random.Random(3); gcol = hexc(TH.get('glow', 0xffd070))
    def prism(mb, cx, cz, y0, y1, r0, r1, n, col, jit=0., rot=0.):
        a = [rot + k * 2 * math.pi / n for k in range(n)]
        lo = [mb.vert(V((cx + math.cos(t) * r0 * (1 + jit * (hsh(cx, t) - .5)), y0, cz + math.sin(t) * r0 * (1 + jit * (hsh(cz, t) - .5)))), col * .72) for t in a]
        hi = [mb.vert(V((cx + math.cos(t) * r1 * (1 + jit * (hsh(t, cz) - .5)), y1, cz + math.sin(t) * r1 * (1 + jit * (hsh(t, cx) - .5)))), col * 1.05) for t in a]
        for k in range(n): j = (k + 1) % n; mb.face([lo[k], lo[j], hi[j], hi[k]])
        mb.face(hi[::-1]); return hi
    def windows(x0, x1, y0, y1, zf, rate):
        y = y0 + 1.6
        while y < y1 - 1.4:
            x = x0 + .7
            while x < x1 - .9:
                if rr.random() < rate: cube(GLOW, x, x + .6, y, y + 1.0, zf, zf + .06, gcol * rr.uniform(.45, 1.0), 0, (1, 0, 0))
                x += 1.35
            y += 3.0
    def building(cx, cz, w, h, c, d):
        tiers = [(w, h * (.55 if h > 14 else 1))]
        if h > 14: tiers.append((w * .74, h * .85))
        if h > 26 and rr.random() < .6: tiers.append((w * .48, h))
        y0 = FY - 2
        for k, (tw, ty) in enumerate(tiers):
            yt = FY + ty
            cube(BACK, cx - tw / 2, cx + tw / 2, y0, yt, cz - tw / 2, cz + tw / 2, c * (1 - .06 * k), 0, (0, 0, 0))
            cube(BACK, cx - tw / 2 - .25, cx + tw / 2 + .25, yt - .35, yt, cz - tw / 2 - .25, cz + tw / 2 + .25, c * .62, 0, (0, 0, 0))   # cornice
            if d < 95: windows(cx - tw / 2, cx + tw / 2, max(y0, FY), yt, cz + tw / 2 + .01, .38)
            y0 = yt
        tw = tiers[-1][0]; yt = y0
        if THEME == 'clock':
            if rr.random() < .14:      # clock tower: shaft, glowing face, spire
                th = rr.uniform(8, 14); cube(BACK, cx - 1.3, cx + 1.3, yt, yt + th, cz - 1.3, cz + 1.3, c * .9, 0, (0, 0, 0))
                ring = [GLOW.vert(V((cx + math.cos(t) * 1.05, yt + th - 1.6 + math.sin(t) * 1.05, cz + 1.32)), gcol) for t in [k * math.pi / 8 for k in range(16)]]
                cen = GLOW.vert(V((cx, yt + th - 1.6, cz + 1.32)), gcol * 1.2)
                for k in range(16): GLOW.face([ring[k], ring[(k + 1) % 16], cen])
                cone(BACK, V((cx, yt + th, cz)), 1.9, 4.5, hexc(0x3e4a5a), 4, hexc(0xd8a848))
            else:
                rc = hexc(rr.choice((0x8a3a2e, 0x6a3a40, 0x3e4a5a))) * rr.uniform(.85, 1.1); rh = tw * rr.uniform(.35, .6); e = .35
                A = V((cx - tw / 2 - e, yt, cz - tw / 2 - e)); Bq = V((cx + tw / 2 + e, yt, cz - tw / 2 - e)); C = V((cx + tw / 2 + e, yt, cz + tw / 2 + e)); Dq = V((cx - tw / 2 - e, yt, cz + tw / 2 + e))
                R0 = V((cx - tw / 2 - e, yt + rh, cz)); R1 = V((cx + tw / 2 + e, yt + rh, cz))
                quad(BACK, A, Bq, R1, R0, rc * .85); quad(BACK, Dq, R0, R1, C, rc)
                BACK.face([BACK.vert(A, c), BACK.vert(R0, c), BACK.vert(Dq, c)]); BACK.face([BACK.vert(Bq, c), BACK.vert(C, c), BACK.vert(R1, c)])
                if rr.random() < .45: cube(BACK, cx + tw * .18, cx + tw * .18 + .7, yt, yt + rh + 1.2, cz - .35, cz + .35, c * .8, 0, (0, 0, 0))
        else:
            r = rr.random()
            if r < .35:        # sawtooth workshop roof
                n = max(2, int(tw / 1.8)); s = tw / n
                for k in range(n):
                    xa = cx - tw / 2 + k * s
                    quad(BACK, V((xa, yt, cz - tw / 2)), V((xa, yt + 1.6, cz - tw / 2)), V((xa, yt + 1.6, cz + tw / 2)), V((xa, yt, cz + tw / 2)), c * .8)
                    quad(BACK, V((xa, yt + 1.6, cz - tw / 2)), V((xa + s, yt, cz - tw / 2)), V((xa + s, yt, cz + tw / 2)), V((xa, yt + 1.6, cz + tw / 2)), c * .95)
            elif r < .7:       # smokestacks with a glowing band
                for k in range(rr.randint(1, 2)):
                    sr = rr.uniform(.5, .9); sh = rr.uniform(6, 14); sx = cx + rr.uniform(-tw / 4, tw / 4)
                    prism(BACK, sx, cz, yt - .5, yt + sh, sr * 1.15, sr, 10, c * .7)
                    cube(GLOW, sx - sr - .05, sx + sr + .05, yt + sh - 1.4, yt + sh - .9, cz - sr - .05, cz + sr + .05, gcol, 0, (1, 0, 0))
            else:              # water tank on legs
                for (lx, lz) in ((-1, -1), (1, -1), (1, 1), (-1, 1)): beam(BACK, V((cx + lx * .9, yt, cz + lz * .9)), V((cx + lx * .9, yt + 2.2, cz + lz * .9)), .14, c * .5)
                prism(BACK, cx, cz, yt + 2.2, yt + 4.4, 1.3, 1.3, 12, c * .85); cone(BACK, V((cx, yt + 4.4, cz)), 1.4, .9, c * .7, 12)
            if rr.random() < .5: beam(BACK, V((cx + tw * .3, FY - 2, cz + tw / 2 + .25)), V((cx + tw * .3, yt, cz + tw / 2 + .25)), .35, c * .55)
    for gx in range(int((X1 - X0) / 9)):
        for gz in range(int((Z1 - Z0) / 9)):
            cx = X0 + gx * 9 + rr.uniform(-1.5, 1.5); cz = Z0 + gz * 9 + rr.uniform(-1.5, 1.5)
            d = dist_walk(cx, cz)
            if d < 26 or cz > BD['z1'] + 6: continue
            if back == 'city':
                if rr.random() < .5: continue
                w = rr.uniform(4.5, 8); h = (BD['y1'] - FY) * rr.uniform(.3, 1.1) + sstep(26, 90, d) * 30
                building(cx, cz, w, h, hill[rr.randint(0, 2)] * rr.uniform(.8, 1.05), d)
            elif THEME == 'citadel' and rr.random() < .3:     # castle towers with crenellations, glowing slits and a roof
                if rr.random() < .4: continue
                r = rr.uniform(1.8, 3.2); h = (BD['y1'] - FY) * rr.uniform(.5, 1.2) + sstep(26, 90, d) * 20; c = hill[rr.randint(1, 2)]
                prism(BACK, cx, cz, FY - 2, FY + h, r * 1.1, r, 10, c)
                for k in range(0, 10, 2):
                    t = k * 2 * math.pi / 10
                    cube(BACK, cx + math.cos(t) * r - .35, cx + math.cos(t) * r + .35, FY + h, FY + h + .9, cz + math.sin(t) * r - .35, cz + math.sin(t) * r + .35, c, 0, (0, 0, 0))
                for k in range(int(h / 5)): cube(GLOW, cx - .15, cx + .15, FY + 3 + k * 5, FY + 4.4 + k * 5, cz + r - .05, cz + r + .05, gcol, 0, (1, 0, 0))
                cone(BACK, V((cx, FY + h + .9, cz)), r * 1.15, r * 1.6, hexc(0x2a1e24), 10, hexc(0x5a2030))
            else:              # jagged basalt spire: stacked, leaning, lumpy segments with glowing cracks
                if rr.random() < .5: continue
                r = rr.uniform(2, 4.6); h = (BD['y1'] - FY) * rr.uniform(.4, 1.3) + sstep(26, 90, d) * 25
                c = hill[rr.randint(0, 2)]; y = FY - 2; px, pz = cx, cz; segs = rr.randint(3, 5)
                for k in range(segs):
                    y1 = y + (FY + h - y) / (segs - k) * rr.uniform(.8, 1.1); r1 = r * (1 - (k + 1) / (segs + 1.5))
                    nx_, nz_ = px + rr.uniform(-.6, .6), pz + rr.uniform(-.6, .6)
                    prism(BACK, px, pz, y, y1, r, r1 * 1.08, 7, c * rr.uniform(.85, 1.1), .35, rr.uniform(0, 1))
                    if k < segs - 1 and rr.random() < .6:
                        cube(GLOW, px - r1 * .9, px + r1 * .9, y1 - .25, y1 - .05, pz + r1 * .55, pz + r1 * .95, gcol * .9, 0, (1, 0, 0))
                    y, r, px, pz = y1, r1, nx_, nz_
                cone(BACK, V((px, y, pz)), r * 1.05, r * 2.4, c * 1.1, 7)
    cube(BACK, X0, X1, FY - 3, FY - 1.9, Z0, Z1, hill[0] * .6, 0, (0, 0, 0))
elif back == 'islands':
    rr = random.Random(5)
    for i in range(30):
        ang = rr.uniform(0, math.pi * 2); R = rr.uniform(45, 115)
        cx = (BD['x0'] + BD['x1']) / 2 + math.cos(ang) * R; cz = (BD['z0'] + BD['z1']) / 2 + math.sin(ang) * R
        if cz > BD['z1'] + 4 or dist_walk(cx, cz) < 30: continue
        s = rr.uniform(3, 9); top = BD['y0'] + rr.uniform(-12, 22)
        pillar(BACK, dict(x0=cx - s, x1=cx + s, z0=cz - s * .8, z1=cz + s * .8, top=top), 'rock', 'grass', None)
        g = hexc(TH['grass'][0]); trk = hexc(0x6a4a2e)
        for k in range(rr.randint(1, 4)):
            tx, tz = cx + rr.uniform(-s * .6, s * .6), cz + rr.uniform(-s * .5, s * .5); ts = rr.uniform(.8, 1.6)
            beam(BACK, V((tx, top - .2, tz)), V((tx, top + 2.4 * ts, tz)), .3 * ts, trk)
            blob(BACK, V((tx, top + 3.2 * ts, tz)), 1.5 * ts, g * rr.uniform(.8, 1.15), .85, .3)
        for k in range(rr.randint(2, 5)):
            blob(BACK, V((cx + rr.uniform(-s * .8, s * .8), top + .2, cz + rr.uniform(-s * .6, s * .6))), rr.uniform(.5, 1.0), g * 1.15, .6, .3)
        if rr.random() < .35:
            wx = cx + rr.uniform(-s * .5, s * .5); wz = cz + s * .8
            quad(GLOW, V((wx - .6, top - .1, wz + .05)), V((wx + .6, top - .1, wz + .05)), V((wx + .4, top - s * 1.4, wz + .4)), V((wx - .4, top - s * 1.4, wz + .4)), hexc(0xcfeaff) * .5)

# floor plane (water / lava / sand / ice / swamp / pit)
FLOOR = MB()
fl = TH['floor']
if fl != 'none':
    st = 6; nu = int((X1 - X0) / st); nv = int((Z1 - Z0) / st); ids = {}
    for j in range(nv + 1):
        for i in range(nu + 1):
            x = X0 + (X1 - X0) * i / nu; z = Z0 + (Z1 - Z0) * j / nv
            n = fbm(x * .05, 0, z * .05, 1, 3) * .5 + .5
            y = FY - 1 + (n * .8 if fl in ('sand', 'pit') else 0)
            c = hexc(TH['water']) * (.85 + .25 * n)
            ids[(i, j)] = FLOOR.vert((x, y, z), c)
    for j in range(nv):
        for i in range(nu): FLOOR.face([ids[(i, j)], ids[(i, j + 1)], ids[(i + 1, j + 1)], ids[(i + 1, j)]])

# ---------------------------------------------------------------- bake shader (procedural -> texture)
def bake_material(img):
    m = bpy.data.materials.new('Bake'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links
    for n in list(N): N.remove(n)
    out = N.new('ShaderNodeOutputMaterial'); em = N.new('ShaderNodeEmission'); Lk.new(em.outputs[0], out.inputs[0])
    geo = N.new('ShaderNodeNewGeometry')
    nsep = N.new('ShaderNodeSeparateXYZ'); Lk.new(geo.outputs['Normal'], nsep.inputs[0])
    def node(t, **kw):
        n = N.new(t)
        for k, v in kw.items(): setattr(n, k, v)
        return n
    def math_(op, a, b=None):
        n = node('ShaderNodeMath', operation=op)
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: Lk.new(v, n.inputs[i])
        return n.outputs[0]
    def mixc(fac, a, b, blend='MIX'):
        n = node('ShaderNodeMix', data_type='RGBA', blend_type=blend); n.clamp_factor = True
        ins = [s for s in n.inputs if s.type == 'RGBA']; fin = [s for s in n.inputs if s.name == 'Factor' and s.type == 'VALUE'][0]
        if isinstance(fac, (int, float)): fin.default_value = fac
        else: Lk.new(fac, fin)
        for s, v in zip(ins, (a, b)):
            if isinstance(v, tuple): s.default_value = (*v, 1)
            else: Lk.new(v, s)
        return [o for o in n.outputs if o.type == 'RGBA'][0]
    def mrange(v, a, b, c=0., d=1.):
        n = node('ShaderNodeMapRange'); Lk.new(v, n.inputs['Value']); n.inputs['From Min'].default_value = a; n.inputs['From Max'].default_value = b
        n.inputs['To Min'].default_value = c; n.inputs['To Max'].default_value = d; n.clamp = True; return n.outputs['Result']
    def tex_noise(scale, detail=3, vec=None):
        n = node('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail
        Lk.new(vec or geo.outputs['Position'], n.inputs['Vector']); return n
    def lc(h): return tuple(lin(hexc(h)))
    def mulf(base, f):
        cm = node('ShaderNodeCombineColor'); Lk.new(f, cm.inputs[0]); Lk.new(f, cm.inputs[1]); Lk.new(f, cm.inputs[2])
        return mixc(1, base, cm.outputs[0], 'MULTIPLY')
    base = node('ShaderNodeVertexColor', layer_name='Col').outputs['Color']
    c1 = node('ShaderNodeSeparateColor'); Lk.new(node('ShaderNodeVertexColor', layer_name='Cap').outputs['Color'], c1.inputs[0])
    c2 = node('ShaderNodeSeparateColor'); Lk.new(node('ShaderNodeVertexColor', layer_name='Cap2').outputs['Color'], c2.inputs[0])
    rough = math_('SUBTRACT', 1, c2.outputs[0])            # 1 = natural rock, 0 = plain (metal / wood)
    base = mulf(base, mrange(tex_noise(.45, 4).outputs['Fac'], .32, .68, .84, 1.12))
    base = mulf(base, mrange(tex_noise(5.0, 3).outputs['Fac'], .35, .65, .9, 1.06))
    def cracks(vs_, scale, width, strength, base):
        vo = node('ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); vo.inputs['Scale'].default_value = scale
        warp = tex_noise(scale * 1.7, 2)
        vs = node('ShaderNodeVectorMath', operation='MULTIPLY'); Lk.new(geo.outputs['Position'], vs.inputs[0]); vs.inputs[1].default_value = vs_
        va = node('ShaderNodeVectorMath', operation='MULTIPLY_ADD'); Lk.new(warp.outputs['Color'], va.inputs[0]); va.inputs[1].default_value = (.3 / scale,) * 3
        Lk.new(vs.outputs[0], va.inputs[2]); Lk.new(va.outputs[0], vo.inputs['Vector'])
        f = mrange(vo.outputs['Distance'], 0, width, 1 - strength, 1)
        f = math_('ADD', math_('MULTIPLY', f, rough), math_('SUBTRACT', 1, rough))
        return mulf(base, f)
    # rain streaks: noise stretched along the height, darkening natural rock in vertical bands
    sv = node('ShaderNodeVectorMath', operation='MULTIPLY'); Lk.new(geo.outputs['Position'], sv.inputs[0]); sv.inputs[1].default_value = (1.6, 1.6, .09)
    stf = mrange(tex_noise(1.0, 4, sv.outputs[0]).outputs['Fac'], .42, .66, .74, 1.04)
    base = mulf(base, math_('ADD', math_('MULTIPLY', stf, rough), math_('SUBTRACT', 1, rough)))
    base = cracks((1, 1, .35), .34, .03, .45, base)
    base = cracks((1, 1, 1), 1.3, .02, .2, base)
    pt = mrange(geo.outputs['Pointiness'], .45, .55, .78, 1.2)
    base = mulf(base, math_('ADD', math_('MULTIPLY', pt, rough), math_('MULTIPLY', math_('SUBTRACT', 1, rough), 1.0)))
    up = mrange(nsep.outputs['Z'], .35, .7)
    # moss (Cap.G + mossy up-facing natural rock)
    mm = math_('MAXIMUM', math_('MULTIPLY', math_('MULTIPLY', up, rough), mrange(tex_noise(.25, 3).outputs['Fac'], .45, .6, 0, .7)), c1.outputs[1])
    if TH['cap'] in ('snow', 'metal', 'tile'): mm = c1.outputs[1]
    base = mixc(mm, base, mixc(mrange(tex_noise(1.3, 3).outputs['Fac'], .35, .65), lc(TH['moss'][0]), lc(TH['moss'][1])))
    # grass (Cap.R)
    g = mixc(mrange(tex_noise(.6, 3).outputs['Fac'], .35, .65), lc(TH['grass'][0]), lc(TH['grass'][1]))
    g = mulf(g, mrange(tex_noise(6, 2).outputs['Fac'], .3, .7, .8, 1.1))
    base = mixc(c1.outputs[0], base, g)
    # snow (Cap2.G): white with blue shade, plus natural snow on up-facing faces in frost
    sm = c2.outputs[1]
    if TH['cap'] == 'snow': sm = math_('MAXIMUM', sm, math_('MULTIPLY', up, mrange(tex_noise(.4, 3).outputs['Fac'], .4, .55)))
    base = mixc(sm, base, mixc(mrange(tex_noise(2, 3).outputs['Fac'], .3, .7), lc(0xd6e4f2), lc(0xffffff)))
    # sand (Cap2.B)
    base = mixc(c2.outputs[2], base, mixc(mrange(tex_noise(3, 3).outputs['Fac'], .3, .7), lc(TH.get('sand', (0xd8bc84, 0xf0d8a4))[0]), lc(TH.get('sand', (0xd8bc84, 0xf0d8a4))[1])))
    # wet / ice (Cap.B): glossy darker
    base = mixc(math_('MULTIPLY', c1.outputs[2], .35), base, mixc(.6, base, lc(0x6a8aa0), 'MULTIPLY'))
    # metal / tile tops: panel seams
    psep = N.new('ShaderNodeSeparateXYZ'); Lk.new(geo.outputs['Position'], psep.inputs[0])
    sx = math_('LESS_THAN', math_('FRACT', math_('MULTIPLY', psep.outputs['X'], 1 / 2.4)), .022)
    sy = math_('LESS_THAN', math_('FRACT', math_('MULTIPLY', psep.outputs['Y'], 1 / 1.6)), .03)
    seam = math_('MULTIPLY', math_('MULTIPLY', math_('MAXIMUM', sx, sy), c2.outputs[0]), mrange(nsep.outputs['Z'], .8, .95))
    base = mulf(base, math_('SUBTRACT', 1, math_('MULTIPLY', seam, .5)))
    ao = node('ShaderNodeAmbientOcclusion', samples=16); ao.inputs['Distance'].default_value = 2.5
    base = mulf(base, mrange(ao.outputs['AO'], 0, 1, .32, 1))
    Lk.new(base, em.inputs['Color'])
    tn = N.new('ShaderNodeTexImage'); tn.image = img; N.active = tn
    return m

def bake_tex(ob, name, finals):
    R = 1024 if FAST else 2048
    img = bpy.data.images.new(name, R, R, alpha=False); img.colorspace_settings.name = 'sRGB'
    ob.data.materials.clear(); ob.data.materials.append(bake_material(img))
    scene.render.engine = 'CYCLES'; scene.cycles.samples = 4 if FAST else 12; scene.cycles.device = 'CPU'
    scene.render.bake.margin = 4; scene.render.bake.target = 'IMAGE_TEXTURES'
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.bake(type='EMIT')
    path = os.path.join(tempfile.gettempdir(), name + '_bake.png'); img.filepath_raw = path; img.file_format = 'PNG'; img.save()
    ob.data.materials.clear()
    for mname, rough in finals:
        m = bpy.data.materials.new(mname); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = img; nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
        b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = 0
        ob.data.materials.append(m)

def smart_uv(ob):
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=.004, area_weight=0, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode='OBJECT')

# ---------------------------------------------------------------- kit pieces for moving parts (top at y=0)
def kit_pieces():
    obs = []; rr = random.Random(5); W = [hexc(h) for h in TH['wood']]
    mech = TH.get('style', 'rock')
    mb = MB()
    if FLOAT:
        a = dict(x0=-1.5, x1=1.5, z0=-2, z1=2, top=0); pillar(mb, a, 'cloud', 'none', None)
    elif mech == 'metal' or THEME in ('core', 'citadel', 'clock'):
        cube(mb, -1.5, 1.5, -.35, 0, -2, 2, STRATA[2] * 1.05, 0, (1, 0, 0))
        cube(mb, -1.4, 1.4, -1.1, -.35, -1.9, 1.9, STRATA[1] * .8, 0, (1, 0, 0))
        for sx in (-1.25, 1.25):
            for sz in (-1.7, 1.7): cube(mb, sx - .08, sx + .08, -.02, .03, sz - .08, sz + .08, STRATA[3] * 1.2, 0, (1, 0, 0))
        g = hexc(TH.get('glow', 0xffc24a))
        for sz in (-2.01, 2.01): cube(mb, -1.2, 1.2, -.75, -.6, sz - .02, sz + .02, g, 0, (1, 0, 0))
    elif THEME == 'frost':
        a = dict(x0=-1.5, x1=1.5, z0=-2, z1=2, top=0); pillar(mb, a, 'ice', 'snow', -1.2)
    else:
        a = dict(x0=-1.5, x1=1.5, z0=-2, z1=2, top=0); pillar(mb, a, 'brick' if mech == 'brick' else 'rock', TH['cap'] if TH['cap'] != 'metal' else 'none', -1.25)
    obs.append(to_object('K_Mech', mb, ['Kit', 'Wet']))
    mb = MB(); w = 3.0; x = -w / 2
    while x < w / 2 - .05:
        pw = min(w / 2 - x, rr.uniform(.38, .5)); c = rr.choice(W) * rr.uniform(1.15, 1.3)
        cube(mb, x + .02, x + pw - .02, -.16 - rr.uniform(0, .03), 0, -2 + rr.uniform(0, .1), 2 - rr.uniform(0, .1), c)
        for zz in (-1.4, 1.4):          # nail heads over the cross battens
            cube(mb, x + pw / 2 - .035, x + pw / 2 + .035, -.005, .012, zz - .035, zz + .035, hexc(0x3a3632))
        x += pw
    for zz in (-1.4, 1.4): cube(mb, -w / 2, w / 2, -.34, -.16, zz - .1, zz + .1, W[2] * .6)
    obs.append(to_object('K_Plank', mb, ['Kit', 'Wet']))
    mb = MB(); c = W[0]
    cube(mb, -.45, .45, -.2, 0, -1.6, 1.6, c)
    for zz in (-1.35, 1.35): cube(mb, -.47, .47, -.24, -.17, zz - .06, zz + .06, hexc(0x6a5a40))
    obs.append(to_object('K_Board', mb, ['Kit', 'Wet']))
    for o in obs: fix_normals(o)
    return obs

def bake_ao(ob, dist=1.6, floor=.45):
    me = ob.data
    ao = me.color_attributes.new('AO', 'BYTE_COLOR', 'POINT'); me.color_attributes.active_color = ao
    scene.render.engine = 'CYCLES'; scene.cycles.samples = 16 if FAST else 32; scene.render.bake.target = 'VERTEX_COLORS'
    scene.world.light_settings.distance = dist
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.bake(type='AO')
    col = me.color_attributes['Col']; ao = me.color_attributes['AO']
    for i in range(len(me.vertices)):
        k = floor + (1 - floor) * ao.data[i].color[0]; c = col.data[i].color; col.data[i].color = (c[0] * k, c[1] * k, c[2] * k, 1)
    me.color_attributes.remove(me.color_attributes['AO']); me.color_attributes.active_color = me.color_attributes['Col']

# ---------------------------------------------------------------- build + export
scene.world = bpy.data.worlds.new('W')
kit_mat('Kit', .88, True); kit_mat('Wet', .3); kit_mat('Back', .95, True); kit_mat('Glow', .5, True, 2.5)
fl_rough = {'water': .12, 'ice': .2, 'swamp': .3, 'lava': .6, 'sand': .95, 'pit': .9}.get(fl, .9)
flat_mat('Floor', TH['water'], fl_rough, 3.0 if fl == 'lava' else 0)

obs = []
rock_ob = to_object('LV_Rocks', ROCKS, ['Kit', 'Wet']); fix_normals(rock_ob); obs.append(rock_ob)
kit_ob = None
if KIT.v:
    # crystals + windows glow; decks are lit: split by Cap2.R==1 and colour brightness is fine -> one 'Kit' object with AO
    kit_ob = to_object('LV_Kit', KIT, ['Kit']); fix_normals(kit_ob); obs.append(kit_ob)
glow_ob = to_object('LV_Glow', GLOW, ['Glow']) if GLOW.v else None
if glow_ob: fix_normals(glow_ob); obs.append(glow_ob)
if FOAM.v:
    kit_mat('Foam', .35, True); foam_ob = to_object('LV_Foam', FOAM, ['Foam']); fix_normals(foam_ob); obs.append(foam_ob)
back_ob = to_object('LV_Back', BACK, ['Back']) if BACK.v else None
if back_ob: fix_normals(back_ob); obs.append(back_ob)
floor_ob = None
if FLOOR.v:
    floor_ob = to_object('LV_Floor', FLOOR, ['Floor']); fix_normals(floor_ob)
    floor_ob.parent = back_ob if back_ob else None; obs.append(floor_ob)
pieces = kit_pieces()
print('verts rocks', len(rock_ob.data.vertices), 'kit', len(kit_ob.data.vertices) if kit_ob else 0, 'back', len(back_ob.data.vertices) if back_ob else 0)

smart_uv(rock_ob)
bake_tex(rock_ob, 'lv_' + KEY + '_rocks', [('Rock', .9), ('RockWet', .28)])
if kit_ob: bake_ao(kit_ob)
for o in pieces: bake_ao(o, 1.2, .5)
if back_ob and not FAST: bake_ao(back_ob, 6, .55)

for o in pieces: o.location = (0, 0, -60)
bpy.ops.object.select_all(action='DESELECT')
for o in obs + pieces: o.select_set(True)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_yup=True, export_animations=False,
                          export_image_format='JPEG', export_jpeg_quality=88)
print('EXPORTED', OUT, os.path.getsize(OUT))

if PREVIEW:
    for o in pieces: o.hide_render = True
    cam = bpy.data.cameras.new('cam'); cam.sensor_fit = 'VERTICAL'; cam.angle = math.radians(52); co = bpy.data.objects.new('cam', cam); scene.collection.objects.link(co)
    scene.camera = co
    sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 3.5; so = bpy.data.objects.new('sun', sun); scene.collection.objects.link(so)
    so.rotation_euler = (math.radians(50), math.radians(-20), math.radians(-30))
    scene.world.use_nodes = True; scene.world.node_tree.nodes['Background'].inputs[0].default_value = (.55, .7, .9, 1)
    scene.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
    scene.render.resolution_x = 1100; scene.render.resolution_y = 508
    cx = (BD['x0'] + BD['x1']) / 2; cz = (BD['z0'] + BD['z1']) / 2; cy = (BD['y0'] + BD['y1']) / 2
    span = max(BD['x1'] - BD['x0'], BD['z1'] - BD['z0'])
    co.location = G(cx, cy + span * .45, BD['z1'] + span * .55); d = G(cx, cy, cz) - co.location; co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = PREVIEW; bpy.ops.render.render(write_still=True)
    print('PREVIEW', PREVIEW)
