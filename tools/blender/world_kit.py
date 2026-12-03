"""World prop kit for Rumble Run: sculpted rocks and background props per world.

Run:  blender -b --factory-startup -P tools/blender/world_kit.py -- <out_dir> [preview]

Writes <out_dir>/world_kit.glb: one node per prop, base at y=0, ~metres, vertex coloured.
Material 'Kit' is lit (vertex colour x lighting). Material 'Glow' marks parts the game draws
unlit/glowing (crystals, lava, lit windows).
"""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, Matrix, noise

argv = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(argv[0]); PREVIEW = 'preview' in argv
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
V = Vector

def hexc(h): return V(((h >> 16 & 255) / 255, (h >> 8 & 255) / 255, (h & 255) / 255))
def lin(c): return V([x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c])
def sstep(a, b, x): t = max(0, min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t)

def mat(name):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Col'
    nt.links.new(vc.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .88; b.inputs['Metallic'].default_value = 0
    if name == 'Glow':
        nt.links.new(vc.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.2
    return m

def obj(name, bm):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); scene.collection.objects.link(ob); return ob

def paint(ob, colfn, matname='Kit', smooth=True, faces=None):
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    if faces and len(ob.data.polygons) > faces:
        d = ob.modifiers.new('dec', 'DECIMATE'); d.ratio = faces / len(ob.data.polygons); bpy.ops.object.modifier_apply(modifier='dec')
    ob.select_set(False)
    me = ob.data
    for p in me.polygons: p.use_smooth = smooth
    ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    for i, v in enumerate(me.vertices): ca.data[i].color = (*lin(colfn(ob.matrix_world @ v.co, v.normal)), 1)
    me.materials.clear(); me.materials.append(mat(matname)); return ob

def join(name, parts):
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts: p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join()
    ob = bpy.context.object; ob.name = ob.data.name = name; ob.select_set(False)
    # base at z=0
    zmin = min(v.co.z for v in ob.data.vertices)
    for v in ob.data.vertices: v.co.z -= zmin
    return ob

def rock(name, sx, sy, sz, seed, cols, top=None, topk=.5, sharp=.0, faces=500):
    """lumpy faceted boulder; cols=(dark, mid, light); top=colour of cap (snow/moss) on up faces"""
    random.seed(seed); off = V((seed * 3.7, seed * 1.3, seed * 2.9))
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1)
    for v in bm.verts:
        p = v.co.copy(); n = noise.noise(p * 1.4 + off) * .28 + noise.noise(p * 3.1 + off) * .1
        cut = noise.voronoi(p * 1.2 + off, distance_metric='DISTANCE')[0][0]
        v.co = p * (1 + n - sharp * max(0, .35 - cut))
        v.co.x *= sx; v.co.y *= sy; v.co.z *= sz
        if v.co.z < -sz * .35: v.co.z = -sz * .35 + (v.co.z + sz * .35) * .15   # flat-ish bottom
    ob = obj(name, bm)
    dark, mid, light = (hexc(c) for c in cols); tc = hexc(top) if top else None
    def col(p, n):
        t = sstep(-sz * .3, sz * .9, p.z); c = dark.lerp(mid, t).lerp(light, max(0, n.z) * .5)
        c = c * (.9 + .2 * noise.noise(p * 2.5 + off))
        cr = noise.voronoi(p * 1.8 + off, distance_metric='DISTANCE')[0]
        if cr[1] - cr[0] < .06: c = c * .7                                     # cracks
        if tc is not None:
            k = sstep(topk, topk + .2, n.z) * (1 if noise.noise(p * 1.7 + off) > -.35 else 0)
            c = c.lerp(tc, k)
        return c
    return paint(ob, col, faces=faces)

def prism(bm, base, axis, r, h, tip, sides=6):
    """pointed crystal prism along axis"""
    q = V((0, 0, 1)).rotation_difference(axis.normalized()).to_matrix().to_4x4()
    M = Matrix.Translation(base) @ q
    geom = bmesh.ops.create_cone(bm, cap_ends=True, segments=sides, radius1=r, radius2=r * .92, depth=h, matrix=M @ Matrix.Translation(V((0, 0, h / 2))))
    bmesh.ops.create_cone(bm, cap_ends=True, segments=sides, radius1=r * .92, radius2=0, depth=tip, matrix=M @ Matrix.Translation(V((0, 0, h + tip / 2))))

kit = []

