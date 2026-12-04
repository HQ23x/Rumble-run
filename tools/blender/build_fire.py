"""Animated fire hazard: two vent bases (temple stone, factory steel) and one looping flame.

Run:  blender -b --factory-startup -P tools/blender/build_fire.py -- <out.glb> [preview.png]

Nodes: fire_vent_temple, fire_vent_factory, fire_flame (animated: tongues flicker, embers rise; 1 s loop at 24 fps).
Footprint 2.5 x 2.5 m centred on the origin, base top at y = .4; the flame starts at y = .35 and reaches about y = 3.6
(matches the hazard's 3.4 m hit height). Flame materials are named Fire* and carry vertex colours (white core -> red tips);
the game draws them unlit and additive.
"""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(argv[0]); PREVIEW = argv[1] if len(argv) > 1 else None
bpy.ops.wm.read_factory_settings(use_empty=True)
R = random.Random(11)
FPS, LOOP = 24, 24
sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start = 0; sc.frame_end = LOOP

def hexc(h, a=1.): return ((h >> 16 & 255) / 255, (h >> 8 & 255) / 255, (h & 255) / 255, a)
def lin(c): return tuple((x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) for x in c[:3]) + (c[3],)

MATS = {}
def mat(name, rough=.7, metal=0.):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Col'
    nt.links.new(vc.outputs['Color'], b.inputs['Base Color'])
    if name.startswith('Fire'):
        b.inputs['Emission Color'].default_value = (1, 1, 1, 1); b.inputs['Emission Strength'].default_value = 1.
        nt.links.new(vc.outputs['Color'], b.inputs['Emission Color'])
    MATS[name] = m; return m

def new_obj(name, bm, material, parent=None):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    if 'Col' in me.color_attributes:   # the glTF exporter only writes the active/render colour attribute
        me.color_attributes.active_color_name = 'Col'; me.color_attributes.render_color_index = me.color_attributes.find('Col')
    me.materials.append(material)
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    if parent: ob.parent = parent
    return ob

def paint(bm, fn):
    lay = bm.loops.layers.color.get('Col') or bm.loops.layers.color.new('Col')
    for f in bm.faces:
        for l in f.loops: l[lay] = lin(fn(l.vert.co, f.normal))

# ---------------- geometry helpers ----------------
def bm_box(bm, size, loc, bevel=.04):
    r = bmesh.ops.create_cube(bm, size=1.)
    vs = r['verts']
    for v in vs: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2])) + Vector(loc)
    if bevel:
        es = list({e for v in vs for e in v.link_edges})
        bmesh.ops.bevel(bm, geom=es, offset=bevel, segments=2, affect='EDGES', profile=.5)

def bm_cyl(bm, r1, r2, h, loc, seg=20, rot=None):
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r1, radius2=r2, depth=h)
    for v in res['verts']:
        co = v.co.copy()
        if rot == 'x': co = Vector((co.z, co.y, co.x))
        if rot == 'y': co = Vector((co.x, co.z, co.y))
        v.co = co + Vector(loc)

def bm_ring(bm, R0, r, loc, seg=28, rseg=8):
    res = bmesh.ops.create_circle(bm, cap_ends=False, segments=rseg, radius=r)
    # sweep a torus by hand
    verts = []
    for i in range(seg):
        a = 2 * math.pi * i / seg; row = []
        for j in range(rseg):
            b = 2 * math.pi * j / rseg
            row.append(bm.verts.new((loc[0] + (R0 + r * math.cos(b)) * math.cos(a), loc[1] + (R0 + r * math.cos(b)) * math.sin(a), loc[2] + r * math.sin(b))))
        verts.append(row)
    bmesh.ops.delete(bm, geom=res['verts'], context='VERTS')
    for i in range(seg):
        for j in range(rseg):
            bm.faces.new((verts[i][j], verts[(i + 1) % seg][j], verts[(i + 1) % seg][(j + 1) % rseg], verts[i][(j + 1) % rseg]))

# ---------------- vent bases ----------------
def vent_temple():
    bm = bmesh.new()
    bm_box(bm, (2.5, 2.5, .3), (0, 0, .15), .06)                   # plinth
    bm_box(bm, (2.2, 2.2, .14), (0, 0, .35), .04)                  # upper step
    for sx in (-1, 1):
        for sy in (-1, 1):
            bm_box(bm, (.34, .34, .22), (sx * 1.02, sy * 1.02, .5), .05)   # corner glyph blocks
            bm_cyl(bm, .1, .06, .06, (sx * 1.02, sy * 1.02, .63), 10)       # bronze studs
    bm_ring(bm, .74, .07, (0, 0, .43), 32, 8)                      # bronze rim around the grate
    for k in range(-3, 4):
        bm_box(bm, (.07, 1.4 * math.sqrt(max(.05, 1 - (k / 3.6) ** 2)), .06), (k * .2, 0, .4), .015)   # grate bars
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    def col(p, n):
        rr = math.hypot(p.x, p.y)
        if .62 < rr < .84 and p.z > .36: return hexc(0xb07a2c)                                  # bronze rim
        if rr < .72 and p.z > .36 and p.z < .46: return hexc(0x5a3a18)                          # bars (sooty bronze)
        if abs(abs(p.x) - 1.02) < .12 and abs(abs(p.y) - 1.02) < .12 and p.z > .58: return hexc(0xc89a40)
        base = 0xc9a26a if p.z > .25 else 0xa8824e
        c = list(hexc(base)); soot = max(0., 1 - rr / 1.05) * .75 if p.z > .38 else 0
        n_ = .06 * math.sin(p.x * 9.1 + p.y * 4.3) * math.sin(p.y * 7.7)
        c = [max(0, min(1, x * (1 - soot) + n_)) for x in c[:3]] + [1]
        return tuple(c)
    paint(bm, col)
    return new_obj('fire_vent_temple', bm, mat('VentStone', .85))

