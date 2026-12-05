"""1-3 Waterfall Chase — the level art (cliff-fortress climb), built from the game's own layout.

Run:  blender -b --factory-startup -P tools/blender/level_1-3.py -- <out.glb> [preview.png] [fast]

Reads tools/blender/data/level_1-3.json (exported from GB13: every rock / deck / rampart / facade / ground piece
and the walkable volumes). Builds, in game coordinates (x east, y up, z south; Blender = (x, -z, y)):
  L13_Cliff   sculpted cliff + canyon walls, one baked 2K painted texture (strata, cracks, moss, wet streaks, AO)
  L13_Kit     every static piece (rock ledges/pads with grass lips, plank walkways, masonry walls, ground, gorge),
              vertex painted, AO baked into the vertex colours. Materials: Kit, Wet (slick stone), Lip (2-sided), Dark
  K_*         loose kit pieces the game clones for moving parts: K_Mech (3 x 4 m carved block, top at 0),
              K_Plank25 / K_Plank3 (crumbling planks), K_Board_a/b/c (bridge boards 1 x 3.2 m)
Collision stays in the game; every walkable top here sits exactly at the collider top.
"""
import bpy, bmesh, sys, os, math, random, json
from mathutils import Vector, noise

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[0]) if argv else os.path.abspath('l13_art.glb')
PREVIEW = next((a for a in argv[1:] if a.endswith('.png')), None)
FAST = 'fast' in argv
HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(HERE, 'data', 'level_1-3.json')))
CLIFF = D['cliff']['z']; TOP = D['cliff']['top']; FALLS = D['cliff']['falls']
WALK = [dict(x0=w[0], x1=w[1], z0=w[2], z1=w[3], top=w[4], yTop=w[5]) for w in D['walk']]
random.seed(13)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
V = Vector
def G(x, y, z): return V((x, -z, y))                       # game -> blender

# ---------------------------------------------------------------- helpers
def hexc(h): return V(((h >> 16 & 255) / 255, (h >> 8 & 255) / 255, (h & 255) / 255))
def lin(c): return V([x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c])
def sstep(a, b, x): t = max(0., min(1., (x - a) / (b - a))); return t * t * (3 - 2 * t)
def clamp(x, a=0., b=1.): return max(a, min(b, x))
def mix(a, b, t): return a.lerp(b, clamp(t))
def nz(x, y, z, s=1.): return noise.noise(V((x * s, y * s, z * s)))            # ~[-1,1]
def fbm(x, y, z, s=1., o=3):
    a = 0; amp = 1; tot = 0; f = s
    for i in range(o): a += noise.noise(V((x * f + i * 17.3, y * f, z * f))) * amp; tot += amp; amp *= .5; f *= 2.03
    return a / tot
def hsh(*k): return (math.sin(sum(v * c for v, c in zip(k, (127.1, 311.7, 74.7, 19.3)))) * 43758.5453) % 1

class MB:
    """mesh builder in game coordinates: verts, faces, per-vertex colours, per-face material index"""
    def __init__(s): s.v = []; s.c = []; s.f = []; s.m = []; s.k = []
    def vert(s, p, col, cap=(0, 0, 0)): s.v.append(V(p)); s.c.append(V(col)); s.k.append(cap); return len(s.v) - 1
    def face(s, idx, mat=0): s.f.append(tuple(idx)); s.m.append(mat)
    def extend(s, o):
        n = len(s.v); s.v += o.v; s.c += o.c; s.k += o.k; s.f += [tuple(i + n for i in f) for f in o.f]; s.m += o.m

