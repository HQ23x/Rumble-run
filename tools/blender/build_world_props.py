"""Build the per-world finish gates and breakables as one GLB.

Run:  blender -b --factory-startup -P tools/blender/build_world_props.py -- <out.glb>

Nodes: gate_<theme> (jungle, temple, factory, sky, crystal, frost, marsh, clock) and
brk_<style> (urn, barrel, cloud, geode, ice, gourd, gear).
Gates: pillars at x = +-4.3, base on y = 0, top near y = 7; the game adds the portal and gem.
Breakables: fit a 1.6 m cube centred on the origin; the game adds type accents (?, bounce pad, metal tint).
Blender is Z-up; the glTF exporter turns it Y-up, and the gate front faces Blender -Y (game +z, toward the player).
"""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(argv[0])
bpy.ops.wm.read_factory_settings(use_empty=True)
random.seed(7)

# ---------------- materials ----------------
MATS = {}
def mat(name, col, rough=.7, metal=0., emit=None, estr=1., alpha=1.):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = estr
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
        try: m.surface_render_method = 'BLENDED'
        except Exception: m.blend_method = 'BLEND'
    MATS[name] = m; return m

def srgb(h):  # hex sRGB -> linear tuple
    c = [((h >> s) & 255) / 255 for s in (16, 8, 0)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)

# ---------------- primitives ----------------
def _fin(o, m, bevel=0., seg=2, smooth=False, sub=0, disp=0., dscale=1.):
    o.data.materials.append(m)
    if sub:
        s = o.modifiers.new('sub', 'SUBSURF'); s.levels = sub; s.render_levels = sub
    if disp:
        t = bpy.data.textures.new('n%d' % len(bpy.data.textures), 'CLOUDS'); t.noise_scale = dscale; t.noise_depth = 2
        d = o.modifiers.new('disp', 'DISPLACE'); d.texture = t; d.strength = disp; d.mid_level = .5; d.texture_coords = 'GLOBAL'
    if bevel:
        b = o.modifiers.new('bev', 'BEVEL'); b.width = bevel; b.segments = seg; b.limit_method = 'ANGLE'
    bpy.context.view_layer.objects.active = o
    for md in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
    if smooth: bpy.ops.object.shade_smooth()
    else: bpy.ops.object.shade_flat()
    PARTS.append(o); return o

def box(m, size, loc, rot=(0, 0, 0), **k):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); o = bpy.context.object
    o.scale = size; bpy.ops.object.transform_apply(scale=True)
    if k.get('disp') or k.get('sub'):
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.subdivide(number_cuts=k.pop('cuts', 4)); bpy.ops.object.mode_set(mode='OBJECT')
    k.pop('cuts', None); return _fin(o, m, **k)

def cyl(m, r, h, loc, rot=(0, 0, 0), v=20, r2=None, **k):
    if r2 is None: bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=h, location=loc, rotation=rot)
    else: bpy.ops.mesh.primitive_cone_add(vertices=v, radius1=r, radius2=r2, depth=h, location=loc, rotation=rot)
    o = bpy.context.object
    if k.get('disp'):
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.subdivide(number_cuts=k.pop('cuts', 6)); bpy.ops.object.mode_set(mode='OBJECT')
    k.pop('cuts', None); return _fin(o, m, **k)

def sph(m, r, loc, sc=(1, 1, 1), seg=24, ring=16, **k):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=ring, radius=r, location=loc); o = bpy.context.object
    o.scale = sc; bpy.ops.object.transform_apply(scale=True); k.setdefault('smooth', True); return _fin(o, m, **k)

def ico(m, r, loc, sc=(1, 1, 1), sub=1, **k):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r, location=loc); o = bpy.context.object
    o.scale = sc; bpy.ops.object.transform_apply(scale=True); return _fin(o, m, **k)

def tor(m, R, r, loc, rot=(0, 0, 0), arc=None, seg=32, **k):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=seg, minor_segments=10, location=loc, rotation=rot)
    o = bpy.context.object
    if arc:  # keep only the top half (an arch): delete verts below the centre
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y < -1e-4], context='VERTS'); bm.to_mesh(o.data); bm.free()
    k.setdefault('smooth', True); return _fin(o, m, **k)

def lathe(m, prof, loc, seg=28, **k):
    """prof: [(r, z)] bottom to top -> revolved mesh"""
    bm = bmesh.new(); rings = []
    for (r, z) in prof:
        ring = []
        for i in range(seg):
            a = i / seg * math.tau; ring.append(bm.verts.new((math.cos(a) * r, math.sin(a) * r, z)))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg; bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    me = bpy.data.meshes.new('lathe'); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('lathe', me); bpy.context.collection.objects.link(o); o.location = loc
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    k.setdefault('smooth', True); return _fin(o, m, **k)

