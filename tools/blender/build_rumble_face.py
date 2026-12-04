"""Rumble's moving face.

Builds 3D eyes (eyeball + shine), upper eyelids, eyebrows and a mouth with shape keys that
sit on top of the hero's face, and paints the old fixed brows/mouth out of his texture so
only the new parts show.

  blender -b --python tools/blender/build_rumble_face.py -- <preview_dir>

Outputs
  assets/models/rumble/rumble_face.glb  face parts, in the same model space as rumble.glb
                                        (the game attaches them to the Head bone)
  assets/models/rumble/rumble_tex.jpg   rumble.glb's texture with the painted brows and mouth removed
  <preview_dir>/face_sheet.png          expression contact sheet (optional)

Object names the game relies on: eye_L/eye_R (rotate to look), lid_L/lid_R (rotation.x opens/closes),
brow_L/brow_R (move/tilt), shine_L/shine_R, mouth (morphs: open, O, frown, grin).
"""
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.interpolate import poly_3d_calc

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SRC = os.path.join(REPO, 'assets', 'models', 'rumble', 'rumble.glb')
OUT_GLB = os.path.join(REPO, 'assets', 'models', 'rumble', 'rumble_face.glb')
OUT_TEX = os.path.join(REPO, 'assets', 'models', 'rumble', 'rumble_tex.jpg')
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
PREV = argv[0] if argv else None

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
for o in list(bpy.data.objects):
    if o.name.startswith('Icosphere'): bpy.data.objects.remove(o)
body = bpy.data.objects['rumble_body']; me = body.data
img = bpy.data.images['Image_0']; W, H = img.size; px = list(img.pixels[:])

bm = bmesh.new(); bm.from_mesh(me); bm.transform(body.matrix_world)
bm.faces.ensure_lookup_table(); uvl = bm.loops.layers.uv.active
bvh = BVHTree.FromBMesh(bm)

def ray(x, z):
    return bvh.ray_cast(Vector((x, -2.0, z)), Vector((0, 1, 0)))

def color_at(p, fi):
    f = bm.faces[fi]; vs = [l.vert.co for l in f.loops]; w = poly_3d_calc(vs, p)
    uv = Vector((0, 0))
    for l, wi in zip(f.loops, w): uv += l[uvl].uv * wi
    x = int((uv.x % 1) * W); y = int((uv.y % 1) * H); i = (y * W + x) * 4
    return px[i:i + 3]

def lum(c): return (c[0] + c[1] + c[2]) / 3

def surf_min(x, z, fallback, r=.007):
    # front-most surface in a small neighbourhood: thin lip/cleft slivers between samples must not poke through
    ys = [surf_y(x + dx, z + dz, None) for dx in (-r, 0, r) for dz in (-r * .6, 0, r * .6)]
    ys = [y for y in ys if y is not None]; return min(ys) if ys else fallback

def surf_y(x, z, fallback):
    h = ray(x, z); return h[0].y if h[0] is not None else fallback

# ---------------------------------------------------------------- find the painted eyes
eyes = {}
for side in (-1, 1):
    pts = []
    for xi in range(0, 41):
        for zi in range(0, 41):
            x = side * (0.02 + xi * 0.004); z = 1.42 + zi * 0.004; h = ray(x, z)
            if h[0] is None: continue
            c = color_at(h[0], h[2])
            if min(c) > .55 or (c[1] > c[0] * 1.15 and c[1] > .2) or lum(c) < .07:
                pts.append(Vector((x, z)))
    # keep the biggest blob near the expected spot (drops brow/ear-shadow strays)
    guess = Vector((side * 0.10, 1.51))
    pts = [p for p in pts if (p - guess).length < 0.075]
    c = sum(pts, Vector((0, 0))) / len(pts)
    r = math.sqrt(len(pts) * 0.004 * 0.004 / math.pi)
    eyes[side] = (c, r)
    print('EYE', side, tuple(round(a, 3) for a in c), 'r', round(r, 3), 'n', len(pts))

