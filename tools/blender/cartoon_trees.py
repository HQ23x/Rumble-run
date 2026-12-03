"""Chunky cartoon trees for Rumble Run (thick curvy trunks, big solid rounded canopies).

Run:  blender -b --factory-startup -P tools/blender/cartoon_trees.py -- <out_dir> [preview] [rumble.glb]

Writes <out_dir>/cartoon_trees.glb (one node per tree, base at y=0, ~metres) and, with 'preview',
<out_dir>/trees_preview.png showing all of them in a row (next to Rumble for scale if given).
Canopies are blob clusters fused with a voxel remesh, smoothed, decimated, and vertex-coloured
(darker underside, lighter top) so they read as soft and rounded without textures.
"""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, Matrix, noise

argv = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(argv[0]); PREVIEW = 'preview' in argv
RUMBLE = next((a for a in argv if a.endswith('.glb')), None)
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

def hexc(h): return Vector(((h >> 16 & 255) / 255, (h >> 8 & 255) / 255, (h & 255) / 255))
def lin(c): return Vector([x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c])

TEXDIR = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'assets_src', 'nature', 'Textures'))
TEX = {'Bark': 'Bark_NormalTree.png', 'Leaves': 'Leaves_NormalTree_C.png'}   # Quaternius MegaKit, CC0

def mat(name):
    """vertex colour x optional painted texture. 'Leaves' is alpha-clipped."""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; bsdf = nt.nodes['Principled BSDF']
    vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Col'
    src = vc.outputs['Color']
    tp = os.path.join(TEXDIR, TEX.get(name, '')) if name in TEX else None
    if tp and os.path.exists(tp):
        ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = bpy.data.images.load(tp)
        mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1
        nt.links.new(vc.outputs['Color'], mul.inputs['A']); nt.links.new(ti.outputs['Color'], mul.inputs['B'])
        if name == 'Leaves':   # leaf texture is a dark olive: lift it so the vertex colour drives the hue
            br = nt.nodes.new('ShaderNodeBrightContrast'); br.inputs['Bright'].default_value = .55
            nt.links.new(ti.outputs['Color'], br.inputs['Color']); nt.links.new(br.outputs['Color'], mul.inputs['B'])
            nt.links.new(ti.outputs['Alpha'], bsdf.inputs['Alpha'])
            try: m.blend_method = 'CLIP'; m.alpha_threshold = .4
            except Exception: pass
            m.use_backface_culling = False
        src = mul.outputs['Result']
    nt.links.new(src, bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = .85; bsdf.inputs['Metallic'].default_value = 0
    return m

def leaf_shell(core, n=170, size=.55, cols=None, seed=None):
    """scatter leaf-cluster cards over a canopy so its outline is leafy, not smooth clay"""
    cols = cols or core['cols']; seed = core['seed'] if seed is None else seed
    random.seed(seed + 100)
    verts = core.data.vertices; mw = core.matrix_world
    zs = [(mw @ v.co).z for v in verts]; z0, z1 = min(zs), max(zs)
    dark, mid, light = (hexc(c) for c in cols)
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); cl = bm.loops.layers.float_color.new('Col')
    picks = random.sample(range(len(verts)), min(n, len(verts)))
    for i in picks:
        v = verts[i]; p = mw @ v.co; nrm = (mw.to_3x3() @ v.normal).normalized()
        # face mostly outward, with a random tilt and spin
        t = nrm.lerp(Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-.2, 1))).normalized(), .35).normalized()
        q = Vector((0, 0, 1)).rotation_difference(t)
        spin = Matrix.Rotation(random.uniform(0, math.tau), 3, 'Z')
        s = size * random.uniform(.75, 1.25)
        corners = [Vector((-s, -s, 0)), Vector((s, -s, 0)), Vector((s, s, 0)), Vector((-s, s, 0))]
        base = p + nrm * s * .25
        vs = [bm.verts.new(base + q.to_matrix() @ (spin @ c)) for c in corners]
        f = bm.faces.new(vs)
        h = (p.z - z0) / max(.01, z1 - z0)
        c = dark.lerp(mid, min(1, h * 1.5)).lerp(light, max(0, nrm.z) * h * .8) * random.uniform(.9, 1.1)
        for lp, uv in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
            lp[uvl].uv = uv; lp[cl] = (*lin(c), 1)
    me = bpy.data.meshes.new(core.name + '_leaves'); bm.to_mesh(me); bm.free()
    if me.color_attributes.get('Col'): pass
    ob = bpy.data.objects.new(core.name + '_leaves', me); scene.collection.objects.link(ob)
    for p in me.polygons: p.use_smooth = True
    me.materials.append(mat('Leaves'))
    return ob