def gear(m, R, teeth, th, loc, rot=(0, 0, 0), hole=.3, **k):
    bm = bmesh.new(); pts = []
    for i in range(teeth * 4):
        a = i / (teeth * 4) * math.tau; r = R if (i % 4) in (1, 2) else R * .82
        pts.append((math.cos(a) * r, math.sin(a) * r))
    top = [bm.verts.new((x, y, th / 2)) for x, y in pts]; bot = [bm.verts.new((x, y, -th / 2)) for x, y in pts]
    hp = [(math.cos(i / 16 * math.tau) * R * hole, math.sin(i / 16 * math.tau) * R * hole) for i in range(16)]
    ht = [bm.verts.new((x, y, th / 2)) for x, y in hp]; hb = [bm.verts.new((x, y, -th / 2)) for x, y in hp]
    n = len(pts)
    for i in range(n): j = (i + 1) % n; bm.faces.new((bot[i], bot[j], top[j], top[i]))
    for i in range(16): j = (i + 1) % 16; bm.faces.new((ht[i], ht[j], hb[j], hb[i]))
    # caps as quads/tris bridging outer ring to the hole ring
    for ring_o, ring_h, flip in ((top, ht, False), (bot, hb, True)):
        for i in range(n):
            j = (i + 1) % n; hi = int(i / n * 16) % 16; hj = int(j / n * 16) % 16
            f = (ring_o[i], ring_o[j], ring_h[hj]) if hi == hj else (ring_o[i], ring_o[j], ring_h[hj], ring_h[hi])
            try: bm.faces.new(tuple(reversed(f)) if flip else f)
            except ValueError: pass
    me = bpy.data.meshes.new('gear'); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('gear', me); bpy.context.collection.objects.link(o); o.location = loc; o.rotation_euler = rot
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return _fin(o, m, **k)

def _n3(x, y, z):  # cheap smooth value noise in [0,1]
    return .5 + .25 * math.sin(x * 3.1 + y * 1.7) * math.cos(z * 2.3 - x * .9) + .25 * math.sin(y * 5.3 - z * 4.1 + x * 2.2) * .8

def shade(o, gate):
    """Bake shading into vertex colours (glTF multiplies them with the material colour):
    cavity grime from Blender's dirt bake, darker feet near the ground (contact shadow), brighter tops, and low-frequency colour variation."""
    me = o.data
    ca = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER'); me.color_attributes.active_color = ca
    for d in ca.data: d.color = (1, 1, 1, 1)
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    try:
        bpy.ops.object.mode_set(mode='VERTEX_PAINT')
        bpy.ops.paint.vertex_color_dirt(blur_strength=1., blur_iterations=2, clean_angle=math.pi, dirt_angle=0., dirt_only=False, normalize=True)
    except Exception as e: print('dirt failed', e)
    bpy.ops.object.mode_set(mode='OBJECT')
    zs = [v.co.z for v in me.vertices]; z0, z1 = min(zs), max(zs); span = max(z1 - z0, 1e-3)
    for li, loop in enumerate(me.loops):
        v = me.vertices[loop.vertex_index].co; c = ca.data[li].color
        dirt = .55 + .45 * c[0]                       # cavity: 0.55 in creases, 1 on open surfaces
        t = (v.z - z0) / span
        feet = (.62 + .38 * min(1, (v.z - z0) / .9)) if gate else (.8 + .2 * t)   # contact darkening near the ground
        top = .92 + .14 * t                           # sky light on the upper parts
        var = .9 + .2 * _n3(v.x * .7, v.y * .7, v.z * .7)
        k = max(0., min(1., dirt * feet * top * var))
        ca.data[li].color = (k, k, k, 1)

PARTS = []; ASSETS = []
def asset(name):
    global PARTS
    bpy.ops.object.select_all(action='DESELECT')
    for p in PARTS: p.select_set(True)
    bpy.context.view_layer.objects.active = PARTS[0]
    bpy.ops.object.join(); o = bpy.context.object; o.name = o.data.name = name
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    shade(o, gate=name.startswith('gate_'))
    tris = sum(len(f.vertices) - 2 for f in o.data.polygons); print('ASSET', name, tris, 'tris')
    ASSETS.append(o); PARTS = []

X, H = 4.3, 6.6
def both(f):
    for s in (-1, 1): f(s * X, s)