# ---------- rocks per world ----------
RK = {
    'Sand':   ((0x9a6a3e, 0xc8925a, 0xe8c08a), None, .5, .4),
    'Ice':    ((0x5a7e9a, 0x8ab4d0, 0xd0e8f6), 0xf6fbff, .35, .5),
    'Basalt': ((0x1c1616, 0x2e2626, 0x4a3e3a), None, .5, .8),
    'Moss':   ((0x3a3a30, 0x585848, 0x7a7a66), 0x4e7a2e, .4, .2),
    'Cave':   ((0x1e2238, 0x2e3450, 0x4a5272), None, .5, .5),
    'Grey':   ((0x4e4a46, 0x77716a, 0xa49c92), 0x5a8a34, .75, .4),
}
for k, (cols, top, topk, sharp) in RK.items():
    for i, (sx, sy, sz) in enumerate(((1.1, .9, .7), (.8, .75, .9), (1.5, 1.0, .55))):
        kit.append(join('Rock_%s_%d' % (k, i + 1), [rock('r', sx, sy, sz, hash(k) % 97 + i * 13, cols, top, topk, sharp)]))

# ---------- temple ruins ----------
SAND = (hexc(0xb08856), hexc(0xd8b880), hexc(0xf0dcae))
def stonecol(p, n, off=V((1, 2, 3))):
    c = SAND[0].lerp(SAND[1], .6 + .4 * noise.noise(p * 1.5 + off)).lerp(SAND[2], max(0, n.z) * .5)
    if noise.noise(p * 4 + off) > .45: c = c * .82
    return c
def column(h, broken, seed):
    random.seed(seed); bm = bmesh.new(); parts = []
    bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(V((0, 0, .18))) @ Matrix.Diagonal(V((1.5, 1.5, .36, 1))))
    bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(V((0, 0, .44))) @ Matrix.Diagonal(V((1.25, 1.25, .16, 1))))
    shaft = bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=.5, radius2=.44, depth=h, matrix=Matrix.Translation(V((0, 0, .52 + h / 2))))
    for v in shaft['verts']:   # flutes + broken jagged top
        a = math.atan2(v.co.y, v.co.x); rr = math.hypot(v.co.x, v.co.y)
        if rr > .3:
            f = 1 - .07 * (math.cos(a * 8) > .3); v.co.x *= f; v.co.y *= f
        if v.co.z > .52 + h - .01 and broken:
            v.co.z -= random.uniform(0, .5) + .25 * math.sin(a * 2)
    if not broken:
        bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(V((0, 0, .6 + h))) @ Matrix.Diagonal(V((1.3, 1.3, .22, 1))))
        bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(V((0, 0, .8 + h))) @ Matrix.Diagonal(V((1.45, 1.45, .2, 1))))
    ob = obj('col', bm)
    bev = ob.modifiers.new('b', 'BEVEL'); bev.width = .04; bev.segments = 2
    bpy.context.view_layer.objects.active = ob; bpy.ops.object.modifier_apply(modifier='b')
    return paint(ob, stonecol, smooth=False)
kit.append(join('Ruin_Column', [column(3.6, False, 1)]))
kit.append(join('Ruin_Broken', [column(2.2, True, 2), rock('rb', .45, .35, .3, 5, (0xb08856, 0xd8b880, 0xf0dcae))]))
# arch: two broken columns + lintel
a1 = column(3.0, False, 3); a2 = column(3.0, False, 4)
for v in a1.data.vertices: v.co.x -= 1.6
for v in a2.data.vertices: v.co.x += 1.6
bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(V((0, 0, 4.1))) @ Matrix.Diagonal(V((5.0, 1.2, .6, 1))))
for v in bm.verts:
    if v.co.x > 2 and v.co.z > 4: v.co.z -= .35
lt = paint(obj('lt', bm), stonecol, smooth=False)
kit.append(join('Ruin_Arch', [a1, a2, lt]))