def finish(ob, faces, colfn, matname):
    """remesh-smooth-decimate-colour one object"""
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    if faces:
        d = ob.modifiers.new('dec', 'DECIMATE'); d.ratio = min(1, faces / max(1, len(ob.data.polygons)))
        bpy.ops.object.modifier_apply(modifier='dec')
    for p in ob.data.polygons: p.use_smooth = True
    me = ob.data
    if not me.color_attributes.get('Col'): me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    ca = me.color_attributes['Col']
    for i, v in enumerate(me.vertices):
        c = colfn(ob.matrix_world @ v.co, v.normal); ca.data[i].color = (*lin(c), 1)
    me.materials.clear(); me.materials.append(mat(matname))
    if matname == 'Bark':   # UVs for the painted bark texture
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.02); bpy.ops.object.mode_set(mode='OBJECT')
    ob.select_set(False)
    return ob

def blobs(name, spheres, voxel, faces, cols, seed):
    """spheres: [(centre, radius)] -> one fused soft canopy"""
    random.seed(seed)
    bm = bmesh.new()
    for c, r in spheres:
        m = Matrix.Translation(c) @ Matrix.Scale(r, 4)
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1, matrix=m)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    rm = ob.modifiers.new('rm', 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = voxel
    bpy.ops.object.modifier_apply(modifier='rm')
    sm = ob.modifiers.new('sm', 'SMOOTH'); sm.factor = .6; sm.iterations = 2
    bpy.ops.object.modifier_apply(modifier='sm')
    # lumpiness + leaf clumps: cell bumps (voronoi) so the surface reads as many rounded clumps
    off = Vector((seed * 3.1, seed * 1.7, seed * 2.3)); clump = {}
    for v in me.vertices:
        n = noise.noise(v.co * 1.3 + off)
        d = noise.voronoi(v.co * 1.6 + off, distance_metric='DISTANCE')[0]
        bump = max(0, .55 - d[0]) * .55        # high in the middle of each clump, dips at the seams
        clump[v.index] = bump
        v.co += v.normal * (n * .16 + bump)
    zs = [v.co.z for v in me.vertices]; z0, z1 = min(zs), max(zs)
    dark, mid, light = (hexc(c) for c in cols)
    def col(p, n):
        t = (p.z - z0) / max(.01, z1 - z0); up = max(0, n.z)
        c = dark.lerp(mid, min(1, t * 1.6)).lerp(light, up * t * .9)
        d = noise.voronoi(p * 1.6 + off, distance_metric='DISTANCE')[0][0]
        seam = min(1, d / .55)                       # darker in the gaps between clumps
        return c * (1.08 - .38 * seam * seam) * (.94 + .1 * noise.noise(p * 2.2))
    ob['cols'] = list(cols); ob['seed'] = seed
    return finish(ob, faces, col, 'Canopy')

def trunk(name, pts, r0, r1, faces, col_hex, roots=4):
    """curvy tapered trunk along pts (list of Vector), flared roots"""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        bp = sp.bezier_points[i]; bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
        bp.radius = r0 + (r1 - r0) * (i / (len(pts) - 1)) ** .7
    cu.bevel_depth = 1; cu.bevel_resolution = 4; cu.resolution_u = 6; cu.use_fill_caps = True
    ob = bpy.data.objects.new(name, cu); scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.convert(target='MESH'); ob.select_set(False)
    if roots:
        bm = bmesh.new()
        for k in range(roots):
            a = k / roots * math.tau + .4
            d = Vector((math.cos(a), math.sin(a), 0))
            m = Matrix.Translation(d * r0 * .75 + Vector((0, 0, r0 * .18))) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Diagonal((r0 * 1.0, r0 * .5, r0 * .42, 1))
            bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1, matrix=m)
        rme = bpy.data.meshes.new(name + 'r'); bm.to_mesh(rme); bm.free()
        ro = bpy.data.objects.new(name + 'r', rme); scene.collection.objects.link(ro)
        bpy.ops.object.select_all(action='DESELECT'); ro.select_set(True); ob.select_set(True)
        bpy.context.view_layer.objects.active = ob; bpy.ops.object.join(); ob.select_set(False)
    base = hexc(col_hex)
    def col(p, n):
        stripe = .5 + .5 * math.sin(p.z * 7 + math.atan2(p.y, p.x) * 2)
        return base * (.82 + .22 * stripe) * (.85 + .15 * max(0, n.z))
    return finish(ob, faces, col, 'Bark')

