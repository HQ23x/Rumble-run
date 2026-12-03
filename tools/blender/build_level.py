"""Build a whole Rumble Run level in Blender and export it as one GLB the game loads.

Run:  blender -b --factory-startup -P tools/blender/build_level.py -- <level> <out_dir> [preview]
      level: 'test' (small proof scene) - more levels are added as functions below.

Conventions (Blender is Z-up; the game reads it Y-up after glTF export):
  Blender  X = sideways (game x),  Y = distance along the level (game d, world z = -d),  Z = height (game y).
  Objects named COL_*   are invisible axis-aligned collision boxes (keep them unrotated).
  Empties named  M_<kind>  are gameplay markers; their custom properties (glTF extras) carry settings:
     M_crate   type=basic|mystery|bounce|checkpoint   (placed at ground height)
     M_apple                                           (placed where the apple floats)
     M_golden                                          (golden apple, placed where it floats)
     M_enemy   type=boar|drone  range=<m>              (placed at ground height)
     M_check                                           (checkpoint, ground height)
     M_finish                                          (finish gate, ground height)
     M_vine    a=<d> b=<d>                             (vine spanning a gap from d=a to d=b)
  Everything else is visible scenery.
"""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, noise

argv = sys.argv[sys.argv.index('--') + 1:]
LEVEL = argv[0]; OUT = os.path.abspath(argv[1]); PREVIEW = 'preview' in argv
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
random.seed(7)

def lin(h):
    c = ((h >> 16 & 255) / 255, (h >> 8 & 255) / 255, (h & 255) / 255)
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)

def vmat(name, rough=.9):
    """Material driven by vertex colour (keeps the chunky painted look of the game)."""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Col'
    nt.links.new(vc.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    return m

def mesh_obj(name, bm, mat):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    me.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    return ob

def paint(bm, fn):
    lay = bm.loops.layers.color.get('Col') or bm.loops.layers.color.new('Col')
    for f in bm.faces:
        for l in f.loops:
            c = fn(l.vert.co, f)
            l[lay] = (c[0], c[1], c[2], 1)

# ------------------------------------------------------------------ gameplay pieces
def col(name, x0, x1, d0, d1, z0, z1):
    """Invisible collision box (game reads its bounds)."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x0 + x1) / 2, (d0 + d1) / 2, (z0 + z1) / 2))
    ob = bpy.context.object; ob.name = 'COL_' + name
    ob.scale = (x1 - x0, d1 - d0, z1 - z0); bpy.ops.object.transform_apply(scale=True)
    return ob

def marker(kind, x, d, z, **props):
    ob = bpy.data.objects.new('M_' + kind, None); bpy.context.collection.objects.link(ob)
    ob.location = (x, d, z); ob.empty_display_size = .4
    for k, v in props.items(): ob[k] = v
    return ob

# ------------------------------------------------------------------ scenery pieces
TRAIL, GRASS, DIRT, ROCK = 0xb08656, 0x6fbf45, 0x6a4e36, 0x7d7466

def trail(name, pts, w, top, depth=6.0, seg=.5):
    """A walkable trail ribbon following centre points [(x,d)...] at height `top`:
    dirt in the middle, grass at the edges, earthy sides down to `top-depth`. Adds matching COL boxes."""
    bm = bmesh.new()
    # resample the polyline
    P = []
    for i in range(len(pts) - 1):
        (xa, da), (xb, db) = pts[i], pts[i + 1]
        n = max(1, int(abs(db - da) / seg))
        for k in range(n): t = k / n; P.append((xa + (xb - xa) * (3 * t * t - 2 * t * t * t), da + (db - da) * t))
    P.append(pts[-1])
    F = [-.5, -.42, -.3, -.15, 0, .15, .3, .42, .5]
    rows = []
    for (x, d) in P:
        row = [bm.verts.new((x + f * w, d, top + (-.04 if abs(f) == .5 else 0))) for f in F]
        row.insert(0, bm.verts.new((x - w / 2, d, top - depth))); row.append(bm.verts.new((x + w / 2, d, top - depth)))
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for i in range(len(a) - 1): bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    # end caps
    for r, flip in ((rows[0], True), (rows[-1], False)):
        vs = r if not flip else list(reversed(r))
        try: bm.faces.new(vs)
        except ValueError: pass
    bm.normal_update()
    tc, gc, dc = lin(TRAIL), lin(GRASS), lin(DIRT)
    def c(co, f):
        if co.z < top - .3: return dc
        # distance from the trail centre, using nearest sample
        x0 = min(P, key=lambda p: abs(p[1] - co.y))[0]
        k = min(1, max(0, (abs(co.x - x0) / (w / 2) - .35) / .45))
        k = min(1, max(0, k + noise.noise(Vector((co.x * .4, co.y * .4, 0))) * .2))
        v = .9 + noise.noise(Vector((co.x * 1.7, co.y * 1.7, 1))) * .08
        return tuple((tc[i] * (1 - k) + gc[i] * k) * v for i in range(3))
    paint(bm, c)
    ob = mesh_obj(name, bm, vmat('Ground'))
    # collision: one box per 2 m slice (follows the bends)
    for i in range(0, len(P) - 1, 4):
        seg_pts = P[i:i + 5]
        xs = [p[0] for p in seg_pts]; d0 = seg_pts[0][1]; d1 = seg_pts[-1][1]
        col(f'{name}_{i}', min(xs) - w / 2 + .15, max(xs) + w / 2 - .15, min(d0, d1) - .02, max(d0, d1) + .02, top - 2, top)
    return ob

def hill(name, x, d, rx, rd, h, base=-1.0, color=0x5f9a3a):
    """Soft rounded hill (scenery only)."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=10, radius=1)
    for v in bm.verts:
        n = noise.noise(v.co * 1.3) * .18
        v.co.x = x + v.co.x * rx * (1 + n); v.co.y = d + v.co.y * rd * (1 + n)
        v.co.z = base + max(0, v.co.z) * h * (1 + n * .5) - (0 if v.co.z > 0 else .5)
    g, dk = lin(color), lin(0x3e6a2a)
    paint(bm, lambda co, f: tuple(dk[i] + (g[i] - dk[i]) * min(1, max(0, (co.z - base) / max(h, .1) + .2)) for i in range(3)))
    return mesh_obj(name, bm, vmat('Hill'))

def water(name, x0, x1, d0, d1, z):
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in ((x0, d0, z), (x1, d0, z), (x1, d1, z), (x0, d1, z))]
    bm.faces.new(vs); paint(bm, lambda co, f: lin(0x3a9fd0))
    return mesh_obj(name, bm, vmat('Water', .15))

