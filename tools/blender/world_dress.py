"""World dressing kit for Rumble Run: hand-built set pieces for every world, with baked ambient occlusion.

Run:  blender -b --factory-startup -P tools/blender/world_dress.py -- <out_dir> [preview] [noao]

Writes <out_dir>/world_dress.glb: one node per prop (base at y=0, metres, vertex coloured).
Material 'Kit' is lit; material 'Glow' is drawn unlit/glowing by the game (flames, lava, crystals, windows).
Each prop's vertex colours are multiplied by a Cycles AO bake so creases, contacts and undersides darken
like a hand-painted asset. Name prefixes: D_ temple/desert, F_ factory, V_ volcanic core, C_ crystal cave,
S_ frost, M_ marsh, K_ clockwork city, SK_ sky ruins, CT_ citadel.
"""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, Matrix, Euler, noise

argv = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(argv[0]); PREVIEW = 'preview' in argv; NOAO = 'noao' in argv
ONLY = [a[5:] for a in argv if a.startswith('only=')]
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
V = Vector; TAU = math.pi * 2; R = math.radians

def hexc(h): return V(((h >> 16 & 255) / 255, (h >> 8 & 255) / 255, (h & 255) / 255))
def lin(c): return V([max(0, x) / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c])
def ss(a, b, x): t = max(0, min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t)
def nz(p, s=1., o=0.): return noise.noise(p * s + V((o, o * 1.7, o * 2.3)))

# ---------------- materials ----------------
def mat(name):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Col'
    nt.links.new(vc.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .85; b.inputs['Metallic'].default_value = 0
    if name == 'Glow':
        nt.links.new(vc.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.5
    return m

# ---------------- colour functions (p = world position, n = normal) ----------------
def C(base, var=.12, up=None, upk=.55, low=None, lowh=.5, sc=1.4, o=0., spots=None):
    b = hexc(base); u = hexc(up) if up is not None else None; l = hexc(low) if low is not None else None
    def f(p, n):
        c = b * (1 + var * nz(p, sc, o) + var * .5 * nz(p, sc * 4.3, o + 3))
        if l is not None: c = c.lerp(l, ss(lowh, 0, p.z) * .85)
        if u is not None: c = c.lerp(u, ss(upk, upk + .22, n.z) * (1 if nz(p, 1.3, o + 7) > -.35 else 0))
        if spots: c = spots(p, n, c)
        return c
    return f
def G(c1, c2=None, h0=0., h1=1.):   # glow gradient by height
    a = hexc(c1); b = hexc(c2) if c2 is not None else a
    return lambda p, n: a.lerp(b, ss(h0, h1, p.z))

# ---------------- mesh building ----------------
def new_ob(name, bm):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); scene.collection.objects.link(ob); return ob

def finish(ob, loc, rot, col, matname, bevel, seg, sub, smooth, disp, dsc, dof):
    if bevel:
        m = ob.modifiers.new('b', 'BEVEL'); m.width = bevel; m.segments = seg; m.limit_method = 'ANGLE'; m.angle_limit = R(35)
    if sub:
        m = ob.modifiers.new('s', 'SUBSURF'); m.levels = sub; m.render_levels = sub
    if ob.modifiers:
        dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
        old = ob.data; ob.modifiers.clear(); ob.data = me; bpy.data.meshes.remove(old)
    me = ob.data
    if disp:
        me.update()
        for v in me.vertices: v.co += v.normal * disp * nz(v.co, dsc, dof)
    me.transform(Matrix.LocRotScale(V(loc), Euler(rot), None)); me.update()
    for p in me.polygons: p.use_smooth = smooth
    ca = me.color_attributes.get('Col') or me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    for i, v in enumerate(me.vertices): ca.data[i].color = (*lin(col(v.co, v.normal)), 1)
    me.materials.clear(); me.materials.append(mat(matname)); return ob

def _grid(bm, dims, step):
    cuts = max(0, min(8, int(max(dims) / step)))
    if cuts: bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)

def box(d, loc=(0, 0, 0), rot=(0, 0, 0), col=None, mat='Kit', bevel=.04, seg=2, sub=0, smooth=False, disp=0, dsc=1, dof=0, step=1.3):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co = V((v.co.x * d[0], v.co.y * d[1], v.co.z * d[2]))
    if step: _grid(bm, d, step)
    return finish(new_ob('p', bm), loc, rot, col, mat, bevel, seg, sub, smooth, disp, dsc, dof)

def cyl(r, h, loc=(0, 0, 0), rot=(0, 0, 0), col=None, mat='Kit', r2=None, v=16, bevel=0, seg=2, sub=0, smooth=True, disp=0, dsc=1, dof=0, rings=0, cap=True):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=cap, segments=v, radius1=r, radius2=r if r2 is None else r2, depth=h)
    n = rings or max(0, min(10, int(h / .6)))
    if n:
        side = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 1e-4]
        bmesh.ops.subdivide_edges(bm, edges=side, cuts=n)
    return finish(new_ob('p', bm), loc, rot, col, mat, bevel, seg, sub, smooth, disp, dsc, dof)

def sph(r, loc=(0, 0, 0), sc=(1, 1, 1), rot=(0, 0, 0), col=None, mat='Kit', sub=2, smooth=True, disp=0, dsc=1, dof=0):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    for v in bm.verts: v.co = V((v.co.x * sc[0], v.co.y * sc[1], v.co.z * sc[2]))
    return finish(new_ob('p', bm), loc, rot, col, mat, 0, 0, 0, smooth, disp, dsc, dof)

def lathe(prof, loc=(0, 0, 0), rot=(0, 0, 0), col=None, mat='Kit', seg=24, smooth=True, disp=0, dsc=1, dof=0, rmod=None):
    bm = bmesh.new(); rings = []
    for (r, z) in prof:
        ring = []
        for i in range(seg):
            a = i / seg * TAU; rr = r * (rmod(a, z) if rmod else 1)
            ring.append(bm.verts.new((math.cos(a) * rr, math.sin(a) * rr, z)))
        rings.append(ring)
    for k in range(len(rings) - 1):
        for i in range(seg):
            j = (i + 1) % seg; bm.faces.new((rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]))
    if prof[0][0] > 0: bm.faces.new(list(reversed(rings[0])))
    if prof[-1][0] > 0: bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return finish(new_ob('p', bm), loc, rot, col, mat, 0, 0, 0, smooth, disp, dsc, dof)

def tube(pts, rads, col=None, mat='Kit', sides=8, smooth=True, disp=0, dsc=1, dof=0, closed=False):
    pts = [V(p) for p in pts]; bm = bmesh.new(); rings = []; prev = None
    for i, p in enumerate(pts):
        if closed: t = (pts[(i + 1) % len(pts)] - pts[i - 1]).normalized()
        else: t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        if prev is None:
            ref = V((0, 0, 1)) if abs(t.z) < .9 else V((1, 0, 0)); x = t.cross(ref).normalized()
        else: x = (prev - t * prev.dot(t)).normalized()
        prev = x; y = t.cross(x); r = rads[i] if isinstance(rads, (list, tuple)) else rads
        rings.append([bm.verts.new(p + (x * math.cos(a) + y * math.sin(a)) * r) for a in (k / sides * TAU for k in range(sides))])
    nr = len(rings)
    for k in range(nr if closed else nr - 1):
        A, B = rings[k], rings[(k + 1) % nr]
        for i in range(sides): j = (i + 1) % sides; bm.faces.new((A[i], A[j], B[j], B[i]))
    if not closed:
        bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return finish(new_ob('p', bm), (0, 0, 0), (0, 0, 0), col, mat, 0, 0, 0, smooth, disp, dsc, dof)

def extrude(prof, L, loc=(0, 0, 0), rot=(0, 0, 0), col=None, mat='Kit', bevel=0, smooth=False, cuts=0):
    """2D profile [(y,z)...] (ccw) extruded along x, centred"""
    bm = bmesh.new(); a = [bm.verts.new((-L / 2, y, z)) for y, z in prof]; b = [bm.verts.new((L / 2, y, z)) for y, z in prof]
    n = len(prof)
    for i in range(n): j = (i + 1) % n; bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(list(reversed(a))); bm.faces.new(b)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    c = cuts or max(0, min(10, int(L / .7)))
    if c:
        long = [e for e in bm.edges if abs(e.verts[0].co.x - e.verts[1].co.x) > 1e-4]
        bmesh.ops.subdivide_edges(bm, edges=long, cuts=c)
    return finish(new_ob('p', bm), loc, rot, col, mat, bevel, 2, 0, smooth, 0, 1, 0)

def prism(base, axis, r, h, tip, col, mat='Glow', sides=6, rot0=0.):
    axis = V(axis).normalized(); q = V((0, 0, 1)).rotation_difference(axis).to_matrix().to_4x4()
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=sides, radius1=r, radius2=r * .9, depth=h, matrix=Matrix.Rotation(rot0, 4, 'Z') @ Matrix.Translation(V((0, 0, h / 2))))
    bmesh.ops.create_cone(bm, cap_ends=True, segments=sides, radius1=r * .9, radius2=0, depth=tip, matrix=Matrix.Rotation(rot0, 4, 'Z') @ Matrix.Translation(V((0, 0, h + tip / 2))))
    bm.transform(Matrix.Translation(V(base)) @ q)
    return finish(new_ob('p', bm), (0, 0, 0), (0, 0, 0), col, mat, 0, 0, 0, False, 0, 1, 0)

def gear(R_, teeth, th, loc, rot, col, hole=.3):
    parts = [cyl(R_, th, loc=(0, 0, 0), col=col, v=max(16, teeth * 2), bevel=.03, smooth=False, rings=1)]
    for k in range(teeth):
        a = k / teeth * TAU
        parts.append(box((R_ * .22, R_ * .26, th * .9), loc=(math.cos(a) * (R_ + R_ * .1), math.sin(a) * (R_ + R_ * .1), 0), rot=(0, 0, a), col=col, bevel=.02, step=0))
    parts.append(cyl(R_ * hole, th * 1.6, col=col, v=16, bevel=.02, smooth=False))
    for k in range(5):
        a = k / 5 * TAU; parts.append(box((R_ * .7, R_ * .12, th * .7), loc=(math.cos(a) * R_ * .45, math.sin(a) * R_ * .45, 0), rot=(0, 0, a), col=col, step=0))
    g = merge(parts); g.data.transform(Matrix.LocRotScale(V(loc), Euler(rot), None)); g.data.update(); return g

def merge(parts):
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts: p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); ob = bpy.context.object; ob.select_set(False); return ob

KIT = []; BUILDERS = []
def prop(fn):
    BUILDERS.append(fn); return fn

def join(name, parts, ground=True, budget=None):
    ob = merge(parts); ob.name = ob.data.name = name
    if ground:
        zmin = min(v.co.z for v in ob.data.vertices)
        for v in ob.data.vertices: v.co.z -= zmin
    me = ob.data
    if budget and len(me.polygons) * 2 > budget:
        bpy.context.view_layer.objects.active = ob
        d = ob.modifiers.new('d', 'DECIMATE'); d.ratio = budget / (len(me.polygons) * 2)
        dg = bpy.context.evaluated_depsgraph_get(); nm = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); ob.modifiers.clear(); old = ob.data; ob.data = nm; nm.name = name; bpy.data.meshes.remove(old)
    KIT.append(ob); return ob

def rnd(seed): random.seed(seed); return random

LATE = []
def prop_late(fn):   # props added later: built (and AO-baked) after all the older ones, so the older bake layout - and output - stays byte-identical
    LATE.append(fn); return fn

# ---------------- helpers for the hand-built hero pieces (C_GiantSpire ... K_ClockFacade) ----------------
# They keep colour clean and low-frequency (shape comes from geometry, not vertex-colour noise) and use local
# random.Random streams, so they never disturb the global random state the older props rely on.
LDIR = V((-.45, -.75, .5)).normalized()   # key light baked into unlit glow facets (front-left-up, toward the camera)

def tone(base, var=.04, top=None, tk=.55, o=0., sc=.8):
    """flat colour with a whisper of variation, optionally lightening on up-facing surfaces"""
    b = hexc(base); t = hexc(top) if top is not None else None
    def f(p, n):
        c = b * (1 + var * nz(p, sc, o))
        if t is not None: c = c.lerp(t, ss(tk, tk + .35, n.z) * .7)
        return c
    return f

def glow_tint(fn, lights):
    """adds soft coloured bounce from nearby glowing things: lights = [(pos, hex, radius, strength)]"""
    L = [(V(q), hexc(c), rad, k) for q, c, rad, k in lights]
    def f(p, n):
        c = fn(p, n)
        for q, gc, rad, k in L:
            d = (p - q).length
            if d < rad: c = c + gc * ((1 - d / rad) ** 2 * k)
        return c
    return f

def gem(base, axis, r, h, tip, c0, c1, c2, sides=6, rot0=0., taper=.88, mat='Glow'):
    """faceted crystal like prism(), but every facet is split and gets its own flat tone (dark / mid / bright by how
    much it faces the key light), brightening toward the tip, so unlit glowing crystals still read as cut gems"""
    axis = V(axis).normalized(); q = V((0, 0, 1)).rotation_difference(axis).to_matrix().to_4x4()
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=sides, radius1=r, radius2=r * taper, depth=h, matrix=Matrix.Rotation(rot0, 4, 'Z') @ Matrix.Translation(V((0, 0, h / 2))))
    bmesh.ops.create_cone(bm, cap_ends=True, segments=sides, radius1=r * taper, radius2=0, depth=tip, matrix=Matrix.Rotation(rot0, 4, 'Z') @ Matrix.Translation(V((0, 0, h + tip / 2))))
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(abs(v.co.z - h) < 1e-4 for v in f.verts)], context='FACES_ONLY')   # hidden caps at the column/tip seam
    bm.transform(Matrix.Translation(V(base)) @ q)
    bmesh.ops.split_edges(bm, edges=bm.edges[:])
    a, b, c = hexc(c0), hexc(c1), hexc(c2); B = V(base); L = h + tip
    def col(p, n):
        t = max(0, min(1, (p - B).dot(axis) / L)); d = n.dot(LDIR)
        k = a.lerp(b, ss(-.75, .05, d)).lerp(c, ss(.2, .9, d) * .8)
        return k * (.62 + .48 * t)
    return finish(new_ob('p', bm), (0, 0, 0), (0, 0, 0), col, mat, 0, 0, 0, False, 0, 1, 0)

GEM_CYAN = (0x1660b4, 0x3fd8f8, 0xd8feff); GEM_VIOLET = (0x4a28a8, 0xa070f8, 0xeedcff); GEM_PINK = (0x9a2486, 0xff7ad8, 0xffdaf4)
def gems(c, d, n, s, pal, seed, spread=.5, r0=.15):
    """a cluster of gem shards fanning out around direction d from base point c (bury c inside the rock)"""
    rr = random.Random(seed); c = V(c); d = V(d).normalized(); P = []
    ref = V((0, 0, 1)) if abs(d.z) < .9 else V((1, 0, 0)); u = d.cross(ref).normalized(); w = d.cross(u)
    for k in range(n):
        if k == 0: ax = d; L = s; rad = s * r0; off = V((0, 0, 0))
        else:
            a = rr.random() * TAU; t = rr.uniform(.4, 1) * spread; ax = (d + (u * math.cos(a) + w * math.sin(a)) * t).normalized()
            L = s * rr.uniform(.4, .8); rad = L * rr.uniform(.12, .16); off = (u * math.cos(a) + w * math.sin(a)) * s * rr.uniform(.08, .18)
        P.append(gem(c + off, ax, rad, L * .7, L * .3, *pal, sides=6 if k < 3 else 5, rot0=rr.random() * TAU))
    return P

def outline(w, d, n, amp, seed, cx=0., cy=0., rr=.4):
    """irregular rounded-rectangle outline (ccw, (x, y) points), evenly spaced along the perimeter, each pushed in/out by up to amp m"""
    r = random.Random(seed); hw, hd = w / 2, d / 2; rc = min(hw, hd) * rr; ex, ey = hw - rc, hd - rc; q = TAU * rc / 4
    segs = [('L', V((-ex, -hd)), V((ex, -hd)), V((0, -1))), ('A', V((ex, -ey)), -math.pi / 2), ('L', V((hw, -ey)), V((hw, ey)), V((1, 0))), ('A', V((ex, ey)), 0.),
            ('L', V((ex, hd)), V((-ex, hd)), V((0, 1))), ('A', V((-ex, ey)), math.pi / 2), ('L', V((-hw, ey)), V((-hw, -ey)), V((-1, 0))), ('A', V((-ex, -ey)), math.pi)]
    lens = [(s[2] - s[1]).length if s[0] == 'L' else q for s in segs]; per = sum(lens); pts = []
    for i in range(n):
        s = (i + r.uniform(-.28, .28)) / n * per
        for sg, Ln in zip(segs, lens):
            if s <= Ln or sg is segs[-1]:
                if sg[0] == 'L': p = sg[1].lerp(sg[2], min(1, s / max(Ln, 1e-6))); nn = sg[3]
                else: a = sg[2] + min(1, s / q) * math.pi / 2; nn = V((math.cos(a), math.sin(a))); p = sg[1] + nn * rc
                break
            s -= Ln
        p = p + nn * r.uniform(-amp, amp * .5); pts.append((cx + p.x, cy + p.y))
    return pts

def slab(pts, z0, z1, col, top=1., loc=(0, 0, 0), rot=(0, 0, 0), bevel=.1, seg=2, mat='Kit'):
    """chunky rock / masonry layer: an (x, y) outline extruded from z0 to z1, its top scaled by `top` toward the centre"""
    bm = bmesh.new(); cx = sum(p[0] for p in pts) / len(pts); cy = sum(p[1] for p in pts) / len(pts)
    lo = [bm.verts.new((x, y, z0)) for x, y in pts]; hi = [bm.verts.new((cx + (x - cx) * top, cy + (y - cy) * top, z1)) for x, y in pts]
    n = len(pts)
    for i in range(n): j = (i + 1) % n; bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bm.faces.new(list(reversed(lo))); bm.faces.new(hi)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return finish(new_ob('p', bm), loc, rot, col, mat, bevel, seg, 0, False, 0, 1, 0)

def cave_rock(base=0x2a3048, top=0x4a5684, o=0.):
    b, t = hexc(base), hexc(top)
    def f(p, n):
        c = b * (1 + .06 * nz(p, .5, o)); c = c.lerp(t, ss(.3, .85, n.z) * .75)
        return c * (.8 + .2 * ss(0, .8, p.z))
    return f

def pebble(x, y, s, seed, col):
    """small chunky rock sitting on the ground (cheap: a tapered, chamfered slab)"""
    return slab(outline(s * 1.35, s, 6, s * .12, seed, x, y, rr=.7), 0, s * .62, col, top=.6, bevel=0)