# ---------- crystals (cave) ----------
for i, cols in enumerate(((0x2a7ae0, 0x7ae8ff, 0xe0faff), (0x6a3ad8, 0xb48aff, 0xf0e0ff), (0xc03a9a, 0xff8ad8, 0xffe0f4))):
    random.seed(40 + i); bm = bmesh.new()
    for k in range(6):
        a = random.uniform(0, math.tau); tl = random.uniform(.1, .5) if k else 0
        ax = V((math.cos(a) * tl, math.sin(a) * tl, 1))
        r = random.uniform(.18, .32) if k else .38; h = random.uniform(.8, 1.8) if k else 2.4
        prism(bm, V((math.cos(a) * .35 * (k > 0), math.sin(a) * .35 * (k > 0), -.1)), ax, r, h, r * 1.6)
    cr = obj('cr', bm); d, m_, l = (hexc(c) for c in cols)
    paint(cr, lambda p, n, d=d, m_=m_, l=l: d.lerp(m_, sstep(0, 1.6, p.z)).lerp(l, sstep(1.4, 2.8, p.z) + max(0, n.z) * .3), 'Glow', smooth=False)
    base = rock('cb', .8, .7, .35, 60 + i, (0x1e2238, 0x2e3450, 0x4a5272), faces=260)
    kit.append(join('Crystal_%d' % (i + 1), [cr, base]))

# ---------- glow mushroom (cave) ----------
for i, cap in enumerate((0x7ae8ff, 0xb48aff, 0x9aff8a)):
    bm = bmesh.new()
    st = bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=.16, radius2=.1, depth=1.0, matrix=Matrix.Translation(V((0, 0, .5))))
    for v in st['verts']: v.co.x += .12 * math.sin(v.co.z * 2.5)
    s = obj('st', bm); paint(s, lambda p, n: hexc(0xe8e0d0) * (.8 + .2 * p.z))
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=8, radius=.55, matrix=Matrix.Translation(V((.12 * math.sin(2.5), 0, 1.0))) @ Matrix.Diagonal(V((1, 1, .55, 1))))
    for v in bm.verts:
        if v.co.z < 1.0: v.co.z = 1.0 - (1.0 - v.co.z) * .25
    c = obj('cap', bm); cc = hexc(cap)
    paint(c, lambda p, n, cc=cc: cc.lerp(V((1, 1, 1)), .35 * max(0, n.z)) * (1 if noise.noise(p * 6) < .35 else 1.3), 'Glow')
    kit.append(join('Mushroom_Glow_%d' % (i + 1), [s, c]))

# ---------- volcanic spire ----------
for i in range(2):
    random.seed(80 + i); bm = bmesh.new()
    sp = bmesh.ops.create_cone(bm, cap_ends=True, segments=9, radius1=1.1, radius2=.15, depth=6 + i * 2, matrix=Matrix.Translation(V((0, 0, 3 + i))))
    bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > .1], cuts=6)
    off = V((i * 5, 1, 2))
    for v in bm.verts:
        v.co.x += noise.noise(v.co * .7 + off) * .45 + .3 * math.sin(v.co.z * .5); v.co.y += noise.noise(v.co * .7 + off + V((9, 0, 0))) * .45
    ob = obj('sp', bm)
    def scol(p, n, off=off):
        c = hexc(0x1c1616).lerp(hexc(0x3e3230), max(0, n.z) * .6 + .2 * noise.noise(p * 2 + off))
        return c
    paint(ob, scol, smooth=False)
    bm = bmesh.new()   # glowing lava seams around the foot
    for k in range(5):
        a = k / 5 * math.tau + i
        bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(V((math.cos(a) * 1.0, math.sin(a) * 1.0, .1 + k * .25))) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Diagonal(V((.12, .5, .12, 1))))
    lv = paint(obj('lv', bm), lambda p, n: hexc(0xff6a1a).lerp(hexc(0xffd24a), max(0, n.z)), 'Glow', smooth=False)
    kit.append(join('Spire_%d' % (i + 1), [ob, lv]))

# ---------- industrial ----------
STEEL = (hexc(0x4a525c), hexc(0x7a848e), hexc(0xa8b2bc))
def metal(p, n): return STEEL[0].lerp(STEEL[1], .5 + .5 * n.z).lerp(STEEL[2], max(0, n.z) * .4)
bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=1.1, radius2=1.1, depth=3.0, matrix=Matrix.Translation(V((0, 0, 1.7))))
bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=8, radius=1.1, matrix=Matrix.Translation(V((0, 0, 3.2))) @ Matrix.Diagonal(V((1, 1, .4, 1))))
for z in (.6, 1.7, 2.8): bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=1.16, radius2=1.16, depth=.12, matrix=Matrix.Translation(V((0, 0, z))))
for a in range(4):
    x, y = math.cos(a * math.pi / 2 + .78) * .85, math.sin(a * math.pi / 2 + .78) * .85
    bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(V((x, y, .15))) @ Matrix.Diagonal(V((.18, .18, .3, 1))))