def branches(t, k=3):
    """a few short branches from the top of the trunk up into the canopy"""
    zs = [(t.matrix_world @ v.co) for v in t.data.vertices]; top = max(zs, key=lambda p: p.z)
    out = []
    for i in range(k):
        a = i / k * math.tau + .7; d = Vector((math.cos(a), math.sin(a), 0))
        p0 = top - Vector((0, 0, .6 + .25 * i)); p0.x *= .9; p0.y *= .9
        out.append(trunk('br%d' % i, [p0, p0 + d * .7 + Vector((0, 0, .6)), p0 + d * 1.2 + Vector((0, 0, 1.3))], .17, .07, 90, BARK, roots=0))
    return out

def join(name, parts):
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts: p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join()
    ob = bpy.context.object; ob.name = ob.data.name = name; ob.select_set(False)
    return ob

V = Vector
GREEN = (0x2f7d2a, 0x4caf3a, 0x9ee45a)
LIME = (0x3f8a22, 0x6cc23a, 0xc6f06a)
DEEP = (0x1f5e2e, 0x2f8a44, 0x7ed68a)
AUTUMN = (0x9a4a1a, 0xe08a2a, 0xffd25a)
BARK = 0xd09a6a   # multiplied by the painted bark texture

trees = []
# 1. Round broadleaf: thick S-curved trunk, big fused cloud canopy
t = trunk('t1', [V((0, 0, 0)), V((.25, 0, 1.2)), V((-.15, .1, 2.4)), V((.1, 0, 3.3))], .55, .32, 260, BARK)
c = blobs('c1', [(V((0, 0, 4.4)), 1.9), (V((1.4, .3, 3.9)), 1.3), (V((-1.3, -.2, 4.0)), 1.35), (V((.2, 1.1, 4.2)), 1.2),
                  (V((-.3, -1.1, 4.3)), 1.2), (V((.3, .2, 5.6)), 1.3)], .22, 700, GREEN, 1)
trees.append(join('CartoonTree_Round', [t, c, leaf_shell(c)] + branches(t)))
# 2. Tall layered: chunky trunk, three stacked puffs getting smaller
t = trunk('t2', [V((0, 0, 0)), V((-.15, 0, 1.6)), V((.1, 0, 3.4)), V((0, 0, 5.2))], .5, .25, 260, BARK)
c = blobs('c2', [(V((0, 0, 3.3)), 1.7), (V((.9, .3, 3.1)), 1.1), (V((-.9, -.2, 3.2)), 1.1),
                  (V((0, 0, 4.9)), 1.35), (V((.6, -.3, 4.7)), .9), (V((0, 0, 6.2)), .95)], .2, 700, LIME, 2)