# ======================= GATES =======================
# --- jungle: carved log posts wrapped in vines, a lashed log lintel, leaf clusters and hanging vines
bark, bark2 = mat('bark', srgb(0x6a4a2e), .92), mat('barkDark', srgb(0x4a3220), .95)
vine, leafA, leafB = mat('vine', srgb(0x3d7a2a), .7), mat('leafA', srgb(0x4f9a36), .65), mat('leafB', srgb(0x3a7d2a), .65)
rope = mat('rope', srgb(0xb89060), .9)
def jungle_post(x, s):
    cyl(bark, .55, H + .3, (x, 0, (H + .3) / 2), v=14, disp=.12, dscale=.6, cuts=8, smooth=True)
    cyl(bark2, .78, .5, (x, 0, .25), v=14, r2=.6, smooth=True)
    for i in range(3): cyl(bark2, .62, .14, (x, 0, 1.6 + i * 1.7), v=14, smooth=True)
    for k in range(26):  # vine spiral
        a = k * .55 * s; z = .3 + k * .24
        sph(vine, .13, (x + math.cos(a) * .58, math.sin(a) * .58, z), seg=8, ring=6)
        if k % 3 == 0: sph(leafA if k % 2 else leafB, .2, (x + math.cos(a) * .72, math.sin(a) * .72, z + .05), sc=(1.4, .5, .9), seg=8, ring=6)
both(jungle_post)
cyl(bark, .42, 2 * X + 1.8, (0, 0, H + .15), rot=(0, math.pi / 2, 0), v=14, disp=.08, dscale=.6, cuts=10, smooth=True)
cyl(bark2, .34, 2 * X + 1.2, (0, -.05, H + .78), rot=(0, math.pi / 2, 0), v=12, smooth=True)
for x in (-X, X):
    for i in range(3): tor(rope, .5, .06, (x + (i - 1) * .14, 0, H + .4), rot=(0, math.pi / 2, 0), seg=16)
for i in range(13):  # canopy
    x = -X - .6 + i * (2 * X + 1.2) / 12
    sph(leafA if i % 2 else leafB, .62 + random.random() * .2, (x, random.uniform(-.2, .2), H + 1.15 + random.random() * .25), sc=(1.2, 1, .7), seg=12, ring=8, disp=.08, dscale=.4)
for i in range(9):  # hanging vines with leaves
    x = -X + 1 + i * (2 * X - 2) / 8; L = .8 + random.random() * 1.1
    cyl(vine, .04, L, (x, -.25, H - L / 2), v=6, smooth=True)
    sph(leafA, .14, (x, -.27, H - L), sc=(1.3, .5, 1), seg=8, ring=6)
stoneJ, fern, shroom = mat('stoneJ', srgb(0x8a8578), .9), mat('fern', srgb(0x4a9a30), .7), mat('shroomJ', srgb(0xe8d8b8), .7)
flowerP, flowerY = mat('flowerP', srgb(0xb070e0), .6), mat('flowerY', srgb(0xf0d040), .6)
for sx in (-1, 1):
    x = sx * X
    for i in range(5):  # mossy rocks around the foot
        a = i / 5 * math.tau + sx; r = 1.0 + random.random() * .4
        ico(stoneJ if i % 2 else mat('moss', srgb(0x5e8a2a), .85), .32 + random.random() * .2, (x + math.cos(a) * r, math.sin(a) * r, .12), sc=(1.2, 1, .7), sub=2, disp=.06, dscale=.3, smooth=True)
    for i in range(7):  # fern fronds
        a = i / 7 * math.tau + .4; cyl(fern, .26, 1.1, (x + math.cos(a) * .95, math.sin(a) * .95, .45), rot=(math.sin(a) * -.9, math.cos(a) * .9, 0), v=5, r2=.02, smooth=True)
    for i in range(3):  # little mushrooms
        a = sx * 1.2 + i * .7; px, py = x + math.cos(a) * .75, math.sin(a) * .75 - .35
        cyl(shroom, .05, .3, (px, py, .15), v=8, smooth=True); sph(mat('shroomCap', srgb(0xd06a3a), .6), .14, (px, py, .32), sc=(1, 1, .55), seg=12, ring=8)
for i in range(14):  # flowers on the canopy
    x = -X + random.random() * 2 * X; sph(flowerP if i % 2 else flowerY, .1, (x, -.55 - random.random() * .2, H + .95 + random.random() * .4), seg=8, ring=6)
asset('gate_jungle')

# --- temple: sandstone doorway, fluted columns, stepped lintel, gold sun disc
sand, sandD, gold = mat('sand', srgb(0xd9bb8c), .88), mat('sandDark', srgb(0xb08d5e), .9), mat('gold', srgb(0xffc040), .3, .85, srgb(0x6a4a00), .3)
def temple_col(x, s):
    box(sandD, (1.9, 1.9, .6), (x, 0, .3), bevel=.05)
    box(sand, (1.6, 1.6, .3), (x, 0, .75), bevel=.04)
    cyl(sand, .62, H - 1.5, (x, 0, .9 + (H - 1.5) / 2), v=24, smooth=False)
    for i in range(12):
        a = i / 12 * math.tau; cyl(sandD, .07, H - 1.7, (x + math.cos(a) * .6, math.sin(a) * .6, .9 + (H - 1.5) / 2), v=6)
    box(sand, (1.7, 1.7, .35), (x, 0, H - .45), bevel=.04)
    box(sandD, (1.9, 1.9, .3), (x, 0, H - .12), bevel=.04)