tk = obj('tk', bm)
paint(tk, lambda p, n: hexc(0xd8a32a) if abs(p.z - 2.8) < .07 and abs(n.z) < .5 else metal(p, n), smooth=False)
bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=.12, radius2=.12, depth=2.6, matrix=Matrix.Translation(V((1.25, 0, 2.0))))
bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=.12, radius2=.12, depth=.5, matrix=Matrix.Translation(V((1.0, 0, 3.3))) @ Matrix.Rotation(math.pi / 2, 4, 'Y'))
pp = paint(obj('pp', bm), lambda p, n: hexc(0xb05a2a) * (.8 + .3 * max(0, n.z)), smooth=False)
kit.append(join('Tank', [tk, pp]))
bm = bmesh.new()
bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(V((0, 0, .5))) @ Matrix.Diagonal(V((1.8, 1.8, 1.0, 1))))
bmesh.ops.create_cone(bm, cap_ends=True, segments=14, radius1=.6, radius2=.5, depth=9, matrix=Matrix.Translation(V((0, 0, 5.5))))
for z in (3, 6, 8.8): bmesh.ops.create_cone(bm, cap_ends=True, segments=14, radius1=.62, radius2=.62, depth=.25, matrix=Matrix.Translation(V((0, 0, z))))
ch = obj('ch', bm)
def brick(p, n):
    c = hexc(0x6a3a2a).lerp(hexc(0x8a4a32), .5 + .5 * noise.noise(p * 3))
    if p.z > 8.6: c = c.lerp(hexc(0x1a1414), sstep(8.6, 10, p.z))   # soot
    if (p.z * 4) % 1 < .12: c = c * .7
    if 2.88 < p.z < 3.12 or 5.88 < p.z < 6.12 or 8.68 < p.z < 8.92: c = hexc(0xd8a32a)
    return c
paint(ch, brick, smooth=False)
bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=14, radius1=.42, radius2=.42, depth=.1, matrix=Matrix.Translation(V((0, 0, 10.02))))
gl = paint(obj('gl', bm), lambda p, n: hexc(0xff7a2a), 'Glow')
kit.append(join('Chimney', [ch, gl]))
# crate stack
bm = bmesh.new(); random.seed(5)
for (x, y, z, s) in ((0, 0, .5, 1), (1.05, .1, .5, 1), (.5, 0, 1.5, 1), (-.9, .3, .4, .8)):
    bmesh.ops.create_cube(bm, size=s, matrix=Matrix.Translation(V((x, y, z))) @ Matrix.Rotation(random.uniform(-.2, .2), 4, 'Z'))
cr = obj('cr', bm); bev = cr.modifiers.new('b', 'BEVEL'); bev.width = .05
bpy.context.view_layer.objects.active = cr; bpy.ops.object.modifier_apply(modifier='b')
def wood(p, n):
    c = hexc(0x8a5a2a).lerp(hexc(0xb07a3a), .5 + .5 * noise.noise(V((p.x * 1, p.y * 1, p.z * 9))))
    return c * (1.1 if n.z > .5 else .9)
kit.append(join('Crates', [paint(cr, wood, smooth=False)]))

# ---------- city building ----------
for i, (w, d, h) in enumerate(((3.2, 3.0, 9), (2.6, 2.6, 14))):
    random.seed(120 + i); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(V((0, 0, h / 2))) @ Matrix.Diagonal(V((w, d, h, 1))))
    bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(V((0, 0, h + .2))) @ Matrix.Diagonal(V((w + .3, d + .3, .4, 1))))
    bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(V((w * .2, 0, h + .9))) @ Matrix.Diagonal(V((.9, .9, 1.0, 1))))
    bd = obj('bd', bm)
    tone = hexc((0x3a3048, 0x4a3e5a)[i])
    paint(bd, lambda p, n, tone=tone: tone * (1.15 if n.z > .5 else .9 + .1 * (abs(n.x) > .5)), smooth=False)
    bm = bmesh.new()
    for fy in range(int(h / 1.3) - 1):
        z = 1.2 + fy * 1.3
        for side in (-1, 1):
            for c in range(3):
                if random.random() < .65:
                    bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(V(((c - 1) * w * .3, side * (d / 2 + .02), z))) @ Matrix.Diagonal(V((.5, .05, .6, 1))))
                if random.random() < .65:
                    bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(V((side * (w / 2 + .02), (c - 1) * d * .3, z))) @ Matrix.Diagonal(V((.05, .5, .6, 1))))
    win = obj('win', bm); cols = [hexc(0xffd88a), hexc(0xffc46a), hexc(0x8ac8ff)]
    paint(win, lambda p, n: cols[int(abs(p.z * 7 + p.x * 3 + p.y * 5)) % 3], 'Glow', smooth=False)
    kit.append(join('Building_%d' % (i + 1), [bd, win]))

