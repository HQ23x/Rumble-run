"""Jump pads for Rumble Run: one per world style, all sharing the same 'this launches you' cues
(glowing teal rim, white top with a teal up-arrow, the same squat round footprint).

Run:  blender -b --factory-startup -P tools/blender/jump_pads.py -- <out_dir> [preview]
  or: python3 tools/blender/jump_pads.py -- <out_dir> [preview]   (with the bpy pip module)

Writes <out_dir>/jump_pads.glb. One empty per style: Pad_<style> (mushroom, drum, coil, ice, cloud, gem, lily, magma),
each with two vertex-coloured children:
  <style>_base   sits on the ground (z=0 = ground), never moves
  <style>_top    the springy part; its origin is the squash pivot, the game squashes it on a bounce
Footprint ~1.5 m wide, top surface ~0.8 m above ground. Blender -Y = game forward.
"""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, Matrix, noise

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['.']
OUT = os.path.abspath(argv[0]); PREVIEW = 'preview' in argv
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
V = Vector
TEAL = 0x2fd6c0

def hexc(h): return V(((h >> 16 & 255) / 255, (h >> 8 & 255) / 255, (h & 255) / 255))
def lin(c): return V([x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c])
def ss(a, b, x): t = max(0, min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t)

def mat(name):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Col'; nt.links.new(vc.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .6
    if name == 'PadGlow':
        nt.links.new(vc.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.5
    return m

def mesh(build, col, m='Pad', smooth=True, wob=0.0, seed=0):
    """build(bm) adds geometry; col(p, n) -> hex or Vector colour; returns object"""
    bm = bmesh.new(); build(bm)
    me = bpy.data.meshes.new('m'); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new('m', me); scene.collection.objects.link(ob)
    if wob:
        for v in me.vertices: v.co += V((noise.noise(v.co * 2.5 + V((seed, 0, 0))), noise.noise(v.co * 2.5 + V((0, seed, 3))), noise.noise(v.co * 2.5 + V((5, 0, seed))))) * wob
    for p in me.polygons: p.use_smooth = smooth
    ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    for i, v in enumerate(me.vertices):
        c = col(v.co, v.normal); c = hexc(c) if isinstance(c, int) else c
        ca.data[i].color = (*lin(c), 1)
    me.materials.append(mat(m)); return ob

def join(name, parts):
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts: p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1: bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active; ob.name = ob.data.name = name; ob.select_set(False); return ob

# ---------- shape helpers (all in metres, z up) ----------
def cyl(bm, r, h, z, seg=32, r2=None):
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h, matrix=Matrix.Translation(V((0, 0, z + h / 2))))
def torus(bm, R, r, z, seg=40, sides=10, sx=1.0):
    vs = []
    for i in range(seg):
        a = i / seg * math.tau; row = []
        for j in range(sides):
            b = j / sides * math.tau; rr = R + r * math.cos(b)
            row.append(bm.verts.new(V((math.cos(a) * rr * sx, math.sin(a) * rr * sx, z + r * math.sin(b)))))
        vs.append(row)
    for i in range(seg):
        for j in range(sides):
            bm.faces.new((vs[i][j], vs[(i + 1) % seg][j], vs[(i + 1) % seg][(j + 1) % sides], vs[i][(j + 1) % sides]))
def sphere(bm, r, c, sc=(1, 1, 1), sub=3):
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r, matrix=Matrix.Translation(V(c)) @ Matrix.Diagonal(V((*sc, 1))))
def chevron(bm, z, y, w=.34, t=.1, h=.035):
    """flat upward-pointing chevron (points toward -Y = forward in game) lying on z"""
    pts = [(-w, y + w * .55), (0, y - w * .2), (w, y + w * .55), (w, y + w * .55 + t), (0, y - w * .2 + t * 1.05), (-w, y + w * .55 + t)]
    pts = [(x, -yy) for x, yy in pts]   # flip so the tip points to -Y
    bot = [bm.verts.new(V((x, yy, z))) for x, yy in pts]; top = [bm.verts.new(V((x, yy, z + h))) for x, yy in pts]
    bm.faces.new(list(reversed(bot))); bm.faces.new(top)
    for i in range(len(pts)): j = (i + 1) % len(pts); bm.faces.new((bot[i], bot[j], top[j], top[i]))