trees.append(join('CartoonTree_Layered', [t, c, leaf_shell(c)] + branches(t)))
# 3. Umbrella / jungle canopy: leaning trunk, wide flat top
t = trunk('t3', [V((0, 0, 0)), V((.4, 0, 1.5)), V((.9, .1, 3.0)), V((1.0, 0, 4.0))], .5, .3, 260, BARK)
c = blobs('c3', [(V((1.0, 0, 4.6)), 1.5), (V((2.4, .3, 4.4)), 1.2), (V((-.4, -.2, 4.5)), 1.25), (V((1.1, 1.3, 4.5)), 1.1),
                  (V((1.0, -1.3, 4.5)), 1.1), (V((2.1, -1.0, 4.3)), .9), (V((-.1, 1.0, 4.3)), .9)], .22, 700, DEEP, 3)
for v in c.data.vertices:   # squash the canopy into an umbrella
    v.co.z = 4.5 + (v.co.z - 4.5) * .6
trees.append(join('CartoonTree_Umbrella', [t, c, leaf_shell(c)] + branches(t)))
# 4. Chunky pine: short trunk, three rounded tiers
t = trunk('t4', [V((0, 0, 0)), V((0, 0, 1.2)), V((0, 0, 2.0))], .45, .32, 160, BARK, roots=3)
tiers = []
for k, (z, r) in enumerate(((2.2, 2.0), (3.6, 1.55), (4.85, 1.1), (5.8, .6))):
    sph = [(V((math.cos(a) * r * .55, math.sin(a) * r * .55, z)), r * .62) for a in [i / 6 * math.tau for i in range(6)]] + [(V((0, 0, z + .2)), r * .7)]
    tiers += sph
c = blobs('c4', tiers, .2, 700, DEEP, 4)
for v in c.data.vertices:    # pull each tier's bottom flat and outward so it reads as a pine
    pass
trees.append(join('CartoonTree_Pine', [t, c, leaf_shell(c)] + branches(t)))
# 5. Small autumn / fruit tree for colour accents
t = trunk('t5', [V((0, 0, 0)), V((.15, 0, 1.0)), V((0, 0, 1.9))], .38, .22, 200, BARK)
c = blobs('c5', [(V((0, 0, 2.8)), 1.3), (V((.9, .2, 2.5)), .85), (V((-.85, -.2, 2.6)), .9), (V((.1, .8, 2.7)), .8), (V((0, 0, 3.7)), .8)], .18, 500, AUTUMN, 5)
trees.append(join('CartoonTree_Autumn', [t, c, leaf_shell(c)] + branches(t)))
# 6. Round bush (same canopy recipe, no trunk)
b = blobs('CartoonBush', [(V((0, 0, .55)), .75), (V((.6, .2, .45)), .55), (V((-.55, -.1, .45)), .55), (V((.1, .55, .5)), .5)], .12, 260, GREEN, 6)
trees.append(b)

# ---------------- world trees (temple / frost / marsh) ----------------
def colour_mesh(ob, colfn, matname):
    me = ob.data
    if not me.color_attributes.get('Col'): me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    ca = me.color_attributes['Col']
    for i, v in enumerate(me.vertices): ca.data[i].color = (*lin(colfn(ob.matrix_world @ v.co, v.normal)), 1)
    for p in me.polygons: p.use_smooth = True
    me.materials.clear(); me.materials.append(mat(matname)); return ob