# ---------- snow: ice shard cluster ----------
bm = bmesh.new(); random.seed(150)
for k in range(5):
    a = random.uniform(0, math.tau); tl = random.uniform(.15, .45) if k else .05
    prism(bm, V((math.cos(a) * .3 * (k > 0), math.sin(a) * .3 * (k > 0), -.1)), V((math.cos(a) * tl, math.sin(a) * tl, 1)), random.uniform(.15, .3), random.uniform(.8, 2.2), .5)
ic = obj('ic', bm)
paint(ic, lambda p, n: hexc(0x6aaee0).lerp(hexc(0xe8f8ff), sstep(0, 2.4, p.z) * .7 + max(0, n.z) * .3), smooth=False)
kit.append(join('IceShards', [ic, rock('ib', .7, .6, .3, 151, (0x5a7e9a, 0x8ab4d0, 0xd0e8f6), 0xf6fbff, .35, faces=220)]))

# ---------- swamp: reed clump + log ----------
bm = bmesh.new(); random.seed(170)
for k in range(14):
    a = random.uniform(0, math.tau); r = random.uniform(0, .45); h = random.uniform(1.0, 2.0)
    b = V((math.cos(a) * r, math.sin(a) * r, 0)); tip = b + V((math.cos(a) * .25, math.sin(a) * .25, h))
    w = .045; side = V((-math.sin(a), math.cos(a), 0)) * w
    vs = [bm.verts.new(b - side), bm.verts.new(b + side), bm.verts.new(tip)]; bm.faces.new(vs)
    if k % 3 == 0:   # cattail head
        bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=.07, radius2=.07, depth=.3, matrix=Matrix.Translation(b.lerp(tip, .8)))
rd = obj('rd', bm)
paint(rd, lambda p, n: hexc(0x5a3a22) if p.z > .6 and abs(n.z) < .9 and False else hexc(0x4a6a2a).lerp(hexc(0x9aaa4a), sstep(0, 2, p.z)))
kit.append(join('Reeds', [rd]))
bm = bmesh.new(); lg = bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=.4, radius2=.34, depth=3.2, matrix=Matrix.Rotation(math.pi / 2, 4, 'Y'))
for v in lg['verts']: v.co.z += .36 + .06 * noise.noise(v.co * 2)
lo = obj('lg', bm)
paint(lo, lambda p, n: hexc(0x5a4632).lerp(hexc(0x4e7a2e), sstep(.3, .9, n.z) * (noise.noise(p * 2) > -.2)) if abs(p.x) < 1.58 else hexc(0xa08060))
kit.append(join('Log_Mossy', [lo]))

# ---------- platform props: unit size (radius 1, height 1), stretched in game over the collider ----------
def unit(ob):
    xs = [v.co for v in ob.data.vertices]; h = max(v.z for v in xs); r = max(max(abs(v.x), abs(v.y)) for v in xs)
    for v in ob.data.vertices: v.co.x /= r; v.co.y /= r; v.co.z = v.co.z / h - .5
    return ob
# tree stump: rings on top, bark ridges, roots
bm = bmesh.new(); st = bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=1.05, radius2=.9, depth=1, matrix=Matrix.Translation(V((0, 0, .5))))
bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > .1], cuts=3)
for v in bm.verts:
    rr = math.hypot(v.co.x, v.co.y); a = math.atan2(v.co.y, v.co.x)
    if rr > .5 and v.co.z < .99: f = 1 + .05 * math.sin(a * 13) + .03 * noise.noise(v.co * 4); v.co.x *= f; v.co.y *= f
    if v.co.z > .99: v.co.z += .03 * math.sin(rr * 25) * (rr < .85) - .04 * noise.noise(v.co * 3)
for k in range(5):
    a = k / 5 * math.tau + .3
    bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=.28, radius2=.12, depth=.9, matrix=Matrix.Translation(V((math.cos(a) * .95, math.sin(a) * .95, .18))) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Rotation(1.1, 4, 'Y'))
