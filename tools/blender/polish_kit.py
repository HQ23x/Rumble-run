"""Polish kit for Rumble Run: apple pickups, platform edge trim, distant backdrop silhouettes.

Run:  blender -b --factory-startup -P tools/blender/polish_kit.py -- <out_dir> [preview]

Writes <out_dir>/polish_kit.glb, vertex coloured, one node per piece:
  Pickup_Apple, Pickup_GoldApple     ~1 unit apples, centred on the body
  Trim_<Kind>                        2 m long along X, top at z=0, hangs down and out toward -Y
                                     (= +Z in the game, so the game turns it to face out of each edge)
  Back_<theme>                       ~120 m wide skyline silhouettes, base at z=0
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
def ss(a, b, x): t = max(0, min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t)

def mat(name):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Col'; nt.links.new(vc.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .85
    if name == 'Glow':
        nt.links.new(vc.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.2
    return m

def obj(name, bm):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); scene.collection.objects.link(ob); return ob

def paint(ob, fn, m='Kit', smooth=True):
    me = ob.data
    for p in me.polygons: p.use_smooth = smooth
    ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    for i, v in enumerate(me.vertices): ca.data[i].color = (*lin(fn(v.co, v.normal)), 1)
    me.materials.clear(); me.materials.append(mat(m)); return ob

def join(name, parts):
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts: p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1: bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active; ob.name = ob.data.name = name; ob.select_set(False); return ob

kit = []

# ---------------- apples ----------------
def apple(name, body, hi, dark):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=20, radius=.5)
    for v in bm.verts:
        p = v.co; r = math.hypot(p.x, p.y); a = math.atan2(p.y, p.x)
        p.z *= .92
        if p.z > 0: p.z -= .16 * math.exp(-(r / .17) ** 2) * 2.2 * .5          # top dimple
        if p.z < 0: p.z += .08 * math.exp(-(r / .14) ** 2); p.x *= 1 - .08 * (-p.z); p.y *= 1 - .08 * (-p.z)   # narrower bottom
        k = 1 + .025 * math.cos(a * 5) * ss(-.1, .3, p.z)                       # soft lobes
        p.x *= k; p.y *= k
    b = obj('b', bm)
    B, H, D = hexc(body), hexc(hi), hexc(dark)
    def col(p, n):
        c = D.lerp(B, ss(-.45, .1, p.z)).lerp(H, ss(.1, .5, p.z) * .55 * (.5 + .5 * math.cos(math.atan2(p.y, p.x) - .8)))
        if noise.noise(p * 14) > .45: c = c.lerp(H, .45)                       # speckles
        return c
    paint(b, col)
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=.035, radius2=.025, depth=.3, matrix=Matrix.Translation(V((.02, 0, .52))) @ Matrix.Rotation(.25, 4, 'Y'))
    st = paint(obj('st', bm), lambda p, n: hexc(0x5e3713))
    bm = bmesh.new(); N = 8; rows = []
    for i in range(N + 1):   # leaf: pointed blade with a raised midrib, curling down
        t = i / N; w = .16 * math.sin(math.pi * t) ** .8
        base = V((.06 + t * .42, 0, .58 + t * .14 - t * t * .2))
        rows.append([bm.verts.new(base + V((0, -w, -w * .25))), bm.verts.new(base + V((0, 0, .02))), bm.verts.new(base + V((0, w, -w * .25)))])
    for i in range(N):
        a, c = rows[i], rows[i + 1]; bm.faces.new((a[0], c[0], c[1], a[1])); bm.faces.new((a[1], c[1], c[2], a[2]))
    lf = paint(obj('lf', bm), lambda p, n: hexc(0x2e8a32).lerp(hexc(0x7ad85a), ss(.0, .1, abs(p.y)) * 0 + (1 - ss(0, .04, abs(p.y))) * .6))
    for o in (b, st, lf): o.data.update()
    ob = join(name, [b, st, lf])
    for v in ob.data.vertices: v.co.z -= 0.0
    kit.append(ob)
apple('Pickup_Apple', 0xd8141a, 0xff6a4a, 0x7a0a10)
apple('Pickup_GoldApple', 0xffc83a, 0xfff2a0, 0xa86a10)

# ---------------- edge trim (2 m along X, top z=0, hangs toward -Y) ----------------
def lip(bm, depth, thick, seed, jag=.06):
    """rounded overhang strip along the edge"""
    random.seed(seed)
    for i in range(6):
        x = -1 + i * .4 + .2; w = random.uniform(.36, .48)
        bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(V((x, -depth / 2 + .05, -thick / 2 + random.uniform(-jag, jag) * .5))) @ Matrix.Diagonal(V((w, depth, thick * random.uniform(.8, 1.2), 1))))

def dangle(bm, n, lmin, lmax, rad, seed, segs=5, sides=5, curl=.0):
    """hanging tapered strands (roots, icicles, moss)"""
    random.seed(seed)
    for k in range(n):
        x = random.uniform(-.95, .95); L = random.uniform(lmin, lmax); r = rad * random.uniform(.7, 1.2)
        top = V((x, -random.uniform(.12, .3), -.05))
        bmesh.ops.create_cone(bm, cap_ends=True, segments=sides, radius1=0.004, radius2=r, depth=L,
                              matrix=Matrix.Translation(top + V((curl * random.uniform(-1, 1), -curl * .5, -L / 2))))

def trim(name, build, col, m='Kit', smooth=True):
    bm = bmesh.new(); build(bm); ob = obj(name, bm)
    for v in ob.data.vertices:   # gentle irregularity
        v.co += V((0, noise.noise(v.co * 3) * .03, noise.noise(v.co * 3 + V((7, 0, 0))) * .03))
    kit.append(join(name, [paint(ob, col, m, smooth)]))

trim('Trim_Grass', lambda bm: (lip(bm, .42, .2, 1), dangle(bm, 7, .35, .9, .045, 2, curl=.05)),
     lambda p, n: hexc(0x3e8a2a).lerp(hexc(0x8ad84a), ss(-.1, .02, p.z) * max(0, n.z)) if p.z > -.24 else hexc(0x5a3a22).lerp(hexc(0x3e8a2a), ss(-.6, -.25, p.z) * .4))
trim('Trim_Stone', lambda bm: lip(bm, .38, .3, 3, .12),
     lambda p, n: hexc(0x9a8462).lerp(hexc(0xd8c49a), max(0, n.z) * .6) * (.8 if noise.noise(p * 6) > .4 else 1), smooth=False)
trim('Trim_Ice', lambda bm: (lip(bm, .4, .18, 4), dangle(bm, 9, .3, 1.0, .07, 5, sides=6)),
     lambda p, n: hexc(0xf6fbff) if p.z > -.2 else hexc(0x7ac0ea).lerp(hexc(0xd8f2ff), ss(-1, -.2, p.z)), smooth=False)
trim('Trim_Moss', lambda bm: (lip(bm, .4, .2, 6), dangle(bm, 9, .4, 1.2, .035, 7, sides=4, curl=.04)),
     lambda p, n: hexc(0x4e6a2a).lerp(hexc(0x7a8a4a), ss(-1.2, -.2, p.z)) if p.z < -.2 else hexc(0x3e5a26).lerp(hexc(0x6a8a3a), max(0, n.z)))
def metal_build(bm):
    bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(V((0, -.05, -.22))) @ Matrix.Diagonal(V((2.0, .1, .44, 1))))
    for i in range(5): bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=5, radius=.05, matrix=Matrix.Translation(V((-.8 + i * .4, -.11, -.1))))
    for i in range(4): bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(V((-.75 + i * .5, -.1, -.34))) @ Matrix.Rotation(.6, 4, 'Y') @ Matrix.Diagonal(V((.16, .02, .3, 1))))
trim('Trim_Metal', metal_build,
     lambda p, n: hexc(0xe3b23c) if -.42 < p.z < -.26 and p.y < -.09 else hexc(0x5a636e).lerp(hexc(0xa8b2bc), max(0, -n.y) * .3 + max(0, n.z) * .5), smooth=False)
def cloud_build(bm):
    random.seed(9)
    for i in range(7):
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=random.uniform(.25, .4), matrix=Matrix.Translation(V((-.9 + i * .3, -.2, -.25 + random.uniform(-.08, .05)))) @ Matrix.Diagonal(V((1, .8, .7, 1))))
trim('Trim_Cloud', cloud_build, lambda p, n: hexc(0xc8dcf4).lerp(hexc(0xffffff), ss(-.5, 0, p.z)))
def crystal_build(bm):
    random.seed(11)
    lip(bm, .36, .22, 12)
    for i in range(6):
        x = random.uniform(-.9, .9); L = random.uniform(.25, .6)
        bmesh.ops.create_cone(bm, cap_ends=True, segments=5, radius1=.0, radius2=.09, depth=L, matrix=Matrix.Translation(V((x, -.22, -.2 - L / 2))) @ Matrix.Rotation(random.uniform(-.4, .4), 4, 'X'))
trim('Trim_Crystal', crystal_build, lambda p, n: hexc(0x3a3150).lerp(hexc(0x5a4a78), max(0, n.z)) if p.z > -.2 else hexc(0x9a6af0).lerp(hexc(0xe0c8ff), ss(-.8, -.2, p.z)), 'Kit', False)
def lava_build(bm): lip(bm, .4, .26, 13, .1); dangle(bm, 5, .2, .5, .06, 14, sides=5)
trim('Trim_Lava', lava_build, lambda p, n: hexc(0xff6a1a).lerp(hexc(0xffc43a), ss(-.5, -.3, p.z)) if p.z < -.28 else hexc(0x1e1818).lerp(hexc(0x3a302e), max(0, n.z)), 'Kit', False)

# ---------------- distant backdrops (120 m wide, silhouettes; game fades them into the horizon) ----------------
def ridge(bm, w, h, seed, rough=.35, peaks=5, base=0, z0=0):
    """a jagged mountain-range strip in the XZ plane with some depth"""
    random.seed(seed); N = 60; top = []
    for i in range(N + 1):
        x = -w / 2 + w * i / N; t = i / N
        y = sum(math.sin(t * math.pi * (k + 1) * peaks / 3 + seed * (k + 1)) / (k + 1) for k in range(3)) * .35 + .65
        y = max(.15, y + noise.noise(V((x * .08, seed, 0))) * rough) * h * math.sin(math.pi * min(1, t * 1.3 + .05)) ** .3
        top.append((x, y))
    for d in (0, 1):
        pass
    vs_f = [(bm.verts.new(V((x, z0, base))), bm.verts.new(V((x, z0, base + y)))) for x, y in top]
    vs_b = [(bm.verts.new(V((x, z0 + 6, base))), bm.verts.new(V((x, z0 + 6, base + y * .9)))) for x, y in top]
    for i in range(N):
        bm.faces.new((vs_f[i][0], vs_f[i + 1][0], vs_f[i + 1][1], vs_f[i][1]))
        bm.faces.new((vs_f[i][1], vs_f[i + 1][1], vs_b[i + 1][1], vs_b[i][1]))

def spire(bm, x, w, h, z0=0, sides=6, tip=.15):
    bmesh.ops.create_cone(bm, cap_ends=True, segments=sides, radius1=w, radius2=w * tip, depth=h, matrix=Matrix.Translation(V((x, z0, h / 2))))
def tower(bm, x, w, h, z0=0, roof=0):
    bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(V((x, z0, h / 2))) @ Matrix.Diagonal(V((w, w, h, 1))))
    if roof: bmesh.ops.create_cone(bm, cap_ends=True, segments=4, radius1=w * .8, radius2=0, depth=roof, matrix=Matrix.Translation(V((x, z0, h + roof / 2))) @ Matrix.Rotation(math.pi / 4, 4, 'Z'))

def back(theme, build, lo, hi, snow=None):
    bm = bmesh.new(); build(bm); ob = obj('Back_' + theme, bm)
    L, H = hexc(lo), hexc(hi); S = hexc(snow) if snow else None
    zs = [v.co.z for v in ob.data.vertices]; zt = max(zs)
    def col(p, n):
        c = L.lerp(H, ss(0, zt, p.z))
        if S is not None and p.z > zt * .62 and noise.noise(p * .2) > -.3: c = S
        return c
    kit.append(join('Back_' + theme, [paint(ob, col, smooth=False)]))

back('jungle', lambda bm: (ridge(bm, 120, 34, 1), ridge(bm, 90, 48, 2, z0=10, peaks=3)), 0x2a5a4a, 0x4a8a6a)
back('temple', lambda bm: (ridge(bm, 120, 14, 3, rough=.1, peaks=2),
                           [bmesh.ops.create_cone(bm, cap_ends=True, segments=4, radius1=s, radius2=0, depth=s * 1.1, matrix=Matrix.Translation(V((x, 8, s * .55))) @ Matrix.Rotation(math.pi / 4, 4, 'Z')) for x, s in ((-30, 20), (0, 28), (26, 16))]), 0xb07a48, 0xe0b080)
back('factory', lambda bm: ([tower(bm, -55 + i * 9.5, random.uniform(5, 9), random.uniform(10, 30)) for i in range(12)],
                            [spire(bm, x, 1.6, h, sides=8, tip=.85) for x, h in ((-40, 44), (-12, 52), (18, 40), (40, 48))]), 0x3a3e48, 0x6a707c)
back('sky', lambda bm: [bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r, matrix=Matrix.Translation(V((x, 0, z))) @ Matrix.Diagonal(V((1.6, .7, .6, 1))))
                        for x, z, r in ((-45, 6, 14), (-25, 10, 12), (-5, 4, 16), (18, 9, 13), (40, 5, 15), (55, 12, 9))], 0xb8cce8, 0xffffff)
back('core', lambda bm: (ridge(bm, 120, 16, 5, peaks=4), [spire(bm, x, s, s * 1.3, z0=6, sides=9, tip=.25) for x, s in ((-30, 24), (22, 30))]), 0x1a1214, 0x4a2a24)
back('crystal', lambda bm: (ridge(bm, 120, 18, 6), [spire(bm, x, w, h, z0=4, sides=5, tip=0) for x, w, h in ((-40, 4, 40), (-34, 3, 28), (-8, 5, 56), (-1, 3, 34), (24, 4, 46), (32, 3, 30), (50, 3, 26))]), 0x22284a, 0x6a5aa8)
back('frost', lambda bm: (ridge(bm, 120, 40, 7, peaks=6), ridge(bm, 100, 56, 8, z0=12, peaks=3)), 0x5a7898, 0xa8c4dc, 0xf4faff)
back('marsh', lambda bm: (ridge(bm, 120, 12, 9, rough=.15, peaks=3),
                          [spire(bm, x, random.uniform(.8, 1.4), random.uniform(14, 24), z0=2, sides=5, tip=.2) for x in range(-55, 56, 6)]), 0x22302a, 0x48584a)
back('clock', lambda bm: ([tower(bm, -50 + i * 11, random.uniform(5, 8), random.uniform(14, 30), roof=random.uniform(5, 10)) for i in range(10)],
                          tower(bm, 0, 9, 52, roof=14)), 0x4a3a2a, 0x8a6a48)
back('citadel', lambda bm: (ridge(bm, 120, 14, 10),
                            [tower(bm, x, w, h, z0=4, roof=w * 1.6) for x, w, h in ((-36, 6, 30), (-20, 5, 44), (0, 9, 60), (20, 5, 40), (36, 6, 28))]), 0x1e1a2c, 0x4a3e62)

for ob in kit: print('POLISH', ob.name, 'tris', sum(len(p.vertices) - 2 for p in ob.data.polygons), 'size %.1f %.1f %.1f' % tuple(ob.dimensions))
bpy.ops.object.select_all(action='DESELECT')
for ob in kit: ob.location = (0, 0, 0); ob.select_set(True)
glb = os.path.join(OUT, 'polish_kit.glb')
bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', use_selection=True, export_yup=True, export_animations=False)
print('EXPORTED', glb, os.path.getsize(glb))

if PREVIEW:
    small = [o for o in kit if not o.name.startswith('Back_')]; backs = [o for o in kit if o.name.startswith('Back_')]
    for i, o in enumerate(small): o.location = ((i % 6) * 2.6 - 6.5, (i // 6) * 3, 1.5 if o.name.startswith('Trim') else .5)
    for i, o in enumerate(backs): o.location = ((i % 5) * 130 - 260, 200 + (i // 5) * 90, 0); o.scale = (1, 1, 1)
    scene.render.engine = 'BLENDER_EEVEE'; scene.render.resolution_x, scene.render.resolution_y = 1600, 900
    w = bpy.data.worlds.new('w'); scene.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (*lin(hexc(0x9fd4ff)), 1)
    sun = bpy.data.lights.new('s', 'SUN'); sun.energy = 3; so = bpy.data.objects.new('s', sun); so.rotation_euler = (.9, 0, .6); scene.collection.objects.link(so)
    cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); scene.collection.objects.link(cam); scene.camera = cam
    cam.location = (0, -14, 6); cam.rotation_euler = (math.radians(72), 0, 0); cd.lens = 28; cd.clip_end = 2000
    scene.render.filepath = os.path.join(OUT, 'polish_small.png'); bpy.ops.render.render(write_still=True)
    cam.location = (0, -260, 60); cam.rotation_euler = (math.radians(84), 0, 0); cd.lens = 22
    scene.render.filepath = os.path.join(OUT, 'polish_backs.png'); bpy.ops.render.render(write_still=True)
    print('RENDERED')