def emblem(z, r=.42):
    """white top disc + two teal chevrons: the universal 'jump here' mark"""
    disc = mesh(lambda bm: cyl(bm, r, .03, z), lambda p, n: 0xf6fffd)
    arr = mesh(lambda bm: (chevron(bm, z + .03, -.02, w=r * .62), chevron(bm, z + .03, -.02 + r * .42, w=r * .62)), lambda p, n: 0x0fa898, 'PadGlow', smooth=False)
    return [disc, arr]

def rim(z, R, r=.05):
    return mesh(lambda bm: torus(bm, R, r, z), lambda p, n: TEAL, 'PadGlow')

pads = []
def pad(style, base_parts, top_parts, pivot):
    base = join(style + '_base', base_parts)
    top = join(style + '_top', top_parts)
    for v in top.data.vertices: v.co.z -= pivot
    top.location = (0, 0, pivot)
    e = bpy.data.objects.new('Pad_' + style, None); scene.collection.objects.link(e)
    base.parent = e; top.parent = e
    pads.append((e, base, top))

TOPZ = .78   # top surface height for every pad

# 1. MUSHROOM (jungle)
stem = mesh(lambda bm: cyl(bm, .26, .5, 0, 24, .2), lambda p, n: hexc(0xd8c49a).lerp(hexc(0xf6ecd4), ss(0, .4, p.z)), wob=.02, seed=1)
cap = mesh(lambda bm: sphere(bm, 1, (0, 0, .42), (.8, .8, .4)), lambda p, n: hexc(0xd9c29a) if p.z < .44 else hexc(0xb42a1a).lerp(hexc(0xf0503a), ss(.45, .7, p.z)))
for v in cap.data.vertices: v.co.z = max(.42, min(v.co.z, TOPZ - .02))        # flat gills underneath, flat top for the emblem
random.seed(3); spots = []
for i in range(8):
    a = i / 8 * math.tau + random.uniform(-.2, .2)
    spots.append(mesh(lambda bm, a=a: sphere(bm, .1, (math.cos(a) * .66, math.sin(a) * .66, .62), (1, 1, .5), 2), lambda p, n: 0xfff4e0))
pad('mushroom', [stem], [cap, *spots, *emblem(TOPZ - .03, .4), rim(TOPZ - .03, .5, .045)], .42)

# 2. DRUM (temple, citadel)
shell = mesh(lambda bm: cyl(bm, .7, .55, 0, 32), lambda p, n: hexc(0x6a3a1c).lerp(hexc(0x9a5a2c), .5 + .5 * math.sin(math.atan2(p.y, p.x) * 18)), wob=.01, seed=2)
bands = mesh(lambda bm: (torus(bm, .71, .045, .06), torus(bm, .71, .045, .5)), lambda p, n: 0xd8a636)
ropes = []
for i in range(12):
    a0, a1 = i / 12 * math.tau, (i + .5) / 12 * math.tau
    def rb(bm, a0=a0, a1=a1):
        p0 = V((math.cos(a0) * .735, math.sin(a0) * .735, .1)); p1 = V((math.cos(a1) * .735, math.sin(a1) * .735, .46))
        d = p1 - p0; m = Matrix.Translation((p0 + p1) / 2) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=.022, radius2=.022, depth=d.length, matrix=m)
    ropes.append(mesh(rb, lambda p, n: 0xe0c08a))
hide = mesh(lambda bm: cyl(bm, .68, .2, .55, 32), lambda p, n: hexc(0xe8d2a6) if p.z > .7 else 0xc89a5a)
pad('drum', [shell, bands, *ropes], [hide, *emblem(.75, .4), rim(.76, .66)], .55)

# 3. COIL SPRING (factory, clock)
plate0 = mesh(lambda bm: cyl(bm, .74, .14, 0, 32), lambda p, n: 0x2c323a)
bolts = [mesh(lambda bm, a=i / 6 * math.tau: bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=.05, radius2=.05, depth=.05, matrix=Matrix.Translation(V((math.cos(a) * .62, math.sin(a) * .62, .16)))), lambda p, n: 0xb8c2cc) for i in range(6)]
def coil(bm):
    N, turns, R, r = 140, 4, .44, .055; pts = [V((math.cos(t / N * turns * math.tau) * R, math.sin(t / N * turns * math.tau) * R, .14 + t / N * .48)) for t in range(N + 1)]
    sides = 8; rings = []
    for k, p in enumerate(pts):
        tng = (pts[min(k + 1, N)] - pts[max(k - 1, 0)]).normalized(); nrm = V((p.x, p.y, 0)).normalized(); bin_ = tng.cross(nrm)
        rings.append([bm.verts.new(p + (nrm * math.cos(j / sides * math.tau) + bin_ * math.sin(j / sides * math.tau)) * r) for j in range(sides)])
    for k in range(N):
        for j in range(sides): bm.faces.new((rings[k][j], rings[k + 1][j], rings[k + 1][(j + 1) % sides], rings[k][(j + 1) % sides]))