def decal(w, L, c, ang, col, mat='Kit'):
    """flat single-sided strip in the XZ plane facing -Y (inlays on dials): width w, length L along its local Z, turned ang about Y"""
    bm = bmesh.new(); bm.faces.new([bm.verts.new((x * w / 2, 0, z * L / 2)) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    return finish(new_ob('p', bm), c, (0, ang, 0), col, mat, 0, 0, 0, False, 0, 1, 0)

def grounded(ob):
    """squash anything below z=0 onto the ground plane (flat-bottomed boulders that sit on the floor)"""
    for v in ob.data.vertices: v.co.z = max(0., v.co.z)
    ob.data.update(); return ob

def revolve(prof, loc=(0, 0, 0), rot=(0, 0, 0), col=None, mat='Kit', seg=32, smooth=False):
    """closed (r, z) loop spun around Z with no caps: rings, rims, bezels, bands"""
    bm = bmesh.new(); rings = [[bm.verts.new((math.cos(i / seg * TAU) * r, math.sin(i / seg * TAU) * r, z)) for i in range(seg)] for r, z in prof]
    m = len(rings)
    for k in range(m):
        A, B = rings[k], rings[(k + 1) % m]
        for i in range(seg): j = (i + 1) % seg; bm.faces.new((A[i], A[j], B[j], B[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return finish(new_ob('p', bm), loc, rot, col, mat, 0, 0, 0, smooth, 0, 1, 0)

def ring_solid(outer, inner, th, col, bevel=0, seg=1):
    """flat ring of thickness th (centred on z=0) between an outer and an inner (x, y) loop of equal length"""
    bm = bmesh.new(); n = len(outer)
    of = [bm.verts.new((x, y, th / 2)) for x, y in outer]; ob_ = [bm.verts.new((x, y, -th / 2)) for x, y in outer]
    nf = [bm.verts.new((x, y, th / 2)) for x, y in inner]; nb = [bm.verts.new((x, y, -th / 2)) for x, y in inner]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((nf[i], nf[j], of[j], of[i])); bm.faces.new((ob_[i], ob_[j], nb[j], nb[i]))
        bm.faces.new((of[i], of[j], ob_[j], ob_[i])); bm.faces.new((nb[i], nb[j], nf[j], nf[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return finish(new_ob('p', bm), (0, 0, 0), (0, 0, 0), col, 'Kit', bevel, seg, 0, False, 0, 1, 0)

def sweep(pts, prof, col, mat='Kit', side=V((1, 0, 0)), smooth=False):
    """2D profile [(u, v)] (u along `side`, v along side x tangent) swept along a path that stays perpendicular to `side`"""
    pts = [V(p) for p in pts]; bm = bmesh.new(); rings = []
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); up = side.cross(t).normalized()
        rings.append([bm.verts.new(p + side * u + up * v) for u, v in prof])
    n = len(prof)
    for k in range(len(rings) - 1):
        for i in range(n): j = (i + 1) % n; bm.faces.new((rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return finish(new_ob('p', bm), (0, 0, 0), (0, 0, 0), col, mat, 0, 0, 0, smooth, 0, 1, 0)

def beam(a, b, w, col, h=None, bevel=.02, seg=1, mat='Kit'):
    """square timber / bar from point a to point b"""
    a = V(a); b = V(b); d = b - a
    return box((w, h or w, d.length), a + d / 2, rot=V((0, 0, 1)).rotation_difference(d.normalized()).to_euler(), col=col, mat=mat, bevel=bevel, seg=seg, step=0)

def xform(parts, M):
    for ob in parts: ob.data.transform(M); ob.data.update()
    return parts

# ======================================================================
#  TEMPLE / DESERT
# ======================================================================
SAND = 0xd2b07a; SAND_D = 0x9c7446; SAND_L = 0xf0d8a6; GOLD = 0xe8b43a
def sandstone(o=0., base=SAND):
    def sp(p, n, c):
        if nz(p, 2.2, o + 5) > .42: c = c * .82                         # weathered pits
        return c.lerp(hexc(SAND_D), ss(.6, 0, p.z) * .55)              # sand-stained foot
    return C(base, .14, up=SAND_L, upk=.7, sc=1.6, o=o, spots=sp)
def glyphs(o=0.):
    base = sandstone(o)
    def f(p, n):
        c = base(p, n)
        if abs(n.z) < .5 and math.sin(p.z * 10) > .35 and nz(V((p.x + p.y, p.z * 3, 0)), 3, o) > .05: c = c * .62
        return c
    return f

@prop
def D_Obelisk():
    P = [box((2.4, 2.4, .5), (0, 0, .25), col=sandstone(1), bevel=.06), box((1.8, 1.8, .45), (0, 0, .72), col=sandstone(2), bevel=.05),
         cyl(.78, 6.2, loc=(0, 0, .95 + 3.1), rot=(0, 0, R(45)), r2=.52, v=4, col=glyphs(3), smooth=False, bevel=.03, rings=10),
         cyl(.54, .8, loc=(0, 0, 7.05 + .4), rot=(0, 0, R(45)), r2=0, v=4, col=C(GOLD, .08, up=0xffe28a), smooth=False)]
    for k in range(4):   # sand drifts at the foot
        a = k / 4 * TAU + .4; P.append(sph(.7, loc=(math.cos(a) * 1.5, math.sin(a) * 1.5, .05), sc=(1.4, 1, .35), col=C(SAND, .1, up=SAND_L), disp=.1, dsc=2))
    join('D_Obelisk', P)

@prop
def D_RuinWall():
    r = rnd(11); P = []
    L = 7.0; tops = [3.4 - 2.6 * ss(.15, .95, abs((x / 20) - .5) * 2) * (0.6 + .4 * math.sin(x * 1.7)) for x in range(21)]
    for course in range(7):
        z = .3 + course * .56; x = -L / 2 + (r.random() * .5 if course % 2 else 0)
        while x < L / 2 - .3:
            w = .9 + r.random() * .6; cx = x + w / 2; i = int((cx + L / 2) / L * 20)
            if z < tops[max(0, min(20, i))] and r.random() > .06:
                P.append(box((w - .05, .9, .52), (cx, r.uniform(-.04, .04), z), rot=(0, 0, r.uniform(-.03, .03)), col=sandstone(course * 3 + x, [SAND, 0xc8a26a, 0xdcbc86][r.randrange(3)]), bevel=.07, seg=2))
            x += w
    for k in range(7):   # tumbled blocks at its foot
        P.append(box((r.uniform(.5, .9), r.uniform(.5, .8), r.uniform(.4, .5)), (r.uniform(-3, 3), r.choice((-1, 1)) * r.uniform(.8, 1.6), .2), rot=(r.uniform(-.2, .2), r.uniform(-.2, .2), r.uniform(0, 3)), col=sandstone(40 + k), bevel=.08))
    P.append(sph(1, loc=(0, 0, 0), sc=(4.2, 1.6, .5), col=C(SAND, .08, up=SAND_L), disp=.12, dsc=1.5))
    join('D_RuinWall', P, budget=5000)

def column(h, x, y, broken, o):
    flute = lambda a, z: 1 + .045 * math.cos(a * 12)
    P = [box((1.3, 1.3, .35), (x, y, .17), col=sandstone(o), bevel=.05), cyl(.6, .25, loc=(x, y, .47), col=sandstone(o + 1), v=24, bevel=.04)]
    P.append(lathe([(.5, .55), (.47, .55 + h * .5), (.44, .55 + h)], loc=(x, y, 0), col=sandstone(o + 2), seg=24, rmod=flute))
    if not broken:
        P.append(cyl(.6, .25, loc=(x, y, .55 + h + .12), col=sandstone(o + 3), v=24, bevel=.04)); P.append(box((1.35, 1.35, .32), (x, y, .55 + h + .4), col=sandstone(o + 4), bevel=.05))
    else:
        P.append(cyl(.46, .3, loc=(x, y, .55 + h + .1), r2=.3, v=10, col=sandstone(o + 5), smooth=False, disp=.08, dsc=4))
    return P

@prop
def D_Colonnade():
    P = column(4.2, -2.4, 0, False, 1) + column(4.2, 0, 0, False, 7) + column(2.6, 2.4, 0, True, 13)
    P.append(box((3.9, 1.2, .55), (-1.2, 0, 5.62), col=sandstone(20), bevel=.06)); P.append(box((1.6, 1.1, .5), (1.4, .2, 5.5), rot=(0, R(14), 0), col=sandstone(21), bevel=.06))
    P.append(box((1.5, .9, .5), (3.6, .9, .25), rot=(.1, 0, .5), col=sandstone(22), bevel=.08)); P.append(cyl(.45, 1.4, loc=(3.4, -1.2, .45), rot=(R(90), 0, .4), col=sandstone(23), v=20))
    P.append(box((8, 2.2, .3), (0, 0, .05), col=C(0xc0a070, .12, up=0xd8bc8a), bevel=.05, step=.6))
    join('D_Colonnade', P, budget=6000)

@prop
def D_Pyramid():   # distant landmark: stepped temple with a stair and a shrine on top
    P = []; w = 30
    for k in range(7):
        P.append(box((w - k * 3.6, w - k * 3.6, 2.6), (0, 0, 1.3 + k * 2.6), col=sandstone(k * 5, [SAND, 0xc8a26a][k % 2]), bevel=.25, seg=1, step=1.6))
    P.append(box((5, 20, 1), (0, -8.6, 9.1), rot=(R(-37.5), 0, 0), col=C(0xb08a58, .1, up=0xe0c494), bevel=.1, step=1))
    P.append(box((6, 6, 4.2), (0, 0, 18.2 + 2.1), col=sandstone(60), bevel=.15, step=1)); P.append(box((7, 7, .6), (0, 0, 22.6), col=sandstone(61), bevel=.1))
    P.append(box((1.8, .3, 2.6), (0, -3.05, 19.6), col=C(0x1a0f08, .1), bevel=0))
    P.append(cyl(1.2, .5, loc=(0, 0, 23.2), r2=.2, v=4, rot=(0, 0, R(45)), col=C(GOLD, .1), smooth=False))
    join('D_Pyramid', P, budget=4000)

def pot(s, x, y, o, tip=0.):
    prof = [(0, 0), (.22, 0), (.38, .12), (.46, .38), (.42, .62), (.28, .8), (.17, .88), (.2, .96), (.23, 1.0), (.18, 1.0)]
    base = hexc(0xb2603a)
    def col(p, n):
        c = base * (1 + .1 * nz(p, 4, o)); zz = (p.z / s)
        if .34 < zz < .42 or .62 < zz < .66: c = hexc(0x3a2218)
        if .44 < zz < .6 and math.sin(math.atan2(p.y - y, p.x - x) * 8) > .6: c = hexc(0xe8c47a)
        return c
    return lathe([(r * s, z * s) for r, z in prof], loc=(x, y, 0), rot=(tip, 0, 0), col=col, seg=20)
@prop
def D_Urns():
    P = [pot(1.1, 0, 0, 1), pot(.8, .8, .3, 2), pot(.6, -.6, .55, 3), pot(.7, .2, -.9, 4, tip=R(80))]
    P.append(sph(1, loc=(0, 0, 0), sc=(1.6, 1.4, .25), col=C(SAND, .08, up=SAND_L), disp=.06, dsc=3))
    join('D_Urns', P)

@prop
def D_Brazier():
    stone = sandstone(9)
    P = [lathe([(.55, 0), (.55, .18), (.32, .26), (.24, .9), (.3, 1.05), (.62, 1.15), (.7, 1.45), (.6, 1.48), (.4, 1.3), (0, 1.3)], col=stone, seg=20),
         lathe([(.68, 1.42), (.74, 1.5), (.66, 1.52)], col=C(GOLD, .08), seg=20)]
    for k in range(5):
        a = k / 5 * TAU; P.append(cyl(.18 - k * .015, .9 - k * .08, loc=(math.cos(a) * .2, math.sin(a) * .2, 1.6 + .35), r2=0, v=6, col=G(0xff5a10, 0xffe070, 1.3, 2.3), mat='Glow', smooth=False))
    P.append(cyl(.12, 1.3, loc=(0, 0, 2.1), r2=0, v=6, col=G(0xffa030, 0xfff2b0, 1.5, 2.8), mat='Glow', smooth=False))
    join('D_Brazier', P)

@prop
def D_Guardian():   # standing stone guardian with a sun staff
    s = sandstone(30)
    P = [box((2, 2, .7), (0, 0, .35), col=sandstone(31), bevel=.08), box((1.7, 1.7, .3), (0, 0, .85), col=sandstone(32), bevel=.05),
         box((1.0, .62, 1.7), (0, 0, 1.85), col=s, bevel=.1), box((.3, .66, 1.6), (0, -.0, 1.85), col=C(0x8a6a3e, .1), bevel=.04),
         cyl(.55, 1.6, loc=(0, 0, 3.5), r2=.72, v=4, rot=(0, 0, R(45)), col=s, smooth=False, bevel=.06),
         box((1.5, .7, .5), (0, 0, 4.4), col=C(0x3f6a8a, .08), bevel=.08),
         box((.7, .62, .8), (0, 0, 5.0), col=s, bevel=.12),
         cyl(.62, 1.1, loc=(0, .22, 5.05), r2=.42, v=4, rot=(R(0), 0, R(45)), col=lambda p, n: hexc(0x2e5a7a) if math.sin(p.z * 14) > 0 else hexc(GOLD), smooth=False),
         box((1.4, .45, .32), (0, -.36, 3.7), rot=(0, 0, 0), col=s, bevel=.08),
         cyl(.07, 4.6, loc=(.82, -.4, 3.2), col=C(0x5a3a1a, .1), v=8),
         cyl(.32, .08, loc=(.82, -.4, 5.6), rot=(R(90), 0, 0), col=C(GOLD, .06), v=20),
         box((.4, .5, .45), (.7, -.45, 3.7), col=s, bevel=.08)]
    join('D_Guardian', P, budget=4000)

@prop
def D_Tuft():
    r = rnd(5); P = []
    for k in range(14):
        a = r.random() * TAU; d = r.random() * .25; h = r.uniform(.35, .8); lean = r.uniform(.1, .45)
        P.append(cyl(.035, h, loc=(math.cos(a) * d, math.sin(a) * d, h / 2), r2=0, v=4, rot=(math.sin(a) * lean, -math.cos(a) * lean, 0), col=G(0x8a7a3a, 0xe8d48a, 0, .7), smooth=False))
    join('D_Tuft', P)

@prop
def D_Rubble():
    r = rnd(9); P = []
    for k in range(5):
        P.append(box((r.uniform(.3, .6), r.uniform(.3, .5), r.uniform(.25, .4)), (r.uniform(-.7, .7), r.uniform(-.5, .5), .12), rot=(r.uniform(-.3, .3), r.uniform(-.3, .3), r.uniform(0, 3)), col=sandstone(k), bevel=.06, step=0))
    join('D_Rubble', P)

# ======================================================================
#  FACTORY
# ======================================================================
STEEL = 0x6a737e
def painted(base, rust=.35, o=0.):
    def sp(p, n, c):
        k = ss(.35, .7, nz(p, 1.6, o + 2) * .5 + .5) * rust
        if k: c = c.lerp(hexc(0x7a4022) * (1 + .3 * nz(p, 6, o)), k)
        return c.lerp(c * .55, ss(.5, 0, p.z) * .6)   # grime at the foot
    return C(base, .08, up=None, sc=2, o=o, spots=sp)
def hazard(base=0x2a2a2a):
    def f(p, n):
        return hexc(0xf0b818) if (math.floor((p.x + p.y + p.z) * 2.2) % 2 == 0) else hexc(0x1e1e1e)
    return f

@prop
def F_PipeRun():
    P = []
    for x in (-3.4, 0, 3.4):
        for y in (-.9, .9): P.append(box((.22, .22, 2.6), (x, y, 1.3), col=painted(0x8a6a28, .5, x), bevel=.02))
        P.append(box((.26, 2.1, .22), (x, 0, 2.55), col=painted(0x8a6a28, .5, x + 1), bevel=.02)); P.append(box((.26, 2.1, .18), (x, 0, 1.25), col=painted(0x8a6a28, .5, x + 2), bevel=.02))
        P.append(box((.6, 2.3, .12), (x, 0, .06), col=C(0x5a5a5a, .1), bevel=.02))
    for (y, z, r, c) in ((-.62, 1.66, .3, 0x4a7a5a), (.05, 1.66, .24, 0x9aa4ae), (.66, 1.66, .2, 0xb04a2a)):
        P.append(cyl(r, 9, loc=(0, y, z + r), rot=(0, R(90), 0), col=painted(c, .4, y), v=20, rings=12))
        for x in (-4.2, -1.7, 1.7, 4.2): P.append(cyl(r + .06, .12, loc=(x, y, z + r), rot=(0, R(90), 0), col=C(0x5a6068, .08), v=20, bevel=.02))
    P.append(tube([(math.cos(a) * .3, -.62 - .4, 1.96 + math.sin(a) * .3) for a in (k / 24 * TAU for k in range(24))], .04, col=C(0xc02020, .05), closed=True, sides=6))
    P.append(cyl(.05, .3, loc=(0, -.92, 1.96), rot=(R(90), 0, 0), col=C(0x3a3a3a, .05), v=8))
    join('F_PipeRun', P, budget=6000)

def lattice(a, b, w, col, n=4):
    a = V(a); b = V(b); P = []; d = b - a; L = d.length; ax = d.normalized()
    rot = V((0, 0, 1)).rotation_difference(ax).to_euler()
    q = rot.to_matrix(); off = [q @ V((sx * w / 2, sy * w / 2, 0)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for o in off: P.append(cyl(.06, L, loc=a + d / 2 + o, rot=rot, col=col, v=6, rings=2, smooth=False))
    for k in range(n):
        t0 = k / n; t1 = (k + 1) / n
        for i in range(4):
            p0 = a + d * t0 + off[i]; p1 = a + d * t1 + off[(i + 1) % 4]; dd = p1 - p0
            P.append(cyl(.035, dd.length, loc=p0 + dd / 2, rot=V((0, 0, 1)).rotation_difference(dd.normalized()).to_euler(), col=col, v=5, rings=0, smooth=False))
    return P

@prop
def F_Gantry():
    Y = painted(0xd8a020, .3, 3); P = []
    for sx in (-1, 1):
        for sy in (-1, 1): P += [box((.3, .3, 6), (sx * 1.3, sy * 1.3, 3), col=Y, bevel=.03), box((.6, .6, .2), (sx * 1.3, sy * 1.3, .1), col=C(0x5a5a5a, .1))]
    for z in (1.5, 3, 4.5):
        for (a, b) in (((-1.3, -1.3), (1.3, -1.3)), ((1.3, -1.3), (1.3, 1.3)), ((1.3, 1.3), (-1.3, 1.3)), ((-1.3, 1.3), (-1.3, -1.3))):
            pa = V((a[0], a[1], z - 1.5)); pb = V((b[0], b[1], z)); d = pb - pa
            P.append(cyl(.06, d.length, loc=pa + d / 2, rot=V((0, 0, 1)).rotation_difference(d.normalized()).to_euler(), col=Y, v=6, smooth=False, rings=1))
    P.append(box((3.4, 3.4, .2), (0, 0, 6.1), col=C(0x4a4e54, .1, up=0x7a8088), bevel=.03))
    for sx in (-1, 1):
        P.append(box((3.4, .06, .06), (0, sx * 1.65, 7.1), col=Y, bevel=0, step=1)); P.append(box((.06, 3.4, .06), (sx * 1.65, 0, 7.1), col=Y, bevel=0, step=1))
        for t in (-1.6, 0, 1.6): P.append(box((.06, .06, 1), (t, sx * 1.65, 6.7), col=Y, bevel=0, step=0)); P.append(box((.06, .06, 1), (sx * 1.65, t, 6.7), col=Y, bevel=0, step=0))
    P.append(box((1.4, 1.2, 1.1), (.6, .5, 6.75), col=painted(0x5a6a7a, .3, 9), bevel=.05))
    P.append(cyl(.18, .3, loc=(-1.1, -1.1, 7.55), col=G(0xff3a1a, 0xff9a6a, 7.4, 7.7), mat='Glow', v=12)); P.append(cyl(.06, .6, loc=(-1.1, -1.1, 7.1), col=C(0x3a3a3a, .1), v=6))
    for k in range(9): P.append(box((.06, .5, .06), (-2.1, -.9, .35 + k * .65), col=C(0x7a7a7a, .1), bevel=0, step=0))
    P += [box((.06, .06, 6), (-2.1, -1.55 + .4, 3), col=Y, bevel=0), box((.06, .06, 6), (-2.1, -.65, 3), col=Y, bevel=0)]
    join('F_Gantry', P, budget=6000)

@prop
def F_Cooling():   # landmark hyperboloid cooling tower with warning stripes
    prof = [(11 * math.sqrt(1 + ((z - 26) / 15) ** 2) * .62, z) for z in [0, 3, 7, 12, 17, 21, 25, 28, 31, 34, 36]]
    def col(p, n):
        c = hexc(0xb8b4aa) * (1 + .06 * nz(p, .4) + .05 * nz(p, 3))
        c = c.lerp(hexc(0x5a5450), ss(8, 0, p.z) * .4 + ss(.3, 1, nz(V((p.x * .3, p.y * .3, p.z * .05)), 2) * .5 + .5) * .25)   # rain streaks
        if 30.5 < p.z < 32.5 or 33.6 < p.z < 35: c = hexc(0xc0302a)
        return c
    P = [lathe(prof, col=col, seg=40), lathe([(r - .5, z) for r, z in reversed(prof)], col=C(0x2a2826, .05), seg=40)]
    for k in range(16):
        a = k / 16 * TAU; P.append(cyl(.45, 3, loc=(math.cos(a) * prof[0][0] * .98, math.sin(a) * prof[0][0] * .98, 1.5), col=C(0x8a8680, .08), v=8, smooth=False))
    join('F_Cooling', P, ground=True, budget=5000)

@prop
def F_Stack():
    def col(p, n):
        c = hexc(0x8a4a3a) * (1 + .08 * nz(p, 2) + .1 * (math.sin(p.z * 6) > .9))
        if p.z > 13 and int((p.z - 13) / 1.1) % 2 == 0: c = hexc(0xe8e4dc)
        elif p.z > 13: c = hexc(0xc0302a)
        return c.lerp(hexc(0x1a1612), ss(16.2, 17, p.z))
    P = [cyl(1.15, 17, loc=(0, 0, 8.5), r2=.85, v=24, col=col, rings=20), cyl(1.5, 1.2, loc=(0, 0, .6), col=C(0x5a5a5a, .1), v=24, bevel=.05),
         lathe([(.95, 12.0), (1.6, 12.0), (1.6, 12.12), (.95, 12.12)], col=C(0x3a3a3a, .08), seg=24)]
    for k in range(10): P.append(box((.5, .05, .05), (0, -1.2 + k * 0.0, 1.5 + k * 1.1), rot=(0, 0, 0), col=C(0x2a2a2a, .05), bevel=0, step=0)) if False else None
    for k in range(16): P.append(box((.42, .05, .05), (0, -1.12 + k * .009, 1.2 + k * .72), col=C(0x2a2a2a, .05), bevel=0, step=0))
    P += [box((.05, .05, 11.5), (-.22, -1.1, 6.6), col=C(0x2a2a2a, .05), bevel=0), box((.05, .05, 11.5), (.22, -1.1, 6.6), col=C(0x2a2a2a, .05), bevel=0)]
    for a in (0, 2.1, 4.2): P.append(sph(.14, loc=(math.cos(a) * .9, math.sin(a) * .9, 16.6), col=G(0xff2a1a), mat='Glow', sub=1))
    join('F_Stack', [p for p in P if p], budget=5000)

@prop
def F_Barrels():
    P = []; cols = [0xd8a020, 0x2a6aa8, 0xb03a2a, 0xd8a020, 0x4a8a4a]
    spots = [(0, 0, 0), (.66, .15, 0), (.2, .68, 0), (-.5, .45, 0), (.98, -.6, 1)]
    for k, (x, y, lay) in enumerate(spots):
        c = painted(cols[k], .45, k); rot = (R(90), 0, .7) if lay else (0, 0, k)
        z = .3 if lay else .44
        P.append(cyl(.3, .88, loc=(x, y, z), rot=rot, col=c, v=20, rings=4))
        for t in (-.22, .22):
            if lay: P.append(cyl(.315, .05, loc=(x + math.sin(.7) * t * -1, y + math.cos(.7) * t, z), rot=rot, col=c, v=20))
            else: P.append(cyl(.315, .05, loc=(x, y, z + t), col=c, v=20))
    P.append(box((2.6, 2.2, .1), (.2, .1, .05), col=C(0x3a3a3a, .1), bevel=.02))
    join('F_Barrels', P)

@prop
def F_Barrier():
    prof = [(-.38, 0), (.38, 0), (.3, .12), (.14, .3), (.12, .8), (-.12, .8), (-.14, .3), (-.3, .12)]
    def col(p, n):
        if p.z > .45: return hexc(0xf0b818) if math.floor((p.x + p.z) * 1.6) % 2 == 0 else hexc(0x1e1e1e)
        return hexc(0x9a968e) * (1 + .1 * nz(p, 3))
    join('F_Barrier', [extrude(prof, 2.4, col=col, bevel=.02)])

@prop
def F_Machine():
    P = [box((2.6, 1.7, 1.9), (0, 0, .95), col=painted(0x4a6a7a, .3, 1), bevel=.08), box((2.8, 1.9, .14), (0, 0, .07), col=C(0x3a3a3a, .1)),
         box((2.7, 1.8, .12), (0, 0, 1.95), col=C(0x3a4248, .08), bevel=.03)]
    for k in range(6): P.append(box((.05, 1.0, .06), (1.32, 0, .5 + k * .16), col=C(0x1a1e22, .05), bevel=0, step=0))
    P += [cyl(.55, .35, loc=(-.5, 0, 2.15), col=C(0x5a646e, .08), v=20, bevel=.03), cyl(.5, .05, loc=(-.5, 0, 2.34), col=C(0x1a1a1a, .05), v=20)]
    for k in range(5): P.append(box((.9, .06, .02), (-.5, 0, 2.37), rot=(0, 0, k / 5 * math.pi), col=C(0x7a7a7a, .05), bevel=0, step=0))
    P.append(box((.7, .06, .5), (.6, -.87, 1.3), col=C(0x1a1e22, .05), bevel=.02))
    for i, c in enumerate((0x30ff60, 0xffc020, 0xff3020)): P.append(box((.1, .04, .1), (.38 + i * .2, -.9, 1.42), col=G(c), mat='Glow', bevel=0, step=0))
    P.append(tube([(1.0, .5, 1.9), (1.0, .5, 2.6), (1.6, .5, 2.9), (2.2, .5, 2.9), (2.6, .5, 2.4), (2.6, .5, 0)], .14, col=painted(0x9aa4ae, .4, 4), sides=10))
    join('F_Machine', P)

@prop
def F_Crane():   # landmark tower crane
    Y = painted(0xe0a818, .2, 6); P = lattice((0, 0, 0), (0, 0, 22), 1.6, Y, n=11)
    P += lattice((-5, 0, 22.8), (16, 0, 22.8), 1.2, Y, n=10)
    P += [box((2.6, 2.6, 2), (0, 0, 22.8), col=painted(0x3a4a5a, .2), bevel=.05), box((2.6, 2.4, 1.8), (-5.8, 0, 22), col=C(0x6a6a6a, .1), bevel=.05),
          box((1.4, 1.4, 1.4), (1.2, 1.6, 21.4), col=painted(0xd8d4c8, .2, 8), bevel=.05), cyl(.04, 9, loc=(12, 0, 17.8), col=C(0x2a2a2a, .05), v=6),
          box((.8, .5, .6), (12, 0, 13.2), col=hazard(), bevel=.03, step=0), box((4, 4, .6), (0, 0, .3), col=C(0x7a7672, .1), bevel=.05)]
    P += lattice((0, 0, 23.6), (0, 0, 27), .9, Y, n=2)
    P.append(sph(.2, loc=(16, 0, 23.4), col=G(0xff2a1a), mat='Glow', sub=1))
    join('F_Crane', P, budget=7000)

# ======================================================================
#  VOLCANIC CORE
# ======================================================================
BAS = C(0x2a2224, .14, up=0x4a3e3a, upk=.6, sc=2)
def lava_col(p, n): return hexc(0xff3a08).lerp(hexc(0xffd25a), ss(.2, .9, nz(p, 1.8) * .5 + .5))

@prop
def V_Basalt():
    r = rnd(3); P = []; k = 0
    for i in range(-2, 3):
        for j in range(-2, 3):
            x = i * .92 + (j % 2) * .46; y = j * .8; d = math.hypot(x, y)
            if d > 2.2: continue
            h = max(.6, 4.6 - d * 1.6 + r.uniform(-.6, .6))
            P.append(cyl(.47, h, loc=(x, y, h / 2), rot=(r.uniform(-.06, .06), r.uniform(-.06, .06), r.uniform(0, 1)), v=6, col=C(0x2c2426, .12, up=0x5a4a44, upk=.7, sc=2.5, o=k), smooth=False, bevel=.03, rings=max(1, int(h / .5))))
            k += 1
    P.append(cyl(2.6, .1, loc=(0, 0, .03), v=24, col=G(0xff3a08, 0xff8a20), mat='Glow', rings=0))
    join('V_Basalt', P, ground=False, budget=4000)

@prop
def V_LavaPool():
    r = rnd(4); P = []
    for k in range(11):
        a = k / 11 * TAU + r.uniform(-.1, .1); d = 2.4 + r.uniform(-.2, .3)
        P.append(sph(.7, loc=(math.cos(a) * d, math.sin(a) * d, .1), sc=(r.uniform(.9, 1.5), r.uniform(.8, 1.2), r.uniform(.5, .8)), rot=(0, 0, a), col=C(0x2a2224, .15, up=0x4a3a36, o=k), disp=.18, dsc=2.2, dof=k, sub=3))
    P.append(cyl(2.5, .1, loc=(0, 0, .1), v=32, col=lava_col, mat='Glow', rings=0))
    for k in range(4):
        a = r.random() * TAU; d = r.uniform(.3, 1.6)
        P.append(sph(.45, loc=(math.cos(a) * d, math.sin(a) * d, .14), sc=(1.3, 1, .18), col=C(0x1a1414, .12, up=0x3a2a28), disp=.05, dsc=4))
    join('V_LavaPool', P, ground=False, budget=4500)

@prop
def V_Volcano():   # distant landmark
    prof = [(40, 0), (34, 3), (26, 8), (18, 14), (12, 20), (8.5, 25), (7.2, 27), (6, 26.4), (3, 25.5), (0, 25.3)]
    def col(p, n):
        c = hexc(0x2a2022).lerp(hexc(0x4a3632), ss(.4, 1, n.z)) * (1 + .15 * nz(p, .15) + .08 * nz(p, 1))
        return c.lerp(hexc(0x120c0c), ss(18, 27, p.z) * .6)
    P = [lathe(prof, col=col, seg=48, disp=1.6, dsc=.12, rmod=lambda a, z: 1 + .06 * math.sin(a * 5) + .04 * math.sin(a * 11 + z * .2))]
    P.append(cyl(6.2, .4, loc=(0, 0, 25.6), v=24, col=lava_col, mat='Glow', rings=0))
    r = rnd(8)
    for k in range(5):
        a = k / 5 * TAU + r.uniform(-.3, .3); pts = []; rad = []
        for t in range(9):
            tt = t / 8; z = 26 * (1 - tt) + .4; rr = 7 + (38 - 7) * tt ** 1.25 * .82
            aa = a + math.sin(tt * 4 + k) * .12; pts.append((math.cos(aa) * (rr + .4), math.sin(aa) * (rr + .4), z)); rad.append(.9 * (1 - tt * .6))
        P.append(tube(pts, rad, col=lava_col, mat='Glow', sides=6))
    join('V_Volcano', P, budget=7000)

@prop
def V_DeadTree():
    r = rnd(12); P = []
    def char(p, n):
        c = hexc(0x1e1716) * (1 + .2 * nz(p, 3))
        if nz(p, 7) > .45: c = hexc(0xc0400a)
        return c
    trunk = [(0, 0, 0), (.1, 0, 1.2), (-.1, .1, 2.4), (.2, .05, 3.4), (.1, -.1, 4.2)]
    P.append(tube(trunk, [.45, .32, .26, .2, .1], col=char, sides=9))
    for k in range(5):
        z = 1.6 + k * .55; a = k * 2.3; L = 1.6 - k * .2
        P.append(tube([(0, 0, z), (math.cos(a) * L * .5, math.sin(a) * L * .5, z + .4), (math.cos(a + .3) * L, math.sin(a + .3) * L, z + .55 + r.uniform(0, .5))], [.13, .08, .02], col=char, sides=6))
    for k in range(4):
        a = k / 4 * TAU + .3; P.append(tube([(0, 0, .5), (math.cos(a) * .6, math.sin(a) * .6, .15), (math.cos(a) * 1.0, math.sin(a) * 1.0, -.1)], [.18, .12, .05], col=char, sides=6))
    join('V_DeadTree', P, budget=3000)

@prop
def V_Obsidian():
    r = rnd(6); P = []
    def obs(p, n): return hexc(0x14101c).lerp(hexc(0x6a5a8a), ss(.2, .9, abs(n.x * .6 + n.y * .3 + n.z * .7)) * .6)
    for k in range(7):
        a = r.random() * TAU; tilt = r.uniform(.05, .5); d = r.uniform(0, .7)
        ax = V((math.cos(a) * tilt, math.sin(a) * tilt, 1)); h = r.uniform(.8, 2.6)
        P.append(prism((math.cos(a) * d, math.sin(a) * d, -.2), ax, r.uniform(.2, .38), h, h * .4, obs, mat='Kit', sides=5, rot0=r.random()))
    P.append(sph(.9, loc=(0, 0, 0), sc=(1.3, 1.2, .4), col=C(0x2a2224, .12), disp=.12, dsc=2))
    join('V_Obsidian', P)

@prop
def V_MagmaRock():
    r = rnd(7); P = [sph(1.2, loc=(0, 0, .5), sc=(1.4, 1.1, .9), col=C(0x2e2426, .16, up=0x4a3a36), disp=.3, dsc=1.6, sub=3)]
    for k in range(6):
        a = r.random() * TAU; ax = V((math.cos(a) * .6, math.sin(a) * .6, 1)); h = r.uniform(.6, 1.4)
        P.append(prism((math.cos(a) * .7, math.sin(a) * .6, .6), ax, r.uniform(.14, .24), h, h * .45, G(0xff4a0a, 0xffc040, .6, 2.2), sides=6, rot0=a))
    join('V_MagmaRock', P)

@prop
def V_Vent():
    P = [lathe([(1.6, 0), (1.3, .6), (.95, 1.6), (.75, 2.4), (.85, 2.7), (.55, 2.75), (.45, 2.3)], col=C(0x2a2224, .15, up=0x5a4440), seg=20, disp=.12, dsc=2.5),
         cyl(.5, .05, loc=(0, 0, 2.45), col=G(0xff6a10), mat='Glow', v=16)]
    join('V_Vent', P)

# ======================================================================
#  CRYSTAL CAVERN
# ======================================================================
CAVE = C(0x2a3048, .15, up=0x48507a, upk=.6, sc=1.8)
def crystals(name, c0, c1, seed):
    r = rnd(seed); P = [sph(1.2, loc=(0, 0, .2), sc=(1.6, 1.3, .7), col=CAVE, disp=.25, dsc=1.8, sub=3)]
    for k in range(9):
        a = r.random() * TAU; tilt = r.uniform(0, .55) if k else 0; d = r.uniform(.2, 1.0) if k else 0
        h = (3.4 if k == 0 else r.uniform(.8, 2.4)); ax = V((math.cos(a) * tilt, math.sin(a) * tilt, 1))
        P.append(prism((math.cos(a) * d, math.sin(a) * d, .3), ax, .45 if k == 0 else r.uniform(.15, .32), h, h * .35, G(c0, c1, 0, 3.5), sides=6, rot0=a))
    join(name, P)
@prop
def C_CrystalsA(): crystals('C_CrystalsA', 0x1a7ae0, 0xb8f6ff, 1)
@prop
def C_CrystalsB(): crystals('C_CrystalsB', 0x7a3ae0, 0xf0c8ff, 2)

@prop
def C_Stalagmites():
    r = rnd(4); P = []
    for k in range(6):
        a = r.random() * TAU; d = r.uniform(0, 1.3) if k else 0; h = r.uniform(1.2, 3.6) if k else 4.2
        def col(p, n, h=h): return hexc(0x2e3450).lerp(hexc(0x7a86b0), ss(0, h, p.z) * .55) * (1 + .1 * math.sin(p.z * 9))
        P.append(lathe([(h * .2, 0), (h * .15, h * .3), (h * .08, h * .7), (h * .02, h), (0, h * 1.02)], loc=(math.cos(a) * d, math.sin(a) * d, 0), col=col, seg=12, disp=.06, dsc=3, dof=k))
    join('C_Stalagmites', P)

@prop
def C_MineFrame():
    W = C(0x6a4a2a, .14, sc=3); P = []
    for sx in (-1, 1):
        P.append(box((.32, .32, 3.4), (sx * 1.9, 0, 1.7), rot=(0, sx * R(-4), 0), col=W, bevel=.03))
        P.append(box((.2, .2, 1.1), (sx * 1.6, 0, 2.95), rot=(0, sx * R(45), 0), col=W, bevel=.02))
    P.append(box((4.6, .36, .34), (0, 0, 3.45), col=W, bevel=.03))
    for sy in (-1, 1): P.append(box((.08, 7, .1), (sy * .62, 0, .14), col=C(0x6a6a72, .08, up=0xa8a8b0)))
    for k in range(7): P.append(box((1.8, .22, .1), (0, -3 + k, .05), col=C(0x4a3420, .12), bevel=.01, step=0))
    P += [cyl(.015, .5, loc=(.8, 0, 3.0), col=C(0x2a2a2a, .05), v=4), box((.24, .24, .3), (.8, 0, 2.62), col=C(0x2a2a2a, .05), bevel=.02, step=0), sph(.11, loc=(.8, 0, 2.62), col=G(0xffd080), mat='Glow', sub=1)]
    join('C_MineFrame', P)

@prop
def C_MineCart():
    P = [extrude([(-.6, .25), (.6, .25), (.75, 1.0), (-.75, 1.0)], 1.5, col=painted(0x6a5a4a, .55, 2), bevel=.02)]
    for sx in (-.5, .5):
        for sy in (-.58, .58): P.append(cyl(.24, .1, loc=(sx, sy, .24), rot=(R(90), 0, 0), col=C(0x2a2a2a, .08), v=14, bevel=.02))
    r = rnd(3)
    for k in range(5):
        a = r.random() * TAU; P.append(prism((r.uniform(-.4, .4), r.uniform(-.3, .3), .8), (math.cos(a) * .4, math.sin(a) * .4, 1), .14, r.uniform(.4, .7), .2, G(0x1a9ae0, 0xc8faff, .8, 1.6)))
    for sy in (-1, 1): P.append(box((3.4, .08, .1), (0, sy * .58, .05), col=C(0x6a6a72, .08)))
    join('C_MineCart', P)

@prop
def C_Mushrooms():
    r = rnd(8); P = []
    for k in range(5):
        a = k * 1.3; d = 0 if k == 0 else r.uniform(.5, 1.1); h = 2.6 if k == 0 else r.uniform(.8, 1.8); x, y = math.cos(a) * d, math.sin(a) * d
        lean = (math.cos(a) * .25 * d, math.sin(a) * .25 * d)
        top = (x + lean[0], y + lean[1], h)
        P.append(tube([(x, y, 0), (x + lean[0] * .4, y + lean[1] * .4, h * .5), top], [.13 * h / 2, .09 * h / 2 + .02, .07 * h / 2 + .02], col=G(0xb8c8d0, 0xe8f0f0, 0, h), sides=8))
        cr = .35 + h * .22
        P.append(sph(cr, loc=top, sc=(1, 1, .45), col=lambda p, n: hexc(0x2ad8c8).lerp(hexc(0xc8fff4), ss(.4, 1, n.z)) if nz(p, 5) < .35 else hexc(0xffffff), mat='Glow', sub=2))
    join('C_Mushrooms', P)

@prop
def C_Geode():
    r = rnd(9); P = [lathe([(1.4, 0), (1.5, .5), (1.3, 1.1), (.9, 1.5), (.7, 1.45), (.95, 1.1), (1.0, .6), (.7, .35), (0, .3)], col=CAVE, seg=20, disp=.15, dsc=2)]
    for k in range(12):
        a = r.random() * TAU; d = r.uniform(.3, .8)
        P.append(prism((math.cos(a) * d, math.sin(a) * d, .3), (-math.cos(a) * .5, -math.sin(a) * .5, 1), .16, r.uniform(.5, .95), .2, G(0x9a3ae0, 0xffc8ff, .3, 1.4)))
    join('C_Geode', P)

# ---- hero pieces (chunky strata rock + split-facet gems) ----
CAVE_TONES = (0x2a3048, 0x333b5a, 0x262b42)

@prop_late
def C_GiantSpire():   # far landmark: a stepped rock mesa with huge faceted glowing spires leaning out of it (tallest ~14 m)
    P = []
    glow = [((0, 0, 5), 0x5af0ff, 7.5, .3), ((2.2, .9, 4), 0xb070ff, 4.5, .25), ((-2.4, -2.2, 1.6), 0xff7ad8, 2.5, .2)]
    rock = lambda k: glow_tint(cave_rock(CAVE_TONES[k % 3], 0x4c5888, k), glow)
    for k, (w, d, z0, z1, top, cx, cy, rz) in enumerate(((10.6, 9.0, 0, 1.4, .93, 0, 0, 0), (7.2, 5.6, 1.25, 2.6, .88, -.5, .9, .7), (4.6, 3.8, 2.45, 3.5, .8, .3, .4, -.5))):
        P.append(slab(outline(w, d, 11 - k * 2, .55, 700 + k, cx, cy, rr=.55), z0, z1, rock(k), top=top, rot=(0, 0, rz), bevel=.2, seg=1))
    for k, (x, y, w, h, z0) in enumerate(((-2.6, 1.7, 1.5, 2.3, 2.0), (2.5, -.2, 1.2, 1.7, 1.9), (3.6, 2.4, 1.3, 1.4, .9), (-3.9, -1.4, 1.4, 1.3, .9))):   # rock fins between the spires
        P.append(slab(outline(w, w * .8, 7, .15, 730 + k, x, y, rr=.5), z0, z0 + h, rock(k + 2), top=.45, rot=(0, 0, k * 1.1), bevel=.12, seg=1))
    for k, (a, rad, s) in enumerate(((.3, 5.6, 1.5), (1.4, 5.4, 1.1), (2.6, 5.7, 1.7), (3.7, 5.3, 1.2), (4.6, 5.6, 1.4), (5.6, 5.2, 1.0))):   # boulders round the foot
        x, y = math.cos(a) * rad, math.sin(a) * rad * .9
        P.append(slab(outline(s * 1.3, s, 8, .14, 720 + k, x, y, rr=.8), 0, s * .55, rock(k + 1), top=.62, bevel=.12, seg=1))
    for base, ax, r_, h, tip, pal, sd in (((0, 0, 2.75), (.04, .02, 1), 1.3, 8.6, 2.9, GEM_CYAN, 1),     # the big one
                                         ((1.45, .55, 2.45), (.34, .12, 1), .95, 6.2, 2.2, GEM_VIOLET, 2),
                                         ((-1.35, .35, 2.45), (-.3, .05, 1), 1.02, 7.0, 2.4, GEM_CYAN, 3),
                                         ((.35, -1.2, 2.3), (.08, -.36, 1), .76, 4.3, 1.6, GEM_CYAN, 4),
                                         ((-.45, 1.35, 2.35), (-.1, .38, 1), .82, 5.1, 1.9, GEM_VIOLET, 5)):
        P.append(gem(base, ax, r_, h, tip, *pal, sides=6, rot0=sd * .7))
    for c, d, n, s, pal, sd in (((2.7, -2.0, 1.2), (.6, -.5, 1), 5, 2.6, GEM_CYAN, 11), ((-3.1, -1.2, 1.2), (-.6, -.4, 1), 4, 2.2, GEM_VIOLET, 12),
                                ((-1.6, -3.0, 1.15), (-.2, -.7, 1), 3, 1.6, GEM_PINK, 13), ((3.4, 2.0, 1.2), (.6, .3, 1), 3, 1.9, GEM_CYAN, 14),
                                ((1.2, -1.6, 2.4), (.3, -.6, 1), 3, 1.5, GEM_VIOLET, 15), ((-2.0, 1.2, 2.4), (-.4, .3, 1), 3, 1.7, GEM_CYAN, 16),
                                ((5.3, -1.0, .45), (.5, -.2, 1), 3, 1.4, GEM_CYAN, 17), ((-4.6, 2.9, .4), (-.4, .3, 1), 2, 1.2, GEM_PINK, 18)):
        P += gems(c, d, n, s, pal, sd)
    join('C_GiantSpire', P, budget=6000)

@prop_late
def C_CrystalWall():   # cliff chunk ~8 m wide (X) x 4.5 m tall x 3 m deep; front (-Y) faces the path. Chunky strata, crystals breaking out
    P = []
    cl = [((-2.6, -.6, 1.25), (-.75, -.5, 1), 6, 2.7, GEM_CYAN, 0x5af0ff, 31), ((1.1, -.3, 2.75), (.55, -.45, 1), 5, 2.3, GEM_VIOLET, 0xb070ff, 32),
          ((3.1, -1.0, .45), (.9, -.45, .7), 5, 1.9, GEM_CYAN, 0x5af0ff, 33), ((-1.7, .4, 4.0), (.2, -.3, 1), 5, 2.3, GEM_VIOLET, 0xb070ff, 34),
          ((.3, -1.3, .4), (.1, -.6, 1), 3, 1.1, GEM_PINK, 0xff7ad8, 35)]
    glow = [(V(c) + V(d).normalized() * .9, hx, 3.0, .32) for c, d, n, s, pal, hx, sd in cl]
    rock = lambda k: glow_tint(cave_rock(CAVE_TONES[k % 3], 0x4c5888, k), glow)
    rr = random.Random(80)
    layers = ((8.4, 3.2, 0., 1.0, 0., 0.), (8.0, 2.8, .85, 1.85, .25, .02), (8.3, 3.0, 1.7, 2.75, .05, -.025), (7.6, 2.5, 2.6, 3.6, .35, .02))
    for k, (w, d, z0, z1, cy, tilt) in enumerate(layers):   # each stratum is two blocks with a vertical joint, set back by different amounts
        xs = rr.uniform(-1.6, 1.6); edges = (-w / 2, xs + .15), (xs - .15, w / 2)
        for j, (a, b) in enumerate(edges):
            bw = b - a; dy = rr.uniform(-.22, .22) if k else 0
            P.append(slab(outline(bw, d, max(6, int(bw * 1.7)), .18, 800 + k * 2 + j, (a + b) / 2, cy + dy, rr=.32), z0, z1, rock(k + j), top=.96, rot=(0, tilt * (1 if j else -1), 0), bevel=.13, seg=1))
    for k, (cx, w, z1, cy) in enumerate(((-2.2, 3.6, 4.5, .4), (.8, 3.0, 4.05, .5), (2.95, 2.1, 4.35, .3))):   # broken top: three blocks of different heights
        P.append(slab(outline(w, 2.3, 11, .18, 810 + k, cx, cy, rr=.4), 3.45, z1, rock(k + 4), top=.88, bevel=.13, seg=1))
    for k, (x, y, s) in enumerate(((-3.3, -2.05, .9), (-.9, -2.1, .6), (1.7, -2.15, .75), (3.6, -1.9, .55))):   # fallen chunks
        P.append(slab(outline(s * 1.3, s, 7, .1, 820 + k, x, y, rr=.6), 0, s * .55, rock(k + 2), top=.7, bevel=.08, seg=1))
    for c, d, n, s, pal, hx, sd in cl: P += gems(c, d, n, s, pal, sd, spread=.55)
    join('C_CrystalWall', P, budget=5000)

@prop_late
def C_Lantern():   # miner's lantern post ~2.8 m: the rhythm beat along the cave path edge (lantern hangs on +X)
    lx, lz = .84, 1.86
    warm = [((lx, 0, lz), 0xffc46a, 1.7, .32)]
    W = glow_tint(tone(0x6e4a2c, .05, top=0x8a6440, sc=2), warm); I = glow_tint(tone(0x2c2c36, .04, top=0x4a4a58), warm); BR = glow_tint(tone(0xb8863a, .05, top=0xf0c878), warm)
    P = [box((.3, .3, 2.8), (0, 0, 1.4), col=W, bevel=.05, seg=1, step=.9),
         cyl(.25, .14, loc=(0, 0, 2.87), r2=.07, v=4, rot=(0, 0, R(45)), col=I, smooth=False),
         box((1.16, .22, .24), (.42, 0, 2.6), col=W, bevel=.04, step=0),
         beam((.1, 0, 1.95), (.64, 0, 2.52), .14, W, bevel=.025),
         box((.35, .35, .08), (0, 0, .5), col=I, bevel=.015, seg=1, step=0), box((.35, .35, .08), (0, 0, 2.3), col=I, bevel=.015, seg=1, step=0),
         box((.1, .26, .1), (lx, 0, 2.53), col=I, bevel=.01, seg=1, step=0)]
    P.append(tube([(lx + math.cos(a) * .05, 0, 2.42 + math.sin(a) * .075) for a in (k / 10 * TAU for k in range(10))], .016, col=I, closed=True, sides=5))   # chain links
    P.append(tube([(lx, math.cos(a) * .05, 2.29 + math.sin(a) * .075) for a in (k / 10 * TAU for k in range(10))], .016, col=I, closed=True, sides=5))
    P.append(tube([(lx + math.cos(a) * .1, 0, 2.12 + math.sin(a) * .1) for a in (k / 10 * math.pi for k in range(11))], .016, col=I, sides=5))   # bail
    P += [cyl(.21, .17, loc=(lx, 0, 2.13), r2=.06, v=8, col=I, smooth=False),
          cyl(.23, .05, loc=(lx, 0, 2.04), v=8, col=BR, smooth=False, bevel=.01),
          cyl(.165, .4, loc=(lx, 0, 1.82), v=8, col=G(0xffa040, 0xfff2c4, 1.62, 2.02), mat='Glow', smooth=False, rings=1),
          cyl(.21, .06, loc=(lx, 0, 1.6), v=8, col=BR, smooth=False, bevel=.01),
          cyl(.09, .1, loc=(lx, 0, 1.52), r2=.03, v=8, col=I, smooth=False)]
    for k in range(4):
        a = k / 4 * TAU; P.append(box((.04, .04, .42), (lx + math.cos(a) * .172, math.sin(a) * .172, 1.82), col=I, bevel=0, step=0))
    rk = glow_tint(cave_rock(o=4), [((-.25, -.25, .5), 0x5af0ff, 1.0, .3)])
    for k, (x, y, s, sx) in enumerate(((.3, -.22, .26, 1.3), (-.26, .24, .22, 1.2), (-.3, -.28, .3, 1.1), (.15, .3, .18, 1.4))):
        P.append(pebble(x, y, s * 1.7, 440 + k, rk))
    P += [grounded(g) for g in gems((-.33, -.3, .08), (-.4, -.35, 1), 3, .9, GEM_CYAN, 41, spread=.5)]
    join('C_Lantern', P, budget=2500)

@prop_late
def C_GlowPool():   # shallow pool ~3.5 m across: a ring of rounded rim stones around a flat glowing turquoise surface
    r = random.Random(41); P = []
    tq = [((0, 0, .35), 0x3ae8d8, 2.2, .32)]
    P.append(lathe([(1.9, 0), (1.8, .1), (1.5, .17), (.8, .19), (0, .19)], col=cave_rock(0x1c2034, 0x262c48, 3), seg=24, smooth=False))
    def water(p, n):
        d = math.hypot(p.x, p.y)
        c = hexc(0x1486a2).lerp(hexc(0x2ee2d2), ss(1.55, 1.1, d)).lerp(hexc(0xb8fff4), ss(.7, 0, d) * .8)
        return c + hexc(0x70fff0) * (.3 * max(0, 1 - abs(d - .95) / .13))
    P.append(lathe([(0, .21), (1.62, .21), (1.62, .29), (1.4, .29), (1.2, .29), (1.07, .29), (.95, .29), (.83, .29), (.55, .29), (.25, .29), (0, .29)], col=water, mat='Glow', seg=32))
    rk = lambda o: glow_tint(cave_rock(CAVE_TONES[o % 3], 0x55609a, o), tq)
    n = 11
    for k in range(n):
        a = k / n * TAU + r.uniform(-.08, .08); d = r.uniform(1.62, 1.74); s = r.uniform(.36, .48)
        P.append(grounded(sph(s, loc=(math.cos(a) * d, math.sin(a) * d, s * .32), sc=(1.4, 1, .82), rot=(0, 0, a + math.pi / 2 + r.uniform(-.2, .2)), col=rk(k), sub=2)))
    for k in range(6):   # a few smaller stones bedded around the outside
        a = r.random() * TAU; d = r.uniform(2.0, 2.2); s = r.uniform(.18, .26)
        P.append(grounded(sph(s, loc=(math.cos(a) * d, math.sin(a) * d, s * .2), sc=(1.3, 1, .75), rot=(0, 0, a), col=rk(k + 3), sub=2)))
    P += gems((1.3, .95, .3), (.5, .4, 1), 3, .95, GEM_CYAN, 51)
    P += gems((-1.4, -.85, .3), (-.5, -.35, 1), 3, .75, GEM_VIOLET, 52)
    P += gems((-.35, 1.66, .38), (-.1, .4, 1), 1, .45, GEM_PINK, 53)
    join('C_GlowPool', P, budget=5000)

@prop_late
def C_Glowcap():   # tall glowing mushroom cluster: one ~3 m glowcap and two smaller ones
    P = []
    for i, (x, y, h, cr, lean, az, nsp) in enumerate(((0, 0, 2.3, 1.3, .12, 2.3, 14), (1.3, .5, 1.35, .78, .3, .35, 8), (-.95, .78, .85, .52, .36, 2.8, 5))):
        dx, dy = math.cos(az) * lean * h, math.sin(az) * lean * h; top = V((x + dx, y + dy, h))
        pts = [(x, y, 0), (x + dx * .12, y + dy * .12, h * .3), (x + dx * .5, y + dy * .5, h * .68), tuple(top)]
        stem = lambda p, n, h=h: hexc(0xe6e8da).lerp(hexc(0x8a90b4), ss(h * .5, 0, p.z) * .5).lerp(hexc(0x9af2e6), ss(h * .7, h, p.z) * .4)
        P.append(grounded(tube(pts, [cr * .36, cr * .25, cr * .21, cr * .2], col=stem, sides=12)))
        tdir = (top - V(pts[2])).normalized(); eu = V((0, 0, 1)).rotation_difference(tdir).to_euler(); M = Matrix.LocRotScale(top, eu, None); Mi = M.inverted()
        def capc(p, n):
            c = hexc(0x40307e).lerp(hexc(0x7c64cc), ss(.1, .95, n.z) * .7)
            return c + hexc(0x40e8d8) * (ss(.3, -.3, n.z) * .5)
        dome = [(cr, -.1), (cr * 1.07, .03), (cr * .98, cr * .25), (cr * .8, cr * .47), (cr * .5, cr * .63), (cr * .18, cr * .7), (0, cr * .71)]
        P.append(lathe(dome, loc=top, rot=eu, col=capc, seg=28))
        def gill(p, n, Mi=Mi, cr=cr):
            lp = Mi @ p; a = math.atan2(lp.y, lp.x); d = math.hypot(lp.x, lp.y) / cr
            return hexc(0x6afff0).lerp(hexc(0x149ea6), (.5 + .5 * math.cos(a * 14)) * .6 * ss(.15, .6, d)).lerp(hexc(0xd0fff8), ss(.35, 0, d) * .6)
        P.append(lathe([(cr * 1.0, -.09), (cr * .86, -.1 - cr * .12), (cr * .56, -.05 - cr * .2), (cr * .26, -.04 - cr * .24), (0, -.04 - cr * .25)], loc=top, rot=eu, col=gill, mat='Glow', seg=28))
        rr = random.Random(60 + i)
        for k in range(nsp):   # glowing spots sitting on the dome
            j = rr.choice((1, 2, 2, 3, 3, 4)); t = rr.uniform(.15, .85); a = (k + rr.uniform(-.3, .3)) / nsp * TAU * 2.618
            (r0, z0), (r1, z1) = dome[j], dome[j + 1]; rad, zz = r0 + (r1 - r0) * t, z0 + (z1 - z0) * t
            ln = math.hypot(r1 - r0, z1 - z0); nr, nzz = (z1 - z0) / ln, -(r1 - r0) / ln
            lp = V((math.cos(a) * rad, math.sin(a) * rad, zz)); lnrm = V((math.cos(a) * nr, math.sin(a) * nr, nzz))
            wp = M @ lp; wn = (M.to_3x3() @ lnrm).normalized(); s = cr * rr.uniform(.05, .11)
            P.append(cyl(s, .05, loc=wp, r2=s * .7, v=10, rot=V((0, 0, 1)).rotation_difference(wn).to_euler(), col=G(0xc8fff6), mat='Glow', rings=1))
    for k, (x, y, h) in enumerate(((.7, -.75, .32), (.95, -.45, .22), (-.6, -.7, .26))):   # little buttons at the foot
        P += [cyl(.045, h, loc=(x, y, h / 2), col=G(0xe6e8da, 0xb8f4ec, 0, h), v=8, rings=1), sph(.1 + h * .1, loc=(x, y, h), sc=(1, 1, .5), col=G(0x7afff0, 0xc8fff8, h - .05, h + .05), mat='Glow', sub=1)]
    rk = glow_tint(cave_rock(o=7), [((0, 0, 1.5), 0x40e8d8, 2.5, .3)])
    for k, (x, y, s) in enumerate(((.55, -.35, .3), (-.5, -.35, .22), (.1, .75, .26))):
        P.append(pebble(x, y, s * 1.8, 470 + k, rk))
    join('C_Glowcap', P, budget=4000)

@prop_late
def C_Rails():   # broken mine-rail section ~5 m along Y (three.js Z): sleepers, two rails, the +Y end bent / snapped up, loose sleepers
    r = random.Random(23); P = []
    WD = lambda o: tone(0x5e4028, .06, top=0x7a5a3a, o=o, sc=2)
    steel = lambda p, n: hexc(0x50545e).lerp(hexc(0x7a4a2e), ss(.05, .55, nz(p, 1.1, 5)) * .55).lerp(hexc(0xc8ccd4), ss(.7, .95, n.z) * .85)
    IR = tone(0x2a2a30, .04)
    RP = [(-.07, 0), (.07, 0), (.07, .022), (.02, .036), (.018, .095), (.036, .1), (.036, .14), (-.036, .14), (-.036, .1), (-.018, .095), (-.02, .036), (-.07, .022)]
    P.append(extrude([(-1.3, 0), (1.3, 0), (1.05, .1), (-1.05, .1)], 5.6, rot=(0, 0, R(90)), col=tone(0x353b4e, .06, top=0x4a5270), bevel=.03, cuts=6))   # ballast bed
    for k in range(8):
        y = -2.45 + k * .7
        if k <= 4: P.append(box((1.9, .26, .15), (r.uniform(-.06, .06), y, .175), rot=(0, 0, r.uniform(-.05, .05)), col=WD(k), bevel=.03, seg=1, step=0))
        elif k == 5: P.append(box((1.9, .26, .15), (0, y, .28), rot=(0, R(6), .08), col=WD(k), bevel=.03, seg=1, step=0))
        elif k == 7: P.append(box((.95, .26, .15), (.5, y, .175), rot=(0, 0, .12), col=WD(k), bevel=.03, seg=1, step=0))
        if k <= 4:
            for sx in (-.6, .6):
                P.append(box((.26, .2, .025), (sx, y, .262), col=IR, bevel=0, step=0))
    left = [(-.6, -2.8, .25), (-.6, -1.4, .25), (-.6, 0, .25), (-.6, .7, .25), (-.6, .95, .3), (-.6, 1.2, .43), (-.6, 1.5, .62), (-.6, 1.8, .9), (-.6, 2.04, 1.25), (-.6, 2.18, 1.6), (-.6, 2.22, 1.9)]
    right = [(.6, -2.8, .25), (.6, -1.4, .25), (.6, 0, .25), (.6, 1.4, .25), (.6, 1.62, .29), (.6, 1.78, .37)]
    P += [sweep(left, RP, steel), sweep(right, RP, steel)]
    P += xform([sweep([(0, -.48, 0), (0, .48, 0)], RP, steel)], Matrix.Translation((1.75, 2.15, 0)) @ Matrix.Rotation(.55, 4, 'Z'))   # snapped-off piece
    P.append(box((1.9, .26, .15), (-1.8, 1.55, .075), rot=(0, 0, .62), col=WD(11), bevel=.03, seg=1, step=0))   # loose sleepers
    P.append(box((1.9, .26, .15), (1.85, -1.3, .075), rot=(0, 0, 1.38), col=WD(12), bevel=.03, seg=1, step=0))
    for k in range(9):   # ballast stones spilling off the bed
        sd = k % 2 * 2 - 1; x = sd * r.uniform(1.05, 1.5); y = r.uniform(-2.6, 2.4); s = r.uniform(.1, .17)
        P.append(pebble(x, y, s * 1.8, 490 + k, cave_rock(CAVE_TONES[k % 3], 0x4c5888, k)))
    P += [grounded(g) for g in gems((-.05, 1.75, .06), (.1, -.25, 1), 3, .6, GEM_CYAN, 61)]
    P += [grounded(g) for g in gems((1.3, -2.2, .02), (.4, -.2, 1), 2, .42, GEM_VIOLET, 62)]
    join('C_Rails', P, budget=3500)

# ======================================================================
#  FROST
# ======================================================================
SNOW = 0xf4faff
def snowy(base, var=.12, k=.45, o=0.): return C(base, var, up=SNOW, upk=k, sc=2, o=o)
def ice(p, n): return hexc(0x6ab4e0).lerp(hexc(0xe8fbff), ss(-.2, .9, n.z * .5 + nz(p, 2) * .4 + .3))

@prop
def S_IceSpikes():
    r = rnd(5); P = []
    for k in range(8):
        a = r.random() * TAU; tilt = r.uniform(.05, .5) if k else 0; d = r.uniform(.2, 1.1) if k else 0; h = r.uniform(1, 3) if k else 4
        P.append(prism((math.cos(a) * d, math.sin(a) * d, -.1), (math.cos(a) * tilt, math.sin(a) * tilt, 1), r.uniform(.2, .4) if k else .5, h, h * .5, ice, mat='Kit', sides=5, rot0=a))
    P.append(sph(1.1, sc=(1.5, 1.3, .35), col=C(SNOW, .04), disp=.08, dsc=3))
    join('S_IceSpikes', P)

@prop
def S_Lantern():
    W = snowy(0x5a3a22, .14, .55)
    P = [box((.22, .22, 2.8), (0, 0, 1.4), col=W, bevel=.03), box((.9, .16, .16), (.35, 0, 2.6), col=W, bevel=.02), cyl(.02, .3, loc=(.7, 0, 2.38), col=C(0x2a2a2a, .05), v=4),
         box((.34, .34, .06), (.7, 0, 2.2), col=C(0x2a2a2a, .05), step=0), box((.28, .28, .36), (.7, 0, 1.99), col=G(0xffc060, 0xfff0b0, 1.8, 2.2), mat='Glow', step=0),
         box((.34, .34, .06), (.7, 0, 1.78), col=C(0x2a2a2a, .05), step=0), cyl(.25, .2, loc=(.7, 0, 2.31), r2=0, v=4, rot=(0, 0, R(45)), col=snowy(0x2a2a2a, .05, .4), smooth=False),
         sph(.2, loc=(0, 0, 2.86), sc=(1.1, 1.1, .5), col=C(SNOW, .03)), box((.95, .2, .07), (.35, 0, 2.71), col=C(SNOW, .03), bevel=.03, step=0),
         sph(.5, sc=(1.4, 1.4, .4), col=C(SNOW, .04), disp=.05, dsc=3)]
    join('S_Lantern', P)

@prop
def S_Log():
    r = rnd(6); bark = lambda p, n: (hexc(SNOW) if n.z > .45 and nz(p, 2) > -.4 else hexc(0x4a3020) * (1 + .25 * math.sin(math.atan2(p.y, p.z) * 14 + nz(p, 3) * 2)))
    P = [tube([(-2.2, 0, .45), (0, .1, .5), (2.2, 0, .42)], .45, col=bark, sides=14)]
    for x in (-2.2, 2.2): P.append(cyl(.44, .04, loc=(x, 0, .45), rot=(0, R(90), 0), col=lambda p, n: hexc(0xc89a62).lerp(hexc(0x8a5a32), (math.sin(math.hypot(p.y, p.z - .45) * 40) + 1) / 2 * .5), v=16))
    for k in range(9):
        x = r.uniform(-1.9, 1.9); h = r.uniform(.15, .35); P.append(cyl(.05, h, loc=(x, r.choice((-.3, .3)), .12), r2=0, rot=(R(180), 0, 0), v=5, col=ice, smooth=False))
    P.append(tube([(-2, 0, .82), (0, .1, .9), (2, 0, .8)], [.18, .22, .15], col=C(SNOW, .03), sides=8))
    join('S_Log', P)

@prop
def S_Cabin():
    L = C(0x6a4428, .12, sc=2); P = []
    for k in range(8): P.append(cyl(.19, 4.6, loc=(0, -1.6, .2 + k * .36), rot=(0, R(90), 0), col=L, v=8, rings=4)); P.append(cyl(.19, 4.6, loc=(0, 1.6, .2 + k * .36), rot=(0, R(90), 0), col=L, v=8, rings=4))
    for k in range(8): P.append(cyl(.19, 3.6, loc=(-2.1, 0, .38 + k * .36), rot=(R(90), 0, 0), col=L, v=8, rings=4)); P.append(cyl(.19, 3.6, loc=(2.1, 0, .38 + k * .36), rot=(R(90), 0, 0), col=L, v=8, rings=4))
    P.append(extrude([(-2.4, 0), (2.4, 0), (0, 1.9)], 5.4, loc=(0, 0, 3.0), rot=(0, 0, 0), col=lambda p, n: hexc(SNOW) * (1 - .05 * nz(p, 2)) if n.z > .3 else hexc(0x4a3020), bevel=.05))
    P += [box((1.6, .1, 1.0), (-.9, -1.82, 1.5), col=G(0xffb050, 0xffe0a0, 1, 2), mat='Glow', step=0), box((1.8, .14, .14), (-.9, -1.86, 2.05), col=C(0x3a2414, .1), step=0),
          box((.9, .1, 1.8), (1.1, -1.82, .9), col=C(0x4a2e18, .1), step=0), box((.6, .6, 2.2), (1.4, .8, 4.6), col=C(0x7a6a62, .14, up=SNOW, upk=.6), bevel=.05),
          sph(2.2, loc=(0, 0, 0), sc=(1.6, 1.3, .2), col=C(SNOW, .03), disp=.08, dsc=2)]
    join('S_Cabin', P, budget=5000)

@prop
def S_Snowman():
    sn = C(SNOW, .03)
    P = [sph(.62, loc=(0, 0, .55), col=sn, sub=3), sph(.45, loc=(0, 0, 1.4), col=sn, sub=3), sph(.32, loc=(0, 0, 2.0), col=sn, sub=3),
         cyl(.06, .42, loc=(0, -.48, 2.0), r2=0, rot=(R(90), 0, 0), col=C(0xf07a1a, .05), v=8),
         sph(.05, loc=(-.12, -.28, 2.1), col=C(0x111111, 0), sub=1), sph(.05, loc=(.12, -.28, 2.1), col=C(0x111111, 0), sub=1),
         tube([(math.cos(a) * .36, math.sin(a) * .36, 1.72) for a in (k / 18 * TAU for k in range(18))], .08, col=C(0xc02a2a, .1), closed=True),
         cyl(.3, .45, loc=(0, 0, 2.48), col=C(0x1a1a22, .05), v=16), cyl(.42, .05, loc=(0, 0, 2.27), col=C(0x1a1a22, .05), v=16),
         tube([(.4, 0, 1.45), (.75, 0, 1.7), (1.0, .05, 1.95)], [.04, .03, .015], col=C(0x4a3020, .1), sides=5), tube([(-.4, 0, 1.45), (-.75, 0, 1.6), (-1.0, .05, 1.9)], [.04, .03, .015], col=C(0x4a3020, .1), sides=5)]
    for z in (1.3, 1.5): P.append(sph(.04, loc=(0, -.44, z), col=C(0x111111, 0), sub=1))
    join('S_Snowman', P)

@prop
def S_Mountain():   # distant landmark
    def col(p, n): return hexc(0x5a6e88).lerp(hexc(0x8aa0b8), ss(0, 1, n.z)).lerp(hexc(SNOW), ss(14, 19, p.z + nz(p, .2) * 4) * ss(.15, .5, n.z))
    prof = [(34, 0), (28, 4), (20, 10), (13, 17), (7, 24), (3, 29), (0, 31)]
    join('S_Mountain', [lathe(prof, col=col, seg=40, disp=2.5, dsc=.1, rmod=lambda a, z: 1 + .2 * math.sin(a * 3 + z * .05) + .1 * math.sin(a * 7))], budget=5000)

@prop
def S_Drift():
    join('S_Drift', [sph(1, sc=(1.6, .9, .45), col=C(SNOW, .04, low=0xc8dcec, lowh=.3), disp=.12, dsc=1.8, sub=3)])

# ======================================================================
#  MARSH
# ======================================================================
BARK = C(0x3e3424, .16, up=0x4e6a2a, upk=.5, sc=3)
@prop
def M_Mangrove():
    r = rnd(4); P = []
    trunk = [(0, 0, 1.5), (.2, .1, 3), (-.1, .2, 4.6), (.2, 0, 6.2)]
    P.append(tube(trunk, [.45, .38, .3, .2], col=BARK, sides=10))
    for k in range(7):
        a = k / 7 * TAU + r.uniform(-.2, .2); d = r.uniform(1.6, 2.4)
        P.append(tube([(0, 0, 2.0), (math.cos(a) * d * .45, math.sin(a) * d * .45, 2.2), (math.cos(a) * d * .85, math.sin(a) * d * .85, 1.0), (math.cos(a) * d, math.sin(a) * d, -.2)], [.22, .17, .12, .09], col=BARK, sides=7))
    for k in range(5):
        a = k * 1.4; L = r.uniform(1.6, 2.6); z = 4 + k * .45
        end = (math.cos(a) * L, math.sin(a) * L, z + r.uniform(.6, 1.2))
        P.append(tube([(0, 0, z), (math.cos(a) * L * .5, math.sin(a) * L * .5, z + .5), end], [.18, .11, .05], col=BARK, sides=6))
        P.append(sph(1.2, loc=end, sc=(1.3, 1.3, .65), col=C(0x2e5a2a, .18, up=0x5a8a3a, upk=.4, sc=1.5, o=k), disp=.3, dsc=1.6, dof=k, sub=3))
        for m in range(4):   # hanging moss
            ma = r.random() * TAU; mx, my = end[0] + math.cos(ma) * .9, end[1] + math.sin(ma) * .9; h = r.uniform(.9, 1.8)
            P.append(cyl(.07, h, loc=(mx, my, end[2] - .3 - h / 2), r2=.01, rot=(R(180), 0, 0), v=4, col=G(0x9aaa5a, 0x6a7a3a, end[2] - h, end[2]), smooth=False))
    P.append(sph(1.3, loc=(0, 0, 6.5), sc=(1.6, 1.6, .7), col=C(0x2e5a2a, .18, up=0x5a8a3a, upk=.4, sc=1.5, o=9), disp=.35, dsc=1.5, sub=3))
    join('M_Mangrove', P, budget=6000)

@prop
def M_Cattails():
    r = rnd(3); P = []
    for k in range(11):
        a = r.random() * TAU; d = r.uniform(0, .6); h = r.uniform(1.0, 1.9); lx, ly = r.uniform(-.2, .2), r.uniform(-.2, .2)
        x, y = math.cos(a) * d, math.sin(a) * d
        P.append(tube([(x, y, 0), (x + lx * .5, y + ly * .5, h * .5), (x + lx, y + ly, h)], .025, col=G(0x4a6a2a, 0x8aa04a, 0, h), sides=4))
        if k % 2 == 0: P.append(cyl(.06, .32, loc=(x + lx, y + ly, h - .2), col=C(0x5a3420, .1), v=8, bevel=.02))
        P.append(cyl(.04, h * .8, loc=(x + .05, y, h * .4), r2=0, rot=(r.uniform(-.3, .3), r.uniform(-.3, .3), 0), v=3, col=G(0x3a5a2a, 0x9ab05a, 0, h), smooth=False))
    join('M_Cattails', P)

@prop
def M_Lily():
    r = rnd(2); P = []
    for k in range(5):
        a = r.random() * TAU; d = r.uniform(0, 1.2); s = r.uniform(.35, .6)
        P.append(cyl(s, .04, loc=(math.cos(a) * d, math.sin(a) * d, .02), v=14, col=C(0x3a7a2a, .12, up=0x5a9a3a), rings=0))
    for k in range(2):
        a = k * 2.5; x, y = math.cos(a) * .4, math.sin(a) * .4
        for m in range(7): pa = m / 7 * TAU; P.append(cyl(.06, .2, loc=(x + math.cos(pa) * .06, y + math.sin(pa) * .06, .14), r2=0, rot=(math.sin(pa) * .7, -math.cos(pa) * .7, 0), v=4, col=G(0xf8c8e0, 0xff7ab0, .05, .25), smooth=False))
        P.append(sph(.05, loc=(x, y, .1), col=G(0xffe060), mat='Glow', sub=1))
    join('M_Lily', P, ground=False)

@prop
def M_LanternPost():
    W = BARK
    P = [tube([(0, 0, 0), (.1, 0, 1.2), (-.05, .05, 2.3), (.1, 0, 3)], [.14, .12, .1, .08], col=W, sides=7),
         tube([(.05, 0, 2.8), (.5, 0, 3.0), (.85, 0, 2.85)], .05, col=W, sides=5), cyl(.01, .3, loc=(.85, 0, 2.66), col=C(0x2a2a2a, .05), v=4),
         lathe([(0, .0), (.14, .05), (.18, .25), (.12, .4), (.05, .45), (0, .46)], loc=(.85, 0, 2.06), col=G(0x8affa0, 0xe8ffc8, 2.06, 2.5), mat='Glow', seg=10),
         cyl(.2, .08, loc=(.85, 0, 2.53), r2=.05, v=10, col=C(0x2a2a22, .05))]
    join('M_LanternPost', P)

@prop
def M_Toadstools():
    r = rnd(5); P = []
    def cap(p, n):
        v = noise.voronoi(p * 5, distance_metric='DISTANCE')[0][0]
        return hexc(0xf4f0e0) if (v < .16 and n.z > .1) else hexc(0xc8282a).lerp(hexc(0x8a1a1a), ss(.8, 0, n.z))
    for k in range(5):
        a = k * 1.7; d = 0 if k == 0 else r.uniform(.4, .8); h = .9 if k == 0 else r.uniform(.3, .6); x, y = math.cos(a) * d, math.sin(a) * d
        P.append(lathe([(.11 * h * 2, 0), (.08 * h * 2, h * .5), (.09 * h * 2, h), (0, h)], loc=(x, y, 0), col=C(0xf0e8d8, .06), seg=10))
        P.append(lathe([(.02, h - .06), (.45 * h + .15, h - .02), (.42 * h + .14, h + .12), (.25 * h + .1, h + .3 * h), (0, h + .34 * h + .02)], loc=(x, y, 0), col=cap, seg=16))
    join('M_Toadstools', P)

@prop
def M_Dock():
    r = rnd(7); W = C(0x5a4630, .16, sc=3, low=0x2a3a22, lowh=.4); P = []
    for k in range(4):
        for sy in (-.9, .9): P.append(cyl(.12, 1.8, loc=(-2.4 + k * 1.6, sy, .3), col=W, v=8, rot=(r.uniform(-.06, .06), r.uniform(-.06, .06), 0)))
    for k in range(11):
        if k in (6, 7) and r.random() < .9: continue
        P.append(box((.36, 2.1, .08), (-2.6 + k * .5, r.uniform(-.05, .05), 1.2 + r.uniform(-.03, .03)), rot=(r.uniform(-.04, .04), (0.2 if k == 8 else r.uniform(-.03, .03)), r.uniform(-.06, .06)), col=W, bevel=.015, step=0))
    for sy in (-.95, .95): P.append(box((5.4, .12, .14), (0, sy, 1.08), col=W, bevel=.02))
    join('M_Dock', P, ground=False)

# ======================================================================
#  CLOCKWORK CITY
# ======================================================================
BRICK = 0x5a3e4e
def bricks(base=BRICK, o=0.):
    b = hexc(base)
    def f(p, n):
        u = p.x if abs(n.x) < abs(n.y) else p.y; row = math.floor(p.z / .28)
        mortar = (p.z / .28 - row) < .14 or ((u / .6 + row * .5) % 1) < .07
        c = b * (1 + .12 * nz(V((math.floor(u / .6 + row * .5), row, 0)), 1.3, o))
        if abs(n.z) > .6: return b * .9
        return c * (.55 if mortar else 1)
    return f
BRASS = C(0xc89a3a, .1, up=0xf0d080, upk=.4)
COPPER = C(0x3a8a7a, .12, up=0x6ac0a8, upk=.4)

@prop
def K_ClockTower():   # landmark
    P = [box((5, 5, 16), (0, 0, 8), col=bricks(), bevel=.1, step=1.5), box((5.6, 5.6, .5), (0, 0, 16.2), col=C(0x7a6a72, .08), bevel=.06),
         box((5.2, 5.2, 4.4), (0, 0, 18.6), col=bricks(0x4a3a48, 2), bevel=.1, step=1), box((5.8, 5.8, .5), (0, 0, 21), col=C(0x7a6a72, .08), bevel=.06),
         cyl(4.2, 6, loc=(0, 0, 24.2), r2=.3, v=4, rot=(0, 0, R(45)), col=COPPER, smooth=False, bevel=.05), cyl(.12, 2.6, loc=(0, 0, 28.4), col=BRASS, v=8), sph(.35, loc=(0, 0, 27.4), col=BRASS, sub=2)]
    for (ax, ay, rz) in ((0, -1, 0), (0, 1, math.pi), (-1, 0, -math.pi / 2), (1, 0, math.pi / 2)):
        cx, cy = ax * 2.62, ay * 2.62
        P.append(cyl(1.75, .12, loc=(cx, cy, 18.6), rot=(R(90), 0, rz), col=BRASS, v=32))
        P.append(cyl(1.55, .14, loc=(cx * 1.005, cy * 1.005, 18.6), rot=(R(90), 0, rz), col=G(0xfff0c0, 0xffe090, 17, 20), mat='Glow', v=32))
        n = V((ax, ay, 0)); t = V((-ay, ax, 0))
        for (L, ang, w) in ((1.0, R(60), .1), (1.35, R(-30), .07)):
            d = t * math.sin(ang) + V((0, 0, 1)) * math.cos(ang); c = V((cx, cy, 18.6)) + n * .14 + d * L / 2
            P.append(box((w if ax == 0 else .04, .04 if ax == 0 else w, L), c, rot=(0 if ax == 0 else -ang * ax, ang * (1 if ay < 0 else -1) if ax == 0 else 0, 0), col=C(0x1a1418, .0), bevel=0, step=0))
        for z in (4, 8, 12):
            P.append(box((1.0 if ax == 0 else .1, .1 if ax == 0 else 1.0, 1.6), (ax * 2.52, ay * 2.52, z), col=G(0xffc860, 0xffe0a0, z - .8, z + .8), mat='Glow', step=0))
    join('K_ClockTower', P, budget=6000)

@prop
def K_House():
    r = rnd(3); P = [box((4, 3.6, 7), (0, 0, 3.5), col=bricks(0x6a4a5a, 1), bevel=.06, step=1), box((4.3, 3.9, .3), (0, 0, 7.1), col=C(0x7a6a72, .08), bevel=.04)]
    P.append(extrude([(-2.1, 0), (2.1, 0), (0, 2.2)], 4.4, loc=(0, 0, 7.2), rot=(0, 0, R(90)), col=lambda p, n: hexc(0x2a3a5a) * (1 + .12 * math.sin(p.z * 18)), bevel=.04))
    for fz in (1.6, 3.6, 5.6):
        for fx in (-1.1, 1.1):
            lit = r.random() < .65
            P.append(box((.8, .1, 1.1), (fx, -1.82, fz), col=G(0xffc860, 0xffe8a8, fz - .5, fz + .5) if lit else C(0x1a2030, .05), mat='Glow' if lit else 'Kit', step=0))
            P.append(box((1.0, .2, .12), (fx, -1.86, fz - .62), col=C(0x7a6a72, .08), bevel=.02, step=0))
    P += [box((.8, .8, 2.2), (1.2, .6, 9), col=bricks(0x5a3a42, 3), bevel=.04), cyl(.16, .5, loc=(1.05, .6, 10.3), col=C(0x7a4a3a, .1), v=10), cyl(.16, .4, loc=(1.38, .6, 10.25), col=C(0x7a4a3a, .1), v=10)]
    P.append(gear(.9, 12, .14, (-1.2, -1.85, 7.7), (R(90), 0, 0), BRASS))
    join('K_House', P, budget=5000)

@prop
def K_Lamp():
    I = C(0x2a2a34, .08, up=0x4a4a5a)
    P = [lathe([(.3, 0), (.3, .15), (.16, .3), (.12, .5), (.08, .6), (.07, 3.4), (.1, 3.5), (0, 3.5)], col=I, seg=14, rmod=lambda a, z: 1 + (.12 * math.cos(a * 8) if .7 < z < 3.3 else 0)),
         tube([(0, 0, 3.4), (.3, 0, 3.75), (.7, 0, 3.75)], .045, col=I, sides=6), tube([(0, 0, 3.4), (-.3, 0, 3.75), (-.7, 0, 3.75)], .045, col=I, sides=6)]
    for sx in (-.75, .75):
        P += [lathe([(0, 0), (.1, .02), (.16, .3), (.18, .34), (0, .36)], loc=(sx, 0, 3.32), col=G(0xffd070, 0xfff4c8, 3.3, 3.7), mat='Glow', seg=8),
              cyl(.22, .14, loc=(sx, 0, 3.72), r2=.04, v=8, col=I, smooth=False)]
    join('K_Lamp', P)

@prop
def K_GearWall():
    P = [box((6, .8, 4.4), (0, 0, 2.2), col=bricks(0x4a3a48, 5), bevel=.06, step=1), box((6.3, 1.0, .3), (0, 0, 4.5), col=C(0x7a6a72, .08), bevel=.04)]
    P += [gear(1.4, 16, .2, (-1.4, -.5, 2.3), (R(90), 0, 0), BRASS), gear(.9, 11, .2, (.75, -.52, 1.6), (R(90), 0, .2), C(0xa87a3a, .1, up=0xe0b860)), gear(.7, 9, .2, (2.1, -.5, 3.1), (R(90), 0, 0), COPPER)]
    P.append(tube([(-3, -.55, 3.9), (3, -.55, 3.9)], .12, col=BRASS, sides=10))
    join('K_GearWall', P, budget=5000)

@prop
def K_Neon():
    I = C(0x2a2a34, .08)
    P = [box((.18, .18, 3.6), (0, 0, 1.8), col=I), box((2.8, .2, 1.4), (1.2, 0, 3.0), col=C(0x1a1a24, .05), bevel=.05)]
    P.append(tube([(1.2 + math.cos(a) * .5, -.14, 3.0 + math.sin(a) * .5) for a in (k / 20 * TAU for k in range(20))], .05, col=G(0xff4ad8), mat='Glow', closed=True, sides=6))
    P.append(tube([(.2, -.14, 2.5), (.2, -.14, 3.5)], .05, col=G(0x4ae8ff), mat='Glow', sides=6)); P.append(tube([(2.2, -.14, 2.5), (2.2, -.14, 3.5)], .05, col=G(0x4ae8ff), mat='Glow', sides=6))
    P.append(tube([(1.2, -.14, 3.0), (1.2, -.14, 3.4)], .04, col=G(0xff4ad8), mat='Glow', sides=6)); P.append(tube([(1.2, -.14, 3.0), (1.5, -.14, 3.0)], .04, col=G(0xff4ad8), mat='Glow', sides=6))
    join('K_Neon', P)

@prop
def K_Chimneys():
    P = []
    for k, (x, h) in enumerate(((-.8, 2.4), (0, 3.0), (.8, 2.2))):
        P.append(box((.7, .7, h), (x, 0, h / 2), col=bricks(0x6a3a3a, k), bevel=.03)); P.append(cyl(.2, .5, loc=(x, 0, h + .25), col=C(0x8a4a3a, .1), v=10)); P.append(box((.82, .82, .14), (x, 0, h - .1), col=C(0x7a6a72, .08), bevel=.02, step=0))
    P.append(box((2.6, 1.2, .5), (0, 0, .25), col=bricks(0x5a3a42, 9), bevel=.04))
    join('K_Chimneys', P)

# ---- hero pieces: warm dusk palette (slate roofs, warm brick, cream plaster, brass, copper + a little verdigris) ----
KSLATE = 0x3a4660; KBRICK = 0x8a4a3a; KCREAM = 0xe6d8b8; KSTONE = 0xcdbd9a; KWOOD = 0x4a3022
k_brass = tone(0xd9a441, .04, top=0xf6d68a, tk=.5)
def k_copper(o=0.):
    b, vg = hexc(0xb8643a), hexc(0x5aa58c)
    def f(p, n):
        c = b * (1 + .05 * nz(p, 1.1, o)); c = c.lerp(hexc(0xe0905a), ss(.5, .95, n.z) * .35)
        return c.lerp(vg, ss(.15, .55, nz(p, 1.7, o + 4)) * (.3 + .5 * ss(.2, .8, n.z)) * .8)
    return f
def k_glass(z0, z1): return G(0xffa848, 0xffe4a8, z0, z1)

def cog(Ro, Rr, Rh, teeth, th, col, loc):
    """small light-weight cog facing -Y (toothed ring around a hub), for trim"""
    outer, inner = [], []
    for k in range(teeth):
        for f, rad in ((0, Rr), (.15, Ro), (.37, Ro), (.52, Rr)):
            a = (k + f) / teeth * TAU; outer.append((math.cos(a) * rad, math.sin(a) * rad)); inner.append((math.cos(a) * Rh, math.sin(a) * Rh))
    P = [ring_solid(outer, inner, th, col), cyl(Rh * 1.35, th * 1.6, col=col, v=10, smooth=False, rings=1)]
    return xform(P, Matrix.Translation(V(loc)) @ Matrix.Rotation(R(90), 4, 'X'))

def k_window(x, y0, z, w, h, lit=True, frame=KCREAM, lintel=None, sill=True, bars=True):
    """window on a front (-Y) wall whose surface is at y0: glowing pane, proud frame + glazing bars, sill, optional lintel"""
    fc = tone(frame, .03); P = []; t = .08
    P.append(box((w, .06, h), (x, y0 - .02, z), col=k_glass(z - h / 2, z + h / 2) if lit else tone(0x1e2434, .03), mat='Glow' if lit else 'Kit', bevel=0, step=0))
    for dz in (-1, 1): P.append(box((w + 2 * t, .1, t), (x, y0 - .05, z + dz * (h + t) / 2), col=fc, bevel=0, step=0))
    for dx in (-1, 1): P.append(box((t, .1, h), (x + dx * (w + t) / 2, y0 - .05, z), col=fc, bevel=0, step=0))
    if bars: P += [box((.04, .07, h), (x, y0 - .06, z), col=fc, bevel=0, step=0), box((w, .07, .04), (x, y0 - .06, z + h * .15), col=fc, bevel=0, step=0)]
    if sill: P.append(box((w + .32, .22, .08), (x, y0 - .1, z - h / 2 - t - .03), col=tone(KSTONE, .03), bevel=0, step=0))
    if lintel is not None: P.append(box((w + .36, .14, .2), (x, y0 - .06, z + h / 2 + t + .09), col=tone(lintel, .03), bevel=0, step=0))
    return P

def k_roof(L, span, H, pitch, wall, seed, ovl=.15, ovr=.15, ove=.3, gutter=(True, False), barge=KCREAM):
    """pitched slate roof, ridge along X, centred on the origin over an L x span footprint whose walls stop at height H:
    gable body in the wall colour, overlapping slate courses (each lower edge stands proud, so the rows read), ridge roll,
    fascia boards, optional copper gutters and barge boards on free gable ends"""
    r = random.Random(seed); P = []; hs = span / 2; rise = hs * math.tan(pitch); W = L + ovl + ovr; xo = (ovr - ovl) / 2
    P.append(extrude([(-hs, 0), (hs, 0), (0, rise)], L, loc=(0, 0, H), col=wall, cuts=1))
    th, lip = .07, .075; Ls = hs / math.cos(pitch) + ove; n = max(3, round(Ls / .4)); e = Ls / n; Lc = e + .13; tilt = math.atan(lip / Lc)
    for sg in (-1, 1):
        E = V((xo, sg * (hs + ove * math.cos(pitch)), H - ove * math.sin(pitch))); d = V((0, -sg * math.cos(pitch), math.sin(pitch))); nr = V((0, sg * math.sin(pitch), math.cos(pitch)))
        for k in range(n):
            m = 1 + r.uniform(-.07, .07)
            P.append(box((W, Lc, th), E + d * (k * e + Lc / 2) + nr * ((lip + th) / 2), rot=(-sg * (pitch - tilt), 0, 0),
                         col=(lambda m: lambda p, n_: hexc(KSLATE) * m * (1 + .03 * nz(p, 1.2)))(m), bevel=0, step=0))
        P.append(box((W, .06, .2), E + V((0, sg * .03, -.08)), col=tone(barge, .03), bevel=0, step=0))
        if gutter[0 if sg < 0 else 1]: P.append(cyl(.075, W, loc=E + V((0, sg * .1, -.15)), rot=(0, R(90), 0), v=8, col=k_copper(seed + sg), rings=1))
    P.append(cyl(.11, W + .04, loc=(xo, 0, H + rise + .06), rot=(0, R(90), 0), v=8, col=tone(0x2c3448, .03), rings=1))
    for ex, ov in ((-L / 2 - ovl, ovl), (L / 2 + ovr, ovr)):
        if ov > .05:
            for sg in (-1, 1): P.append(beam((ex, sg * (hs + ove * math.cos(pitch)), H - ove * math.sin(pitch) + .06), (ex, 0, H + rise + .1), .07, tone(barge, .03), h=.22, bevel=0))
    return P

def k_dormer(x, yw, H, pitch, wall, lit):
    """dormer on a front roof slope whose eave wall face is at y=yw (slope rising toward +Y)"""
    tp = math.tan(pitch); yd = yw + 1.0; zs = H + 1.0 * tp; hd = 1.05; zt = zs + hd; Ld = hd / tp + .3
    P = [box((1.05, Ld, hd + .3), (x, yd + Ld / 2, zs + (hd - .3) / 2), col=wall, bevel=.03, seg=1, step=0),
         extrude([(-.7, 0), (.7, 0), (0, .58)], Ld + .22, loc=(x, yd + Ld / 2 - .11, zt), rot=(0, 0, R(90)), col=tone(KSLATE, .04), bevel=0, cuts=1),
         box((1.42, .06, .16), (x, yd - .2, zt + .02), col=tone(KCREAM, .03), bevel=0, step=0)]
    return P + k_window(x, yd, zs + .62, .56, .5, lit, sill=False)

def k_quoins(x, y0, z0, z1, side, col):
    P = []
    for k in range(int((z1 - z0) / .4)):
        wq = .36 if k % 2 == 0 else .24
        P.append(box((wq, .07, .3), (x - side * wq / 2, y0 - .025, z0 + k * .4 + .2), col=col, bevel=0, step=0))
    return P

def k_chimney(x, y, z0, z1, seed, w=.72, d=.84):
    soot = hexc(0x2a1e1c); st = tone(KSTONE, .03); pot = tone(0xb0603a, .04)
    def brick(p, n): return (hexc(KBRICK) * (1 + .05 * nz(p, 1.4, seed))).lerp(soot, ss(z1 - .8, z1, p.z) * .45)
    P = [box((w, d, z1 - z0), (x, y, (z0 + z1) / 2), col=brick, bevel=.035, seg=1, step=0),
         box((w + .12, d + .12, .12), (x, y, z1 - .42), col=st, bevel=0, step=0),
         box((w + .16, d + .16, .14), (x, y, z1 + .02), col=st, bevel=.025, seg=1, step=0)]
    for k, dx in enumerate((-.17, .17)):
        h = .42 if k == 0 else .32; zb = z1 + .09
        P += [cyl(.12, h, loc=(x + dx, y, zb + h / 2), r2=.1, v=8, col=pot, rings=1), cyl(.135, .06, loc=(x + dx, y, zb + h), v=8, col=pot, rings=1),
              cyl(.085, .02, loc=(x + dx, y, zb + h + .03), v=8, col=tone(0x1a1414, .02), rings=1)]
    return P

@prop_late
def K_RoofRow():   # terraced row of three townhouse tops ~12 m (X) x 5 m deep, 5-7 m tall; front (-Y) faces the path like K_House
    P = []; brick = lambda b, o: tone(b, .045, o=o, sc=.6); stone = tone(KSTONE, .03); plaster = tone(KCREAM, .03, o=3)
    houses = ((-4.1, 3.8, 5.0, 0., 3.0, R(42), brick(KBRICK, 1)), (0., 4.4, 5.2, -.1, 3.6, R(50), plaster), (4.1, 3.8, 4.9, .05, 2.7, R(48), brick(0x9a5442, 2)))
    for i, (x, w, D, yc, H, pitch, wall) in enumerate(houses):
        yf = yc - D / 2
        P += [box((w, D, H), (x, yc, H / 2), col=wall, bevel=.04, seg=1, step=1.3),
              box((w + .06, D + .06, .32), (x, yc, .16), col=stone, bevel=.03, seg=1, step=0),
              box((w + .02, .22, .22), (x, yf - .08, H - .13), col=stone, bevel=.025, seg=1, step=0)]
        if i == 1:   # cream gable-fronted house, ridge running back from the path
            P += xform(k_roof(D, w, H, pitch, wall, 90 + i, ovl=.3, ovr=.1, gutter=(False, False)), Matrix.Translation((x, yc, 0)) @ Matrix.Rotation(R(90), 4, 'Z'))
            P += k_quoins(x - w / 2, yf, .32, H - .25, -1, brick(KBRICK, 5)) + k_quoins(x + w / 2, yf, .32, H - .25, 1, brick(KBRICK, 6))
            for k, fx in enumerate((-1.05, 1.05)): P += k_window(x + fx, yf, 1.95, .8, 1.3, True, frame=KWOOD, lintel=KBRICK)
            zc = H + 1.1; yv = yf - .02
            P += [revolve([(.36, 0), (.47, 0), (.5, .06), (.47, .12), (.36, .12), (.34, .06)], loc=(x, yf, zc), rot=(R(90), 0, 0), col=k_brass, seg=24, smooth=True),
                  cyl(.37, .06, loc=(x, yv, zc), rot=(R(90), 0, 0), v=20, col=k_glass(zc - .37, zc + .37), mat='Glow', rings=1),
                  box((.74, .06, .05), (x, yf - .06, zc), col=tone(KWOOD, .03), bevel=0, step=0), box((.05, .06, .74), (x, yf - .06, zc), col=tone(KWOOD, .03), bevel=0, step=0)]
            P += k_chimney(-1.0, 1.45, 4.5, 6.4, 13)
        else:
            free = (.15, 0) if i == 0 else (0, .15)
            P += xform(k_roof(w, D, H, pitch, wall, 90 + i, ovl=free[0], ovr=free[1], gutter=(True, False)), Matrix.Translation((x, yc, 0)))
            P += k_dormer(x, yf, H, pitch, tone(KCREAM, .03, o=i), True)
            P += k_quoins(x + (-w / 2 if i == 0 else w / 2), yf, .32, H - .25, -1 if i == 0 else 1, stone)
            for k, fx in enumerate((-.95, .95)): P += k_window(x + fx, yf, 1.6 if i == 0 else 1.45, .72, 1.1, not (i == 2 and k == 1), lintel=KSTONE)
            P += k_chimney(x + (-1.15 if i == 0 else 1.1), yc + .2, H + 1.4, H + D / 2 * math.tan(pitch) + .9, 11 + i)
    for x, ztop, yp in ((-2.32, 2.7, -2.56), (2.32, 2.4, -2.46)):   # copper downpipes at the party walls
        P += [cyl(.055, ztop, loc=(x, yp, ztop / 2), v=8, col=k_copper(x), rings=2), box((.16, .1, .06), (x, yp + .03, ztop * .35), col=tone(0x2a2a30, .03), bevel=0, step=0),
              box((.16, .1, .06), (x, yp + .03, ztop * .8), col=tone(0x2a2a30, .03), bevel=0, step=0)]
    join('K_RoofRow', P, budget=6500)

@prop_late
def K_GearSpin():
    """ONE big brass gear (4 m across, 0.4 m thick) with spokes, hub and rivets.
    EXCEPTION to 'base at y=0': its centre is at the origin and its axle runs along Blender -Y = three.js +Z, so the game can
    spin it in place about its local Z axis while it faces a camera looking down -Z."""
    teeth, Ro, Rr, Ri, th = 16, 2.0, 1.72, 1.4, .4
    outer, inner = [], []
    for k in range(teeth):
        for f, rad in ((0, Rr), (.15, Ro), (.37, Ro), (.52, Rr)):
            a = (k + f) / teeth * TAU; outer.append((math.cos(a) * rad, math.sin(a) * rad)); inner.append((math.cos(a) * Ri, math.sin(a) * Ri))
    def brass(p, n):
        c = hexc(0xd9a441).lerp(hexc(0xa8762a), ss(1.95, 1.35, math.hypot(p.x, p.y)) * .45) * (1 + .03 * nz(p, .8))
        return c.lerp(hexc(0xf6d68a), ss(.6, .95, abs(n.z)) * .25)
    dark = tone(0xb08030, .03); P = [ring_solid(outer, inner, th, brass, bevel=.035, seg=1)]
    for k in range(6):
        a = k / 6 * TAU + TAU / 32; P.append(box((.3, 1.0, .26), (math.cos(a) * .95, math.sin(a) * .95, 0), rot=(0, 0, a - math.pi / 2), col=dark, bevel=.04, seg=1, step=0))
    P += [cyl(.48, .5, col=dark, v=20, bevel=.04, seg=2, smooth=False, rings=1), cyl(.62, .34, col=k_copper(2), v=20, bevel=.03, seg=1, smooth=False, rings=1),
          cyl(.2, .7, col=k_brass, v=12, bevel=.03, seg=2, smooth=False, rings=1)]
    for sg in (1,):   # rivets and bolts on the camera side only (local +Z -> Blender -Y -> three.js +Z; the back never shows while it spins)
        for k in range(12):
            a = (k + .5) / 12 * TAU; P.append(cyl(.075, .06, loc=(math.cos(a) * 1.56, math.sin(a) * 1.56, sg * (th / 2 + .02)), r2=.045, rot=(0 if sg > 0 else math.pi, 0, 0), v=6, col=k_copper(k), smooth=False))
        for k in range(6):
            a = k / 6 * TAU; P.append(cyl(.06, .05, loc=(math.cos(a) * .36, math.sin(a) * .36, sg * .27), r2=.035, rot=(0 if sg > 0 else math.pi, 0, 0), v=6, col=k_brass, smooth=False))
    xform(P, Matrix.Rotation(R(90), 4, 'X'))   # axle: local Z -> Blender -Y (= three.js +Z)
    join('K_GearSpin', P, ground=False, budget=4500)

@prop_late
def K_WaterTower():   # rooftop water tank on four braced timber legs, stepped copper cap, ~5 m
    WD = tone(0x6e4a2e, .05, top=0x8a6440, sc=2); IR = tone(0x2c2c34, .04, top=0x4a4a56); P = []; zt = 2.1
    pz = lambda z: 1.18 - .26 * (z - .1) / (zt - .05)
    for sx in (-1, 1):
        for sy in (-1, 1):
            P.append(box((.52, .52, .16), (sx * 1.2, sy * 1.2, .08), col=tone(0x8a8478, .04, top=0xa8a294), bevel=.03, seg=1, step=0))
            P.append(beam((sx * 1.18, sy * 1.18, .1), (sx * .92, sy * .92, zt + .05), .24, WD, bevel=.03))
    for z in (.95, 1.75):
        p = pz(z)
        for (a, b) in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
            P.append(beam((a[0] * p, a[1] * p, z), (b[0] * p, b[1] * p, z), .12, WD, bevel=0))
    for (ux, uy, nx, ny) in ((1, 0, 0, -1), (0, 1, 1, 0), (1, 0, 0, 1), (0, 1, -1, 0)):   # X braces on every face, just outside the legs
        for s in (-1, 1):
            z0, z1 = .25, zt - .15; q0, q1 = pz(z0), pz(z1); o0, o1 = q0 + .15, q1 + .15
            a = V((ux * s * q0 + nx * o0, uy * s * q0 + ny * o0, z0)); b = V((-ux * s * q1 + nx * o1, -uy * s * q1 + ny * o1, z1))
            P.append(beam(a, b, .08, WD, h=.12, bevel=0))
    P += [box((2.75, 2.75, .16), (0, 0, zt + .08), col=WD, bevel=.035, seg=1, step=1.4)]
    for y in (-.6, .6): P.append(beam((-1.25, y, zt - .08), (1.25, y, zt - .08), .16, WD))
    zb = zt + .16
    P.append(lathe([(1.02, 0), (1.07, .45), (1.09, .85), (1.07, 1.25), (1.02, 1.7)], loc=(0, 0, zb), col=tone(0x7a5434, .05, o=2, sc=1.5), seg=36, smooth=False,
                   rmod=lambda a, z: 1 - .022 * (int(round(a / TAU * 36)) % 2)))
    for z, rb in ((.22, 1.06), (.85, 1.085), (1.48, 1.06)):
        P.append(revolve([(rb - .03, z - .07), (rb + .03, z - .055), (rb + .03, z + .055), (rb - .03, z + .07)], loc=(0, 0, zb), col=k_copper(z), seg=36, smooth=True))
    zc = zb + 1.7
    P.append(lathe([(1.3, 0), (1.24, .1), (.94, .38), (.96, .42), (.68, .66), (.7, .7), (.4, .9), (.08, 1.02), (0, 1.03)], loc=(0, 0, zc), col=k_copper(9), seg=18, smooth=False))
    P += [sph(.11, loc=(0, 0, zc + 1.08), col=k_brass, sub=1), cyl(.025, .3, loc=(0, 0, zc + 1.25), r2=.005, v=6, col=k_brass)]
    for x in (-.22, .22): P.append(beam((x, -1.75, .03), (x, -1.33, zt + .55), .06, WD, bevel=0))
    for k in range(8):
        z = .3 + k * .3; t = (z - .03) / (zt + .52); P.append(box((.5, .045, .045), (0, -1.75 + .42 * t, z), col=IR, bevel=0, step=0))
    P += [cyl(.085, zt, loc=(.38, .38, zt / 2), v=10, col=k_copper(5), rings=2), cyl(.13, .08, loc=(.38, .38, zt - .25), v=10, col=k_brass, rings=1),
          cyl(.13, .08, loc=(.38, .38, .55), v=10, col=k_brass, rings=1), box((.3, .3, .14), (.38, .38, .07), col=IR, bevel=.02, seg=1, step=0)]
    join('K_WaterTower', P, budget=4500)

@prop_late
def K_PipeStack():   # cluster of brass/copper steam pipes: valve wheel, pressure gauge (glass face), little vent stack, ~3 m
    IR = tone(0x3a3c4a, .04, top=0x5a5c6a); P = []
    P.append(box((2.3, 1.5, .22), (0, .1, .11), col=tone(0x30303a, .04, top=0x4c4c58), bevel=.04, seg=2, step=.8))
    for x, y in ((-1.0, -.52), (1.0, -.52), (-1.0, .72), (1.0, .72)): P.append(cyl(.06, .06, loc=(x, y, .24), v=6, col=k_brass, smooth=False))
    def flange(x, y, z, r_): return cyl(r_ + .06, .08, loc=(x, y, z), v=14, col=k_brass, bevel=.015, seg=1, smooth=True, rings=1)
    # vent stack (dark iron, brass bands, rain hat on struts)
    P += [cyl(.26, 2.55, loc=(.62, .3, .22 + 1.275), v=16, col=IR, rings=3), flange(.62, .3, .27, .26), flange(.62, .3, 1.0, .26), flange(.62, .3, 2.05, .26),
          lathe([(.26, 2.72), (.33, 2.8), (.33, 2.86), (.22, 2.86), (.22, 2.8)], loc=(.62, .3, 0), col=IR, seg=16, smooth=False),
          cyl(.44, .22, loc=(.62, .3, 3.0), r2=.04, v=16, col=k_copper(4), smooth=False, bevel=.01)]
    for k in range(3):
        a = k / 3 * TAU; P.append(cyl(.022, .13, loc=(.62 + math.cos(a) * .26, .3 + math.sin(a) * .26, 2.92), v=5, col=IR))
    # big copper riser with a handwheel valve, elbowing over into the stack
    P += [cyl(.18, 1.95, loc=(-.62, .2, .22 + .975), v=16, col=k_copper(1), rings=3), flange(-.62, .2, .27, .18), flange(-.62, .2, 2.13, .18),
          tube([(-.62, .2, 2.1), (-.62, .2, 2.32), (-.56, .2, 2.44), (-.44, .2, 2.5), (.4, .2, 2.5)], .18, col=k_copper(2), sides=16)]
    P += [cyl(.13, .22, loc=(-.62, -.03, 1.25), rot=(R(90), 0, 0), v=12, col=k_brass, rings=1, bevel=.015), cyl(.03, .16, loc=(-.62, -.2, 1.25), rot=(R(90), 0, 0), v=6, col=IR),
          tube([(-.62 + math.cos(a) * .22, -.3, 1.25 + math.sin(a) * .22) for a in (k / 20 * TAU for k in range(20))], .03, col=k_brass, closed=True, sides=6),
          box((.44, .035, .035), (-.62, -.3, 1.25), col=k_brass, bevel=0, step=0), box((.035, .035, .44), (-.62, -.3, 1.25), col=k_brass, bevel=0, step=0),
          cyl(.055, .07, loc=(-.62, -.3, 1.25), rot=(R(90), 0, 0), v=8, col=k_brass)]
    # brass pipe with the pressure gauge, bending into the stack
    P += [cyl(.12, 1.33, loc=(0, -.3, .22 + .665), v=14, col=k_brass, rings=2), flange(0, -.3, .27, .12), flange(0, -.3, 1.52, .12),
          tube([(0, -.3, 1.5), (0, -.3, 1.64), (.07, -.22, 1.74), (.5, .2, 1.8)], .12, col=k_brass, sides=14)]
    gz, gy = 1.05, -.6
    P += [cyl(.03, .16, loc=(0, -.47, gz), rot=(R(90), 0, 0), v=6, col=k_brass), cyl(.2, .1, loc=(0, gy, gz), rot=(R(90), 0, 0), v=20, col=k_brass, bevel=.02, rings=1),
          cyl(.168, .03, loc=(0, gy - .055, gz), rot=(R(90), 0, 0), v=20, col=tone(0xfff2d4, .02), mat='Glow', rings=1),
          revolve([(.16, 0), (.205, 0), (.205, .035), (.165, .035)], loc=(0, gy - .05, gz), rot=(R(90), 0, 0), col=k_brass, seg=20, smooth=True),
          cyl(.025, .02, loc=(0, gy - .078, gz), rot=(R(90), 0, 0), v=8, col=tone(0x1e1a1a, .02))]
    for k in range(7):
        ph = R(-135 + k * 45); P.append(decal(.016, .045, (math.sin(ph) * .125, gy - .072, gz + math.cos(ph) * .125), ph, tone(0x2a2024, .02)))
    ph = R(40); P.append(box((.022, .012, .13), (math.sin(ph) * .05, gy - .08, gz + math.cos(ph) * .05), rot=(0, ph, 0), col=tone(0x9a2a22, .03), bevel=0, step=0))
    # thin copper line at the back and a low return pipe with a lever valve at the front
    P += [cyl(.08, 1.7, loc=(-.2, .62, .22 + .85), v=10, col=k_copper(6), rings=2), flange(-.2, .62, .27, .08), flange(-.2, .62, 1.88, .08),
          tube([(-.2, .62, 1.85), (-.2, .62, 1.97), (-.3, .55, 2.04), (-.56, .28, 2.06)], .08, col=k_copper(7), sides=10),
          tube([(-.62, .1, .62), (-.62, -.3, .62), (-.62, -.46, .52), (-.62, -.5, .32), (-.62, -.5, .2)], .09, col=k_copper(8), sides=10),
          cyl(.12, .14, loc=(-.62, -.22, .62), rot=(R(90), 0, 0), v=10, col=k_brass, rings=1), beam((-.62, -.22, .74), (-.36, -.24, .84), .04, IR, h=.05, bevel=0)]
    join('K_PipeStack', P, budget=4500)

ROMAN = ('XII', 'I', 'II', 'III', 'IIII', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI')
@prop_late
def K_ClockFacade():   # narrow tall building front ~4 m wide x 9 m: big clock (roman numerals, hands at 10:10), brass trim, lit windows below. Front = -Y
    P = []; stone = tone(KSTONE, .03); plaster = tone(KCREAM, .03, o=5); brick = tone(KBRICK, .045, o=2, sc=.6); wood = tone(KWOOD, .04); ink = tone(0x241c20, .02)
    P += [box((4.06, 2.46, .3), (0, 0, .15), col=stone, bevel=.03, seg=1, step=0), box((4, 2.4, 2.8), (0, 0, 1.4), col=brick, bevel=.04, seg=1, step=1.0),
          box((4.2, 2.6, .28), (0, 0, 2.86), col=stone, bevel=.03, seg=1, step=0), box((4.22, .04, .06), (0, -1.31, 2.86), col=k_brass, bevel=0, step=0),
          box((3.84, 2.3, 4.5), (0, .05, 5.25), col=plaster, bevel=.04, seg=1, step=.8),
          box((4.3, 2.7, .3), (0, 0, 7.62), col=stone, bevel=.04, seg=1, step=0), box((4.32, .04, .06), (0, -1.36, 7.62), col=k_brass, bevel=0, step=0)]
    yw = -1.1
    for sx in (-1, 1): P += [box((.36, .16, 4.5), (sx * 1.74, yw - .07, 5.25), col=stone, bevel=.03, seg=1, step=0), box((.42, .2, .12), (sx * 1.74, yw - .09, 7.4), col=k_brass, bevel=.015, seg=1, step=0)]
    for k in range(11): P.append(box((.14, .1, .12), (-1.5 + k * .3, -1.2, 7.41), col=stone, bevel=0, step=0))   # dentils
    # pediment with brass raking trim, a little gear and a finial; slate roof behind
    P += [extrude([(-2.1, 0), (2.1, 0), (0, 1.05)], .5, loc=(0, -1.05, 7.77), rot=(0, 0, R(90)), col=stone, bevel=.02, cuts=1),
          beam((-2.14, -1.32, 7.8), (0, -1.32, 8.87), .12, k_brass, h=.06, bevel=.01), beam((2.14, -1.32, 7.8), (0, -1.32, 8.87), .12, k_brass, h=.06, bevel=.01),
          *cog(.34, .27, .09, 9, .1, k_brass, (0, -1.34, 8.17)), sph(.13, loc=(0, -1.05, 8.95), col=k_brass, sub=2), cyl(.03, .3, loc=(0, -1.05, 9.15), r2=.005, v=6, col=k_brass),
          extrude([(-1.25, 0), (1.25, 0), (0, 1.0)], 4.0, loc=(0, .15, 7.77), col=tone(KSLATE, .04), bevel=.02, cuts=2)]
    # ground floor: shop window, sign board, door with lit transom, step
    P += k_window(-.6, -1.2, 1.42, 1.9, 1.4, True, frame=KWOOD, sill=True, bars=False)
    for fx in (-.6 - .32, -.6 + .32): P.append(box((.05, .07, 1.4), (fx, -1.26, 1.42), col=wood, bevel=0, step=0))
    P += [box((3.5, .12, .42), (0, -1.26, 2.47), col=tone(KSLATE, .03), bevel=.02, seg=1, step=0), box((3.56, .05, .05), (0, -1.33, 2.69), col=k_brass, bevel=0, step=0),
          box((3.56, .05, .05), (0, -1.33, 2.25), col=k_brass, bevel=0, step=0),
          box((.8, .08, 1.7), (1.3, -1.22, .3 + .85), col=wood, bevel=.015, seg=1, step=0), box((.28, .05, .62), (1.12, -1.27, .82), col=tone(0x5a3a28, .04), bevel=0, step=0),
          box((.28, .05, .62), (1.48, -1.27, .82), col=tone(0x5a3a28, .04), bevel=0, step=0), box((.28, .05, .5), (1.12, -1.27, 1.6), col=tone(0x5a3a28, .04), bevel=0, step=0),
          box((.28, .05, .5), (1.48, -1.27, 1.6), col=tone(0x5a3a28, .04), bevel=0, step=0), sph(.045, loc=(1.6, -1.29, 1.2), col=k_brass, sub=1),
          box((.8, .06, .17), (1.3, -1.22, 2.115), col=k_glass(2.03, 2.2), mat='Glow', bevel=0, step=0), box((.92, .1, .05), (1.3, -1.25, 2.0), col=wood, bevel=0, step=0),
          box((.12, .12, 1.95), (.84, -1.24, 1.275), col=stone, bevel=.01, seg=1, step=0), box((.12, .12, 1.95), (1.76, -1.24, 1.275), col=stone, bevel=.01, seg=1, step=0),
          box((1.1, .42, .14), (1.3, -1.41, .07), col=stone, bevel=.02, seg=1, step=0)]
    for fx in (-.9, .9): P += k_window(fx, yw, 3.82, .66, .8, True, frame=KWOOD, lintel=KSTONE)
    # the clock
    cz = 5.95; Cy = yw - .06; ax = (R(90), 0, 0)
    P += [cyl(1.54, .06, loc=(0, yw - .03, cz), rot=ax, v=40, col=tone(0x2c3448, .03), rings=1),
          revolve([(1.12, 0), (1.42, 0), (1.46, .09), (1.4, .18), (1.24, .2), (1.15, .13)], loc=(0, Cy, cz), rot=ax, col=k_brass, seg=48, smooth=True),
          cyl(1.14, .08, loc=(0, Cy - .06, cz), rot=ax, v=40, col=tone(0xfff0c8, .015), mat='Glow', rings=1),
          revolve([(.99, .1), (1.03, .1), (1.03, .112), (.99, .112)], loc=(0, Cy, cz), rot=ax, col=ink, seg=40, smooth=True),
          revolve([(.6, .1), (.625, .1), (.625, .112), (.6, .112)], loc=(0, Cy, cz), rot=ax, col=ink, seg=32, smooth=True)]
    yf = Cy - .106; gh, sw = .21, .034
    def stroke(a, b):
        a = V(a); b = V(b); d = b - a; m = (a + b) / 2
        P.append(decal(sw, d.length + sw * .6, (m.x, yf - .002, m.y), math.atan2(d.x, d.y), ink))
    for hr, txt in enumerate(ROMAN):
        ph = hr / 12 * TAU; rd = V((math.sin(ph), math.cos(ph))); td = V((math.cos(ph), -math.sin(ph))); c0 = V((0, cz)) + rd * .8
        wid = {'I': .05, 'V': .14, 'X': .14}; tot = sum(wid[ch] for ch in txt) + .03 * (len(txt) - 1); u = -tot / 2
        P2 = lambda uu, vv: c0 + td * uu + rd * vv
        for ch in txt:
            if ch == 'I': stroke(P2(u + .025, -gh / 2), P2(u + .025, gh / 2))
            elif ch == 'V': stroke(P2(u, gh / 2), P2(u + .07, -gh / 2)); stroke(P2(u + .14, gh / 2), P2(u + .07, -gh / 2))
            else: stroke(P2(u, gh / 2), P2(u + .14, -gh / 2)); stroke(P2(u, -gh / 2), P2(u + .14, gh / 2))
            u += wid[ch] + .03
    hand_h = [(-.06, -.16), (.06, -.16), (.055, .28), (.13, .4), (0, .6), (-.13, .4), (-.055, .28)]
    hand_m = [(-.045, -.2), (.045, -.2), (.035, .74), (0, .92), (-.035, .74)]
    P += [slab(hand_h, 0, .025, ink, loc=(0, yf - .006, cz), rot=(R(90), R(305), 0), bevel=0),     # 10:10
          slab(hand_m, 0, .025, ink, loc=(0, yf - .034, cz), rot=(R(90), R(60), 0), bevel=0),
          cyl(.08, .07, loc=(0, yf - .07, cz), rot=ax, v=12, col=k_brass, rings=1)]
    join('K_ClockFacade', P, budget=6500)

# ======================================================================
#  SKY RUINS
# ======================================================================
MARBLE = C(0xe8e4f0, .07, up=0xffffff, upk=.6, sc=1.2)
GRASS_T = C(0x5aae42, .12, up=0x7ac85a, upk=.6)
GOLD_T = C(0xe8c060, .08, up=0xffe8a0)
def sky_tree(x, y, z, s, seed):
    r = rnd(seed); P = [tube([(x, y, z - .2), (x + .15 * s, y, z + 1.4 * s), (x - .1 * s, y + .1 * s, z + 2.6 * s)], [.28 * s, .2 * s, .14 * s], col=C(0x7a5236, .12, sc=3), sides=8)]
    for k in range(4):
        a = k / 4 * TAU + r.random(); d = (0 if k == 0 else .9) * s
        P.append(sph((1.25 if k == 0 else .95) * s, loc=(x + math.cos(a) * d, y + math.sin(a) * d, z + (3.3 if k == 0 else 2.7 + r.random() * .4) * s), sc=(1, 1, .85),
                     col=C(0x3f8f3a, .12, up=0x8ad060, upk=.25, sc=1.4, o=seed + k), disp=.12 * s, dsc=1.8 / s, dof=k, sub=3))
    for k in range(3):   # pink blossoms
        a = r.random() * TAU; P.append(sph(.16 * s, loc=(x + math.cos(a) * 1.1 * s, y + math.sin(a) * 1.1 * s, z + 3.4 * s), col=C(0xffb0d0, .05), sub=1))
    return P
def sky_ruin(x, y, z, s, seed):
    r = rnd(seed); flute = lambda a, zz: 1 + .05 * math.cos(a * 12); P = []
    for i, (dx, h) in enumerate(((-.9, 2.4), (.9, 1.3))):
        P += [box((.9 * s, .9 * s, .25 * s), (x + dx * s, y, z + .12 * s), col=MARBLE, bevel=.04 * s),
              lathe([(.33 * s, .25 * s), (.3 * s, (.25 + h) * s)], loc=(x + dx * s, y, z), col=MARBLE, seg=16, rmod=flute),
              cyl(.3 * s, .25 * s, loc=(x + dx * s, y, z + (.25 + h + .1) * s), r2=.18 * s, v=8, col=MARBLE, smooth=False, disp=.04 * s, dsc=4)]
    P.append(cyl(.3 * s, .7 * s, loc=(x + .2 * s, y + 1.0 * s, z + .3 * s), rot=(R(90), 0, r.uniform(0, 3)), col=MARBLE, v=16))
    for k in range(4): P.append(box((.8 * s, .8 * s, .12 * s), (x + r.uniform(-1.4, 1.4) * s, y + r.uniform(-.6, .9) * s, z + .03), rot=(0, 0, r.uniform(-.3, .3)), col=MARBLE, bevel=.03 * s, step=0))
    return P
def island(name, Rr, depth, seed, tree=None, ruin=None, fall=None, crystals=0, bushes=4, roots=8):
    r = rnd(seed); ph = [r.uniform(0, TAU) for _ in range(5)]
    shape = lambda a, z: 1 + .13 * math.sin(a * 3 + ph[0]) + .07 * math.sin(a * 5 + ph[1]) + .04 * math.sin(a * 9 + ph[2])
    D = depth
    prof = [(0, .5), (Rr * .45, .46), (Rr * .78, .34), (Rr * .95, .14), (Rr, 0), (Rr * .98, -.4), (Rr * .88, -.7), (Rr * .9, -1.2), (Rr * .76, -1.7),
            (Rr * .78, -2.4), (Rr * .6, -3.0), (Rr * .6, -D * .5), (Rr * .4, -D * .66), (Rr * .42, -D * .74), (Rr * .2, -D * .9), (Rr * .05, -D), (0, -D - .3)]
    def col(p, n):
        a = math.atan2(p.y, p.x); edge = -.3 - .35 * (.5 + .5 * math.sin(a * 7 + ph[3])) - .2 * nz(p, 1.5)
        if p.z > edge and (n.z > -.3 or p.z > -.05):
            return hexc(0x4f9e3c).lerp(hexc(0x92d466), ss(.2, 1, n.z) * .6 + .25 * nz(p, .7))
        if p.z > edge - .4: return hexc(0x6e4c32) * (1 + .12 * nz(p, 4))
        band = int(math.floor((p.z + nz(p, .5) * .35) / .75)) % 3
        base = (hexc(0xb4a6c4), hexc(0x8e7ea8), hexc(0xc8bad2))[band]
        return base.lerp(hexc(0x463a60), ss(-1, -D, p.z) * .75) * (1 + .08 * nz(p, 3))
    P = [lathe(prof, col=col, seg=48, rmod=shape, disp=.16 * Rr / 4, dsc=1.1 * 4 / Rr, dof=seed)]
    rim = lambda a: Rr * shape(a, 0)
    for k in range(roots):   # hanging roots and vines
        a = r.random() * TAU; rr = rim(a) * r.uniform(.72, .9); L = r.uniform(1.4, 3.2)
        P.append(tube([(math.cos(a) * rr, math.sin(a) * rr, -.6), (math.cos(a) * rr * 1.02, math.sin(a) * rr * 1.02, -.6 - L * .5), (math.cos(a + .05) * rr * .98, math.sin(a + .05) * rr * .98, -.6 - L)],
                      [.07, .05, .015], col=G(0x3f6a2e, 0x6a8a3a, -.6 - L, -.6), sides=5))
    for k in range(bushes):
        a = r.random() * TAU; d = rim(a) * r.uniform(.3, .78); zt = .5 - .2 * (d / Rr) ** 2
        P.append(sph(r.uniform(.35, .6), loc=(math.cos(a) * d, math.sin(a) * d, zt + .1), sc=(1.2, 1.2, .8), col=C(0x3f8f3a, .14, up=0x8ad060, upk=.3, o=k), disp=.06, dsc=4, sub=2))
    for k in range(int(Rr * 3)):
        a = r.random() * TAU; d = rim(a) * r.uniform(.2, .92); zt = .5 - .45 * (d / Rr) ** 2
        for m in range(3): P.append(cyl(.04, .35, loc=(math.cos(a) * d + r.uniform(-.1, .1), math.sin(a) * d + r.uniform(-.1, .1), zt + .12), r2=0, v=3, rot=(r.uniform(-.4, .4), r.uniform(-.4, .4), 0), col=G(0x4f9e3c, 0xb0e07a, zt, zt + .3), smooth=False))
    if tree: P += sky_tree(tree[0] * Rr, tree[1] * Rr, .45, tree[2], seed + 1)
    if ruin: P += sky_ruin(ruin[0] * Rr, ruin[1] * Rr, .42, ruin[2], seed + 2)
    for k in range(crystals):
        a = r.random() * TAU; d = rim(a) * .85; h = r.uniform(.6, 1.3)
        P.append(prism((math.cos(a) * d, math.sin(a) * d, -.3 - r.random()), (math.cos(a) * .5, math.sin(a) * .5, -1 if k % 2 else 1), .14, h, h * .4, G(0x5ad8ff, 0xe0fbff, -2, 1)))
    if fall is not None:   # waterfall: a pool on top spilling over the rim, a falling sheet and a mist puff below
        a = fall; ca, sa = math.cos(a), math.sin(a); rr = rim(a)
        water = lambda p, n: hexc(0x7ad0ff).lerp(hexc(0xf4fcff), .35 + .35 * math.sin((p.x * sa - p.y * ca) * 9 + p.z * .7))
        P.append(cyl(1.0, .08, loc=(ca * (rr - 1.4), sa * (rr - 1.4), .44), v=20, col=lambda p, n: hexc(0x5ab8f0).lerp(hexc(0xc8f0ff), .5 + .5 * nz(p, 3)), mat='Cloud', rings=0))
        pts = [(ca * (rr - .6), sa * (rr - .6), .42), (ca * (rr + .15), sa * (rr + .15), .25), (ca * (rr + .45), sa * (rr + .45), -1.5), (ca * (rr + .55), sa * (rr + .55), -D * .6), (ca * (rr + .6), sa * (rr + .6), -D - 3)]
        bm = bmesh.new(); W = .55; side = V((-sa, ca, 0)); vs = []
        for i, p in enumerate(pts):
            p = V(p); vs.append((bm.verts.new(p - side * W * (1 + i * .12)), bm.verts.new(p + side * W * (1 + i * .12))))
        for i in range(len(vs) - 1): bm.faces.new((vs[i][0], vs[i][1], vs[i + 1][1], vs[i + 1][0]))
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=3, use_grid_fill=True)
        bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=.12)
        P.append(finish(new_ob('p', bm), (0, 0, 0), (0, 0, 0), water, 'Cloud', 0, 0, 0, True, 0, 1, 0))
        for k in range(5): P.append(sph(r.uniform(.6, 1.1), loc=(ca * (rr + .6) + r.uniform(-.6, .6), sa * (rr + .6) + r.uniform(-.6, .6), -D - 3 + r.uniform(-.3, .3)), col=lambda p, n: hexc(0xe8f4ff), mat='Cloud', sub=2))
    join(name, P, ground=False, budget=7000)

@prop
def SK_IslandA(): island('SK_IslandA', 7, 9, 21, tree=(.25, .1, 1.1), ruin=(-.35, -.25, 1.0), fall=2.4, bushes=6, roots=12)
@prop
def SK_IslandB(): island('SK_IslandB', 4.5, 6.5, 33, tree=(-.2, .2, .8), crystals=4, bushes=4, roots=8)
@prop
def SK_IslandC(): island('SK_IslandC', 2.6, 4, 47, ruin=(0, 0, .55), bushes=2, roots=5)
@prop
def SK_IslandD(): island('SK_IslandD', 1.6, 2.6, 58, bushes=2, roots=4, crystals=2)

@prop
def SK_Rail():
    vase = [(.09, 0), (.13, .08), (.07, .25), (.12, .48), (.07, .62), (.09, .7)]
    P = [box((4, .5, .22), (0, 0, .11), col=MARBLE, bevel=.04), box((4.1, .46, .16), (0, 0, 1.0), col=MARBLE, bevel=.05)]
    for sx in (-1, 1): P += [box((.42, .55, 1.15), (sx * 1.95, 0, .58), col=MARBLE, bevel=.05), sph(.14, loc=(sx * 1.95, 0, 1.24), col=GOLD_T, sub=2)]
    for k in range(8): P.append(lathe([(r_, z + .22) for r_, z in vase], loc=(-1.53 + k * .44, 0, 0), col=MARBLE, seg=10))
    join('SK_Rail', P)
@prop
def SK_RailBroken():
    vase = [(.09, 0), (.13, .08), (.07, .25), (.12, .48), (.07, .62), (.09, .7)]
    P = [box((4, .5, .22), (0, 0, .11), col=MARBLE, bevel=.04), box((2.4, .46, .16), (-.85, 0, 1.0), rot=(0, R(-4), 0), col=MARBLE, bevel=.05),
         box((.42, .55, 1.15), (-1.95, 0, .58), col=MARBLE, bevel=.05), box((.42, .55, .5), (1.95, 0, .25), col=MARBLE, bevel=.05),
         box((1.3, .42, .16), (1.0, .55, .1), rot=(0, 0, R(18)), col=MARBLE, bevel=.05)]
    for k in range(5): P.append(lathe([(r_, z + .22) for r_, z in vase], loc=(-1.53 + k * .44, 0, 0), col=MARBLE, seg=10))
    P.append(lathe([(r_, z + .22) for r_, z in vase[:3]], loc=(.67, 0, 0), col=MARBLE, seg=10))
    P.append(cyl(.1, .5, loc=(.4, .6, .12), rot=(R(90), 0, .5), col=MARBLE, v=10))
    join('SK_RailBroken', P)
@prop
def SK_Brazier():
    P = [box((.8, .8, .25), (0, 0, .12), col=MARBLE, bevel=.04), lathe([(.26, .25), (.2, .4), (.16, 1.1), (.22, 1.2)], col=MARBLE, seg=16, rmod=lambda a, z: 1 + .06 * math.cos(a * 8)),
         lathe([(.2, 1.18), (.5, 1.3), (.58, 1.5), (.5, 1.52), (0, 1.38)], col=GOLD_T, seg=20)]
    for k in range(5):
        a = k / 5 * TAU; P.append(cyl(.14, .75 - k * .06, loc=(math.cos(a) * .17, math.sin(a) * .17, 1.75), r2=0, v=6, col=G(0x3a9aff, 0xe0f8ff, 1.4, 2.2), mat='Glow', smooth=False))
    P.append(cyl(.1, 1.1, loc=(0, 0, 1.95), r2=0, v=6, col=G(0x7ad0ff, 0xffffff, 1.5, 2.5), mat='Glow', smooth=False))
    join('SK_Brazier', P)

@prop
def SK_Column():
    r = rnd(5); flute = lambda a, z: 1 + .05 * math.cos(a * 12)
    vine = lambda p, n, c: c.lerp(hexc(0x4a9a3a), 1 if (math.sin(math.atan2(p.y, p.x) * 3 + p.z * 2.2) > .82 and p.z < 3.5) else 0)
    P = [box((1.6, 1.6, .4), (0, 0, .2), col=MARBLE, bevel=.06), lathe([(.55, .4), (.5, 2.5), (.47, 4.4)], col=C(0xe8e4f0, .07, sc=1.2, spots=vine), seg=24, rmod=flute),
         cyl(.5, .4, loc=(0, 0, 4.6), r2=.3, v=10, col=MARBLE, smooth=False, disp=.08, dsc=4), box((.9, .7, .5), (1.3, .5, .25), rot=(.1, .2, .6), col=MARBLE, bevel=.06),
         lathe([(.6, 0), (.66, .1), (.6, .14)], loc=(0, 0, .44), col=C(0xe8c060, .08), seg=24)]
    join('SK_Column', P)

@prop
def SK_Arch():
    P = []; gold = C(0xe8c060, .08)
    for sx in (-1, 1):
        P += [box((1.1, 1.1, .4), (sx * 2.2, 0, .2), col=MARBLE, bevel=.05), lathe([(.42, .4), (.4, 3.4)], loc=(sx * 2.2, 0, 0), col=MARBLE, seg=20)]
    pts = [(math.cos(a) * 2.2, 0, 3.4 + math.sin(a) * 2.0) for a in (k / 16 * math.pi for k in range(17))]
    P.append(tube(pts, .38, col=MARBLE, sides=8)); P.append(tube([(x, -.38, z) for x, _, z in pts], .06, col=gold, sides=5))
    join('SK_Arch', P)

def cloud(name, W, H, seed, n):
    """cumulus: big puffs in the middle, smaller toward the ends, flat soft base. Unlit ('Cloud'), shaded in the vertex colours:
    sunlit white crowns, lavender undersides."""
    r = rnd(seed); P = []
    def ccol(p, n):
        k = ss(-.35, .9, n.z) * .5 + ss(-H * .1, H * 1.1, p.z) * .5 + .12 * max(0, n.x * .6 + n.y * -.4)
        return hexc(0xa8b2e0).lerp(hexc(0xffffff), min(1, k)).lerp(hexc(0xfff2e0), ss(.6, 1, n.z) * .25)
    for k in range(n):
        t = (k / (n - 1)) * 2 - 1 + r.uniform(-.08, .08); x = t * W; fall = 1 - abs(t) ** 1.6 * .65
        s = fall * H * r.uniform(.8, 1.1); y = r.uniform(-.3, .3) * W * .35
        P.append(sph(s, loc=(x, y, s * .45 + r.uniform(0, .25) * H * fall), sc=(1.15, 1, .9), col=ccol, mat='Cloud', sub=3))
        if fall > .7 and r.random() < .6: P.append(sph(s * .7, loc=(x + r.uniform(-.4, .4) * s, y + r.uniform(-.5, .5) * s, s * 1.2), col=ccol, mat='Cloud', sub=2))
    ob = join(name, P, ground=False, budget=3500)
    for v in ob.data.vertices:
        if v.co.z < 0: v.co.z *= .1
@prop
def SK_CloudA(): cloud('SK_CloudA', 5, 2.2, 4, 11)
@prop
def SK_CloudB(): cloud('SK_CloudB', 3, 1.7, 9, 8)
@prop
def SK_CloudC(): cloud('SK_CloudC', 8, 2.8, 15, 15)

@prop
def SK_Debris():
    r = rnd(12); P = []
    for k in range(5):
        s = r.uniform(.3, .75); P.append(sph(s, loc=(r.uniform(-2, 2), r.uniform(-1.5, 1.5), r.uniform(-1.5, 1.5)), sc=(1.2, 1, .8), rot=(r.random(), r.random(), r.random()),
                                         col=lambda p, n: (hexc(0x5aa842) if n.z > .55 else hexc(0xa89ab8).lerp(hexc(0x5a4a74), ss(.2, -1, n.z))) * (1 + .1 * nz(p, 3)), disp=.15 * s, dsc=2, dof=k, sub=2))
    join('SK_Debris', P, ground=False)

# ======================================================================
#  CITADEL
# ======================================================================
DARK = C(0x3a2a30, .14, up=0x5a4448, upk=.65, sc=1.6)
IRON = C(0x2a2628, .08, up=0x4a4448)
@prop
def CT_Brazier():
    P = [lathe([(.5, 1.0), (.75, 1.3), (.85, 1.55), (.7, 1.55), (.6, 1.35), (0, 1.25)], col=IRON, seg=16)]
    for k in range(3):
        a = k / 3 * TAU; P.append(tube([(math.cos(a) * .9, math.sin(a) * .9, 0), (math.cos(a) * .5, math.sin(a) * .5, 1.1)], .06, col=IRON, sides=6))
    for k in range(6):
        a = k / 6 * TAU; P.append(cyl(.2, 1.1 - k * .08, loc=(math.cos(a) * .3, math.sin(a) * .3, 1.95), r2=0, v=6, col=G(0xff3a08, 0xffd060, 1.4, 2.6), mat='Glow', smooth=False))
    P.append(cyl(.18, 1.6, loc=(0, 0, 2.3), r2=0, v=6, col=G(0xff8a20, 0xfff0a0, 1.5, 3.1), mat='Glow', smooth=False))
    join('CT_Brazier', P)

@prop
def CT_Banner():
    def cloth(p, n):
        c = hexc(0x8a1a22) * (1 + .08 * nz(p, 3))
        if .22 < math.hypot(p.x, p.z - 3.4) < .4 or (abs(p.x) < .08 and abs(p.z - 3.4) < .3): c = hexc(0xe8b43a)
        if abs(p.x) > .54 or p.z > 4.45: c = hexc(0xe8b43a)
        return c
    bm = bmesh.new(); W, H = 1.3, 3.4; nx, nzz = 14, 28; vs = []
    for j in range(nzz + 1):
        row = []
        for i in range(nx + 1):
            x = -W / 2 + W * i / nx; z = 4.6 - H * j / nzz
            if j == nzz: z += .35 * (1 - abs(x) / (W / 2))   # swallowtail cut
            row.append(bm.verts.new((x, .12 * math.sin(x * 4 + z) * (j / nzz), z)))
        vs.append(row)
    for j in range(nzz):
        for i in range(nx): bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=.04)
    clothob = finish(new_ob('p', bm), (0, 0, 0), (0, 0, 0), cloth, 'Kit', 0, 0, 0, True, 0, 1, 0)
    P = [clothob, cyl(.08, 5.4, loc=(-.75, 0, 2.7), col=IRON, v=8), box((1.7, .1, .1), (0, 0, 4.7), col=IRON, step=0), sph(.12, loc=(-.75, 0, 5.45), col=C(0xe8b43a, .05), sub=1), box((.5, .5, .2), (-.75, 0, .1), col=DARK)]
    join('CT_Banner', P)

@prop
def CT_Spikes():
    P = [box((5, .3, .2), (0, 0, .6), col=IRON), box((5, .3, .2), (0, 0, 1.6), col=IRON)]
    for k in range(11):
        x = -2.4 + k * .48; P.append(cyl(.05, 2.2, loc=(x, 0, 1.1), col=IRON, v=6)); P.append(cyl(.09, .35, loc=(x, 0, 2.35), r2=0, v=4, col=C(0x6a5a5a, .08, up=0x9a8a8a), smooth=False))
    join('CT_Spikes', P)

@prop
def CT_Tower():
    P = [lathe([(3, 0), (2.8, 2), (2.6, 14), (3.1, 14.4), (3.1, 15.4), (0, 15.4)], col=DARK, seg=20)]
    for k in range(10):
        a = k / 10 * TAU; P.append(box((.9, .7, 1.2), (math.cos(a) * 2.8, math.sin(a) * 2.8, 16), rot=(0, 0, a), col=DARK, bevel=.05))
    for z in (5, 9, 12.5):
        for a in (.4, 2.4, 4.4): P.append(box((.6, .2, 1.4), (math.cos(a) * 2.68, math.sin(a) * 2.68, z), rot=(0, 0, a + math.pi / 2), col=G(0xff7a20, 0xffc060, z - .7, z + .7), mat='Glow', step=0))
    P.append(cyl(3.2, 4, loc=(0, 0, 18.4), r2=.2, v=10, col=C(0x2a1a1e, .1, up=0x4a2a2e), smooth=False))
    join('CT_Tower', P, budget=5000)

# ======================================================================
BUILDERS.extend(LATE)
for fn in BUILDERS:
    if ONLY and not any(fn.__name__.startswith(o) for o in ONLY): continue
    fn()

# ---------------- AO bake into the vertex colours ----------------
if not NOAO:
    scene.render.engine = 'CYCLES'; scene.cycles.samples = 48; scene.cycles.device = 'CPU'
    try: scene.render.bake.target = 'VERTEX_COLORS'
    except Exception: pass
    scene.world = bpy.data.worlds.new('w')
    bpy.ops.mesh.primitive_plane_add(size=4000, location=(0, 0, 0)); floor = bpy.context.object
    x = 0
    for ob in KIT:
        w = max(ob.dimensions.x, ob.dimensions.y); ob.location = (x + w / 2, 0, 0); x += w + 30
        bpy.context.view_layer.update()
    for ob in KIT:
        me = ob.data; ao = me.color_attributes.new('AO', 'FLOAT_COLOR', 'POINT'); me.color_attributes.active_color = ao
        bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
        try:
            bpy.ops.object.bake(type='AO', target='VERTEX_COLORS')
        except Exception as e:
            print('BAKE FAIL', ob.name, e); me.color_attributes.remove(ao); continue
        col = me.color_attributes['Col']; ao = me.color_attributes['AO']
        glow = set()
        gi = [i for i, m in enumerate(me.materials) if m and m.name.startswith(('Glow', 'Cloud'))]
        if gi:
            for p in me.polygons:
                if p.material_index in gi: glow.update(p.vertices)
        for i in range(len(me.vertices)):
            if i in glow: continue
            a = ao.data[i].color[0]; k = .3 + .7 * a ** .8
            c = col.data[i].color; col.data[i].color = (c[0] * k, c[1] * k, c[2] * k, 1)
        me.color_attributes.remove(ao); me.color_attributes.active_color = me.color_attributes['Col']
        print('AO', ob.name, len(me.vertices))
    bpy.data.objects.remove(floor)
    for ob in KIT: ob.location = (0, 0, 0)

for ob in KIT: print('KIT', ob.name, 'tris', sum(len(p.vertices) - 2 for p in ob.data.polygons), 'size %.1f %.1f %.1f' % tuple(ob.dimensions))
print('TOTAL TRIS', sum(sum(len(p.vertices) - 2 for p in ob.data.polygons) for ob in KIT))
bpy.ops.object.select_all(action='DESELECT')
for ob in KIT: ob.select_set(True)
glb = os.path.join(OUT, 'world_dress.glb')
bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', use_selection=True, export_yup=True, export_animations=False)
print('EXPORTED', glb, os.path.getsize(glb))

if PREVIEW:   # one contact sheet per world prefix
    scene.render.engine = 'BLENDER_EEVEE'; scene.render.resolution_x, scene.render.resolution_y = 1600, 800
    w = bpy.data.worlds.new('pw'); scene.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (*lin(hexc(0x9fb8d4)), 1); w.node_tree.nodes['Background'].inputs[1].default_value = .8
    sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 3.5; so = bpy.data.objects.new('sun', sun); so.rotation_euler = (R(50), 0, R(35)); scene.collection.objects.link(so)
    cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); scene.collection.objects.link(cam); scene.camera = cam
    try: scene.view_settings.view_transform = 'AgX'; scene.view_settings.look = 'AgX - Punchy'
    except Exception: pass
    for pre in ('D_', 'F_', 'V_', 'C_', 'S_', 'M_', 'K_', 'SK_', 'CT_'):
        grp = [o for o in KIT if o.name.startswith(pre) and not (pre == 'S_' and o.name.startswith('SK_'))]
        if not grp: continue
        small = [o for o in grp if max(o.dimensions) < 12]
        for o in KIT: o.hide_render = o not in small
        x = 0
        for o in small: w2 = max(o.dimensions.x, o.dimensions.y); o.location = (x + w2 / 2, 0, 0); x += w2 + 1.5
        span = x; cam.location = (span / 2, -span * .75 - 4, span * .38 + 3); cam.rotation_euler = (R(68), 0, 0); cd.lens = 35
        scene.render.filepath = os.path.join(OUT, 'dress_' + pre.strip('_') + '.png'); bpy.ops.render.render(write_still=True)
        for o in small: o.location = (0, 0, 0)
        big = [o for o in grp if max(o.dimensions) >= 12]
        if big:
            for o in KIT: o.hide_render = o not in big
            x = 0
            for o in big: w2 = max(o.dimensions.x, o.dimensions.y); o.location = (x + w2 / 2, 0, 0); x += w2 + 4
            span = max(x, 30); cam.location = (span / 2, -span * 1.1, span * .45); cam.rotation_euler = (R(72), 0, 0)
            scene.render.filepath = os.path.join(OUT, 'dress_' + pre.strip('_') + '_big.png'); bpy.ops.render.render(write_still=True)
            for o in big: o.location = (0, 0, 0)
    print('PREVIEWS DONE')