def vent_factory():
    bm = bmesh.new()
    bm_box(bm, (2.5, 2.5, .26), (0, 0, .13), .05)                  # steel plate
    bm_box(bm, (2.1, 2.1, .1), (0, 0, .31), .03)                   # raised deck
    bm_cyl(bm, .86, .9, .18, (0, 0, .38), 32)                      # nozzle collar
    bm_ring(bm, .8, .05, (0, 0, .48), 32, 8)
    bm2 = bmesh.new()                                              # radial grate spokes, inner ring, bolts, feed pipe
    for k in range(4):
        a = k * math.pi / 4
        res = bmesh.ops.create_cube(bm2, size=1.)
        for v in res['verts']:
            x, y, z = v.co.x * 1.42, v.co.y * .07, v.co.z * .05
            v.co = Vector((x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), z + .49))
    bm_ring(bm2, .36, .04, (0, 0, .49), 24, 6)
    for sx in (-1, 1):
        for sy in (-1, 1):
            for (ox, oy) in ((.0, .0),):
                bm_cyl(bm2, .07, .07, .06, (sx * 1.08, sy * 1.08, .29), 8)   # bolts
    # pipe feeding the vent
    bm_cyl(bm2, .16, .16, 1.4, (1.3, 0, .2), 14, rot='x')
    bm_ring(bm2, .17, .03, (0, 0, 0), 14, 5)
    # merge bm2 into bm
    me_tmp = bpy.data.meshes.new('tmp'); bm2.to_mesh(me_tmp); bm2.free(); bm.from_mesh(me_tmp); bpy.data.meshes.remove(me_tmp)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    def col(p, n):
        rr = math.hypot(p.x, p.y)
        if p.z > .44 and rr < .82: return hexc(0x2a2a2e)                       # grate (dark, sooty)
        if .78 < rr < .9 and p.z > .3: return hexc(0x8a8f96)                   # collar
        if p.z > .26 and p.z < .37 and max(abs(p.x), abs(p.y)) > .78:          # hazard stripes on the deck rim
            s = (p.x + p.y) * 2.2
            return hexc(0xe8b62a) if (math.floor(s) % 2 == 0) else hexc(0x1e1e22)
        if abs(abs(p.x) - 1.08) < .1 and abs(abs(p.y) - 1.08) < .1 and p.z > .26: return hexc(0xb8bcc2)
        if p.x > 1.0 and abs(p.y) < .25 and p.z < .4: return hexc(0x6a4a3a)  # rusty pipe
        c = hexc(0x5c626b); rust = max(0, math.sin(p.x * 5.3) * math.sin(p.y * 6.1)) * .25
        return (c[0] + rust * .4, c[1] + rust * .15, c[2], 1)
    paint(bm, col)
    return new_obj('fire_vent_factory', bm, mat('VentSteel', .45, .6))

# ---------------- flame ----------------
def flame_col(t):
    """t = 0 at the base .. 1 at the tip: white-yellow core -> orange -> deep red."""
    stops = [(0, (1., .97, .78)), (.25, (1., .82, .32)), (.55, (1., .48, .08)), (.82, (.88, .2, .04)), (1., (.45, .06, .02))]
    for i in range(len(stops) - 1):
        a, ca = stops[i]; b, cb = stops[i + 1]
        if t <= b:
            k = (t - a) / (b - a); return tuple(ca[j] + (cb[j] - ca[j]) * k for j in range(3)) + (1.,)
    return stops[-1][1] + (1.,)