spring = mesh(coil, lambda p, n: hexc(0x8a949e).lerp(hexc(0xe4eaf0), max(0, n.z) * .6 + .2))
plate1 = mesh(lambda bm: cyl(bm, .7, .1, .62, 32), lambda p, n: 0x4a525c)
hz = mesh(lambda bm: torus(bm, .6, .05, .72, 48, 8), lambda p, n: 0xffc93a if math.sin(math.atan2(p.y, p.x) * 8) > 0 else 0x1c1f24, smooth=False)
pad('coil', [plate0, *bolts], [spring, plate1, hz, *emblem(.72, .48), rim(.73, .66, .04)], .14)

# 4. ICE (frost)
snow = mesh(lambda bm: sphere(bm, 1, (0, 0, 0), (.82, .82, .26)), lambda p, n: hexc(0xd8e8f8).lerp(hexc(0xffffff), ss(0, .2, p.z)), wob=.04, seed=4)
random.seed(5); chunks = []
for i in range(7):
    a = i / 7 * math.tau + .3
    chunks.append(mesh(lambda bm, a=a: bmesh.ops.create_icosphere(bm, subdivisions=1, radius=.13, matrix=Matrix.Translation(V((math.cos(a) * .74, math.sin(a) * .74, .14))) @ Matrix.Rotation(a * 3, 4, 'Z') @ Matrix.Diagonal(V((1, .8, 1.2, 1)))), lambda p, n: hexc(0x7cc4ef).lerp(hexc(0xe0f6ff), max(0, n.z)), smooth=False))
slab = mesh(lambda bm: cyl(bm, .66, .5, .24, 6), lambda p, n: hexc(0x5aa8e0).lerp(hexc(0xbfe9ff), ss(.24, .74, p.z)), smooth=False)
pad('ice', [snow, *chunks], [slab, *emblem(.74, .44), rim(.75, .6, .045)], .24)

# 5. CLOUD (sky)
puffs = []
for c, r in (((0, 0, .5), .62), ((.45, .2, .42), .42), ((-.45, -.15, .42), .44), ((.15, -.48, .4), .4), ((-.2, .48, .42), .4), ((.48, -.35, .36), .32), ((-.5, .35, .36), .3)):
    puffs.append(mesh(lambda bm, c=c, r=r: sphere(bm, r, c, (1, 1, .62)), lambda p, n: hexc(0xc8dcf4).lerp(hexc(0xffffff), ss(.2, .7, p.z))))
cl = join('tmp_cloud', puffs)
for v in cl.data.vertices: v.co.z = min(v.co.z, TOPZ - .02)
pad('cloud', [mesh(lambda bm: sphere(bm, .3, (0, 0, .2), (1, 1, .5)), lambda p, n: 0xb8cce8)], [cl, *emblem(TOPZ - .03, .42), rim(TOPZ - .03, .52, .045)], .2)

# 6. GEM (crystal)
rock = mesh(lambda bm: bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1, matrix=Matrix.Translation(V((0, 0, .12))) @ Matrix.Diagonal(V((.82, .82, .26, 1)))), lambda p, n: hexc(0x1e1a30).lerp(hexc(0x4a4268), max(0, n.z)), smooth=False, wob=.05, seed=6)
gems = []
for i, a in enumerate((.5, 2.6, 4.4)):
    gems.append(mesh(lambda bm, a=a: bmesh.ops.create_icosphere(bm, subdivisions=1, radius=.14, matrix=Matrix.Translation(V((math.cos(a) * .7, math.sin(a) * .7, .26))) @ Matrix.Diagonal(V((1, 1, 1.4, 1)))), lambda p, n: 0xc89aff, 'PadGlow', smooth=False))