def rock(name, x, d, z, s):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=s)
    for v in bm.verts: v.co = Vector((x, d, z)) + v.co * (1 + noise.noise(v.co * 2) * .3) * Vector((1, 1, .7))
    paint(bm, lambda co, f: tuple(c * (.85 + noise.noise(co * 3) * .1) for c in lin(ROCK)))
    return mesh_obj(name, bm, vmat('Rock'))

# ------------------------------------------------------------------ levels
def level_test():
    """Proof scene: a winding valley trail, a stream to jump, a raised ledge, a few markers."""
    trail('trail_a', [(0, -4), (0, 10), (3, 22), (-2, 34)], 7, 0)
    water('stream', -12, 12, 34, 40, -1.2)
    trail('trail_b', [(-2, 40), (-4, 52), (1, 64)], 7, 0)
    trail('ledge', [(5.5, 52), (5.5, 60)], 3.2, 2.2, depth=3.2)          # raised side ledge with a golden apple
    trail('trail_c', [(1, 64), (0, 80)], 8, 0)
    for i, (x, d) in enumerate([(-9, 8), (10, 16), (-10, 28), (11, 46), (-11, 58), (12, 72)]):
        hill(f'hill_{i}', x, d, 6, 9, 4 + i % 3)
    for i, (x, d) in enumerate([(4, 6), (-4.5, 18), (5, 30), (-6, 48)]): rock(f'rock_{i}', x, d, .2, .7)
    for d in range(4, 32, 3): marker('apple', 0 if d < 12 else 2, d, 1.25)
    marker('crate', 2, 12, 0, type='basic'); marker('crate', -1, 26, 0, type='mystery')
    marker('enemy', 0, 46, 0, type='boar', range=2.0)
    marker('check', 0, 44, 0)
    marker('crate', 5.5, 54, 2.2, type='bounce')
    marker('golden', 5.5, 58, 3.9)
    marker('finish', 0, 76, 0)

# ================================================================== 1-1 (full level, non-flat)
SAMP = {}          # int(d) -> [(x, d, z, w, bank)]  path samples for terrain shaping
RIVERS = []        # (d0, d1)  valley crossings carved down to the river
def sstep(t): t = min(1, max(0, t)); return t * t * (3 - 2 * t)