# symmetric placement, averaged from both painted eyes
ex = (abs(eyes[-1][0].x) + abs(eyes[1][0].x)) / 2
ez = (eyes[-1][0].y + eyes[1][0].y) / 2
er = .054          # a touch bigger than the painted eyes so they fully cover them
midx = (eyes[-1][0].x + eyes[1][0].x) / 2
print('EYES at', round(ex, 3), round(ez, 3), 'r', round(er, 3), 'mid', round(midx, 3))

def avg_color(test, box):
    acc = [0, 0, 0]; n = 0
    x0, x1, z0, z1 = box
    for xi in range(25):
        for zi in range(25):
            x = x0 + (x1 - x0) * xi / 24; z = z0 + (z1 - z0) * zi / 24; h = ray(x, z)
            if h[0] is None: continue
            c = color_at(h[0], h[2])
            if test(c): acc = [a + b for a, b in zip(acc, c)]; n += 1
    return [a / max(1, n) for a in acc]

FUR = avg_color(lambda c: c[0] > .5 and c[1] > .25 and c[0] > c[2] * 1.6 and lum(c) < .65, (midx - .2, midx + .2, ez + .04, ez + .16))
CREAM = avg_color(lambda c: lum(c) > .5 and c[2] > .3, (midx - .1, midx + .12, 1.355, 1.41))
print('FUR', [round(a, 3) for a in FUR], 'CREAM', [round(a, 3) for a in CREAM])

# ---------------------------------------------------------------- fill the carved mouth opening
# The original mouth is a slit cut into the mesh between the muzzle and the lower jaw. Its vertices get pulled
# forward onto a smooth surface spanning the two lips (here for the preview, and in the game via the list stored
# on the mouth object), so the new mouth can be drawn on a closed muzzle.
Z_UP, Z_LO, X_LIM = 1.360, 1.296, .088
def lip_y(x, z):
    h = ray(x, z); return h[0].y if h[0] is not None and h[0].y < -.17 else None
def fill_y(x, z):
    yu = lip_y(x, Z_UP); yl = lip_y(x, Z_LO)
    if yu is None or yl is None: return None
    t = (z - Z_LO) / (Z_UP - Z_LO)
    return yl + (yu - yl) * t - .012 * math.sin(math.pi * t)      # slight forward bulge so the closed muzzle reads round
moved = []
for v in me.vertices:
    c = body.matrix_world @ v.co
    if abs(c.x) > X_LIM or not (Z_LO - .02 <= c.z <= Z_UP + .02) or c.y > -.08: continue   # +-2cm: also the mouth roof/floor
    fy = fill_y(c.x, min(Z_UP, max(Z_LO, c.z)))
    if fy is None or c.y <= fy + .004: continue
    moved.append((v.index, c.copy(), fy + .002))
for i, c, fy in moved: me.vertices[i].co = body.matrix_world.inverted() @ Vector((c.x, fy, c.z))
me.update(); print("mouth fill moved", len(moved))
# the collapsed slit faces keep their old (downward / backward) normals and render dark: point them forward
try:
    FWD = body.matrix_world.inverted().to_3x3() @ Vector((0, -1, .25)).normalized()
    mv = set(i for i, c, fy in moved)
    me.normals_split_custom_set_from_vertices([tuple(FWD) if v.index in mv else tuple(v.normal) for v in me.vertices])
except Exception as e: print("normals", e)
FILL_LIST = []
for i, c, fy in moved: FILL_LIST += [round(c.x, 5), round(c.z, 5), round(-c.y, 5), round(-fy, 5)]   # glTF space: x, y(up), z(fwd) -> new z
bm.free(); bm = bmesh.new(); bm.from_mesh(me); bm.transform(body.matrix_world); bm.normal_update(); bm.faces.ensure_lookup_table(); uvl = bm.loops.layers.uv.active
bvh = BVHTree.FromBMesh(bm)