plate = mesh(lambda bm: cyl(bm, .64, .42, .32, 8), lambda p, n: hexc(0x5a2aa8).lerp(hexc(0xa070f0), ss(.32, .74, p.z)), smooth=False)
pad('gem', [rock, *gems], [plate, *emblem(.74, .42), rim(.75, .6, .045)], .32)

# 7. LILY PAD (marsh)
water_stem = mesh(lambda bm: cyl(bm, .1, .6, 0, 10, .08), lambda p, n: 0x3a6a24)
def leaf(bm):
    N = 40; gap = .45; ring = []
    c = bm.verts.new(V((0, 0, .66)))
    for i in range(N + 1):
        a = gap / 2 + (math.tau - gap) * i / N - math.pi / 2; ring.append(bm.verts.new(V((math.cos(a) * .82, math.sin(a) * .82, .64 + .04 * math.sin(i * .9)))))
    for i in range(N): bm.faces.new((c, ring[i], ring[i + 1]))
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=.08)
lf = mesh(leaf, lambda p, n: hexc(0x2e6a1e) if n.z < 0 else hexc(0x7cc24e).lerp(hexc(0x3f8a2a), ss(.2, .8, math.hypot(p.x, p.y))))
pad('lily', [water_stem], [lf, *emblem(.7, .38), rim(.71, .5, .04)], .6)

# 8. MAGMA VENT (core)
vrock = mesh(lambda bm: bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1, matrix=Matrix.Translation(V((0, 0, .18))) @ Matrix.Diagonal(V((.84, .84, .34, 1)))), lambda p, n: hexc(0x1a1210).lerp(hexc(0x4a3028), max(0, n.z)), smooth=False, wob=.05, seed=8)
crust = mesh(lambda bm: cyl(bm, .66, .32, .42, 14), lambda p, n: hexc(0x2a1a14).lerp(hexc(0xff6a1a), ss(.42, .1, p.z - .32) * .0) if p.z < .7 else 0x3a2a24, smooth=False, wob=.02, seed=9)
lava = mesh(lambda bm: torus(bm, .56, .05, .74, 28, 6), lambda p, n: 0xff7a1a, 'PadGlow')
pad('magma', [vrock], [crust, lava, *emblem(.74, .42), rim(.75, .62, .045)], .42)

for e, b, t in pads: print('PAD', e.name, 'tris', sum(len(p.vertices) - 2 for p in b.data.polygons) + sum(len(p.vertices) - 2 for p in t.data.polygons), 'size %.2f %.2f %.2f' % tuple(b.dimensions))
bpy.ops.object.select_all(action='DESELECT')
for e, b, t in pads: e.select_set(True); b.select_set(True); t.select_set(True)
glb = os.path.join(OUT, 'jump_pads.glb')
bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', use_selection=True, export_yup=True, export_animations=False)
print('EXPORTED', glb, os.path.getsize(glb))

if PREVIEW:
    for i, (e, b, t) in enumerate(pads): e.location = ((i % 4) * 2.1 - 3.15, (i // 4) * 2.4, 0)
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 2, 0)); gp = bpy.context.object
    gm = bpy.data.materials.new('g'); gm.use_nodes = True; gm.node_tree.nodes['Principled BSDF'].inputs[0].default_value = (*lin(hexc(0x8aa86a)), 1); gp.data.materials.append(gm)
    scene.view_settings.view_transform = 'Standard'; scene.render.engine = 'BLENDER_EEVEE'; scene.render.resolution_x, scene.render.resolution_y = 1600, 1000
    w = bpy.data.worlds.new('w'); scene.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (*lin(hexc(0x9fd4ff)), 1); w.node_tree.nodes['Background'].inputs[1].default_value = .8
    sun = bpy.data.lights.new('s', 'SUN'); sun.energy = 3.5; so = bpy.data.objects.new('s', sun); so.rotation_euler = (.75, 0, .5); scene.collection.objects.link(so)
    cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); scene.collection.objects.link(cam); scene.camera = cam
    cam.location = (0, -6.5, 5.2); cam.rotation_euler = (math.radians(55), 0, 0); cd.lens = 30
    scene.render.filepath = os.path.join(OUT, 'jump_pads.png'); bpy.ops.render.render(write_still=True)
    print('RENDERED')