def path(name, pts, w, walls='both', bank=1, tex='dirt', depth=5.0, seg=.5):
    """Walkable trail that follows control points [(x, d, z)...] - it really climbs and drops.
    Collision is cut into 0.5 m slices so slopes stay walkable (each slice rises <= ~0.1 m).
    walls: 'both' | 'left' | 'right' | 'none'  invisible side walls (none = you can fall off).
    bank: +1 hills rise beside it, -1 the ground falls away (ridge / bridge)."""
    P = []
    for i in range(len(pts) - 1):
        (xa, da, za), (xb, db, zb) = pts[i], pts[i + 1]
        n = max(1, int(round(abs(db - da) / seg)))
        for k in range(n):
            t = k / n; e = sstep(t)
            P.append((xa + (xb - xa) * e, da + (db - da) * t, za + (zb - za) * e))
    P.append(pts[-1])
    for (x, d, z) in P: SAMP.setdefault(int(math.floor(d)), []).append((x, d, z, w, bank))
    # ---- visual ribbon
    bm = bmesh.new(); F = [-.5, -.42, -.3, -.15, 0, .15, .3, .42, .5]; rows = []
    for (x, d, z) in P:
        row = [bm.verts.new((x + f * w, d, z + (-.3 if abs(f) == .5 else -.08 if abs(f) == .42 else 0))) for f in F]
        row.insert(0, bm.verts.new((x - w / 2, d, z - depth))); row.append(bm.verts.new((x + w / 2, d, z - depth)))
        rows.append(row)
    for ra, rb in zip(rows, rows[1:]):
        for i in range(len(ra) - 1): bm.faces.new((ra[i], ra[i + 1], rb[i + 1], rb[i]))
    for r in (list(reversed(rows[0])), rows[-1]):
        try: bm.faces.new(r)
        except ValueError: pass
    bm.normal_update()
    top_c = {'dirt': lin(TRAIL), 'wood': lin(0x9a6a3e), 'stone': lin(0x9a9284)}[tex]
    side_c = lin(0x7a5232) if tex == 'wood' else lin(DIRT); gc = lin(GRASS)
    def c(co, f_):
        near = min(P, key=lambda p: abs(p[1] - co.y))
        if co.z < near[2] - .3: return side_c
        k = 0 if tex != 'dirt' else min(1, max(0, (abs(co.x - near[0]) / (w / 2) - .35) / .45 + noise.noise(Vector((co.x * .4, co.y * .4, 0))) * .2))
        v = .9 + noise.noise(Vector((co.x * 1.7, co.y * 1.7, 1))) * .08
        if tex == 'wood': v *= .85 + .15 * (abs(math.sin(co.y * 3.1)) > .2)
        return tuple((top_c[i] * (1 - k) + gc[i] * k) * v for i in range(3))
    paint(bm, c); mesh_obj(name, bm, vmat('Ground'))
    # ---- collision slices (merged where flat and straight)
    boxes = []
    for i in range(len(P) - 1):
        (x0, d0, z0), (x1, d1, z1) = P[i], P[i + 1]
        bx = [min(x0, x1) - w / 2 + .15, max(x0, x1) + w / 2 - .15, min(d0, d1), max(d0, d1), round((z0 + z1) / 2, 3)]
        if boxes and abs(boxes[-1][4] - bx[4]) < .005 and abs(boxes[-1][0] - bx[0]) < .02 and abs(boxes[-1][1] - bx[1]) < .02 and boxes[-1][3] - boxes[-1][2] < 12:
            boxes[-1][3] = bx[3]
        else: boxes.append(bx)
    for j, (xa, xb, da, db, zt) in enumerate(boxes): col(f'{name}_{j}', xa, xb, da - .02, db + .02, zt - 2, zt)
    # ---- side walls (stop you walking into the hillside)
    for j in range(0, len(P) - 1, 4):
        ch = P[j:j + 5]; env = P[max(0, j - 6):j + 11]   # wall follows the outer envelope of nearby slices, so bends never make a corner to snag on
        xs = [p[0] for p in env]; zs = [p[2] for p in ch]; da, db = ch[0][1], ch[-1][1]
        if walls in ('both', 'left'): col(f'{name}_wl{j}', min(xs) - w / 2 - 1.6, min(xs) - w / 2 - .9, da, db, min(zs) - 3, max(zs) + 7)
        if walls in ('both', 'right'): col(f'{name}_wr{j}', max(xs) + w / 2 + .9, max(xs) + w / 2 + 1.6, da, db, min(zs) - 3, max(zs) + 7)
    return P