# ---------------------------------------------------------------- paint out the old brows + mouth
def paint_region(box, test, color, front=True):
    x0, x1, z0, z1 = box; n = 0
    for f in bm.faces:
        c = f.calc_center_median()
        if not (x0 <= c.x <= x1 and z0 <= c.z <= z1) or c.y > -0.08 or (front and (c.y > 0.05 or f.normal.y > 0.2)): continue
        uvs = [Vector(((l[uvl].uv.x % 1) * W, (l[uvl].uv.y % 1) * H)) for l in f.loops]
        for k in range(1, len(uvs) - 1):
            a, b, d = uvs[0], uvs[k], uvs[k + 1]
            area = (b.x - a.x) * (d.y - a.y) - (d.x - a.x) * (b.y - a.y)
            if abs(area) < 1e-6: continue
            for yy in range(int(min(a.y, b.y, d.y)) - 1, int(max(a.y, b.y, d.y)) + 2):
                for xx in range(int(min(a.x, b.x, d.x)) - 1, int(max(a.x, b.x, d.x)) + 2):
                    if not (0 <= xx < W and 0 <= yy < H): continue
                    p = Vector((xx + .5, yy + .5))
                    w1 = ((b.x - p.x) * (d.y - p.y) - (d.x - p.x) * (b.y - p.y)) / area
                    w2 = ((d.x - p.x) * (a.y - p.y) - (a.x - p.x) * (d.y - p.y)) / area
                    w3 = 1 - w1 - w2
                    if min(w1, w2, w3) < -0.08: continue          # ~1 texel of bleed so seams don't show
                    i = (yy * W + xx) * 4
                    if test(px[i:i + 3]):
                        px[i:i + 3] = color; n += 1
    return n

nb = paint_region((midx - ex - .09, midx + ex + .09, ez + er * 1.15, ez + er * 2.9), lambda c: lum(c) < .33, FUR)
nm = paint_region((-X_LIM - .02, X_LIM + .02, 1.262, Z_UP + .012), lambda c: True, CREAM, front=False)   # whole lower muzzle + chin: one clean cream
# old painted eyes -> a soft darker-fur socket ring around the new eyeballs
SOCK = [v * .62 for v in FUR]
ns = sum(paint_region((max(midx + s * ex - er * 1.8, midx + s * .05) if s > 0 else midx + s * ex - er * 1.8, midx + s * ex + er * 1.8 if s > 0 else min(midx + s * ex + er * 1.8, midx + s * .05), ez - er * 1.3, ez + er * 1.95), lambda c: (c[2] >= c[0] * .82 and lum(c) > .2) or (c[1] > c[0] * 1.05 and c[1] > .15) or lum(c) < .12, SOCK) for s in (-1, 1))   # old eye colours only: whites/blue-greys, green iris, dark outline (not the tan muzzle edge)
print('painted texels brows', nb, 'mouth', nm, 'sockets', ns)
img.pixels = px; img.update()
img.filepath_raw = OUT_TEX; img.file_format = 'JPEG'
bpy.context.scene.render.image_settings.quality = 92
img.save()