MATS = {}
def kit_mat(name, rough=.9, two=False, unlit=False):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Col'
    nt.links.new(vc.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = 0
    m.use_backface_culling = not two
    MATS[name] = m; return m
MAT_ORDER = ['Kit', 'Wet', 'Lip', 'Dark']
def mats_init():
    kit_mat('Kit', .9); kit_mat('Wet', .28); kit_mat('Lip', .95, two=True); kit_mat('Dark', 1, two=True)

def to_object(name, mb, mats=MAT_ORDER, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata([G(*p) for p in mb.v], [], mb.f)
    for nm in mats: me.materials.append(MATS[nm])
    for i, p in enumerate(me.polygons): p.material_index = mb.m[i] if i < len(mb.m) else 0; p.use_smooth = smooth
    ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    for i, c in enumerate(mb.c): ca.data[i].color = (*lin(c), 1)
    if any(any(k) for k in mb.k):
        cp = me.color_attributes.new('Cap', 'FLOAT_COLOR', 'POINT')
        for i, k in enumerate(mb.k): cp.data[i].color = (*k, 1)
    me.color_attributes.active_color = ca
    me.validate(clean_customdata=False)
    ob = bpy.data.objects.new(name, me); scene.collection.objects.link(ob); return ob

def cube(mb, x0, x1, y0, y1, z0, z1, col, mat=0, bev=.0, colfn=None):
    """box by corners with an optional chamfer (bev) on every edge: a 26-face rounded block"""
    if bev <= 0:
        P = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        ix = [mb.vert(p, colfn(V(p)) if colfn else col) for p in P]
        for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (0, 4, 7, 3)):
            mb.face([ix[i] for i in f], mat)
        return
    b = min(bev, (x1 - x0) * .45, (y1 - y0) * .45, (z1 - z0) * .45)
    # chamfered box: 24 verts (each corner split in 3) -> 6 main faces, 12 edge faces, 8 corner triangles
    cx = (x0 + x1) / 2; cy = (y0 + y1) / 2; cz = (z0 + z1) / 2; hx = (x1 - x0) / 2; hy = (y1 - y0) / 2; hz = (z1 - z0) / 2
    idx = {}
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                for ax in range(3):
                    p = [cx + sx * hx, cy + sy * hy, cz + sz * hz]
                    # pull in the two axes other than ax
                    for k, (s, c) in enumerate(((sx, 0), (sy, 1), (sz, 2))):
                        if k != ax: p[k] -= s * b
                    q = V(p); idx[(sx, sy, sz, ax)] = mb.vert(q, colfn(q) if colfn else col)
    def F(lst): mb.face([idx[k] for k in lst], mat)
    # main faces (ax = face axis)
    for s in (-1, 1):
        f = [(s, -1, -1, 0), (s, 1, -1, 0), (s, 1, 1, 0), (s, -1, 1, 0)]; F(f if s < 0 else f[::-1])
        f = [(-1, s, -1, 1), (-1, s, 1, 1), (1, s, 1, 1), (1, s, -1, 1)]; F(f if s < 0 else f[::-1])
        f = [(-1, -1, s, 2), (1, -1, s, 2), (1, 1, s, 2), (-1, 1, s, 2)]; F(f if s < 0 else f[::-1])
    # edge faces
    for sy in (-1, 1):
        for sz in (-1, 1):   # edges along x
            f = [(-1, sy, sz, 1), (1, sy, sz, 1), (1, sy, sz, 2), (-1, sy, sz, 2)]
            F(f if (sy * sz) > 0 else f[::-1])
    for sx in (-1, 1):
        for sz in (-1, 1):   # edges along y
            f = [(sx, -1, sz, 0), (sx, 1, sz, 0), (sx, 1, sz, 2), (sx, -1, sz, 2)]
            F(f[::-1] if (sx * sz) > 0 else f)
    for sx in (-1, 1):
        for sy in (-1, 1):   # edges along z
            f = [(sx, sy, -1, 0), (sx, sy, 1, 0), (sx, sy, 1, 1), (sx, sy, -1, 1)]
            F(f if (sx * sy) > 0 else f[::-1])
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                f = [(sx, sy, sz, 0), (sx, sy, sz, 1), (sx, sy, sz, 2)]
                F(f if sx * sy * sz > 0 else f[::-1])

def fix_normals(ob):
    bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free()

# ---------------------------------------------------------------- palettes (sRGB)
ROCK_D, ROCK_M, ROCK_L = hexc(0x5e5249), hexc(0x94826d), hexc(0xc9b89a)
ROCK_W = hexc(0xa98a66)       # warm band
GRASS_D, GRASS_M, GRASS_L = hexc(0x34621a), hexc(0x548a28), hexc(0x7eaa3a)
MOSS_D, MOSS_L = hexc(0x4a6e26), hexc(0x7ea23a)
WET_D, WET_M, WET_L = hexc(0x2f434c), hexc(0x4f6b76), hexc(0x86a3ab)
ALGAE = hexc(0x2f6a55)
WOOD = [hexc(0x8a5a32), hexc(0x9c6838), hexc(0x7c4e2a), hexc(0xa87444), hexc(0x8e6036)]
WOOD_DK = hexc(0x4e331c)
STONE = [hexc(0x9d9380), hexc(0x8f8571), hexc(0xaba089), hexc(0x857d6c), hexc(0x978a74)]
MORTAR = hexc(0x5d584c)
PALE = [hexc(0xc8ab7a), hexc(0xd6bb88), hexc(0xb89a6a)]
DIRT = hexc(0x6e5a40)

# ---------------------------------------------------------------- strata: one layered-rock colour shared by the cliff and every ledge
PAL0 = hexc(0xa58e72)
PAL = [PAL0.lerp(hexc(h), .5) for h in (0xb89a72, 0xa08b78, 0xc0a47a, 0x9a8b7c, 0xae8668, 0xbcae92, 0x958c82, 0xac9372)]
LH = 3.8
def layer(x, y):
    yy = y + 1.6 * fbm(x * .035, 0, 4.4, 1, 2) + 40
    k = math.floor(yy / LH); return k, yy / LH - k
def strata_col(x, y, z=0.):
    k, fr = layer(x, y)
    c = PAL[int(hsh(k, 2.2) * len(PAL)) % len(PAL)].lerp(PAL[int(hsh(k + 1, 2.2) * len(PAL)) % len(PAL)], sstep(.75, 1, fr) * .5)
    c = c * (1.08 if fr > .82 else .84 + .2 * sstep(0, .2, fr))
    vo = noise.voronoi(V((x * .16, y * .07, 3.3)), distance_metric='DISTANCE')[1][0]
    c = c * (.93 + .14 * hsh(round(vo.x * 7), round(vo.y * 7)))
    return c

# ---------------------------------------------------------------- the rock bottom profile (same rule as the game)
def bottom_fn(x0, x1, top, z0, z1, kind):
    front = z1; drop = (2.4, 7.5) if kind == 'pad' else (1.6, 1.6) if kind == 'stone' else (1.5, 6.5)
    below = [w for w in WALK if w['yTop'] < top - .4 and w['x1'] > x0 - 1.6 and w['x0'] < x1 + 1.6]
    zb = z0 if kind == 'stone' else -61.5
    if kind != 'stone':
        for w in below:
            if w['z1'] <= z0 + .01 and top - 1.2 < w['yTop'] + 4.6: zb = max(zb, w['z1'] + .25)
    def b(x, z):
        t = clamp((front - z) / (front - CLIFF)); y = top - drop[0] - (drop[1] - drop[0]) * t ** 1.3
        for w in below:
            if w['x0'] - 1.6 < x < w['x1'] + 1.6 and w['z0'] - .6 < z < w['z1'] + .6: y = max(y, w['yTop'] + 4.6)
        return min(y, top - 1.1)
    return zb, drop, b

ROCKS = MB()          # baked like the cliff
def seg_box_rock(mb, x0, x1, y0, top, z0, z1, bottom, opts):
    """a chunk of the cliff: flat top at `top`, a chiselled slab edge, then a body tapering back into the wall"""
    sg = opts.get('seg', .5); sd = opts.get('seed', (x0 * 1.37 + z0 * .71 + top * .3) % 50)
    kind = opts.get('kind', 'ledge'); wet = opts.get('wet', False); cap = opts.get('cap', 'grass'); J = opts.get('jit', .22)
    slab = opts.get('slab', .9); taper = opts.get('taper', .32)
    nx = max(2, round((x1 - x0) / sg)); nzs = max(2, round((z1 - z0) / sg)); ny = max(3, round((top - y0) / sg))
    keys = {}; faces = []
    for (axis, side) in ((0, 0), (0, 1), (1, 0), (1, 1), (2, 0), (2, 1)):
        dims = [nx, ny, nzs]; a, b_ = [d for d in range(3) if d != axis]
        for i in range(dims[a]):
            for j in range(dims[b_]):
                q = []
                for (di, dj) in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    p = [0, 0, 0]; p[axis] = side * dims[axis]; p[a] = i + di; p[b_] = j + dj; q.append(tuple(p)); keys[tuple(p)] = 1
                faces.append(q)
    order = {}
    W = x1 - x0; Dp = z1 - z0
    for kk in keys:
        i, j, k = kk; u, v, w = i / nx, j / ny, k / nzs
        ox = x0 + W * u; oz = z0 + Dp * w
        yb = bottom(ox, oz); istop = j == ny; isbot = j == 0
        y = top - (top - yb) * (1 - v)
        dx = (-1 if i == 0 else 1 if i == nx else 0); dz = (-1 if k == 0 else 1 if k == nzs else 0)
        x, z = ox, oz
        dt = top - y
        if not istop:
            lump = fbm(ox * .4 + sd, y * .4, oz * .4, 1, 3)
            kq, fr = layer(ox, y)
            step = (hsh(kq, sd) - .5) * .5 - .25 * sstep(.8, .98, fr)
            cell = noise.voronoi(V((ox * .6 + sd, y * .5, oz * .6)), distance_metric='DISTANCE')[0][0]
            chisel = (.3 - cell) * .6 * J / .22
            if dt < slab:      # the slab edge right under the walk surface: only ever cut inward
                disp = -abs(lump) * .22 - .06 * sstep(0, slab, dt)
            else:
                body = lump * J * 1.8 + step + chisel
                ins = (dt - slab) * taper
                disp = body - ins
            if dz == 1: z += disp; z = max(z, z0 + .3)
            if dx: x += dx * max(disp, -W * .38)
            if isbot: y -= abs(lump) * .7 + .15
            elif dt > slab: y += lump * .2
            if dz == -1 and kind != 'stone': z = min(z, z0)
            if dz == -1 and kind == 'stone': z -= disp
        else:
            x -= dx * .015; z -= dz * .015
        c = strata_col(x, y, z) * (.92 if kind != 'pad' else 1) * (1 - .3 * sstep(1.5, 8, dt))
        g = 0.; m = 0.; wt = 0.
        if wet: wt = 1.
        elif istop:
            if cap == 'grass': g = 1.
            else: m = 1.
        else:
            drip = .3 + .55 * (fbm(x * 1.2, 0, z * 1.2, 1, 2) * .5 + .5)
            if dt < drip and kind != 'stone':
                f = sstep(drip, drip * .25, dt)
                if cap == 'grass': g = f * .9
                else: m = f
        order[kk] = mb.vert((x, y, z), c, (g, m, wt))
    mat = 1 if wet else 0
    for q in faces: mb.face([order[k] for k in q], mat)

def grass_lip(mb, x0, x1, top, z0, z1, sides='lrf', moss=False, sd=0.):
    """a hanging grass/moss skirt round the top edge (front and the two ends; never on the cliff side)"""
    top_c = (GRASS_M if not moss else MOSS_L); bot_c = (GRASS_D if not moss else MOSS_D) * .7
    def strip(pts, outv):
        n = len(pts); idx = []
        for i, (x, z) in enumerate(pts):
            hang = .16 + .38 * (fbm(x * 1.1 + sd, 0, z * 1.1, 1, 2) * .5 + .5) + (.12 if i % 2 else 0)
            o = outv
            a = mb.vert((x + o[0] * .05, top + .025, z + o[1] * .05), top_c * (1.05 + .1 * nz(x, 1, z, 2)))
            b = mb.vert((x + o[0] * .16, top - hang, z + o[1] * .16), bot_c)
            idx.append((a, b))
        for i in range(n - 1):
            a0, b0 = idx[i]; a1, b1 = idx[i + 1]; mb.face([a0, a1, b1, b0], 2)
    st = .45
    if 'f' in sides:
        xs = [x0 + (x1 - x0) * t / max(1, round((x1 - x0) / st)) for t in range(round((x1 - x0) / st) + 1)]
        strip([(x, z1) for x in xs], (0, 1))
    if 'l' in sides:
        zs = [z0 + (z1 - z0) * t / max(1, round((z1 - z0) / st)) for t in range(round((z1 - z0) / st) + 1)]
        strip([(x0, z) for z in zs], (-1, 0))
    if 'r' in sides:
        zs = [z0 + (z1 - z0) * t / max(1, round((z1 - z0) / st)) for t in range(round((z1 - z0) / st) + 1)]
        strip([(x1, z) for z in zs], (1, 0))

# ---------------------------------------------------------------- pieces
KIT = MB()

def build_rock(a):
    x0, x1, top, z0, z1, kind, slick = a['x0'], a['x1'], a['top'], a['z0'], a['z1'], a['kind'], a['slick']
    zb, drop, bfn = bottom_fn(x0, x1, top, z0, z1, kind)
    zfront = z1 + .06
    zback = z0 if kind == 'stone' else zb
    seg_box_rock(ROCKS, x0 - .04, x1 + .04, top - drop[1] - .5, top, zback, zfront, bfn,
                 dict(kind=kind, wet=slick, cap='grass' if kind == 'pad' else 'moss', jit=.26 if kind == 'pad' else .2,
                      seg=.6 if kind == 'pad' else .45, taper=.0 if kind == 'stone' else .3, slab=.7 if kind == 'stone' else .9))
    if not slick and kind != 'stone':
        grass_lip(KIT, x0 - .04, x1 + .04, top, zback, zfront, 'lrf', moss=(kind != 'pad'), sd=x0)
    if zback > CLIFF + .5:          # no room to reach the cliff: iron chains up to the rock
        for x in (x0 + .45, x1 - .45):
            chain(KIT, V((x, top - .3, z0 + .25)), V((x, top + 5.5, CLIFF - .2)))

def chain(mb, a, b, r=.07):
    d = b - a; L = d.length; n = max(2, int(L / .22)); u = d.normalized()
    side = u.cross(V((1, 0, 0))).normalized() if abs(u.x) < .9 else u.cross(V((0, 1, 0))).normalized()
    for i in range(n):
        c = a + u * (L * (i + .5) / n); s = side if i % 2 else u.cross(side).normalized()
        p0 = c - u * .12; p1 = c + u * .12
        q = [p0 - s * r, p1 - s * r, p1 + s * r, p0 + s * r]
        ia = [mb.vert(p, hexc(0x3a3a40)) for p in q]; mb.face(ia, 0); mb.face(ia[::-1], 0)

def build_deck(a):
    x0, x1, top, z0, z1 = a['x0'], a['x1'], a['top'], a['z0'], a['z1']
    rnd = random.Random(int(x0 * 10 + top * 7))
    x = x0
    while x < x1 - .05:
        w = rnd.uniform(.3, .38); xe = min(x1, x + w)
        c = rnd.choice(WOOD) * rnd.uniform(.9, 1.08)
        dz0 = rnd.uniform(-.05, .05); dz1 = rnd.uniform(-.05, .12)
        def wc(p, c=c): return c * (.82 + .18 * (fbm(p.x * 3, p.y * 2, p.z * .9, 1, 2) * .5 + .5))
        cube(KIT, x + .015, xe - .015, top - .14 - rnd.uniform(0, .02), top, z0 + dz0, z1 + .15 + dz1, c, 0, .035, wc)
        x = xe
    # stringers + front beam + ledger
    for zz in (z0 + .5, z1 - .5): cube(KIT, x0, x1, top - .42, top - .14, zz - .14, zz + .14, WOOD_DK * 1.3, 0, .04)
    cube(KIT, x0 - .1, x1 + .1, top - .9, top - .36, z1 - .05, z1 + .3, WOOD[2] * .9, 0, .07)
    if z0 <= CLIFF + .01: cube(KIT, x0, x1, top - .85, top - .4, CLIFF - .6, CLIFF + .2, WOOD_DK * 1.2, 0, .05)
    below = [w for w in WALK if w['yTop'] < top - .4 and w['x1'] > x0 - 1 and w['x0'] < x1 + 1]
    xx = x0 + .8
    while xx < x1 - .3:
        clear = not any(w['x0'] - .6 < xx < w['x1'] + .6 and w['yTop'] + 2.4 > top - 4.2 and w['z1'] > CLIFF for w in below)
        if clear: beam(KIT, V((xx, top - .6, z1 - .1)), V((xx, top - 4.2, CLIFF - .4)), .26, WOOD[0] * .85)
        else: chain(KIT, V((xx, top - .3, z1 - .1)), V((xx, top + 4.5, CLIFF - .2)))
        xx += 2.6
    # posts with rope rail along the front? (no: the camera looks across the front edge) -- small post caps only
    for xx in (x0 + .15, x1 - .15):
        cube(KIT, xx - .16, xx + .16, top - 1.0, top + .35, z1 - .05, z1 + .27, WOOD[1] * .85, 0, .05)

def beam(mb, a, b, t, col):
    d = b - a; L = d.length; u = d.normalized()
    s = u.cross(V((1, 0, 0))).normalized(); w = u.cross(s).normalized()
    corners = []
    for e in (a, b):
        corners.append([e + (s * sx + w * sy) * t / 2 for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    ia = [[mb.vert(p, col * (.9 if k else 1)) for p in ring] for k, ring in enumerate(corners)]
    for i in range(4):
        j = (i + 1) % 4; mb.face([ia[0][i], ia[0][j], ia[1][j], ia[1][i]], 0)
    mb.face(ia[0][::-1], 0); mb.face(ia[1], 0)

def masonry(mb, x0, x1, y0, y1, zf, holes=(), course=.56, depth=.28, sd=0., tint=1.):
    """a wall face of individual bevelled stone blocks; the face plane is z = zf, blocks stand out to zf + depth"""
    rnd = random.Random(int(sd * 100 + x0 * 13 + y0 * 7))
    y = y0; row = 0
    while y < y1 - .05:
        h = min(course, y1 - y); x = x0 - (rnd.uniform(.2, .6) if row % 2 else 0)
        while x < x1 - .05:
            w = rnd.uniform(.75, 1.45); xa = max(x, x0); xe = min(x + w, x1)
            if xe - xa > .2:
                cx = (xa + xe) / 2; cy = y + h / 2
                if not any(hx0 < cx < hx1 and hy0 < cy < hy1 for hx0, hx1, hy0, hy1 in holes):
                    c = rnd.choice(STONE) * tint * rnd.uniform(.9, 1.08)
                    mossy = fbm(cx * .3, cy * .4, sd, 1, 2) > .25
                    if mossy: c = mix(c, MOSS_D, .35)
                    def sc(p, c=c): return c * (.86 + .14 * (fbm(p.x * 2.5, p.y * 2.5, p.z, 1, 2) * .5 + .5))
                    cube(mb, xa + .025, xe - .025, y + .025, y + h - .025, zf - .1, zf + depth * rnd.uniform(.85, 1.05), c, 0, .06, sc)
            x += w
        y += h; row += 1
    # mortar backing
    cube(mb, x0, x1, y0, y1, zf - .4, zf + .02, MORTAR, 0)

def arch_door(mb, cx, base, zf, w=1.5, h=1.7, tint=1.):
    r = w / 2
    # dark interior (recessed)
    n = 10; pts = [(cx - r, base), (cx - r, base + h)] + [(cx - r * math.cos(math.pi * i / n), base + h + r * math.sin(math.pi * i / n)) for i in range(1, n)] + [(cx + r, base + h), (cx + r, base)]
    ia = [mb.vert((p[0], p[1], zf + .03), hexc(0x0d0b0a)) for p in pts]
    mb.face(ia[::-1], 3)
    # voussoirs round the arch + jambs
    for i in range(7):
        a0 = math.pi * i / 7; a1 = math.pi * (i + 1) / 7
        q = []
        for a, rr in ((a0, r), (a1, r), (a1, r + .45), (a0, r + .45)):
            q.append((cx - rr * math.cos(a), base + h + rr * math.sin(a)))
        c = (STONE[2] if i != 3 else STONE[0] * 1.1) * tint
        fr = [mb.vert((p[0], p[1], zf + .36), c) for p in q]; bk = [mb.vert((p[0], p[1], zf - .05), c * .8) for p in q]
        mb.face(fr[::-1], 0)
        for k in range(4):
            j = (k + 1) % 4; mb.face([fr[k], fr[j], bk[j], bk[k]], 0)
    for sx in (-1, 1):
        cube(mb, cx + sx * r - (.45 if sx < 0 else 0), cx + sx * r + (0 if sx < 0 else .45), base, base + h, zf - .05, zf + .36, STONE[2] * tint, 0, .05)
    # wooden door half-open? keep dark: a step stone
    cube(mb, cx - r - .2, cx + r + .2, base - .05, base + .12, zf, zf + .5, STONE[3] * tint, 0, .04)

def build_facade(a):
    x0, x1, base, h, doors = a['x0'], a['x1'], a['base'], a['h'], a['doors']
    zf = CLIFF - .5
    holes = [(d - 1.25, d + 1.25, base - .1, base + 1.7 + 1.25) for d in doors]
    masonry(KIT, x0, x1, base, base + h, zf, holes, sd=x0)
    for d in doors: arch_door(KIT, d, base, zf)
    # string course + crenellations
    cube(KIT, x0 - .1, x1 + .1, base + h - .05, base + h + .25, zf - .3, zf + .45, STONE[0] * 1.05, 0, .06)
    x = x0 + .3
    while x < x1 - .7:
        cube(KIT, x, x + .85, base + h + .25, base + h + 1.05, zf - .3, zf + .38, STONE[1], 0, .07); x += 1.55
    # corner pilasters
    for xx in (x0, x1):
        cube(KIT, xx - .55, xx + .55, base - .3, base + h + 1.6, zf - .3, zf + .55, STONE[0] * .98, 0, .08)
        cube(KIT, xx - .7, xx + .7, base + h + 1.6, base + h + 1.9, zf - .3, zf + .7, STONE[2], 0, .07)
    # arrow slits
    for xx in [x0 + 2.2 + 3.4 * i for i in range(int((x1 - x0 - 3) / 3.4) + 1)]:
        if any(abs(xx - d) < 2.2 for d in doors) or xx > x1 - 1.5: continue
        ia = [KIT.vert(p, hexc(0x100d0b)) for p in ((xx - .12, base + h - 2.3, zf + .31), (xx + .12, base + h - 2.3, zf + .31), (xx + .12, base + h - 1.1, zf + .31), (xx - .12, base + h - 1.1, zf + .31))]
        KIT.face(ia, 3)

def build_rampart(a):
    x0, x1, top, z0, z1 = a['x0'], a['x1'], a['top'], a['z0'], a['z1']
    rnd = random.Random(int(x0 * 7))
    # paving slabs (walk surface exactly at top)
    x = x0
    while x < x1 - .05:
        w = rnd.uniform(.9, 1.3); xe = min(x1, x + w); z = z0
        while z < z1 - .05:
            d = rnd.uniform(.9, 1.4); ze = min(z1, z + d)
            c = rnd.choice(STONE) * rnd.uniform(.92, 1.06)
            cube(KIT, x + .02, xe - .02, top - .25, top, z + .02, ze - .02, c, 0, .04); z = ze
        x = xe
    # front wall of blocks and a lip course
    masonry(KIT, x0, x1, top - 2.6, top - .25, z1 - .1, sd=x0 + 5, course=.5, depth=.22)
    cube(KIT, x0 - .1, x1 + .1, top - .3, top - .02, z1 - .2, z1 + .28, STONE[0], 0, .05)
    for xx in [x0 + .6 + 3 * i for i in range(int((x1 - x0) / 3) + 1)]:
        if xx > x1 - .3: continue
        cube(KIT, xx - .35, xx + .35, top - 3.4, top - 2.5, z1 - .3, z1 + .15, STONE[1], 0, .05)
    # rough support under it
    _, _, bfn = bottom_fn(x0, x1, top, z0, z1, 'ledge')
    seg_box_rock(ROCKS, x0, x1, top - 9, top - 2.6, CLIFF - 1.2, z1 - .15, lambda x, z: min(bfn(x, z) - 1, top - 3.2), dict(kind='ledge', cap='moss', jit=.2, slab=0, taper=.25))

def build_ground(a):
    x0, x1, z0, z1, y = a['x0'], a['x1'], a['z0'], a['z1'], a['y']
    if z0 <= CLIFF + .01: z0 = CLIFF - 6          # run under the cliff foot
    st = .7; nx = max(1, round((x1 - x0) / st)); nzz = max(1, round((z1 - z0) / st))
    pools = D['cliff']['pools']
    ids = {}
    for i in range(nx + 1):
        for k in range(nzz + 1):
            x = x0 + (x1 - x0) * i / nx; z = z0 + (z1 - z0) * k / nzz; yy = y
            g = fbm(x * .15, 0, z * .15, 1, 3) * .5 + .5
            c = mix(GRASS_D, GRASS_M, sstep(.25, .65, g)); c = mix(c, GRASS_L, sstep(.65, .85, g) * .6)
            c = c * (.8 + .3 * (fbm(x * .8, 1, z * .8, 1, 2) * .5 + .5))
            for px0, px1, pz0, pz1 in pools[:2]:
                dd = max(px0 - x, x - px1, pz0 - z, z - pz1)
                if dd < .9: c = mix(c, DIRT * .9, sstep(.9, -.2, dd))
                if dd < -.4: yy = y - .45 * sstep(-.4, -1.6, dd)
            if z < CLIFF + .4: c = mix(c, DIRT, .6)
            ids[(i, k)] = KIT.vert((x, yy, z), c)
    for i in range(nx):
        for k in range(nzz): KIT.face([ids[(i, k)], ids[(i, k + 1)], ids[(i + 1, k + 1)], ids[(i + 1, k)]], 0)
    # earthy side toward the camera / stream
    for (xa, za, xb, zb) in ((x0, z1, x1, z1),):
        q = [KIT.vert(p, DIRT * .8) for p in ((xa, y, za), (xb, y, zb), (xb, y - 2.5, zb), (xa, y - 2.5, za))]; KIT.face(q[::-1], 0)

def build_gorge():
    for a, b in ((-10, -6), (6, 10)):
        inner = b if a < 0 else a
        seg_box_rock(ROCKS, a, b, -2, 7, -26.5, 8, lambda x, z: -2, dict(kind='pad', cap='grass', jit=.3, seg=.7, taper=0, slab=.6))
        grass_lip(KIT, a, b, 7, -26.5, 8, 'r' if a < 0 else 'l', sd=a)
    # stream bed
    q = [KIT.vert(p, hexc(0x3c4a3e)) for p in ((-6, -2, -20), (6, -2, -20), (6, -2, -12), (-6, -2, -12))]; KIT.face(q[::-1], 3)
    for x in range(-6, 6):
        for z in (-19.5, -16, -12.5):
            r = random.uniform(.25, .5); cube(KIT, x - r, x + r, -2, -1.6 + random.uniform(0, .3), z - r, z + r, hexc(0x7d7a6e) * random.uniform(.8, 1.1), 0, .12)

# ---------------------------------------------------------------- the cliff (heightfield along x,y; depth behind z = CLIFF)
def top_y(x): return TOP + 2.2 * fbm(x * .06, 7.7, 2.2, 1, 3)
def c_depth(x, y):
    d = .4 + 2.4 * (fbm(x * .04, y * .05, 1.3, 1, 3) * .5 + .5)
    vo = noise.voronoi(V((x * .16, y * .07, 3.3)), distance_metric='DISTANCE')
    cid = vo[1][0]; d += 2.2 * hsh(round(cid.x * 7), round(cid.y * 7))                 # blocky vertical columns
    k, fr = layer(x, y)
    d += 1.3 * hsh(k, 3.1) + 1.0 * sstep(.8, .985, fr)                                    # strata shelves with undercut tops
    for cx, w in FALLS: d += 3.4 * math.exp(-((x - cx) / (w * .72)) ** 2)                # gullies
    yt = top_y(x); d += 2.2 * sstep(yt - 4, yt, y) ** 2                                   # rounded lip at the top
    return d

def build_cliff():
    X0, X1 = -64., 50.; st = .9 if FAST else .5
    nu = round((X1 - X0) / st); nv = round((TOP + 3) / st)
    mb = MB(); uvs = []; wet = []
    ids = {}
    for j in range(nv + 1):
        for i in range(nu + 1):
            x = X0 + (X1 - X0) * i / nu; yt = top_y(x); y = -1 + (yt + 1) * j / nv
            z = CLIFF - .2 - c_depth(x, y)
            w0 = 0
            for cx, ww in FALLS: w0 = max(w0, math.exp(-((x - cx) / (ww * .85)) ** 2))
            ids[(i, j)] = mb.vert((x, y, z), strata_col(x, y), (0, 0, w0 * .8))
            uvs.append(((x - X0) / (X1 - X0), .62 * (y + 1) / (TOP + 4)))
            w = 0
            for cx, ww in FALLS: w = max(w, math.exp(-((x - cx) / (ww * .85)) ** 2))
            wet.append(w)
    for j in range(nv):
        for i in range(nu): mb.face([ids[(i, j)], ids[(i + 1, j)], ids[(i + 1, j + 1)], ids[(i, j + 1)]])
    # canyon walls (x = const, running from the cliff toward the camera, sloping down)
    for xp, dirn, u0 in ((-58.2, -1, 0.), (46.2, 1, .5)):
        nzz = round(34 / (st * 1.4)); nvv = round((TOP + 3) / (st * 1.4)); base = len(mb.v); loc = {}
        for j in range(nvv + 1):
            for k in range(nzz + 1):
                z = CLIFF - 1 + 33 * k / nzz; yt = top_y(xp + k * .3) * (1 - .62 * k / nzz); y = -1 + (yt + 1) * j / nvv
                x = xp + dirn * (.3 + 2 * (fbm(z * .08, y * .09, dirn * 3, 1, 3) * .5 + .5) + .6 * (fbm(z * .3, y * .25, dirn, 1, 2) * .5 + .5)
                                 + 1.2 * hsh(math.floor((y + 2 * nz(z, 0, 0, .05)) / 4.4), dirn))
                loc[(k, j)] = mb.vert((x, y, z), strata_col(z * .7 + xp, y))
                uvs.append((u0 + .5 * k / nzz, .64 + .36 * (y + 1) / (TOP + 4))); wet.append(0)
        for j in range(nvv):
            for k in range(nzz):
                q = [loc[(k, j)], loc[(k + 1, j)], loc[(k + 1, j + 1)], loc[(k, j + 1)]]
                mb.face(q if dirn > 0 else q[::-1])
    ob = to_object('L13_Cliff', mb, mats=['Kit'])
    me = ob.data
    uv = me.uv_layers.new(name='UVMap')
    for p in me.polygons:
        for li in p.loop_indices: uv.data[li].uv = uvs[me.loops[li].vertex_index]
    fix_normals(ob)
    # make sure every face points toward the camera (+z game = -y blender)
    return ob

def cliff_material(img):
    m = bpy.data.materials.new('CliffBake'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links
    for n in list(N): N.remove(n)
    out = N.new('ShaderNodeOutputMaterial'); em = N.new('ShaderNodeEmission'); Lk.new(em.outputs[0], out.inputs[0])
    geo = N.new('ShaderNodeNewGeometry')
    sep = N.new('ShaderNodeSeparateXYZ'); Lk.new(geo.outputs['Position'], sep.inputs[0])
    nsep = N.new('ShaderNodeSeparateXYZ'); Lk.new(geo.outputs['Normal'], nsep.inputs[0])
    def node(t, **kw):
        n = N.new(t)
        for k, v in kw.items(): setattr(n, k, v)
        return n
    def math_(op, a, b=None, clamp_=False):
        n = node('ShaderNodeMath', operation=op); n.use_clamp = clamp_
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
    def tex_noise(scale, detail=3, vec=None, rough=.55):
        n = node('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough
        Lk.new(vec or geo.outputs['Position'], n.inputs['Vector']); return n
    def lc(h): return tuple(lin(hexc(h)))
    vcol = node('ShaderNodeVertexColor', layer_name='Col'); base = vcol.outputs['Color']
    cap = node('ShaderNodeVertexColor', layer_name='Cap'); capsep = node('ShaderNodeSeparateColor'); Lk.new(cap.outputs['Color'], capsep.inputs[0])
    def mulf(base, f):
        cm = node('ShaderNodeCombineColor'); Lk.new(f, cm.inputs[0]); Lk.new(f, cm.inputs[1]); Lk.new(f, cm.inputs[2])
        return mixc(1, base, cm.outputs[0], 'MULTIPLY')
    base = mulf(base, mrange(tex_noise(.45, 4).outputs['Fac'], .32, .68, .8, 1.14))           # mottling
    base = mulf(base, mrange(tex_noise(5.0, 3).outputs['Fac'], .35, .65, .88, 1.06))          # grain
    def cracks(vec_scale, scale, width, strength, base):
        vo = node('ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); vo.inputs['Scale'].default_value = scale; vo.inputs['Randomness'].default_value = 1
        warp = tex_noise(scale * 1.7, 2)
        vs = node('ShaderNodeVectorMath', operation='MULTIPLY'); Lk.new(geo.outputs['Position'], vs.inputs[0]); vs.inputs[1].default_value = vec_scale
        vadd = node('ShaderNodeVectorMath', operation='MULTIPLY_ADD'); Lk.new(warp.outputs['Color'], vadd.inputs[0]); vadd.inputs[1].default_value = (.3 / scale,) * 3
        Lk.new(vs.outputs[0], vadd.inputs[2]); Lk.new(vadd.outputs[0], vo.inputs['Vector'])
        return mulf(base, mrange(vo.outputs['Distance'], 0, width, 1 - strength, 1))
    base = cracks((1, 1, .3), .32, .03, .5, base)          # vertical joints
    base = cracks((1, 1, 1), 1.2, .02, .22, base)           # small cracks
    base = mulf(base, mrange(geo.outputs['Pointiness'], .45, .55, .74, 1.24))
    stv = node('ShaderNodeVectorMath', operation='MULTIPLY'); Lk.new(geo.outputs['Position'], stv.inputs[0]); stv.inputs[1].default_value = (1.4, 1.4, .06)
    stain = mrange(tex_noise(1.0, 3, stv.outputs[0]).outputs['Fac'], .52, .72, 0, .3)
    base = mixc(stain, base, lc(0x4a4038))
    # moss on up-facing shelves + forced moss (Cap.G)
    up = mrange(nsep.outputs['Z'], .3, .65)
    mmask = math_('MULTIPLY', up, mrange(tex_noise(.25, 3).outputs['Fac'], .4, .56))
    mmask = math_('MAXIMUM', mmask, capsep.outputs[1])
    mcol = mixc(mrange(tex_noise(1.3, 3).outputs['Fac'], .35, .65), lc(0x41662a), lc(0x7c9e3a))
    base = mixc(mmask, base, mcol)
    # grass (Cap.R): bright two-tone turf with clover patches
    gsh = mrange(tex_noise(.6, 3).outputs['Fac'], .35, .65)
    gcol = mixc(gsh, lc(0x3c6e1e), lc(0x76a83a))
    gcol = mulf(gcol, mrange(tex_noise(6, 2).outputs['Fac'], .3, .7, .78, 1.1))
    gcol = mulf(gcol, mrange(tex_noise(1.8, 3).outputs['Fac'], .3, .7, .8, 1.08))
    base = mixc(capsep.outputs[0], base, gcol)
    # wet (Cap.B): darker, cooler
    base = mixc(math_('MULTIPLY', capsep.outputs[2], .8), base, mixc(.7, base, lc(0x3a5862), 'MULTIPLY'))
    # ambient occlusion
    ao = node('ShaderNodeAmbientOcclusion', samples=16); ao.inputs['Distance'].default_value = 3.0
    aov = mrange(ao.outputs['AO'], 0, 1, .3, 1)
    cm = node('ShaderNodeCombineColor'); Lk.new(aov, cm.inputs[0]); Lk.new(aov, cm.inputs[1]); Lk.new(aov, cm.inputs[2])
    base = mixc(1, base, cm.outputs[0], 'MULTIPLY')
    # height darkening at the bottom (sits in the spray / shade)
    hb = mrange(sep.outputs['Z'], -1, 6, .78, 1)
    cm = node('ShaderNodeCombineColor'); Lk.new(hb, cm.inputs[0]); Lk.new(hb, cm.inputs[1]); Lk.new(hb, cm.inputs[2])
    base = mixc(1, base, cm.outputs[0], 'MULTIPLY')
    Lk.new(base, em.inputs['Color'])
    tn = N.new('ShaderNodeTexImage'); tn.image = img; N.active = tn
    return m

def bake_tex(ob, name, finals):
    R = 1024 if FAST else 2048
    img = bpy.data.images.new(name, R, R, alpha=False); img.colorspace_settings.name = 'sRGB'
    mtmp = cliff_material(img)
    ob.data.materials.clear(); ob.data.materials.append(mtmp)
    scene.render.engine = 'CYCLES'; scene.cycles.samples = 4 if FAST else 12; scene.cycles.device = 'CPU'
    scene.render.bake.margin = 4; scene.render.bake.target = 'IMAGE_TEXTURES'
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.bake(type='EMIT')
    import tempfile; path = os.path.join(tempfile.gettempdir(), name + '_bake.png'); img.filepath_raw = path; img.file_format = 'PNG'; img.save()
    ob.data.materials.clear()
    for mname, rough in finals:          # final materials: the baked image, lit
        m = bpy.data.materials.new(mname); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = img; nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
        b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = 0
        ob.data.materials.append(m)
    return img

def bake_ao(ob, dist=2.2, floor=.38):
    """Cycles AO into a temp colour attribute, multiplied into Col"""
    me = ob.data
    ao = me.color_attributes.new('AO', 'BYTE_COLOR', 'POINT')
    me.color_attributes.active_color = ao
    scene.render.engine = 'CYCLES'; scene.cycles.samples = 16 if FAST else 48
    scene.render.bake.target = 'VERTEX_COLORS'
    bpy.context.scene.world.light_settings.distance = dist
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.bake(type='AO')
    col = me.color_attributes['Col']; ao = me.color_attributes['AO']
    for i in range(len(me.vertices)):
        a = ao.data[i].color[0]; k = floor + (1 - floor) * a
        c = col.data[i].color; col.data[i].color = (c[0] * k, c[1] * k, c[2] * k, 1)
    me.color_attributes.remove(me.color_attributes['AO'])
    me.color_attributes.active_color = me.color_attributes['Col']

# ---------------------------------------------------------------- loose kit pieces for moving parts
def kit_pieces():
    obs = []
    # K_Mech: carved fortress block 3 (x) x 4 (z) x 1.25, top at y=0, centred
    mb = MB()
    cube(mb, -1.5, 1.5, -.3, 0, -2, 2, STONE[2], 0, .06)                                          # capstone
    rnd = random.Random(5)
    for zf, sgn in ((2, 1), (-2, -1)):
        x = -1.5
        for row, (y0, y1) in enumerate(((-1.25, -.75), (-.75, -.3))):
            x = -1.5 + (.4 if row else 0); xs = [-1.5]
            while x < 1.45: xs.append(x); x += rnd.uniform(.8, 1.2)
            xs = sorted(set([max(-1.5, min(1.5, v)) for v in xs] + [1.5]))
            for a, b in zip(xs, xs[1:]):
                if b - a < .2: continue
                c = rnd.choice(STONE) * rnd.uniform(.9, 1.05)
                if sgn > 0: cube(mb, a + .02, b - .02, y0 + .02, y1 - .02, zf - .3, zf + .02, c, 0, .05)
                else: cube(mb, a + .02, b - .02, y0 + .02, y1 - .02, zf - .02, zf + .3, c, 0, .05)
    cube(mb, -1.45, 1.45, -1.25, -.3, -1.75, 1.75, STONE[3] * .9, 0, .04)                       # core
    obs.append(to_object('K_Mech', mb))
    # crumbling pale planks (2.5 m and 3 m wide, 4 m deep), top at 0
    for nm, w in (('K_Plank25', 2.5), ('K_Plank3', 3.0)):
        mb = MB(); x = -w / 2; i = 0
        while x < w / 2 - .05:
            pw = min(w / 2 - x, rnd.uniform(.38, .5)); c = rnd.choice(PALE) * rnd.uniform(.92, 1.05)
            def wc(p, c=c): return c * (.85 + .15 * (fbm(p.x * 3, p.y, p.z * 1.2, 1, 2) * .5 + .5))
            cube(mb, x + .02, x + pw - .02, -.16 - rnd.uniform(0, .03), 0, -2 + rnd.uniform(0, .1), 2 - rnd.uniform(0, .1), c, 0, .03, wc)
            # crack line
            cx = x + pw * rnd.uniform(.3, .7)
            q = [mb.vert(p, hexc(0x3a2a1a)) for p in ((cx - .02, .002, -1.4), (cx + .02, .002, -1.4), (cx + .05, .002, 1.2), (cx + .01, .002, 1.2))]; mb.face(q[::-1], 3)
            x += pw; i += 1
        for zz in (-1.4, 1.4): cube(mb, -w / 2, w / 2, -.34, -.16, zz - .1, zz + .1, WOOD_DK * 1.4, 0, .03)
        obs.append(to_object(nm, mb))
    # bridge boards 1 x 3.2 (x -0.46..0.46), top at 0, three variants
    for k, nm in enumerate(('K_Board_a', 'K_Board_b', 'K_Board_c')):
        mb = MB(); c = WOOD[k] * (.95 + .05 * k)
        def wc(p, c=c): return c * (.82 + .18 * (fbm(p.x * 4, p.y, p.z * 1.3 + k, 1, 2) * .5 + .5))
        cube(mb, -.45, .45, -.2, 0, -1.6 + .05 * k, 1.6 - .04 * k, c, 0, .035, wc)
        for zz in (-1.35, 1.35): cube(mb, -.47, .47, -.24, -.17, zz - .06, zz + .06, hexc(0x6a5a40), 0, .01)  # rope lashing
        obs.append(to_object(nm, mb))
    for o in obs: fix_normals(o)
    return obs

# ---------------------------------------------------------------- build
mats_init()
scene.world = bpy.data.worlds.new('W') if not scene.world else scene.world
for a in D['art']:
    {'rock': build_rock, 'deck': build_deck, 'rampart': build_rampart, 'facade': build_facade, 'ground': build_ground}[a['t']](a)
build_gorge()
# cliff-top plateau (grass)
PL = MB(); ids = {}
for i in range(0, 61):
    for k in range(7):
        x = -70 + 126 * i / 60; yt = top_y(x); z = CLIFF - .2 - c_depth(x, yt) - k * 6.5 + .5
        y = yt + (k * k * .06) + (nz(x, k, 0, .1) * .8 if k else -.1)
        g = fbm(x * .1, k, 0, 1, 2) * .5 + .5
        ids[(i, k)] = PL.vert((x, y, z), mix(GRASS_D, GRASS_M, g) * (1 - .25 * k / 6))
for i in range(60):
    for k in range(6): PL.face([ids[(i, k)], ids[(i + 1, k)], ids[(i + 1, k + 1)], ids[(i, k + 1)]], 0)
KIT.extend(PL)

kit_ob = to_object('L13_Kit', KIT); fix_normals(kit_ob)
cliff_ob = build_cliff()
rock_ob = to_object('L13_Rocks', ROCKS, mats=['Kit', 'Wet']); fix_normals(rock_ob)
bpy.ops.object.select_all(action='DESELECT'); rock_ob.select_set(True); bpy.context.view_layer.objects.active = rock_ob
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=.004, area_weight=0, scale_to_bounds=True)
bpy.ops.object.mode_set(mode='OBJECT')
pieces = kit_pieces()
print('verts kit', len(kit_ob.data.vertices), 'cliff', len(cliff_ob.data.vertices), 'rocks', len(rock_ob.data.vertices))

# bake (cliff texture first, then AO into the kit's vertex colours)
bake_tex(cliff_ob, 'l13_cliff', [('Cliff', .93)])
bake_tex(rock_ob, 'l13_rocks', [('Rock', .9), ('RockWet', .3)])
bake_ao(kit_ob)
for o in pieces: bake_ao(o, 1.2, .5)

# lighter cliff mesh after baking (the texture carries the detail)
if not FAST:
    bpy.ops.object.select_all(action='DESELECT'); cliff_ob.select_set(True); bpy.context.view_layer.objects.active = cliff_ob
    d = cliff_ob.modifiers.new('dec', 'DECIMATE'); d.ratio = .42; bpy.ops.object.modifier_apply(modifier='dec')
    bpy.ops.object.select_all(action='DESELECT'); rock_ob.select_set(True); bpy.context.view_layer.objects.active = rock_ob
    d = rock_ob.modifiers.new('dec', 'DECIMATE'); d.ratio = .6; bpy.ops.object.modifier_apply(modifier='dec')
tri = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
print('tris kit', tri(kit_ob), 'cliff', tri(cliff_ob), 'rocks', tri(rock_ob))

for o in pieces: o.location = (0, 0, -30)        # out of the way (the game places clones)
bpy.ops.object.select_all(action='DESELECT')
for o in [kit_ob, cliff_ob, rock_ob] + pieces: o.select_set(True)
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
    scene.world.use_nodes = True; scene.world.node_tree.nodes['Background'].inputs[0].default_value = (.55, .7, .9, 1); scene.world.node_tree.nodes['Background'].inputs[1].default_value = .8
    scene.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
    scene.render.resolution_x = 1100; scene.render.resolution_y = 508
    shots = [('all', (-4, 30, 18), (-4, 28, -58)), ('t2', (-6, 14.2, -42.5), (-3, 11.4, -54)), ('t1', (-18, 5.6, -37.5), (-15, 3.6, -51)), ('t5', (18, 43.6, -37.5), (21, 41.6, -51))]
    for nm, p, t in shots:
        co.location = G(*p); d = G(*t) - G(*p); co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = PREVIEW.replace('.png', '_' + nm + '.png'); bpy.ops.render.render(write_still=True)
    print('PREVIEW', PREVIEW)