both(temple_col)
box(sand, (2 * X + 2.6, 1.8, .7), (0, 0, H + .35), bevel=.06)
box(sandD, (2 * X + 1.6, 1.5, .55), (0, 0, H + .98), bevel=.05)
box(sand, (2 * X - 1.4, 1.2, .5), (0, 0, H + 1.5), bevel=.05)
for i in range(9): box(sandD, (.5, .1, .4), (-X + .6 + i * (2 * X - 1.2) / 8, -.92, H + .35), bevel=.02)
cyl(gold, .9, .14, (0, -.85, H + 1.1), rot=(math.pi / 2, 0, 0), v=32, bevel=.03)
for i in range(16):
    a = i / 16 * math.tau; cyl(gold, .09, .45, (math.cos(a) * 1.15, -.85, H + 1.1 + math.sin(a) * 1.15), rot=(0, -a + math.pi / 2, 0), v=4, r2=0)
for sx in (-1, 1):  # sand drifts and fallen blocks at the feet
    x = sx * X
    sph(sand, 1.6, (x, 0, -.25), sc=(1.4, 1.1, .35), seg=20, ring=10, disp=.05, dscale=.4)
    box(sandD, (.8, .6, .5), (x + sx * 1.5, -.9, .25), rot=(0, .1, .5), bevel=.06)
    box(sand, (.5, .5, .4), (x + sx * 2.1, -.2, .2), rot=(.2, 0, -.3), bevel=.05)
for k in range(30):  # a creeping vine on the left column
    t = k / 29; a = t * 9; z = .5 + t * (H - 1)
    sph(mat('vineT', srgb(0x4a8a2a), .7), .09, (-X + math.cos(a) * .66, math.sin(a) * .66, z), seg=8, ring=6)
    if k % 3 == 0: sph(mat('leafT', srgb(0x5aa03a), .65), .17, (-X + math.cos(a) * .78, math.sin(a) * .78, z), sc=(1.4, .5, .9), seg=8, ring=6)
for i in range(4):  # glyph panels on the lintel
    x = -2.4 + i * 1.6; box(sandD, (.9, .06, .45), (x, -.92, H + .98), bevel=.02)
    cyl(gold, .1, .05, (x - .2, -.96, H + 1.0), rot=(math.pi / 2, 0, 0), v=12); box(gold, (.06, .04, .3), (x + .2, -.96, H + .98))
asset('gate_temple')

# --- factory: riveted steel girders with hazard stripes, a shutter header and signal lamps
steel, steelD = mat('steel', srgb(0x6a7078), .38, .85), mat('steelDark', srgb(0x34383e), .45, .8)
yel, blk = mat('hazYel', srgb(0xf2c41e), .5), mat('hazBlk', srgb(0x1e2024), .55)
lampG = mat('lampG', srgb(0x40ff70), .2, 0, srgb(0x30ff60), 4)
def fac_post(x, s):
    box(steelD, (1.6, 1.6, .4), (x, 0, .2), bevel=.04)
    for dx in (-.42, .42): box(steel, (.22, 1.0, H), (x + dx, 0, H / 2 + .2), bevel=.03)  # I-beam flanges
    box(steel, (.84, .16, H), (x, 0, H / 2 + .2), bevel=.02)
    for i in range(7):
        box(yel if i % 2 == 0 else blk, (1.12, 1.08, .42), (x, 0, .7 + i * .48), bevel=.02)
    for i in range(10):
        for dx in (-.42, .42): sph(steelD, .05, (x + dx, -.52, 3.8 + i * .28), seg=8, ring=6)
both(fac_post)
box(steel, (2 * X + 2, 1.4, 1.3), (0, 0, H + .75), bevel=.05)
for i in range(6): box(steelD, (2 * X + 1.4, .08, .14), (0, -.72, H + .3 + i * .17), bevel=.01)
for x in (-X, X):
    cyl(steelD, .32, .35, (x, -.7, H + 1.6), rot=(math.pi / 2, 0, 0), v=16, bevel=.02)
    sph(lampG, .26, (x, -.85, H + 1.6), seg=16, ring=10)
box(yel, (2.2, .1, .5), (0, -.72, H + 1.1), bevel=.01)
for sx in (-1, 1):  # bolted floor plates and cable coils
    x = sx * X
    box(steelD, (2.2, 2.2, .1), (x, 0, .05), bevel=.02)
    for dx in (-.9, .9):
        for dy in (-.9, .9): cyl(steel, .08, .06, (x + dx, dy, .12), v=8)
    tor(blk, .45, .1, (x + sx * 1.4, -.6, .12), seg=20); tor(blk, .35, .1, (x + sx * 1.4, -.6, .3), seg=20)