so = obj('stump', bm)
def stcol(p, n):
    rr = math.hypot(p.x, p.y)
    if n.z > .8 and p.z > .9: return hexc(0xc9a26a).lerp(hexc(0x8a6a3e), .5 + .5 * math.sin(rr * 25)) * (.85 if rr > .82 else 1)
    c = hexc(0x4a3220).lerp(hexc(0x6a4a2e), .5 + .5 * noise.noise(V((p.x * 3, p.y * 3, p.z * .5))))
    return c.lerp(hexc(0x4f8a34), sstep(.25, .05, p.z) * (noise.noise(p * 3) > -.2))
kit.append(join('Prop_Stump', [unit(paint(so, stcol))]))
# stone column (temple/citadel/sky are tinted in game)
c = column(3.0, False, 9); kit.append(join('Prop_Column', [unit(c)]))
# ice pillar: faceted hexagonal block with shards and snow cap
bm = bmesh.new(); random.seed(200)
prism(bm, V((0, 0, 0)), V((0, 0, 1)), 1.0, 2.6, .01)
for k in range(4):
    a = k / 4 * math.tau + .4; prism(bm, V((math.cos(a) * .8, math.sin(a) * .8, 0)), V((math.cos(a) * .35, math.sin(a) * .35, 1)), .32, random.uniform(.8, 1.5), .4)
for v in bm.verts: v.co.x += .06 * noise.noise(v.co * 2); v.co.y += .06 * noise.noise(v.co * 2 + V((5, 0, 0)))
ic = paint(obj('ip', bm), lambda p, n: hexc(0x4a8ec8).lerp(hexc(0xbfe6fa), sstep(0, 2.6, p.z) * .6 + abs(n.x) * .2).lerp(hexc(0xf6fbff), sstep(.7, .95, n.z) * sstep(2.4, 2.6, p.z)), smooth=False)
kit.append(join('Prop_Ice', [unit(ic)]))
# basalt pillar with lava seams
bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=7, radius1=1.05, radius2=.92, depth=3, matrix=Matrix.Translation(V((0, 0, 1.5))))
bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > .1], cuts=5)
for v in bm.verts:
    if v.co.z < 2.99: v.co.x += .07 * noise.noise(v.co * 2); v.co.y += .07 * noise.noise(v.co * 2 + V((3, 0, 0)))
bp = obj('bp', bm)
def bcol(p, n):
    if abs(n.z) < .5 and (abs(p.z - 1.0 - .2 * math.sin(math.atan2(p.y, p.x) * 3)) < .07 or abs(p.z - 2.1) < .05): return hexc(0xff6a1a)
    return hexc(0x1e1818).lerp(hexc(0x3a302e), max(0, n.z) * .7 + .3 * noise.noise(p * 3))
kit.append(join('Prop_Basalt', [unit(paint(bp, bcol, smooth=False))]))

for ob in kit: print('KIT', ob.name, 'tris', sum(len(p.vertices) - 2 for p in ob.data.polygons), 'size %.1f %.1f %.1f' % tuple(ob.dimensions))

bpy.ops.object.select_all(action='DESELECT')
for ob in kit: ob.location = (0, 0, 0); ob.select_set(True)
glb = os.path.join(OUT, 'world_kit.glb')
bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', use_selection=True, export_yup=True, export_animations=False)
print('EXPORTED', glb, os.path.getsize(glb))

if PREVIEW:
    cols = 8
    for i, ob in enumerate(kit): ob.location = ((i % cols) * 4.2 - cols * 2.1, (i // cols) * 5, 0)
    bpy.ops.mesh.primitive_plane_add(size=120, location=(0, 10, 0)); g = bpy.context.object
    gm = bpy.data.materials.new('g'); gm.use_nodes = True
    gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*lin(hexc(0x8a9a7a)), 1); g.data.materials.append(gm)
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x, scene.render.resolution_y = 1800, 1000
    w = bpy.data.worlds.new('w'); scene.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (*lin(hexc(0x9fd4ff)), 1)
    sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 3.2
    so = bpy.data.objects.new('sun', sun); so.rotation_euler = (math.radians(50), 0, math.radians(35)); scene.collection.objects.link(so)
    cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); scene.collection.objects.link(cam); scene.camera = cam
    cam.location = (-2, -28, 22); cam.rotation_euler = (math.radians(55), 0, 0); cd.lens = 30
    try: scene.view_settings.view_transform = 'AgX'; scene.view_settings.look = 'AgX - Punchy'
    except Exception: pass
    scene.render.filepath = os.path.join(OUT, 'kit_preview.png'); bpy.ops.render.render(write_still=True)
    print('RENDERED', scene.render.filepath)