def terrain_h(x, d):
    """Valley ground: hugs the nearest trail, rises into hills (or falls away beside ridges), carved at rivers."""
    best = None
    for k in range(int(math.floor(d)) - 4, int(math.floor(d)) + 5):
        for (sx, sd, sz, sw, sb) in SAMP.get(k, ()):
            dist = math.hypot(x - sx, (d - sd) * 1.6) - sw / 2
            if best is None or dist < best[0]: best = (dist, sz, sb)
    if best is None: best = (abs(x), 0, 1)
    dist, top, bank = best
    n = noise.noise(Vector((x * .045, d * .045, 3)))
    if dist < 0: h = top - .12
    elif bank > 0:
        hh = 7 + n * 5 + 3 * noise.noise(Vector((x * .12, d * .12, 7)))
        h = top - .06 + .1 * n + hh * sstep(dist / 16) ** .85 + max(0, dist - 16) * .18
    else:
        h = top - .06 - 9 * sstep(dist / 5) + 6 * sstep((dist - 14) / 20)
    for (r0, r1) in RIVERS:
        k = sstep((d - r0 + 1.5) / 3) * sstep((r1 + 1.5 - d) / 3)
        if k > 0: h = h * (1 - k) + (-6.5 + n * .6) * k
    return h

def ground(d0, d1, x0=-72, x1=72, step=2.0):
    bm = bmesh.new(); nx = int((x1 - x0) / step) + 1; nd = int((d1 - d0) / step) + 1
    V = [[bm.verts.new((x0 + i * step, d0 + j * step, terrain_h(x0 + i * step, d0 + j * step))) for i in range(nx)] for j in range(nd)]
    for j in range(nd - 1):
        for i in range(nx - 1): bm.faces.new((V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]))
    bm.normal_update()
    g1, g2, rk, sd = lin(0x5f9a3a), lin(0x7ab84a), lin(0x8a7a62), lin(0xb59b6a)
    def c(co, f_):
        sl = 1 - f_.normal.z; n = noise.noise(co * .2) * .5 + .5
        base = tuple(g1[i] * (1 - n) + g2[i] * n for i in range(3))
        if co.z < -3.5: return sd
        k = min(1, max(0, (sl - .25) * 2.2))
        return tuple(base[i] * (1 - k) + rk[i] * k for i in range(3))
    paint(bm, c); mesh_obj('valley', bm, vmat('Hill'))

def deco(model, x, d, z, s=1.0, r=None):
    return marker('deco', x, d, z, model=model, s=s, r=random.random() * 6.283 if r is None else r)

def stone(name, x, d, top, s=1.3):
    rock(name, x, d, top - s * .55, s); col(name, x - s * .8, x + s * .8, d - s * .8, d + s * .8, top - 2, top)