for i in range(8): tor(steelD, .12, .03, (2.6, -.75, H - .1 - i * .2), rot=(0, (i % 2) * math.pi / 2, 0), seg=12)  # hanging chain + lamp
cyl(lampG, .12, .2, (2.6, -.75, H - 1.8), v=10)
box(mat('sign', srgb(0xf2c41e), .5), (1.2, .05, .7), (-2.4, -.73, H + 1.05), bevel=.03)
for i in range(3): box(blk, (.12, .06, .5), (-2.75 + i * .35, -.77, H + 1.05), rot=(0, .6, 0))
asset('gate_factory')

# --- sky: stacked cloud pillars, a rainbow arch with cloud puffs at the feet
cloud = mat('cloud', srgb(0xffffff), .95, 0, srgb(0x9fb4d8), .12)
def sky_post(x, s):
    for i in range(6):
        z = .5 + i * 1.08; r = .95 - i * .05
        sph(cloud, r, (x + math.sin(i * 2.1) * .18, math.cos(i * 1.7) * .1, z), sc=(1, 1, .8), seg=20, ring=12, disp=.06, dscale=.5)
        sph(cloud, r * .6, (x + s * .6, -.2, z + .2), seg=16, ring=10)
both(sky_post)
RB = [0xff5a5a, 0xffa23a, 0xffe85a, 0x5ae06a, 0x4ab0ff, 0x9a7aff]
for i, c in enumerate(RB):
    tor(mat('rb%d' % i, srgb(c), .5, 0, srgb(c), .35), X + .35 - i * .24, .13, (0, 0, H - 1.2), rot=(math.pi / 2, 0, 0), arc=True, seg=48)
for x in (-X, X): sph(cloud, 1.1, (x, 0, H - 1.0), sc=(1.1, 1, .8), seg=20, ring=12, disp=.06, dscale=.5)
for sx in (-1, 1):  # cloud skirts at the base
    x = sx * X
    for i in range(6):
        a = i / 6 * math.tau; sph(cloud, .55 + random.random() * .2, (x + math.cos(a) * 1.1, math.sin(a) * 1.1, .2), sc=(1.2, 1.2, .6), seg=14, ring=8)
for i in range(4):  # gold stars hanging inside the arch
    x = -2 + i * 1.33; cyl(mat('starS', srgb(0xffe070), .4, 0, srgb(0xffd040), 1.5), .2, .08, (x, 0, H - 1.6 - (i % 2) * .5), rot=(math.pi / 2, 0, 0), v=5)
    cyl(mat('thread', srgb(0xffffff), .8), .01, 1.2, (x, 0, H - .9 - (i % 2) * .25), v=4)
asset('gate_sky')

# --- crystal: rock bases with clusters of glowing crystal shards and a faceted crystal arch
rock = mat('rockC', srgb(0x3e3650), .9)
cry, cry2 = mat('cry', srgb(0xb47cff), .15, .1, srgb(0x8a40ff), 1.4), mat('cry2', srgb(0x7ad8ff), .15, .1, srgb(0x40b0ff), 1.2)
def cry_post(x, s):
    ico(rock, 1.2, (x, 0, .5), sc=(1.2, 1.1, .7), sub=2, disp=.15, dscale=.5)
    cyl(cry, .55, H, (x, 0, H / 2 + .3), v=6, r2=.15)
    for i in range(6):
        a = i / 6 * math.tau + .3; tilt = .35 + random.random() * .3; L = 1.4 + random.random() * 1.8
        cyl(cry if i % 2 else cry2, .22, L, (x + math.cos(a) * .55, math.sin(a) * .55, .7 + L / 2 * .8), rot=(math.sin(a) * -tilt, math.cos(a) * tilt, 0), v=6, r2=.03)
both(cry_post)
tor(cry, X, .34, (0, 0, H - 1.6), rot=(math.pi / 2, 0, 0), arc=True, seg=18, smooth=False)
for i in range(7):
    a = math.pi * (i + .5) / 7; cyl(cry2, .14, .9, (math.cos(a) * (X + .1), 0, H - 1.6 + math.sin(a) * (X + .1) + .35), rot=(0, -(a - math.pi / 2), 0), v=6, r2=.02)
for sx in (-1, 1):  # crystal sprouts and pebbles around the feet
    x = sx * X
    for i in range(8):
        a = i / 8 * math.tau; L = .3 + random.random() * .5
        cyl(cry2 if i % 2 else cry, .1, L, (x + math.cos(a) * 1.5, math.sin(a) * 1.5, L * .4), rot=(math.sin(a) * -.5, math.cos(a) * .5, 0), v=6, r2=.01)
    for i in range(5): ico(rock, .2, (x + (random.random() - .5) * 2.6, (random.random() - .5) * 2.2, .1), sub=1, smooth=False)
cyl(cry2, .2, 1.2, (0, 0, H + X - 1.0), v=6, r2=.02)
asset('gate_crystal')