def frond(name, base, ang, length, droop, width, cols, seed):
    """one palm frond: arched, V-folded strip with serrated edges"""
    random.seed(seed); dark, mid, light = (hexc(c) for c in cols)
    d = Vector((math.cos(ang), math.sin(ang), 0)); side = Vector((-d.y, d.x, 0))
    bm = bmesh.new(); N = 14; rows = []
    for i in range(N + 1):
        t = i / N
        p = base + d * length * t + Vector((0, 0, length * (.35 * t - droop * t * t)))
        w = width * (math.sin(math.pi * min(1, t * 1.15)) * .9 + .1) * (1.25 if i % 2 else .8)   # serrated edge
        fold = Vector((0, 0, -w * .35))
        rows.append([bm.verts.new(p - side * w + fold), bm.verts.new(p + Vector((0, 0, .04))), bm.verts.new(p + side * w + fold)])
    for i in range(N):
        a, b = rows[i], rows[i + 1]
        bm.faces.new((a[0], b[0], b[1], a[1])); bm.faces.new((a[1], b[1], b[2], a[2]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); scene.collection.objects.link(ob)
    L = length
    return colour_mesh(ob, lambda p, n: dark.lerp(mid, min(1, (p - base).length / L * 1.4)).lerp(light, max(0, n.z) * .5) * random.uniform(.92, 1.06), 'Canopy')

# 7. Palm: slim curved ringed trunk, ten arched fronds, coconuts
PALM = (0x2e7a2a, 0x4fae38, 0xa6e06a)
pts = [V((0, 0, 0)), V((.35, 0, 1.8)), V((.95, .05, 3.6)), V((1.7, 0, 5.2)), V((2.2, 0, 6.3))]
t = trunk('t7', pts, .36, .22, 300, 0xc8a070, roots=3)
for v in t.data.vertices:   # ring bands up the trunk
    w = t.matrix_world @ v.co; s = .5 + .5 * math.cos(w.z * 9)
    v.co += v.normal * .035 * s
top = V((2.2, 0, 6.35)); parts = [t]
for k in range(10):
    a = k / 10 * math.tau + .3
    parts.append(frond('f%d' % k, top, a, 2.9 + (k % 3) * .35, .95 + (k % 2) * .3, .42, PALM, 70 + k))
bm = bmesh.new()
for k in range(4):
    a = k / 4 * math.tau
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=.2, matrix=Matrix.Translation(top + V((math.cos(a) * .28, math.sin(a) * .28, -.32))))
me = bpy.data.meshes.new('coco'); bm.to_mesh(me); bm.free(); co = bpy.data.objects.new('coco', me); scene.collection.objects.link(co)
parts.append(colour_mesh(co, lambda p, n: hexc(0x6a4422) * (.8 + .3 * max(0, n.z)), 'Bark'))
trees.append(join('CartoonTree_Palm', parts))

# 8. Snow pine: five drooping scalloped tiers, snow on the upward faces
t = trunk('t8', [V((0, 0, 0)), V((0, 0, 1.2)), V((0, 0, 2.2))], .34, .24, 140, BARK, roots=3)
parts = [t]; PG = (hexc(0x163a2a), hexc(0x24583c), hexc(0x3a7a52)); SNOW = hexc(0xf2f8ff)
for k in range(5):
    tk = k / 4; z = 1.5 + k * 1.05; r = 2.3 - tk * 1.65; h = 1.5 - tk * .35
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=20, radius1=r, radius2=0, depth=h, matrix=Matrix.Translation(V((0, 0, z + h / 2))))
    bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > .01], cuts=4)
    for v in bm.verts:
        rr = math.hypot(v.co.x, v.co.y)
        if rr > r * .9 and v.co.z < z + .05:   # scalloped, drooping, jagged rim
            a = math.atan2(v.co.y, v.co.x); i = round(a / math.tau * 20); f = 1.12 if i % 2 else .9
            v.co.x *= f; v.co.y *= f; v.co.z -= .3 + .18 * math.sin(a * 10) + (.12 if i % 2 else 0)
    me = bpy.data.meshes.new('tier%d' % k); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new('tier%d' % k, me); scene.collection.objects.link(ob)
    zt = z + h
    def pcol(p, n, z=z, zt=zt):
        u = (p.z - z) / max(.01, zt - z); g = PG[0].lerp(PG[1], min(1, u * 1.6)).lerp(PG[2], max(0, n.z) * .4)
        a = math.atan2(p.y, p.x); patch = math.sin(a * 5 + z * 3) * .5 + math.sin(a * 11 - z) * .3 + .2
        snow = max(0, min(1, (u - .08) * 6)) * max(0, min(1, (.45 - u) * 6)) * (1 if patch > -.1 else .1) + max(0, min(1, (u - .9) * 10))
        snow = min(1, snow)
        return g.lerp(SNOW, snow)
    parts.append(colour_mesh(ob, pcol, 'Canopy'))