def level_1_1():
    L = 440
    # 1. START CLEARING -> up a grassy hill (trail rises 3.5 m) -> down to the river
    path('t_start', [(0, -8, 0), (0, 12, 0), (-4, 30, 1.6), (3, 48, 3.5), (5, 60, 3.5), (0, 78, .4)], 7)
    # 2. RIVER 1: stepping stones
    RIVERS.append((80, 92)); water('river1', -72, 72, 78, 94, -3.0)
    for i, (x, d) in enumerate([(-.5, 81.2), (.6, 85.2), (-.3, 89.2)]): stone(f'stone{i}', x, d, .3, 1.9)
    # 3. bank, then the trail SPLITS
    path('t_bank', [(0, 92, .4), (-2, 104, .8), (0, 110, .8)], 7)
    #   LOW route (left): down into a mossy gully, boars and crates - safer, slower
    low = path('t_low', [(0, 110, .8), (-8, 120, -.6), (-10, 140, -.6), (-7, 158, .2), (0, 172, .6)], 6, walls='left')
    #   HIGH route (right): climbs a ridge, one jump over a ravine, more apples - riskier, faster
    hi1 = path('t_high1', [(0, 110, .8), (7, 118, 2.2), (8.5, 130, 4.4)], 4.6, walls='right')
    hi2 = path('t_high2', [(8.5, 133.5, 4.4), (8, 148, 4.4), (5, 160, 2.0), (0, 172, .6)], 4.6, walls='right')
    #   DIVIDER between the two routes: a rocky spine with a wall, so running straight ahead
    #   never drops you into the gap - you have to pick left (low) or right (high).
    def x_at(P, d): return min(P, key=lambda p: abs(p[1] - d))
    for d in range(111, 171, 2):
        lo, hi = x_at(low, d), x_at(hi1 + hi2, d)
        a, b = lo[0] + 3.0 + .05, hi[0] - 2.3 - .05
        if b - a > .3: col(f'divider_{d}', a, b, d - 1, d + 1, -6, 10)
    for i, (x, d, s) in enumerate([(0, 112.6, 1.5), (.6, 115.5, 1.9), (1.4, 120, 2.2), (.4, 126, 1.6), (0, 160, 1.6), (.4, 166, 1.4)]):
        rock(f'split_rk{i}', x, d, terrain_h(x, d) + .4, s)
    # 4. REJOIN + checkpoint, then CLIMB a staircase of stone ledges (jump up 1.2 m each, no gaps)
    path('t_join', [(0, 172, .6), (0, 186, .6)], 8)
    steps = [(1.5, 186, 1.8), (-1.5, 193, 3.0), (1.5, 200, 4.2), (0, 207, 5.4)]
    for i, (x, d, z) in enumerate(steps): path(f't_step{i}', [(x, d, z), (x, d + (13.5 if i == 3 else 7), z)], 6, walls='none', bank=-1, tex='stone')
    # 5. RIDGE RUN on top: narrow, the ground falls away on both sides
    ridge = path('t_ridge', [(0, 220.5, 5.4), (-3, 236, 5.8), (-2, 250, 6.2), (3, 266, 6.6), (0, 284, 6.6)], 4.4, walls='none', bank=-1)
    #   SECRET: a hidden ledge below the ridge (drop off the left side behind the big rocks). Bounce crate brings you back up.
    path('t_secret', [(-9.5, 244, 3.2), (-9.5, 258, 3.2)], 4, walls='left', bank=-1, tex='stone')
    # 6. down off the ridge to a high LOG BRIDGE over river 2
    path('t_down', [(0, 284, 6.6), (0, 298, 3.8)], 6)
    RIVERS.append((300, 322)); water('river2', -72, 72, 296, 326, -3.0)
    path('t_bridge', [(0, 298, 3.8), (0, 324, 3.8)], 1.9, walls='none', bank=-1, tex='wood')
    # 7. far bank, dip down to river 3 (drifting log rafts)
    path('t_far', [(0, 324, 3.8), (-4, 338, 1.6), (2, 354, .2), (0, 361, .2)], 7)
    RIVERS.append((362, 380)); water('river3', -72, 72, 358, 384, -3.0)
    # 8. final climb to the finish, the giant tree landmark behind it
    path('t_end', [(0, 380.5, .2), (4, 396, 1.4), (0, 414, 2.6), (0, 432, 2.6)], 8)
    ground(-40, L + 70)

    # ---- landmark: the giant tree you see from the start, on a hill behind the finish
    deco('CartoonTree_Umbrella', 0, 470, terrain_h(0, 470), 6.5, 0)
    # ---- gameplay markers
    for d in range(4, 76, 4):
        smp = min(SAMP[int(d)], key=lambda p: abs(p[0])); marker('apple', smp[0], d, smp[2] + 1.25)
    marker('crate', 3, 14, 0, type='basic'); marker('crate', -3.5, 16, 0, type='basic')
    marker('crate', 8.0, 60, 3.5, type='mystery')
    marker('enemy', -2, 40, 2.4, type='boar', range=2.0)
    for (x, d) in [(-.5, 81.2), (.6, 85.2), (-.3, 89.2)]: marker('apple', x, d, 1.6)
    marker('check', 2.4, 100, .6)
    for (x, d, z) in low[8::7]: marker('apple', x, d, z + 1.25)
    marker('enemy', -10, 132, -.6, type='boar', range=2.2); marker('enemy', -8.5, 150, -.4, type='boar', range=2.0)
    marker('crate', -12.2, 128, -.6, type='basic'); marker('crate', -12.2, 129.6, -.6, type='basic'); marker('crate', -12, 146, -.6, type='mystery')
    for (x, d, z) in (hi1[::3] + hi2[::3]): marker('apple', x, d, z + 1.25)
    marker('enemy', 8, 142, 4.4, type='drone', range=2.5)
    marker('crate', 9.9, 146, 4.4, type='basic')
    marker('check', 3.0, 178, .6)
    for (x, d, z) in steps: marker('apple', x, d + 3.2, z + 1.4)
    marker('crate', -4.3, 202, 3.0, type='basic')
    for (x, d, z) in ridge[6::6]: marker('apple', x, d, z + 1.25)
    marker('enemy', -2, 252, 6.2, type='drone', range=2.2)
    marker('golden', -9.5, 251, 3.2 + 1.7); marker('crate', -10.8, 247, 3.2, type='mystery'); marker('crate', -8.2, 247, 3.2, type='basic')
    marker('crate', -9.5, 256, 3.2, type='bounce')
    marker('check', 1.9, 292, 4.9)
    for d in range(300, 324, 3): marker('apple', 0, d, 3.8 + 1.25)
    for i, d in enumerate([364, 368.4, 372.8, 377.2]): marker('mover', 0, d, -.2, w=4.2, dep=3.6, amp=1.4, spd=.8 + i * .12, ph=i * 1.3)
    marker('check', 4.4, 388, .68)
    marker('crate', -1.2, 404, 2.0, type='basic'); marker('crate', 5.8, 404, 2.0, type='basic'); marker('crate', 3.2, 420, 2.6, type='mystery')
    for d in range(384, 428, 4):
        smp = min(SAMP[int(d)], key=lambda p: abs(p[0])); marker('apple', smp[0], d, smp[2] + 1.25)
    marker('finish', 0, 432, 2.6)
    # ---- scenery: rocks at the turns, forest on the valley sides
    for i, (x, d) in enumerate([(-5.5, 26), (6.8, 56), (-6, 104), (-13.5, 128), (-13, 146), (-6.2, 243), (-6.6, 260), (5.5, 340)]):
        rock(f'rk{i}', x, d, terrain_h(x, d) + .2, 1.2 + (i % 3) * .4)
    trees = ['CommonTree_1', 'CommonTree_2', 'CommonTree_3', 'CommonTree_4', 'CommonTree_5', 'CommonTree_3', 'CommonTree_4', 'Pine_1', 'Pine_2', 'Pine_3', 'CartoonTree_Umbrella']
    small = ['Bush_Common_Flowers', 'Fern_1', 'Plant_1_Big', 'Bush_Common', 'Plant_7_Big']
    for j in range(-30, L + 60, 3):
        for x in range(-66, 67, 3):
            jx, jd = x + random.uniform(-1.4, 1.4), j + random.uniform(-1.4, 1.4)
            if any(r0 - 2 < jd < r1 + 2 for (r0, r1) in RIVERS): continue
            best = min((math.hypot(jx - s[0], (jd - s[1]) * 1.6) - s[3] / 2 for k in range(int(jd) - 4, int(jd) + 5) for s in SAMP.get(k, ())), default=99)
            if best < 1.6: continue
            h = terrain_h(jx, jd); r = random.random()
            if best < 5 and r < .16: deco(random.choice(small), jx, jd, h, random.uniform(.7, 1.2))
            elif best > 5 and r < (.22 if best < 30 else .12): deco(random.choice(trees), jx, jd, h, random.uniform(.85, 1.35))

LEVELS = {'test': level_test, '1-1': level_1_1}
LEVELS[LEVEL]()

# ------------------------------------------------------------------ export
glb = os.path.join(OUT, f'level_{LEVEL}.glb')
bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', export_yup=True, export_extras=True,
                          export_animations=False, export_apply=True)
print('WROTE', glb)

if PREVIEW:
    sc = bpy.context.scene
    for o in list(bpy.data.objects):
        if o.name.startswith('COL_'): o.hide_render = True
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam)
    if LEVEL == 'test': cam.location = (0, -30, 45); cam.rotation_euler = (math.radians(42), 0, 0)
    else: cam.location = (95, 60, 140); cam.rotation_euler = (math.radians(38), 0, math.radians(62)); cam.data.clip_end = 2000
    sc.camera = cam
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(40), 0, math.radians(30)); sun.data.energy = 3
    sc.world = bpy.data.worlds.new('w'); sc.world.color = (.5, .7, .9)
    sc.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE'
    sc.render.resolution_x, sc.render.resolution_y = 900, 700
    sc.render.filepath = os.path.join(OUT, f'level_{LEVEL}_preview.png')
    bpy.ops.render.render(write_still=True)
    print('PREVIEW', sc.render.filepath)