# --- frost: chunky ice blocks, a snow-capped lintel and icicles
ice = mat('ice', srgb(0x8ccdf2), .08, .05, srgb(0x2a6a9a), .25, alpha=.92)
iceD = mat('iceDeep', srgb(0x4e9ad0), .1, .05, srgb(0x1a4a7a), .2)
snow = mat('snow', srgb(0xf4f9ff), .95)
def frost_post(x, s):
    for i in range(4):
        box(ice if i % 2 == 0 else iceD, (1.55 - i * .1, 1.5 - i * .08, 1.55), (x + (random.random() - .5) * .12, 0, .78 + i * 1.6), rot=(0, 0, (random.random() - .5) * .25), bevel=.12, seg=3)
    sph(snow, .95, (x, 0, H + .05), sc=(1, 1, .45), seg=20, ring=10, disp=.05, dscale=.4)
both(frost_post)
box(ice, (2 * X + 1.8, 1.4, .9), (0, 0, H + .45), bevel=.14, seg=3)
for i in range(8): sph(snow, .62, (-X - .6 + i * (2 * X + 1.2) / 7, 0, H + .95), sc=(1.3, 1.2, .5), seg=16, ring=8)
for i in range(14):
    x = -X + .7 + i * (2 * X - 1.4) / 13; L = .5 + random.random() * .9
    cyl(ice, .13, L, (x, -.55, H - L / 2), v=6, r2=0, rot=(math.pi, 0, 0))
for sx in (-1, 1):  # snow piles and a warm lantern on each post
    x = sx * X
    sph(snow, 1.3, (x, 0, -.2), sc=(1.4, 1.2, .45), seg=20, ring=10, disp=.06, dscale=.4)
    sph(snow, .6, (x + sx * 1.4, -.7, 0), sc=(1.2, 1, .5), seg=14, ring=8)
    cyl(mat('lantI', srgb(0x2a3a4a), .4, .6), .06, .5, (x - sx * .9, -.8, 3.4), v=8)
    box(mat('lantG', srgb(0xffd890), .3, 0, srgb(0xffb050), 3), (.35, .35, .45), (x - sx * .9, -.8, 2.95), bevel=.04)
    box(mat('lantI', srgb(0x2a3a4a), .4, .6), (.45, .45, .08), (x - sx * .9, -.8, 3.2))
asset('gate_frost')

# --- marsh: twisted root posts with moss, big spotted mushroom caps, a curling root arch
root, rootD = mat('root', srgb(0x4e3828), .95), mat('rootDark', srgb(0x33241a), .95)
moss = mat('moss', srgb(0x5e8a2a), .85)
capM, dotM = mat('cap', srgb(0xd0482e), .55), mat('dot', srgb(0xfff2dc), .6)
glowM = mat('fly', srgb(0xe0ff7a), .3, 0, srgb(0xd0ff50), 3)
def marsh_post(x, s):
    for i in range(3):  # three twisted strands
        a = i / 3 * math.tau
        for k in range(14):
            t = k / 13; ang = a + t * 2.4 * s; z = t * (H - .2)
            sph(root if i else rootD, .3 - t * .08, (x + math.cos(ang) * .28, math.sin(ang) * .28, z + .2), seg=10, ring=8)
    for k in range(3):  # buttress roots
        a = k / 3 * math.tau + .5; cyl(rootD, .2, 1.6, (x + math.cos(a) * .6, math.sin(a) * .6, .45), rot=(math.sin(a) * .9, -math.cos(a) * .9, 0), v=8, r2=.05, smooth=True)
    sph(moss, .45, (x + s * .2, -.3, H * .5), sc=(1, .6, 1.4), seg=10, ring=8, disp=.06, dscale=.3)
    sph(capM, 1.5, (x, 0, H + .15), sc=(1, 1, .5), seg=24, ring=12)
    cyl(mat('gill', srgb(0xe8d6b8), .8), 1.35, .12, (x, 0, H - .05), v=24)
    for k in range(7):
        a = k / 7 * math.tau; r = .9 if k % 2 else .5
        sph(dotM, .17, (x + math.cos(a) * r, math.sin(a) * r, H + .15 + math.sqrt(max(0, 1 - (r / 1.5) ** 2)) * .72), sc=(1, 1, .5), seg=10, ring=6)