trees.append(join('CartoonTree_SnowPine', parts))

# 9. Swamp tree: twisted leaning trunk, big roots, crooked branches, olive clumps, hanging moss
SW = (0x24381e, 0x3c5a2a, 0x7e9a4a); MOSS = hexc(0x4e5a3a)
t = trunk('t9', [V((0, 0, 0)), V((.5, .2, 1.4)), V((.1, -.2, 2.8)), V((.7, .1, 4.2))], .62, .3, 320, 0x8a6a4a, roots=6)
parts = [t]; tips = []
for k, (a, z, L) in enumerate(((.3, 3.3, 2.0), (2.3, 3.7, 1.8), (4.1, 3.0, 2.2), (5.4, 4.0, 1.6))):
    d = V((math.cos(a), math.sin(a), 0)); p0 = V((.45, 0, z))
    tip = p0 + d * L + V((0, 0, .9))
    parts.append(trunk('sb%d' % k, [p0, p0 + d * L * .5 + V((0, 0, .1)), tip], .2, .08, 120, 0x8a6a4a, roots=0)); tips.append(tip)
sph = []
for tp in tips: sph += [(tp + V((0, 0, .5)), 1.0), (tp + V((.5, .3, .2)), .7), (tp + V((-.4, -.3, .3)), .7)]
sph.append((V((.8, .1, 5.0)), 1.1))
c = blobs('c9', sph, .2, 900, SW, 9); parts += [c, leaf_shell(c, n=140, cols=SW)]
bm = bmesh.new(); random.seed(99)
for tp in tips + [V((.8, .1, 4.6))]:
    for m in range(5):
        p = tp + V((random.uniform(-.8, .8), random.uniform(-.8, .8), -.1)); L = random.uniform(1.0, 2.0); w = .07
        vs = [bm.verts.new(p + V((-w, 0, 0))), bm.verts.new(p + V((w, 0, 0))), bm.verts.new(p + V((w * .2, .25, -L))), bm.verts.new(p + V((-w * .2, .25, -L)))]
        bm.faces.new(vs)
me = bpy.data.meshes.new('moss'); bm.to_mesh(me); bm.free(); mo = bpy.data.objects.new('moss', me); scene.collection.objects.link(mo)
parts.append(colour_mesh(mo, lambda p, n: MOSS * random.uniform(.8, 1.1), 'Canopy'))
trees.append(join('CartoonTree_Swamp', parts))

for ob in trees:
    print('TREE', ob.name, 'tris', sum(len(p.vertices) - 2 for p in ob.data.polygons), 'h %.2f' % ob.dimensions.z)