def tongue(name, H, Rad, twist, seed, parent, bright=1.):
    rr = random.Random(seed); bm = bmesh.new()
    rings, seg = 14, 12; verts = []
    for i in range(rings + 1):
        t = i / rings
        r = Rad * (math.sin(math.pi * min(1, t * 1.15 + .08)) ** .7) * (1 - t) ** .55 + .002
        row = []
        for j in range(seg):
            a = 2 * math.pi * j / seg + twist * t
            wob = 1 + .12 * math.sin(a * 3 + seed) * t
            x = r * wob * math.cos(a) + .12 * Rad * math.sin(t * 5 + seed) * t
            y = r * wob * math.sin(a) + .1 * Rad * math.cos(t * 4 + seed) * t
            row.append(bm.verts.new((x, y, t * H)))
        verts.append(row)
    for i in range(rings):
        for j in range(seg):
            bm.faces.new((verts[i][j], verts[i][(j + 1) % seg], verts[i + 1][(j + 1) % seg], verts[i + 1][j]))
    bm.faces.new(list(reversed(verts[0])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    paint(bm, lambda p, n: tuple(min(1, c * bright) for c in flame_col(max(0, min(1, p.z / H)))[:3]) + (1,))
    ob = new_obj(name, bm, mat('FireFlame', 1.), parent)
    return ob

def key_loop(ob, frames):
    """frames: list of (frame, loc, rot_z, scale) with the last equal to the first for a clean loop."""
    for (f, loc, rz, s) in frames:
        ob.location = loc; ob.rotation_euler = (0, 0, rz); ob.scale = s
        ob.keyframe_insert('location', frame=f); ob.keyframe_insert('rotation_euler', frame=f); ob.keyframe_insert('scale', frame=f)

def build_flame():
    root = bpy.data.objects.new('fire_flame', None); bpy.context.collection.objects.link(root)
    # inner bright core + a ring of tongues + small licks
    specs = [('core', 0, 0, 2.6, .52, 1.2, 1.25)]
    for k in range(5):
        a = k * 2 * math.pi / 5 + .3; d = R.uniform(.28, .42)
        specs.append(('tongue%d' % k, math.cos(a) * d, math.sin(a) * d, R.uniform(2.6, 3.25), R.uniform(.38, .5), R.uniform(-2, 2), 1.))
    for k in range(4):
        a = k * 2 * math.pi / 4 + 1.1; d = R.uniform(.55, .7)
        specs.append(('lick%d' % k, math.cos(a) * d, math.sin(a) * d, R.uniform(1.2, 1.8), R.uniform(.2, .28), R.uniform(-3, 3), .95))
    for idx, (nm, x, y, H, Rad, tw, br) in enumerate(specs):
        ob = tongue('Flame_' + nm, H, Rad, tw, idx * 7 + 3, root, br)
        ph = R.uniform(0, 2 * math.pi); amp = .22 if nm.startswith('lick') else .14
        fr = []
        for f in range(0, LOOP + 1, 3):
            u = 2 * math.pi * f / LOOP
            sy = 1 + amp * math.sin(u * 2 + ph) + amp * .5 * math.sin(u * 3 + ph * 1.7)
            sxz = 1 - amp * .45 * math.sin(u * 2 + ph)
            rz = .25 * math.sin(u + ph)
            dx = .05 * math.sin(u * 2 + ph * .5); dy = .05 * math.cos(u * 3 + ph)
            fr.append((f, (x + dx, y + dy, .35), rz, (sxz, sxz, sy)))
        key_loop(ob, fr)
    # embers: small glowing chips rising and fading (scale -> 0) once per loop, staggered
    for k in range(10):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=.05)
        paint(bm, lambda p, n: (1., .7, .25, 1.))
        ob = new_obj('Flame_ember%d' % k, bm, mat('FireEmber', 1.), root)
        a = R.uniform(0, 2 * math.pi); d = R.uniform(.1, .7); off = R.randint(0, LOOP - 1)
        x0, y0 = math.cos(a) * d, math.sin(a) * d
        fr = []
        for f in range(0, LOOP + 1, 2):
            t = ((f + off) % LOOP) / LOOP
            z = .6 + t * 3.6; s = math.sin(math.pi * t) * R.uniform(.8, 1.3) if t > .02 else 0
            fr.append((f, (x0 + .25 * math.sin(t * 6 + a), y0 + .25 * math.cos(t * 5 + a), z), t * 4, (s, s, s)))
        key_loop(ob, fr)
        # rising embers wrap around: make the wrap step instant
    for ob in bpy.data.objects:
        ad = ob.animation_data
        if not ad or not ad.action: continue
        try:
            for fc in ad.action.fcurves:
                for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
        except AttributeError:   # layered actions (Blender 4.4+)
            for layer in ad.action.layers:
                for strip in layer.strips:
                    for bag in strip.channelbags:
                        for fc in bag.fcurves:
                            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    return root

t_vent = vent_temple(); t_vent.location = (-4, 0, 0)
f_vent = vent_factory(); f_vent.location = (4, 0, 0)
flame = build_flame()

if PREVIEW:
    for ob in (t_vent, f_vent): pass
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); bpy.context.collection.objects.link(cam)
    cam.location = (0, -13, 5.5); cam.rotation_euler = (math.radians(72), 0, 0); sc.camera = cam
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 3; sun.rotation_euler = (.7, .2, .5)
    bpy.context.collection.objects.link(sun)
    w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.05, .05, .08, 1); sc.world = w
    sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
    sc.render.resolution_x, sc.render.resolution_y = 960, 540
    sc.frame_set(6); sc.render.filepath = PREVIEW; bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam); bpy.data.objects.remove(sun)

t_vent.location = (0, 0, 0); f_vent.location = (0, 0, 0)
sc.frame_set(0)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_yup=True, export_apply=True,
                          export_animations=True, export_animation_mode='SCENE', export_vertex_color='ACTIVE',
                          export_frame_range=True, export_force_sampling=True)
print('WROTE', OUT)