both(marsh_post)
tor(root, X, .26, (0, 0, H - 1.2), rot=(math.pi / 2, 0, 0), arc=True, seg=40, disp=.05, dscale=.3)
for i in range(5): sph(glowM, .1, (-2.4 + i * 1.2, -.6, H - 1.6 + math.sin(i) * .4), seg=8, ring=6)
for sx in (-1, 1):  # bog puddles, reeds and small mushrooms
    x = sx * X
    cyl(mat('puddle', srgb(0x1e3226), .35, 0.), 1.3, .04, (x + sx * .5, -.6, .02), v=24)
    for i in range(9):
        a = i / 9 * math.tau; px, py = x + math.cos(a) * 1.3, math.sin(a) * 1.0
        cyl(mat('reed', srgb(0x6a8a3a), .8), .04, 1.2 + random.random() * .8, (px, py, .7), rot=((random.random() - .5) * .3, (random.random() - .5) * .3, 0), v=5, smooth=True)
        if i % 3 == 0: cyl(mat('cattail', srgb(0x5a3a22), .9), .08, .35, (px, py, 1.5), v=8, smooth=True)
    for i in range(3):
        a = i * 1.9; cyl(dotM, .05, .25, (x + math.cos(a) * .7, math.sin(a) * .7, .12), v=8); sph(capM, .14, (x + math.cos(a) * .7, math.sin(a) * .7, .28), sc=(1, 1, .5), seg=10, ring=6)
asset('gate_marsh')

# --- clock: brass columns with bands, a cog-lined header and a clock face with hands
brass, brassD = mat('brass', srgb(0xe0b058), .35, .4), mat('brassDark', srgb(0x8a6030), .45, .4)
face, ink = mat('face', srgb(0xf4ead0), .6), mat('ink', srgb(0x22180e), .5)
def clock_post(x, s):
    box(brassD, (1.5, 1.5, .5), (x, 0, .25), bevel=.05)
    cyl(brass, .52, H - .8, (x, 0, .5 + (H - .8) / 2), v=24, smooth=True)
    for i in range(4): tor(brassD, .55, .07, (x, 0, 1.1 + i * 1.4), seg=24)
    sph(brass, .55, (x, 0, H + .05), seg=20, ring=12)
    gear(brassD, .75, 10, .16, (x, -.6, H - 1.2), rot=(math.pi / 2, 0, 0), bevel=.02)
both(clock_post)
box(brass, (2 * X + 1.4, 1.1, .7), (0, 0, H + .35), bevel=.05)
for i in range(5): gear(brassD, .38, 8, .1, (-3 + i * 1.5, -.58, H + .35), rot=(math.pi / 2, 0, i * .3), bevel=.01)
cyl(brass, 1.45, .35, (0, 0, H + 1.85), rot=(math.pi / 2, 0, 0), v=40, bevel=.04)
cyl(face, 1.25, .1, (0, -.2, H + 1.85), rot=(math.pi / 2, 0, 0), v=40)
for i in range(12):
    a = i / 12 * math.tau; box(ink, (.07, .04, .22 if i % 3 else .32), (math.sin(a) * 1.05, -.27, H + 1.85 + math.cos(a) * 1.05), rot=(0, -a, 0))
box(ink, (.08, .04, .8), (0, -.29, H + 2.15), bevel=.01)
box(ink, (.55, .04, .08), (.25, -.29, H + 1.85), bevel=.01)
sph(brass, .1, (0, -.32, H + 1.85), seg=10, ring=6)
for sx in (-1, 1):  # stepped brass plinth and scattered cogs
    x = sx * X
    cyl(brassD, 1.1, .15, (x, 0, .08), v=24, bevel=.02); cyl(brass, .95, .12, (x, 0, .2), v=24, bevel=.02)
    for i in range(3): gear(brass, .22 + i * .05, 8, .06, (x + sx * (1.3 + i * .3), -.6 + i * .5, .05), bevel=.01)
cyl(brassD, .03, 1.4, (0, -.35, H - .45), v=6); cyl(brass, .25, .06, (0, -.35, H - 1.2), rot=(math.pi / 2, 0, 0), v=20, bevel=.01)  # pendulum
asset('gate_clock')

# ======================= BREAKABLES (fit a 1.6 m cube, centred) =======================
clay, clayD = mat('clay', srgb(0xbf6a3c), .82), mat('clayDark', srgb(0x7a3a20), .85)
lathe(clay, [(.38, -.78), (.5, -.74), (.68, -.45), (.76, -.05), (.7, .3), (.46, .55), (.34, .62), (.36, .7), (.46, .76), (.42, .8)], (0, 0, 0))
tor(clayD, .74, .05, (0, 0, -.12)); tor(clayD, .7, .04, (0, 0, .22)); tor(clayD, .44, .06, (0, 0, .74))
for i in range(8):
    a = i / 8 * math.tau; box(clayD, (.14, .04, .14), (math.cos(a) * .77, math.sin(a) * .77, .05), rot=(0, 0, a + math.pi / 2), bevel=.01)
for s in (-1, 1): tor(clay, .18, .05, (s * .5, 0, .45), rot=(0, math.pi / 2, 0), seg=16)
for i in range(12):  # painted zigzag band
    a = i / 12 * math.tau; box(clayD, (.16, .03, .06), (math.cos(a) * .75, math.sin(a) * .75, .05 + (.06 if i % 2 else -.06)), rot=(0, (.6 if i % 2 else -.6), a + math.pi / 2))