# ---------------------------------------------------------------- materials
def mat(name, color, rough=.6, emit=0.0, image=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; bs = m.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = (*color, 1); bs.inputs['Roughness'].default_value = rough
    if emit:
        bs.inputs['Emission Color'].default_value = (*color, 1); bs.inputs['Emission Strength'].default_value = emit
    if image:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = image
        m.node_tree.links.new(t.outputs['Color'], bs.inputs['Base Color'])
    return m

def srgb2lin(c): return [(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4) for v in c]

# eye texture: rows = angle from the front pole (pupil, iris, ring, white)
EH = 256
eimg = bpy.data.images.new('rumble_eye', 8, EH)
ep = []
for j in range(EH):
    phi = (1 - (j + .5) / EH) * 180
    if phi < 14: c = (.02, .02, .03)
    elif phi < 16: k = (phi - 14) / 2; c = (.02 + .3 * k, .02 + .5 * k, .03 + .12 * k)
    elif phi < 30: k = (phi - 16) / 14; c = (.42 - .22 * k, .78 - .34 * k, .22 - .12 * k)
    elif phi < 33: c = (.07, .16, .05)
    elif phi < 35: k = (phi - 33) / 2; c = (.07 + .9 * k, .16 + .81 * k, .05 + .9 * k)
    else: k = max(0, (phi - 70) / 110); c = (.97 - .2 * k, .97 - .2 * k, .95 - .16 * k)
    for _ in range(8): ep += [*c, 1]
eimg.pixels = ep
eimg.filepath_raw = os.path.join(bpy.app.tempdir, 'rumble_eye.png'); eimg.file_format = 'PNG'; eimg.save()

M_EYE = mat('rumble_eye', (1, 1, 1), .12, image=eimg)
M_SHINE = mat('rumble_shine', (1, 1, 1), .1, emit=2.0)
M_LASH = mat("rumble_lash", srgb2lin((.12, .06, .03)), .8)
M_LID = mat('rumble_lid', srgb2lin(FUR), .75)
M_BROW = mat('rumble_brow', srgb2lin((.16, .09, .05)), .7)
M_MOUTH = mat('rumble_mouth', (1, 1, 1), .55)

made = []
def finish(o, m):
    o.data.materials.clear(); o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = True
    made.append(o); return o

# ---------------------------------------------------------------- eyes, shines, lids
LID_OPEN = -0.55          # rad: rest pose of the lids (tilted back, edge above the pupil)
for side, tag in ((-1, 'L'), (1, 'R')):
    x = midx + side * ex; sy = surf_y(x, ez, -0.15)
    cen = Vector((x, sy + er * 0.5, ez))           # eyeball half-sunk into the socket
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32, radius=er, location=(0, 0, 0))
    e = bpy.context.object; e.name = 'eye_' + tag
    uvd = e.data.uv_layers.active.data
    for l in e.data.loops:
        co = e.data.vertices[l.vertex_index].co; phi = math.acos(max(-1, min(1, co.z / er)))
        uvd[l.index].uv = (.5, 1 - phi / math.pi)
    e.data.transform(Matrix.Rotation(math.radians(90), 4, 'X'))   # front pole -> -Y (the face's forward)
    e.location = cen; finish(e, M_EYE)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=er * .2, location=(0, 0, 0))
    s = bpy.context.object; s.name = 'shine_' + tag; s.data.transform(Matrix.Diagonal((1, .45, 1, 1)))
    d = Vector((-.38, -1, .42)).normalized()
    s.location = cen + d * er * 1.0; finish(s, M_SHINE)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=er * 1.045, location=(0, 0, 0))
    lid = bpy.context.object; lid.name = 'lid_' + tag
    lb = bmesh.new(); lb.from_mesh(lid.data)
    bmesh.ops.delete(lb, geom=[v for v in lb.verts if v.co.z < -1e-4], context='VERTS')
    lb.to_mesh(lid.data); lb.free()
    lid.location = cen; lid.rotation_euler = (LID_OPEN, 0, 0); finish(lid, M_LID)
    sol = lid.modifiers.new('thick', 'SOLIDIFY'); sol.thickness = er * .04; sol.offset = 1
    bpy.context.view_layer.objects.active = lid; bpy.ops.object.modifier_apply(modifier=sol.name)
    # dark lash line along the lid edge
    bpy.ops.mesh.primitive_torus_add(major_radius=er * 1.05, minor_radius=er * .075, major_segments=48, minor_segments=8, location=(0, 0, 0))
    lash = bpy.context.object; lash.data.materials.append(M_LASH)
    lb2 = bmesh.new(); lb2.from_mesh(lash.data); bmesh.ops.delete(lb2, geom=[v for v in lb2.verts if v.co.y > er * .25], context="VERTS"); lb2.to_mesh(lash.data); lb2.free()   # front half of the ring only
    lash.location = cen; lash.rotation_euler = (LID_OPEN, 0, 0)
    bpy.ops.object.select_all(action="DESELECT"); lash.select_set(True); lid.select_set(True); bpy.context.view_layer.objects.active = lid; bpy.ops.object.join()

    # brow: tapered tube following the forehead
    bz = ez + er * 1.85; bw = er * 1.05
    cu = bpy.data.curves.new('brow_' + tag, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = er * .2; cu.bevel_resolution = 3; cu.use_fill_caps = True
    spn = cu.splines.new('POLY'); N = 9; spn.points.add(N - 1)
    pts = []
    for k in range(N):
        sk = -1 + 2 * k / (N - 1)                        # -1 = inner end (toward the nose)
        bx = x + side * sk * bw; bzk = bz + er * .28 * (1 - sk * sk) + er * .1 * sk
        by = surf_y(bx, bzk, sy) - er * .12
        pts.append(Vector((bx, by, bzk)))
    bc = sum(pts, Vector()) / N
    for k, p in enumerate(pts):
        sk = -1 + 2 * k / (N - 1)
        spn.points[k].co = (*(p - bc), 1); spn.points[k].radius = .55 + .45 * math.cos(sk * 1.25) if sk < .6 else .5
    bo = bpy.data.objects.new('brow_' + tag, cu); bpy.context.collection.objects.link(bo); bo.location = bc
    bpy.context.view_layer.objects.active = bo; bo.select_set(True)
    bpy.ops.object.convert(target='MESH'); bo = bpy.context.object; bo.name = 'brow_' + tag; finish(bo, M_BROW)

# ---------------------------------------------------------------- smooth muzzle patch over the filled slit
# (the collapsed slit faces shadow each other into blotches; this clean cream surface hides them)
M_PATCH = mat("rumble_muzzle", srgb2lin(CREAM), .85)
PU, PT = 24, 8; pv = []; pf = []
for i in range(PU):
    u = -1 + 2 * i / (PU - 1)
    for j in range(PT):
        t = j / (PT - 1); x = u * (X_LIM + .004); z = Z_LO - .006 + (Z_UP - Z_LO + .01) * t
        fy = fill_y(x, min(Z_UP, max(Z_LO, z))); hy = surf_min(x, z, -.2)
        pv.append((x, (min(hy, fy) if fy is not None else hy) - .004, z))
for i in range(PU - 1):
    for j in range(PT - 1): pf.append((i * PT + j, i * PT + j + 1, (i + 1) * PT + j + 1, (i + 1) * PT + j))
pm = bpy.data.meshes.new("muzzle"); pm.from_pydata(pv, [], pf); pm.update()
# (kept off: in game light the plain patch read as a flat panel; the filled slit + painted texture looks better)
# po = bpy.data.objects.new("muzzle", pm); bpy.context.collection.objects.link(po); finish(po, M_PATCH)

# ---------------------------------------------------------------- mouth with shape keys
MZ = (Z_UP + Z_LO) / 2 + .004; MX = 0.0
NC, NR = 30, 8
def sh_base(u):  c = .026 * u * u - .004; return .072, c + .0042, c - .0042
def sh_open(u):  return .068, .006 + .022 * u * u, -.046 * (1 - u * u) ** .75 + .022 * u * u
def sh_O(u):     s = math.sqrt(max(0, 1 - u * u)); return .03, .03 * s - .014, -.032 * s - .014
def sh_frown(u): c = -.02 * u * u + .004; return .05, c + .004, c - .007
def sh_grin(u):  return .085, .008 + .028 * u * u, -.013 + .028 * u * u
SHAPES = [('Basis', sh_base), ('open', sh_open), ('O', sh_O), ('frown', sh_frown), ('grin', sh_grin)]

def mouth_verts(fn):
    out = []
    for i in range(NC):
        u = -math.cos(math.pi * i / (NC - 1))
        w, top, bot = fn(u)
        for j in range(NR):
            t = j / (NR - 1); x = MX + w * u; z = MZ + bot + (top - bot) * t
            fy = fill_y(x, min(Z_UP, max(Z_LO, z))); hy = surf_min(x, z, -0.25)
            out.append(Vector((x, (min(hy, fy) if fy is not None else hy) - .008, z)))
    return out

mm = bpy.data.meshes.new('mouth'); bv = mouth_verts(sh_base)
faces = [(i * NR + j, (i + 1) * NR + j, (i + 1) * NR + j + 1, i * NR + j + 1) for i in range(NC - 1) for j in range(NR - 1)]
mm.from_pydata([tuple(v) for v in bv], [], faces); mm.update()
mo = bpy.data.objects.new('mouth', mm); bpy.context.collection.objects.link(mo)
ca = mm.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
DARK, TONGUE = srgb2lin((.2, .05, .05)), srgb2lin((.86, .38, .4))
for i in range(NC):
    u = -math.cos(math.pi * i / (NC - 1))
    for j in range(NR):
        t = j / (NR - 1); k = max(0, 1 - t / .4) * max(0, 1 - abs(u) / .7)
        ca.data[i * NR + j].color = (*[d + (g - d) * min(1, k * 1.6) for d, g in zip(DARK, TONGUE)], 1)
mm.color_attributes.active_color_name = 'Col'; mm.attributes.render_color_index = mm.attributes.active_color_index
vc = M_MOUTH.node_tree.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Col'
M_MOUTH.node_tree.links.new(vc.outputs['Color'], M_MOUTH.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
for name, fn in SHAPES:
    kb = mo.shape_key_add(name=name, from_mix=False)
    if name != 'Basis':
        for v, p in zip(kb.data, mouth_verts(fn)): v.co = p
finish(mo, M_MOUTH); mo["rrFill"] = FILL_LIST

# move each object's origin to its own centre (eyes/lids/brows already are), mouth origin at its middle
# ---------------------------------------------------------------- preview sheet
if PREV:
    sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x = sc.render.resolution_y = 420
    wd = bpy.data.worlds.new('w'); wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[1].default_value = 1.2; sc.world = wd
    L = bpy.data.lights.new('s', 'SUN'); L.energy = 3.2; lo = bpy.data.objects.new('s', L); sc.collection.objects.link(lo); lo.rotation_euler = (.75, 0, -.35)
    cam = bpy.data.cameras.new('c'); cam.lens = float(os.environ.get('LENS', '85')); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
    co.location = (midx + float(os.environ.get('CAMX', '0')), -2.1, float(os.environ.get('CAMZ', '1.52'))); dvec = Vector((midx, 0, float(os.environ.get('LOOKZ', '1.47')))) - co.location; co.rotation_euler = dvec.to_track_quat('-Z', 'Y').to_euler()
    O = bpy.data.objects
    def pose(lid=0.0, look=(0, 0), brow=(0, 0), keys=None):
        for t, s in (('L', -1), ('R', 1)):
            O['lid_' + t].rotation_euler.x = LID_OPEN + lid
            O['eye_' + t].rotation_euler = (look[1], 0, look[0])
            b = O['brow_' + t]; b.delta_location = (0, 0, brow[0] * er); b.delta_rotation_euler = (0, s * brow[1], 0)
        for kb in O['mouth'].data.shape_keys.key_blocks[1:]: kb.value = (keys or {}).get(kb.name, 0)
    EXPR = [('neutral', dict()), ('blink', dict(lid=2.1)), ('happy', dict(keys={'open': 1}, brow=(.25, 0))),
            ('angry', dict(lid=.55, brow=(-.2, -.35), keys={'grin': 1})), ('surprised', dict(lid=-.35, brow=(.55, .1), keys={'O': 1})),
            ('hurt', dict(lid=1.9, brow=(-.1, .4), keys={'frown': 1})), ('look', dict(look=(.45, .15)))]
    tiles = []
    for nm_, kw in EXPR:
        pose(**kw); sc.render.filepath = os.path.join(PREV, 'face_%s.png' % nm_); bpy.ops.render.render(write_still=True)
        tiles.append(bpy.data.images.load(sc.render.filepath))
    TW = 420; sheet = bpy.data.images.new('sheet', TW * 4, TW * 2); sp = [0.0] * (TW * 4 * TW * 2 * 4)
    for k, t in enumerate(tiles):
        tp = t.pixels[:]; ox = (k % 4) * TW; oy = (1 - k // 4) * TW
        for y in range(TW):
            a = ((oy + y) * TW * 4 + ox) * 4; sp[a:a + TW * 4] = tp[y * TW * 4:(y + 1) * TW * 4]
    sheet.pixels = sp; sheet.filepath_raw = os.path.join(PREV, 'face_sheet.png'); sheet.file_format = 'PNG'; sheet.save()
    pose()

# ---------------------------------------------------------------- export
bpy.ops.object.select_all(action='DESELECT')
for o in made: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT_GLB, use_selection=True, export_apply=True, export_morph=True,
                          export_yup=True, export_extras=True, export_animations=False, export_skins=False)
print('WROTE', OUT_GLB)