GAME = 'game' in argv
export = list(trees)
if GAME:
    # ---- 1. mid-distance copy: same tree without the leaf-card shell, lighter canopy
    for ob in [t for t in trees if t.name != 'CartoonBush']:
        lo = ob.copy(); lo.data = ob.data.copy(); lo.name = lo.data.name = ob.name + '_lo'; scene.collection.objects.link(lo)
        li = next((i for i, m in enumerate(lo.data.materials) if m and m.name == 'Leaves'), None)
        if li is not None:
            bm = bmesh.new(); bm.from_mesh(lo.data)
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == li], context='FACES')
            bm.to_mesh(lo.data); bm.free()
        bpy.ops.object.select_all(action='DESELECT'); lo.select_set(True); bpy.context.view_layer.objects.active = lo
        d = lo.modifiers.new('dec', 'DECIMATE'); d.ratio = min(1, 650 / max(1, len(lo.data.polygons))); bpy.ops.object.modifier_apply(modifier='dec')
        export.append(lo)
    # ---- 2. far copy: render each tree to a cutout picture, pack them into one atlas, make crossed quads
    for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
        try: scene.render.engine = eng; break
        except TypeError: pass
    scene.render.film_transparent = True; CELL = 256
    scene.render.resolution_x = scene.render.resolution_y = CELL
    if not scene.world:
        w = bpy.data.worlds.new('w'); scene.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = 1.3
    sun = bpy.data.lights.new('bbsun', 'SUN'); sun.energy = 3.0
    so = bpy.data.objects.new('bbsun', sun); so.rotation_euler = (math.radians(45), 0, math.radians(20)); scene.collection.objects.link(so)
    cd = bpy.data.cameras.new('bbcam'); cd.type = 'ORTHO'
    cam = bpy.data.objects.new('bbcam', cd); scene.collection.objects.link(cam); scene.camera = cam
    try: scene.view_settings.view_transform = 'Standard'
    except Exception: pass
    big = [t for t in trees if t.name != 'CartoonBush']
    atlas = bpy.data.images.new('TreeAtlas', CELL * len(big), CELL, alpha=True)
    apx = [0.0] * (CELL * len(big) * CELL * 4); cells = {}
    for k, ob in enumerate(big):
        for o in scene.objects:
            if o.type == 'MESH': o.hide_render = (o is not ob)
        bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
        h = max(p.z for p in bb); w = max(max(abs(p.x - ob.location.x), abs(p.y - ob.location.y)) for p in bb) * 2
        size = max(h, w) * 1.04; cd.ortho_scale = size
        cam.location = (ob.location.x, ob.location.y - 30, size / 2); cam.rotation_euler = (math.radians(90), 0, 0)
        tmp = os.path.join(OUT, '_bb_%d.png' % k); scene.render.filepath = tmp; bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(tmp); px = list(im.pixels)
        for y in range(CELL):
            row = px[y * CELL * 4:(y + 1) * CELL * 4]
            o0 = (y * CELL * len(big) + k * CELL) * 4; apx[o0:o0 + CELL * 4] = row
        bpy.data.images.remove(im); os.remove(tmp)
        cells[ob.name] = (k, size)
    atlas.pixels = apx; ap = os.path.join(OUT, '_tree_atlas.png'); atlas.filepath_raw = ap; atlas.file_format = 'PNG'; atlas.save()
    atlas = bpy.data.images.load(ap); atlas.pack(); os.remove(ap)
    bbm = bpy.data.materials.new('Billboard'); bbm.use_nodes = True; nt = bbm.node_tree; bsdf = nt.nodes['Principled BSDF']
    ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = atlas; ti.interpolation = 'Linear'
    nt.links.new(ti.outputs['Color'], bsdf.inputs['Base Color']); nt.links.new(ti.outputs['Alpha'], bsdf.inputs['Alpha'])
    bsdf.inputs['Roughness'].default_value = 1
    try: bbm.blend_method = 'CLIP'; bbm.alpha_threshold = .5
    except Exception: pass
    n = len(big)
    for name, (k, size) in cells.items():
        bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
        for a in (0, math.pi / 2):   # two crossed quads
            d = Vector((math.cos(a), math.sin(a), 0)) * size / 2
            vs = [bm.verts.new(p) for p in (-d, d, d + Vector((0, 0, size)), -d + Vector((0, 0, size)))]
            f = bm.faces.new(vs)
            for lp, uv in zip(f.loops, ((k / n, 0), ((k + 1) / n, 0), ((k + 1) / n, 1), (k / n, 1))): lp[uvl].uv = uv
        me = bpy.data.meshes.new(name + '_bb'); bm.to_mesh(me); bm.free(); me.materials.append(bbm)
        bo = bpy.data.objects.new(name + '_bb', me); scene.collection.objects.link(bo); export.append(bo)
    # ---- 3. phone-size textures
    for img in bpy.data.images:
        lim = 256 if 'Bark' in img.name else 512 if 'Leaves' in img.name else 0
        if lim and img.size[0] > lim: img.scale(lim, lim * img.size[1] // img.size[0])
    for ob in export: ob.location = (0, 0, 0)

bpy.ops.object.select_all(action='DESELECT')
for ob in export: ob.select_set(True)
glb = os.path.join(OUT, 'cartoon_trees.glb')
bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', use_selection=True, export_yup=True, export_animations=False)
print('EXPORTED', glb, os.path.getsize(glb), [(o.name, sum(len(p.vertices) - 2 for p in o.data.polygons)) for o in export])

if PREVIEW:
    xs = [-12, -5.5, 1.5, 9, 14.5, 18.5, 24, 31, 38]
    for ob in export: ob.hide_render = ob not in trees
    for ob, x in zip(trees, xs): ob.location.x = x
    if 'newonly' in argv:
        for ob in trees[:6]: ob.hide_render = True
        for ob in trees[6:]: ob.location.x -= 31
    if RUMBLE and os.path.exists(RUMBLE):
        before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=RUMBLE)
        for o in set(bpy.data.objects) - before:
            if o.parent is None: o.location = (3.2, -1.5, 0); o.rotation_euler = (0, 0, math.radians(-20)); o.scale = (1.58, 1.58, 1.58)
        if scene.objects.get('rumble_rig') and scene.objects['rumble_rig'].animation_data:
            scene.objects['rumble_rig'].animation_data.action = None
    # ground
    bpy.ops.mesh.primitive_plane_add(size=80, location=(2, 4, 0)); g = bpy.context.object
    gm = bpy.data.materials.new('g'); gm.use_nodes = True
    gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*lin(hexc(0x5fb84a)), 1)
    g.data.materials.append(gm)
    for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
        try: scene.render.engine = eng; break
        except TypeError: pass
    scene.render.resolution_x, scene.render.resolution_y = 1600, 760
    w = bpy.data.worlds.new('w'); scene.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (*lin(hexc(0x9fd4ff)), 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = 1.1
    sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 3.2; sun.angle = math.radians(8)
    so = bpy.data.objects.new('sun', sun); so.rotation_euler = (math.radians(50), 0, math.radians(35)); scene.collection.objects.link(so)
    cd = bpy.data.cameras.new('cam'); cd.lens = 40
    cam = bpy.data.objects.new('cam', cd); scene.collection.objects.link(cam); scene.camera = cam
    cam.location = (2.2, -30, 7.5); cam.rotation_euler = (math.radians(81), 0, 0); cd.lens = 32
    try: scene.view_settings.view_transform = 'AgX'; scene.view_settings.look = 'AgX - Punchy'
    except Exception: pass
    scene.render.filepath = os.path.join(OUT, 'trees_preview.png'); bpy.ops.render.render(write_still=True)
    print('RENDERED', scene.render.filepath)

if PREVIEW:   # close-up of the first tree with Rumble
    for o in scene.objects:
        if o.parent is None and o.name.startswith('rumble'): o.location = (-9.6, -2.6, 0); o.rotation_euler = (0, 0, math.radians(-35))
    cam.location = (-9.0, -9.5, 3.6); cam.rotation_euler = (math.radians(84), 0, math.radians(-18)); cd.lens = 35
    scene.render.resolution_x, scene.render.resolution_y = 1200, 1000
    scene.render.filepath = os.path.join(OUT, 'trees_closeup.png'); bpy.ops.render.render(write_still=True)
    print('RENDERED', scene.render.filepath)