asset('brk_urn')

red = mat('barrelRed', srgb(0xc4432a), .45, .5)
lathe(red, [(.0, -.78), (.6, -.78), (.66, -.6), (.7, -.2), (.7, .2), (.66, .6), (.6, .78), (.0, .78)], (0, 0, 0), seg=28)
for z in (-.62, 0, .62): tor(steelD, .69, .055, (0, 0, z), seg=28)
cyl(steelD, .52, .03, (0, 0, .78), v=28); cyl(steel, .1, .06, (.28, .12, .8), v=12, bevel=.01)
box(yel, (.5, .02, .3), (0, -.7, .3), rot=(0, 0, 0), bevel=.005)
for i in range(3):  # oil drips from the lid
    a = i * 2.1; cyl(mat('oil', srgb(0x1a1612), .15, .3), .03, .25 + i * .08, (math.cos(a) * .68, math.sin(a) * .68, .62 - i * .04), v=6, smooth=True)
asset('brk_barrel')

for (p, r) in [((0, 0, 0), .62), ((.42, .1, .12), .45), ((-.45, -.05, .08), .45), ((.1, -.15, .42), .4), ((-.15, .2, -.32), .42), ((.32, -.2, -.3), .38), ((-.3, -.3, .3), .34)]:
    sph(cloud, r, p, seg=18, ring=12, disp=.04, dscale=.4)
asset('brk_cloud')

ico(rock, .72, (0, 0, -.05), sc=(1.05, 1, .95), sub=2, disp=.12, dscale=.45)
for i in range(7):
    a = i / 7 * math.tau; tilt = .5 + random.random() * .5; L = .45 + random.random() * .35
    cyl(cry if i % 2 else cry2, .12, L, (math.cos(a) * .4, math.sin(a) * .4, .35 + L * .3), rot=(math.sin(a) * -tilt, math.cos(a) * tilt, 0), v=6, r2=.02)
cyl(cry, .16, .6, (0, 0, .7), v=6, r2=.02)
asset('brk_geode')

box(ice, (1.5, 1.5, 1.5), (0, 0, 0), bevel=.16, seg=3)
ico(iceD, .45, (0, 0, -.05), sub=1)
sph(snow, .78, (0, 0, .72), sc=(1, 1, .22), seg=20, ring=8, disp=.03, dscale=.3)
for i in range(9):  # trapped bubbles
    sph(mat('bubble', srgb(0xe8f6ff), .1, 0, srgb(0xb0e0ff), .4), .04 + random.random() * .05, ((random.random() - .5) * 1.1, (random.random() - .5) * 1.1, (random.random() - .5) * 1.0), seg=8, ring=6)
asset('brk_ice')

gourdM, gourdD = mat('gourd', srgb(0xd7762a), .5), mat('gourdDark', srgb(0x8a4618), .55)
stem = mat('stem', srgb(0x4e3a1e), .9)
lathe(gourdM, [(.0, -.75), (.4, -.72), (.66, -.5), (.72, -.2), (.6, .05), (.36, .2), (.3, .32), (.42, .48), (.4, .62), (.2, .72), (.0, .74)], (0, 0, 0), seg=32)
for i in range(8):
    a = i / 8 * math.tau; sph(gourdD, .06, (math.cos(a) * .66, math.sin(a) * .66, -.25), sc=(1, 1, 7), seg=8, ring=8)
cyl(stem, .07, .3, (0, 0, .86), v=8, smooth=True, rot=(.3, 0, 0))
sph(leafA, .16, (.18, 0, .82), sc=(1.6, .3, .8), seg=10, ring=6)
asset('brk_gourd')

box(brass, (1.5, 1.5, 1.5), (0, 0, 0), bevel=.08, seg=2)
for z in (-.62, .62): box(brassD, (1.56, 1.56, .14), (0, 0, z), bevel=.03)
for (loc, rot) in [((0, -.78, 0), (math.pi / 2, 0, 0)), ((0, .78, 0), (math.pi / 2, 0, 0)), ((.78, 0, 0), (0, math.pi / 2, 0)), ((-.78, 0, 0), (0, math.pi / 2, 0))]:
    gear(brassD, .48, 10, .08, loc, rot=rot, bevel=.01)
    sph(brass, .1, (loc[0] * 1.08, loc[1] * 1.08, 0), seg=10, ring=6)
for z in (-.62, .62):  # corner rivets
    for dx in (-.68, .68):
        for dy in (-.68, .68): sph(brass, .07, (dx * 1.12, dy * 1.12, z), seg=8, ring=6)
asset('brk_gear')

# ---------------- export ----------------
bpy.ops.object.select_all(action='DESELECT')
for i, o in enumerate(ASSETS): o.location = (i * 14, 0, 0); o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE')
print('WROTE', OUT)
