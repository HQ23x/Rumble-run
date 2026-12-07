"""LVX obstacle kit — studio-quality replacements for the code-built hazard visuals.

Run:  blender -b --factory-startup -P tools/blender/obstacle_kit.py -- [out.glb] [preview.png]
Writes assets/models/props/lvx_obstacles.glb. Every piece matches the size / origin of the primitive it replaces in
src/lvx_mech*.js (game axes: y up), so the game only swaps geometry + material and keeps its own animation:
  O_SpringBase_Mush / O_SpringCap_Mush   glowcap mushroom (stem + spotted dome)      base centred, h .3 / cap centred
  O_SpringBase_Pad  / O_SpringCap_Pad    steel coil pad with chevron plate
  O_ButtonBase                           riveted ring the glowing button sits in   (r .9, h .16, centred)
  O_Vent                                 iron grate with bolts                       (1.2 x .14 x 1.2, origin bottom)
  O_Spike / O_SpikePlate                 bevelled steel spike (r .16 h .9 centred) / perforated plate (1 x .06 x 1)
  O_Crusher_Stone / O_Crusher_Metal      2.2 cube, origin bottom centre: carved block with teeth / piston head with stripes
  O_Ram                                  pendulum: bracket at the origin, chains, spiked iron-banded log centred at y -5.3, axis x
  O_Log / O_Barrel                       r 1, h 1 along y, centred (game scales to radius / length)
  O_Gear / O_Arm                         toothed hub (r .6, axis y) / riveted girder 1 m tall (game scales y = R)
  O_Post / O_Beam                        pendulum gantry: iron post 6.7 m (origin bottom) / beam 1 m along x, centred
  O_Icicle / O_Stalactite / O_Rivet      r .55 h 1.8 along +y, centred (the game flips them to point down)
  O_SweepPost / O_SweepLog|Blade|Beam    sweeper pivot (origin bottom, h 1.1) / bars 1 m along x, centred (scaled to 2R)
  O_CannonBase / O_CannonTube            carriage (origin bottom) / barrel along y, centred, h 1.6, rim on top
  O_GateBar / O_GateBeam                 spear bar (h 3.4 centred) / strapped beam 1 m along x, centred
"""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = next((os.path.abspath(a) for a in argv if a.endswith('.glb')), os.path.join(ROOT, 'assets', 'models', 'props', 'lvx_obstacles.glb'))
PREVIEW = next((a for a in argv if a.endswith('.png')), None)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
rnd = random.Random(11)

def lin(h):
    c = ((h >> 16 & 255) / 255, (h >> 8 & 255) / 255, (h & 255) / 255)
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)
MATS = {}
def mat(name, col, rough=.6, metal=0., emit=0.):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*lin(col), 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit: b.inputs['Emission Color'].default_value = (*lin(col), 1); b.inputs['Emission Strength'].default_value = emit
    MATS[name] = m; return m

# game (x, y, z) -> blender (x, -z, y)
def G(x, y, z): return Vector((x, -z, y))
def apply_all(ob):
    bpy.context.view_layer.objects.active = ob
    for md in list(ob.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
def finish(ob, m, bevel=0., seg=2, smooth=True):
    ob.data.materials.clear(); ob.data.materials.append(m)
    if bevel:
        md = ob.modifiers.new('b', 'BEVEL'); md.width = bevel; md.segments = seg; md.limit_method = 'ANGLE'
    apply_all(ob)
    for p in ob.data.polygons: p.use_smooth = smooth
    return ob
def cyl(r, h, n=24, at=(0, 0, 0), r2=None, axis='y'):
    bpy.ops.mesh.primitive_cone_add(vertices=n, radius1=r, radius2=r if r2 is None else r2, depth=h, location=(0, 0, 0))
    ob = bpy.context.object
    if axis == 'x': ob.rotation_euler = (0, math.pi / 2, 0)
    elif axis == 'z': ob.rotation_euler = (math.pi / 2, 0, 0)
    bpy.ops.object.transform_apply(rotation=True); ob.location = G(*at); bpy.ops.object.transform_apply(location=True); return ob
def box(sx, sy, sz, at=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=G(*at)); ob = bpy.context.object; ob.scale = (sx, sz, sy)
    bpy.ops.object.transform_apply(scale=True); return ob
def sphere(r, at=(0, 0, 0), sub=3, sq=1.):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r, location=G(*at)); ob = bpy.context.object; ob.scale = (1, 1, sq)
    bpy.ops.object.transform_apply(scale=True); return ob
def join(obs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]; bpy.ops.object.join(); ob = bpy.context.object; ob.name = name; ob.data.name = name
    return ob
def noise_disp(ob, amt, scale=1.5, seed=0):
    for v in ob.data.vertices:
        p = v.co; n = math.sin(p.x * 3.1 * scale + seed) * math.cos(p.y * 2.7 * scale) * math.sin(p.z * 3.3 * scale + 1.7)
        v.co = p + v.normal * n * amt

M_STEEL = mat('Steel', 0xb8bcc4, .32, .85); M_DARK = mat('Iron', 0x34363c, .55, .7); M_BRASS = mat('Brass', 0xd8a848, .35, .9)
M_WOOD = mat('Wood', 0x7a5232, .8); M_WOOD2 = mat('WoodDark', 0x553a24, .85); M_STONE = mat('Stone', 0x8c8478, .9)
M_STONE2 = mat('StoneDark', 0x5e584f, .9); M_RED = mat('MushRed', 0xd8382c, .45); M_CREAM = mat('MushCream', 0xf2e6c8, .6)
M_SPOT = mat('MushSpot', 0xfff6e0, .5); M_GLOWB = mat('GlowCyan', 0x6ae8ff, .3, 0, 2.0); M_YEL = mat('Hazard', 0xf2c21a, .5)
M_ICE = mat('Ice', 0xcfeeff, .08); M_CRYS = mat('Crystal', 0x9a7cff, .15, 0, .8); M_ROPE = mat('Rope', 0xb08a58, .9)

pieces = []
# ---- spring: glowcap mushroom
st = cyl(.42, .3, 20, (0, 0, 0), .32); noise_disp(st, .02); finish(st, M_CREAM, .03)
ring = cyl(.85, .08, 24, (0, -.12, 0), .8); finish(ring, M_WOOD2, .02)
pieces.append(join([st, ring], 'O_SpringBase_Mush'))
dome = sphere(.82, (0, -.05, 0), 3, .55)
bm = bmesh.new(); bm.from_mesh(dome.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -.05], context='VERTS'); bm.to_mesh(dome.data); bm.free()
finish(dome, M_RED, 0); dome.modifiers.new('s', 'SOLIDIFY').thickness = .08; apply_all(dome)
under = cyl(.8, .04, 24, (0, -.06, 0)); finish(under, M_CREAM, .01)
spots = []
for k in range(9):
    a = k * 2.399; rr_ = .25 + .5 * ((k * .37) % 1); h = math.sqrt(max(0, 1 - (rr_ / .82) ** 2)) * .82 * .55 - .05
    s = sphere(.09 + .04 * (k % 3), (math.cos(a) * rr_, h + .01, math.sin(a) * rr_), 2, .35); finish(s, M_SPOT); spots.append(s)
pieces.append(join([dome, under] + spots, 'O_SpringCap_Mush'))
# ---- spring: steel coil pad
base = cyl(.85, .12, 28, (0, -.09, 0)); finish(base, M_DARK, .03)
coil = []
for k in range(3):
    bpy.ops.mesh.primitive_torus_add(major_radius=.55, minor_radius=.05, major_segments=28, minor_segments=6, location=G(0, -.02 + k * .07, 0)); t = bpy.context.object; finish(t, M_STEEL); coil.append(t)
pieces.append(join([base] + coil, 'O_SpringBase_Pad'))
plate = cyl(.72, .14, 28); finish(plate, M_DARK, .03)
chev = []
for k in range(4):
    a = k * math.pi / 2; b_ = box(.5, .03, .12, (math.cos(a) * .38, .075, math.sin(a) * .38)); b_.rotation_euler = (0, 0, -a); bpy.ops.object.transform_apply(rotation=True); finish(b_, M_YEL); chev.append(b_)
pieces.append(join([plate] + chev, 'O_SpringCap_Pad'))
# ---- button base
bb = cyl(.9, .16, 32, (0, 0, 0), .84); finish(bb, M_DARK, .03)
rv = []
for k in range(8):
    a = k * math.pi / 4; s = sphere(.05, (math.cos(a) * .76, .08, math.sin(a) * .76), 1); finish(s, M_BRASS); rv.append(s)
pieces.append(join([bb] + rv, 'O_ButtonBase'))
# ---- vent grate
frame = box(1.2, .14, 1.2, (0, .07, 0)); finish(frame, M_DARK, .03)
bars = []
for k in range(5): b_ = box(.08, .05, 1.0, (-.4 + k * .2, .145, 0)); finish(b_, M_STEEL, .01); bars.append(b_)
glow = box(1.0, .02, 1.0, (0, .1, 0)); finish(glow, mat('VentGlow', 0xff6a20, .5, 0, 3.0))
bolts = [finish(sphere(.045, (x, .145, z), 1), M_BRASS) for x in (-.52, .52) for z in (-.52, .52)]
pieces.append(join([frame, glow] + bars + bolts, 'O_Vent'))
# ---- spike + plate
sp = cyl(.16, .9, 8, (0, 0, 0), .0); finish(sp, M_STEEL, .012, 1, False)
collar = cyl(.2, .1, 8, (0, -.42, 0)); finish(collar, M_DARK, .01)
pieces.append(join([sp, collar], 'O_Spike'))
pl = box(1, .06, 1, (0, .03, 0)); finish(pl, M_DARK, .008)
pieces.append(join([pl], 'O_SpikePlate'))
# ---- crushers (2.2 cube, origin bottom centre)
cs = box(2.2, 2.0, 2.2, (0, 1.2, 0)); noise_disp(cs, .03, 2); finish(cs, M_STONE, .06)
band = box(2.3, .25, 2.3, (0, 1.65, 0)); finish(band, M_DARK, .02)
teeth = [finish(cyl(0., .4, 4, (x, .2, z), .16), M_STONE2, .01) for x in (-.8, -.27, .27, .8) for z in (-.8, 0, .8)]
eyes = [finish(box(.38, .22, .06, (x, 1.25, 1.12)), mat('CrushEye', 0xff5a2a, .4, 0, 2.5)) for x in (-.5, .5)]
brow = finish(box(1.5, .14, .12, (0, 1.45, 1.12)), M_STONE2, .02)
pieces.append(join([cs, band, brow] + teeth + eyes, 'O_Crusher_Stone'))
cm = box(2.2, 1.6, 2.2, (0, 1.0, 0)); finish(cm, M_DARK, .05)
stripes = []
for k in range(6):
    for zf in (1.12, -1.12):
        s_ = box(.22, .55, .04, (-.85 + k * .34, .45, zf)); s_.rotation_euler = (0, .6, 0); bpy.ops.object.transform_apply(rotation=True); finish(s_, M_YEL if k % 2 == 0 else M_DARK); stripes.append(s_)
rod = cyl(.35, .8, 20, (0, 2.2, 0)); finish(rod, M_STEEL, .02)
pieces.append(join([cm, rod] + stripes, 'O_Crusher_Metal'))
# ---- pendulum ram: bracket, chains, spiked banded log (axis x) centred at y -5.3
br = box(.6, .3, .6, (0, 0, 0)); finish(br, M_DARK, .03)
links = []
for side in (-.45, .45):
    for k in range(9):
        bpy.ops.mesh.primitive_torus_add(major_radius=.13, minor_radius=.035, major_segments=10, minor_segments=5, location=G(side, -.35 - k * .5, 0)); t = bpy.context.object
        t.rotation_euler = (math.pi / 2, 0, (k % 2) * math.pi / 2) ; bpy.ops.object.transform_apply(rotation=True); finish(t, M_DARK); links.append(t)
log = cyl(.55, 1.6, 20, (0, -5.3, 0), axis='x'); noise_disp(log, .02, 3); finish(log, M_WOOD, .03)
bands = [finish(cyl(.6, .12, 20, (x, -5.3, 0), axis='x'), M_DARK, .01) for x in (-.6, 0, .6)]
spikes = []
for k in range(10):
    a = k * 2 * math.pi / 10; x = -.3 if k % 2 else .3
    s_ = cyl(.09, .45, 6, (0, 0, 0), 0.); s_.rotation_euler = (0, 0, 0)
    s_.matrix_world = Matrix.Translation(G(x, -5.3 + math.sin(a) * .72, math.cos(a) * .72)) @ Matrix.Rotation(-a + math.pi / 2, 4, 'X')
    bpy.ops.object.transform_apply(location=True, rotation=True); finish(s_, M_STEEL, 0, 1, False); spikes.append(s_)
pieces.append(join([br, log] + links + bands + spikes, 'O_Ram'))
# ---- rollers (r 1, h 1 along y)
lg = cyl(1, 1, 22); noise_disp(lg, .03, 2.5); finish(lg, M_WOOD, .04)
ends = [finish(cyl(.86, .02, 22, (0, y, 0)), mat('LogEnd', 0xc8a070, .8)) for y in (-.505, .505)]
rings_ = [finish(cyl(r, .022, 22, (0, y, 0)), M_WOOD2) for y in (-.51, .51) for r in (.3, .6)]
pieces.append(join([lg] + ends + rings_, 'O_Log'))
ba = cyl(1, 1, 24, (0, 0, 0));
for v in ba.data.vertices:
    v.co.x *= 1 + .12 * (1 - (v.co.z * 2) ** 2); v.co.y *= 1 + .12 * (1 - (v.co.z * 2) ** 2)
finish(ba, M_WOOD, .03)
hoops = [finish(cyl(1.1, .07, 24, (0, y, 0), 1.1), M_DARK, .01) for y in (-.38, .38)]
pieces.append(join([ba] + hoops, 'O_Barrel'))
# ---- gear hub + arm
gh = cyl(.42, .4, 24); finish(gh, M_BRASS, .02)
teeth = []
for k in range(12):
    a = k * math.pi / 6; t = box(.16, .34, .2, (math.cos(a) * .5, 0, math.sin(a) * .5)); t.rotation_euler = (0, 0, -a); bpy.ops.object.transform_apply(rotation=True); finish(t, M_BRASS, .02); teeth.append(t)
axle = cyl(.14, .55, 12); finish(axle, M_DARK)
pieces.append(join([gh, axle] + teeth, 'O_Gear'))
gi = box(.16, 1, .16); finish(gi, M_DARK, .015)
rivs = [finish(sphere(.035, (.09, y, 0), 1), M_BRASS) for y in (-.4, -.2, 0, .2, .4)]
pieces.append(join([gi] + rivs, 'O_Arm'))
# ---- droppers (r .55, h 1.8, tip +y, centred)
ic = cyl(.55, 1.8, 9, (0, 0, 0), 0.); noise_disp(ic, .04, 2); finish(ic, M_ICE, .02)
ic2 = cyl(.2, .8, 7, (.3, -.4, .1), 0.); finish(ic2, M_ICE)
pieces.append(join([ic, ic2], 'O_Icicle'))
ca = cyl(.55, 1.8, 7, (0, 0, 0), .05); noise_disp(ca, .06, 2); finish(ca, M_STONE2, .03)
gems = [finish(cyl(.12, .5, 6, (math.cos(k * 2.1) * .3, -.5 + k * .2, math.sin(k * 2.1) * .3), 0.), M_CRYS) for k in range(4)]
pieces.append(join([ca] + gems, 'O_Stalactite'))
rvt = cyl(.22, 1.3, 12, (0, -.25, 0)); finish(rvt, M_STEEL, .02)
head = cyl(.55, .4, 20, (0, .7, 0), .45); finish(head, M_STEEL, .04)
pieces.append(join([rvt, head], 'O_Rivet'))

# ================= pass 5: the last primitive-built things =================
def bm_obj(name, build):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); build(bm); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); scene.collection.objects.link(ob)
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob; return ob
def single(ob, name):   # one-material piece whose geometry the game borrows (it keeps its own glow material)
    ob.name = name; ob.data.name = name; return ob
M_LILY = mat('Lily', 0x4f8f30, .55); M_LILYV = mat('LilyVein', 0x86c25a, .5); M_LILYU = mat('LilyUnder', 0x7a3a4a, .7)
M_SLAB = mat('SlabBody', 0xd0d2d8, .6, .08); M_SLABT = mat('SlabTop', 0x8e9098, .75, .04); M_RUNE = mat('SlabGlow', 0xffffff, .3, 0, 2.5)
M_SAND = mat('Sand', 0xd8b880, .95); M_SNOW = mat('Snow', 0xeef6ff, .7); M_MUD = mat('Mud', 0x5a4a2a, .35); M_PEB = mat('Pebble', 0x8a7c6a, .85)
M_GRASS = mat('DryGrass', 0xa89a52, .8); M_GOLD = mat('Gold', 0xffc53a, .25, 1.0)

# ---- lily pad: notched leaf, radius 1, top surface at y 0, curled rim, radial veins, purple underside
def lily(bm):
    n, rings, notch = 44, 6, .32
    angs = [notch + (2 * math.pi - 2 * notch) * k / n for k in range(n + 1)]
    top = [[None] * (n + 1) for _ in range(rings + 1)]; bot = []
    c = bm.verts.new(G(0, .03, 0))
    for i in range(1, rings + 1):
        r = i / rings
        for k, a in enumerate(angs):
            rr = r * (1 + .035 * math.sin(a * 7) + .02 * math.sin(a * 13))
            y = .03 * (1 - r * r) + (.07 * ((r - .82) / .18) ** 2 if r > .82 else 0) + .01 * math.sin(a * 9 + r * 6)
            top[i][k] = bm.verts.new(G(math.cos(a) * rr, y, math.sin(a) * rr))
    for k, a in enumerate(angs):
        rr = 1 + .035 * math.sin(a * 7) + .02 * math.sin(a * 13); bot.append(bm.verts.new(G(math.cos(a) * rr * .97, -.12, math.sin(a) * rr * .97)))
    cb = bm.verts.new(G(0, -.12, 0))
    for k in range(n):
        bm.faces.new([c, top[1][k], top[1][k + 1]])
        for i in range(1, rings): bm.faces.new([top[i][k], top[i + 1][k], top[i + 1][k + 1], top[i][k + 1]])
        bm.faces.new([top[rings][k], bot[k], bot[k + 1], top[rings][k + 1]])
        bm.faces.new([cb, bot[k + 1], bot[k]])
    bm.faces.new([c, cb, bot[0], top[rings][0]] + [top[i][0] for i in range(rings - 1, 0, -1)])
    bm.faces.new([c] + [top[i][n] for i in range(1, rings + 1)] + [bot[n], cb])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
lp = bm_obj('lp', lily); lp.data.materials.append(M_LILY); lp.data.materials.append(M_LILYU)
for p in lp.data.polygons:
    p.use_smooth = True
    if p.center.z < -.08: p.material_index = 1
veins = []
for k in range(9):
    a = .32 + (2 * math.pi - .64) * (k + .5) / 9
    v = box(.86, .025, .05, (math.cos(a) * .5, .045, math.sin(a) * .5)); v.rotation_euler = (0, 0, -a); bpy.ops.object.transform_apply(rotation=True); finish(v, M_LILYV, .01); veins.append(v)
mid = cyl(.09, .04, 12, (0, .05, 0)); finish(mid, M_LILYV, .01)
pieces.append(join([lp, mid] + veins, 'O_LilyPad'))
# ---- lotus: layered petals, origin at the base, r ~.32 (single mesh: the game paints it with its own glow colour)
pet = []
for layer, (cnt, ln, tilt, y) in enumerate(((8, .3, .95, .02), (6, .24, .6, .06), (5, .16, .3, .1))):
    for k in range(cnt):
        a = k * 2 * math.pi / cnt + layer * .4
        s = sphere(1, (0, 0, 0), 2); s.scale = (ln * .5, ln * .22, .045 + ln * .05); bpy.ops.object.transform_apply(scale=True)
        s.matrix_world = Matrix.Translation(G(math.cos(a) * ln * .45, y + math.sin(tilt) * ln * .3, math.sin(a) * ln * .45)) @ Matrix.Rotation(-a, 4, 'Z') @ Matrix.Rotation(-tilt, 4, 'Y')
        bpy.ops.object.transform_apply(location=True, rotation=True); pet.append(s)
pet.append(sphere(.07, (0, .12, 0), 2, .7))
lot = join(pet, 'O_Lotus'); finish(lot, M_LILYV); single(lot, 'O_Lotus'); pieces.append(lot)

# ---- carved mech slab for blinking / timed / orbit platforms: 3 x 4 footprint, .5 thick, origin = top centre
sb = box(3, .44, 4, (0, -.28, 0)); finish(sb, M_SLAB, .07, 3)
stp = box(2.64, .07, 3.64, (0, -.035, 0)); finish(stp, M_SLABT, .025, 2)
rune = []
bpy.ops.mesh.primitive_torus_add(major_radius=.95, minor_radius=.05, major_segments=48, minor_segments=8, location=G(0, .015, 0)); t_ = bpy.context.object; t_.scale = (1, 1, .5); bpy.ops.object.transform_apply(scale=True); rune.append(finish(t_, M_RUNE))
for k in range(4):
    a = k * math.pi / 2 + math.pi / 4; r_ = box(.5, .05, .1, (math.cos(a) * 1.35, .012, math.sin(a) * 1.35)); r_.rotation_euler = (0, 0, -a); bpy.ops.object.transform_apply(rotation=True); rune.append(finish(r_, M_RUNE))
rune.append(finish(cyl(.24, .05, 20, (0, .012, 0)), M_RUNE))
for (sx, sz) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
    rune.append(finish(box(.55, .1, .14, (sx * 1.2, -.01, sz * 1.78)), M_BRASS, .02)); rune.append(finish(box(.14, .1, .55, (sx * 1.38, -.01, sz * 1.6)), M_BRASS, .02))
for k in range(5):
    for sz in (-1, 1): rune.append(finish(sphere(.045, (-1.2 + k * .6, -.26, sz * 2.0), 1), M_BRASS))
pieces.append(join([sb, stp] + rune, 'O_Slab'))
# glow trim (single mesh): a rounded band around a 3 x 4 footprint, .08 tall, centred
tr = []
for (sx, sy, x, z) in ((3.24, .14, 0, 2.05), (3.24, .14, 0, -2.05), (.14, 4.24, 1.55, 0), (.14, 4.24, -1.55, 0)):
    tr.append(finish(box(sx, .1, sy, (x, 0, z)), M_RUNE, .035, 2))
trim = join(tr, 'O_Trim'); single(trim, 'O_Trim'); pieces.append(trim)
# ---- button lens: faceted dome r .6, h .2 centred (single mesh, keeps the game's colour-changing material)
bl_ = cyl(.6, .1, 24, (0, -.05, 0), .58); finish(bl_, M_RUNE, .015)
dm = sphere(.52, (0, -.02, 0), 2, .3)
bm = bmesh.new(); bm.from_mesh(dm.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -.03], context='VERTS'); bm.to_mesh(dm.data); bm.free(); finish(dm, M_RUNE, 0, 1, False)
btn = join([bl_, dm], 'O_ButtonCap'); single(btn, 'O_ButtonCap'); pieces.append(btn)

# ---- sinking mounds (3 x 3 footprint, top at y 0, .6 deep): sand / snow slush / bog mud
def mound(name, m_top, extra, m_dark=None, m_rim=None):
    """quicksand-style pit: flat basin that sinks into a central funnel with concentric ripples, ringed by stones"""
    g_ = bm_obj(name + '_m', lambda bm: bmesh.ops.create_grid(bm, x_segments=26, y_segments=26, size=1.5))
    mx = max(max(abs(v.co.x), abs(v.co.y)) for v in g_.data.vertices)
    for v in g_.data.vertices: v.co.x *= 1.44 / mx; v.co.y *= 1.44 / mx
    for v in g_.data.vertices:
        x, y_ = v.co.x, v.co.y; r = math.hypot(x, y_); a = math.atan2(y_, x)
        f = max(0., 1 - r / 1.25); v.co.z = -.13 * f ** 1.6 + .016 * math.sin(r * 15 - a * 1.0) * min(1., r / .3) * (1 - .6 * f) + .008 * math.sin(x * 9 + y_ * 7)
    if m_dark:
        g_.data.materials.append(m_top); g_.data.materials.append(m_dark)
        for p in g_.data.polygons: p.material_index = 1 if math.hypot(p.center.x, p.center.y) < .5 else 0
        sk = g_.modifiers.new('s', 'SOLIDIFY'); sk.thickness = .45; sk.offset = -1; apply_all(g_)
        for p in g_.data.polygons: p.use_smooth = True
    else:
        sk = g_.modifiers.new('s', 'SOLIDIFY'); sk.thickness = .45; sk.offset = -1; finish(g_, m_top, 0)
    obs = [g_] + extra()
    if m_rim:
        k = 0
        for side in range(4):
            for j in range(7):
                t = -1.32 + j * .44 + rp.uniform(-.06, .06); e = 1.42 + rp.uniform(-.04, .04)
                x, z = [(t, e), (e, -t), (-t, -e), (-e, t)][side]
                st_ = sphere(rp.uniform(.15, .22), (x, rp.uniform(-.04, .03), z), 2, rp.uniform(.55, .75)); noise_disp(st_, .025, 3, k); finish(st_, m_rim); obs.append(st_); k += 1
    return join(obs, name)
rp = random.Random(4)
def sand_extra():
    o = []
    for k in range(5): o.append(finish(sphere(rp.uniform(.05, .1), (rp.uniform(-1.1, 1.1), .0, rp.uniform(-1.1, 1.1)), 1, .6), M_PEB))
    for k in range(2):
        cx, cz = rp.uniform(-1, 1), rp.uniform(-1, 1)
        for j in range(5):
            b_ = cyl(.02, .38, 4, (cx + rp.uniform(-.1, .1), .18, cz + rp.uniform(-.1, .1)), 0.); b_.rotation_euler = (rp.uniform(-.4, .4), rp.uniform(-.4, .4), 0); bpy.ops.object.transform_apply(rotation=True); finish(b_, M_GRASS, 0, 1, False); o.append(b_)
    return o
def snow_extra():
    return [finish(sphere(rp.uniform(.08, .16), (rp.uniform(-1.1, 1.1), .06, rp.uniform(-1.1, 1.1)), 2, .5), M_ICE) for k in range(6)]
def mud_extra():
    o = [finish(sphere(rp.uniform(.07, .12), (rp.uniform(-1, 1), .05, rp.uniform(-1, 1)), 2, .45), mat('MudBubble', 0x7a6a4a, .15)) for k in range(6)]
    for k in range(3):
        cx, cz = rp.uniform(-1.1, 1.1), rp.uniform(-1.1, 1.1)
        for j in range(4):
            b_ = cyl(.025, .6, 5, (cx + rp.uniform(-.08, .08), .28, cz + rp.uniform(-.08, .08)), .01); finish(b_, mat('Reed', 0x6a7a3a, .7), 0, 1, False); o.append(b_)
        o.append(finish(cyl(.05, .18, 8, (cx, .62, cz)), mat('Cattail', 0x5a3a22, .8)))
    return o
pieces.append(mound('O_Sink_Sand', M_SAND, sand_extra, mat('SandDeep', 0x9a7a48, .95), mat('Sandstone', 0xb48a5a, .85)))
pieces.append(mound('O_Sink_Snow', M_SNOW, snow_extra, mat('Slush', 0xa8c8e0, .25), M_ICE))
pieces.append(mound('O_Sink_Mud', M_MUD, mud_extra, mat('MudDeep', 0x3a2e1a, .3), mat('BogStone', 0x5e6a4a, .9)))

# ---- rollers: packed snowball / craggy boulder (r 1, centred)
sn = sphere(1, (0, 0, 0), 4); noise_disp(sn, .05, 1.2, 1); finish(sn, M_SNOW)
clumps = [finish(sphere(rp.uniform(.12, .18), (math.cos(a) * .9, math.sin(a * 1.7) * .4, math.sin(a) * .92), 2), M_SNOW) for a in (0.3, 1.9, 3.4, 4.6, 5.7)]
twig = cyl(.04, .7, 5, (.6, .6, .4), .02); twig.rotation_euler = (.6, 0, .8); bpy.ops.object.transform_apply(rotation=True); finish(twig, M_WOOD2, 0, 1, False)
pieces.append(join([sn, twig] + clumps, 'O_Snowball'))
bo = sphere(1, (0, 0, 0), 4)
for v in bo.data.vertices:
    p = v.co; n_ = .16 * math.sin(p.x * 3.3 + 1) * math.cos(p.y * 2.9) + .1 * math.sin(p.z * 4.7 + p.x * 2) + .06 * math.sin(p.y * 9)
    v.co = p * (1 + n_)
finish(bo, M_STONE, 0, 1, True)
moss = sphere(.95, (0, .22, 0), 3, .45); finish(moss, mat('Moss', 0x5a7a34, .9))
bm = bmesh.new(); bm.from_mesh(moss.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < .12], context='VERTS'); bm.to_mesh(moss.data); bm.free()
pieces.append(join([bo, moss], 'O_Boulder'))

# ---- updraft fan (2.2 x .15 x 2.2, origin bottom): round housing, grille, blades (O_FanBlades spins in the game)
fh = cyl(1.1, .15, 36, (0, .075, 0), 1.04); finish(fh, M_DARK, .03)
fr = []
bpy.ops.mesh.primitive_torus_add(major_radius=.98, minor_radius=.06, major_segments=32, minor_segments=6, location=G(0, .16, 0)); fr.append(finish(bpy.context.object, M_STEEL))
for k in range(4):
    a = k * math.pi / 4; b_ = box(1.9, .03, .05, (0, .17, 0)); b_.rotation_euler = (0, 0, a); bpy.ops.object.transform_apply(rotation=True); finish(b_, M_STEEL); fr.append(b_)
fr += [finish(box(.3, .04, .12, (math.cos(a) * .95, .16, math.sin(a) * .95)), M_YEL) for a in (0, math.pi / 2, math.pi, 3 * math.pi / 2)]
pieces.append(join([fh] + fr, 'O_FanBase'))
bla = []
for k in range(5):
    a = k * 2 * math.pi / 5; b_ = box(.8, .03, .26, (math.cos(a) * .45, 0, math.sin(a) * .45)); b_.rotation_euler = (.35, 0, -a); bpy.ops.object.transform_apply(rotation=True); finish(b_, M_STEEL, .01); bla.append(b_)
bla.append(finish(cyl(.16, .08, 16), M_BRASS, .01))
pieces.append(join(bla, 'O_FanBlades'))
# ---- geyser vent (1.4 x .18 x 1.4, origin bottom): crusted rock cone with a steaming throat
gv = cyl(.9, .4, 20, (0, .1, 0), .42); noise_disp(gv, .05, 2.4); finish(gv, M_STONE2, .03)
lip = cyl(.44, .06, 18, (0, .3, 0), .38); finish(lip, mat('Crust', 0xd8c8a0, .9))
th_ = cyl(.34, .05, 16, (0, .31, 0)); finish(th_, mat('Throat', 0x1a1410, .9))
crust = [finish(sphere(rp.uniform(.1, .18), (math.cos(a) * .7, .04, math.sin(a) * .7), 1, .5), mat('Crust', 0xd8c8a0, .9)) for a in (0, 1.4, 2.6, 3.9, 5.1)]
pieces.append(join([gv, lip, th_] + crust, 'O_Geyser'))
# geyser jet / updraft swirl (single meshes, game keeps its translucent materials)
jt = cyl(.55, 6, 16, (0, 0, 0), .85)
bm = bmesh.new(); bm.from_mesh(jt.data); bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 1], cuts=10); bm.to_mesh(jt.data); bm.free()
for v in jt.data.vertices:
    a = math.atan2(v.co.y, v.co.x); h = v.co.z; w = 1 + .16 * math.sin(a * 5 + h * 2.2) + .08 * math.sin(a * 9 - h * 4)
    v.co.x *= w; v.co.y *= w
bm = bmesh.new(); bm.from_mesh(jt.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if abs(f.normal.z) > .9], context='FACES_ONLY'); bm.to_mesh(jt.data); bm.free()
finish(jt, M_ICE); single(jt, 'O_Jet'); pieces.append(jt)
sw = []
for k in range(3):
    a0 = k * 2 * math.pi / 3
    def rib(bm, a0=a0):
        vs = []
        for j in range(13):
            a = a0 + j * .14; r = 1.1; y = j * .02
            vs.append((bm.verts.new(G(math.cos(a) * r, y - .03, math.sin(a) * r)), bm.verts.new(G(math.cos(a) * r, y + .05 - j * .003, math.sin(a) * r))))
        for j in range(12): bm.faces.new([vs[j][0], vs[j + 1][0], vs[j + 1][1], vs[j][1]])
    sw.append(bm_obj('sw%d' % k, rib))
swirl = join(sw, 'O_Swirl'); finish(swirl, M_ICE); single(swirl, 'O_Swirl'); pieces.append(swirl)

# ---- finish-gate gem: brilliant cut r .55 (single mesh, keeps the game's emissive material)
def gem(bm):
    n = 8; tbl = [bm.verts.new(G(math.cos(k * 2 * math.pi / n) * .28, .3, math.sin(k * 2 * math.pi / n) * .28)) for k in range(n)]
    gir = [bm.verts.new(G(math.cos((k + .5) * 2 * math.pi / n) * .55, .08, math.sin((k + .5) * 2 * math.pi / n) * .55)) for k in range(n)]
    gir2 = [bm.verts.new(G(math.cos((k + .5) * 2 * math.pi / n) * .55, .0, math.sin((k + .5) * 2 * math.pi / n) * .55)) for k in range(n)]
    tip = bm.verts.new(G(0, -.62, 0))
    bm.faces.new(tbl[::-1])
    for k in range(n):
        j = (k + 1) % n
        bm.faces.new([tbl[k], gir[k], tbl[j]]); bm.faces.new([tbl[j], gir[k], gir[j]])
        bm.faces.new([gir[k], gir2[k], gir2[j], gir[j]]); bm.faces.new([gir2[k], tip, gir2[j]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
gm = bm_obj('O_Gem', gem); finish(gm, M_RUNE, 0, 1, False); single(gm, 'O_Gem'); pieces.append(gm)
# ---- mystery halo: twisted gold rope ring, major r 1, tube ~.12 (single mesh; replaces the torus on mystery crates)
def halo(bm):
    N, M_, R = 64, 8, 1.
    rows = []
    for i in range(N):
        a = i * 2 * math.pi / N; row = []
        for j in range(M_):
            b = j * 2 * math.pi / M_; r = .1 + .035 * math.cos(b * 2 + a * 12)
            row.append(bm.verts.new(Vector(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b)))))
        rows.append(row)
    for i in range(N):
        for j in range(M_): bm.faces.new([rows[i][j], rows[(i + 1) % N][j], rows[(i + 1) % N][(j + 1) % M_], rows[i][(j + 1) % M_]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
ha = bm_obj('O_Halo', halo); finish(ha, M_GOLD); single(ha, 'O_Halo'); pieces.append(ha)
# ---- shooter bolt: spiky ember orb r ~.32 (single mesh)
bo2 = sphere(.26, (0, 0, 0), 1); sp_ = [bo2]
for v in list(bo2.data.vertices)[:12]:
    d = v.co.normalized(); c_ = cyl(.08, .22, 5, (0, 0, 0), 0.); c_.matrix_world = Matrix.Translation(Vector((d.x * .3, d.y * .3, d.z * .3))) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    bpy.ops.object.transform_apply(location=True, rotation=True); sp_.append(c_)
bolt = join(sp_, 'O_Bolt'); finish(bolt, M_RUNE, 0, 1, False); single(bolt, 'O_Bolt'); pieces.append(bolt)
# ---- conveyor rail (1 m along z, origin bottom-centre, rail height .3) + end roller (r .3, 1 m along x)
rl = box(.22, .26, 1, (0, .13, 0)); finish(rl, M_DARK, .02)
rs = finish(box(.24, .05, 1, (0, .27, 0)), M_YEL, .01)
rb = [finish(sphere(.035, (.115, .14, z), 1), M_BRASS) for z in (-.3, .3)]
pieces.append(join([rl, rs] + rb, 'O_BeltRail'))
ro = cyl(.3, 1, 20, (0, 0, 0), axis='x'); finish(ro, M_STEEL, .02)
rg = [finish(cyl(.32, .05, 20, (x, 0, 0), axis='x'), M_DARK) for x in (-.45, -.15, .15, .45)]
pieces.append(join([ro] + rg, 'O_BeltRoller'))

# ---- pendulum gantry: riveted iron post (origin bottom, 6.7 m) + cross beam (1 m along x, centred; game scales x to the lane)
pc = box(.3, 6.5, .3, (0, 3.3, 0)); finish(pc, M_DARK, .03)
pf = [finish(box(.06, 6.3, .34, (x, 3.3, 0)), M_DARK, .01) for x in (-.15, .15)]
pb = finish(box(.7, .12, .7, (0, .06, 0)), M_DARK, .03)
pbolt = [finish(cyl(.05, .08, 8, (x, .16, z)), M_BRASS) for x in (-.25, .25) for z in (-.25, .25)]
ptop = finish(box(.5, .1, .5, (0, 6.6, 0)), M_DARK, .02)
priv = [finish(sphere(.032, (.19, y, z), 1), M_BRASS) for y in (1, 2, 3, 4, 5, 6) for z in (-.09, .09)]
pband = [finish(box(.36, .16, .36, (0, y, 0)), M_YEL, .01) for y in (.45, .85)]
pieces.append(join([pc, pb, ptop] + pf + pbolt + priv + pband, 'O_Post'))
bm_ = box(1, .34, .26, (0, 0, 0)); finish(bm_, M_DARK, .02)
bfl = [finish(box(1, .05, .34, (0, y, 0)), M_DARK, .01) for y in (-.17, .17)]
briv = [finish(sphere(.03, (x, 0, .14), 1), M_BRASS) for x in (-.4, -.2, 0, .2, .4)]
pieces.append(join([bm_] + bfl + briv, 'O_Beam'))

# ================= pass 6: mech3 hazards (sweeper, cannon, gate) =================
M_IRON2 = mat('IronWarm', 0x4a4038, .6, .3); M_RED2 = mat('CannonRed', 0xa83a28, .45, .1); M_BORE = mat('Bore', 0x141210, .9)
M_STRAP = mat('Strap', 0x2e2a28, .5, .3)
# ---- sweeper post (origin bottom, h 1.1, r .34): carved stone drum with iron collar + bronze pivot
sp1 = cyl(.36, .5, 16, (0, .25, 0), .42); noise_disp(sp1, .015, 3); finish(sp1, M_STONE2, .03)
sp2 = cyl(.27, .6, 16, (0, .8, 0), .3); finish(sp2, M_STONE, .03)
sp3 = cyl(.33, .1, 16, (0, .52, 0)); finish(sp3, M_IRON2, .02)
spb = [finish(sphere(.04, (math.cos(k * math.pi / 4) * .34, .52, math.sin(k * math.pi / 4) * .34), 1), M_BRASS) for k in range(8)]
pieces.append(join([sp1, sp2, sp3] + spb, 'O_SweepPost'))
# ---- sweeper bars: 1 m along x, centred, cross-section ~.34 (game scales x to 2R)
lgb = cyl(.17, 1, 14, (0, 0, 0), axis='x'); noise_disp(lgb, .008, 6); finish(lgb, M_WOOD, .02)
lgs = [finish(cyl(.185, .05, 14, (x, 0, 0), axis='x'), M_STRAP) for x in (-.42, -.2, .2, .42)]
lgk = [finish(cyl(.05, .12, 6, (x, .19 if k % 2 else -.19, 0), 0.), M_STEEL, 0, 1, False) for k, x in enumerate((-.32, -.1, .1, .32))]
for k, s_ in enumerate(lgk):
    if k % 2 == 0: s_.rotation_euler = (math.pi, 0, 0); bpy.ops.object.select_all(action='DESELECT'); s_.select_set(True); bpy.context.view_layer.objects.active = s_; bpy.ops.object.transform_apply(rotation=True)
pieces.append(join([lgb] + lgs + lgk, 'O_SweepLog'))
def blade(bm):   # flat double-edged blade, serrated, 1 m along x, height .34, thickness .06
    N = 20; top = []; bot = []
    for i in range(N + 1):
        x = -.5 + i / N; tooth = .05 if i % 2 else 0.
        top.append((x, .12 + tooth)); bot.append((x, -.12 - tooth))
    pts = top + bot[::-1]
    f = [bm.verts.new(Vector((x, -.03, y))) for x, y in pts]; b = [bm.verts.new(Vector((x, .03, y))) for x, y in pts]
    bm.faces.new(f); bm.faces.new(b[::-1])
    n = len(pts)
    for i in range(n): bm.faces.new([f[i], b[i], b[(i + 1) % n], f[(i + 1) % n]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bl_ = bm_obj('O_SweepBladeB', blade); finish(bl_, M_STEEL, .004, 1, False)
blc = finish(box(.24, .2, .1, (0, 0, 0)), M_DARK, .02)
pieces.append(join([bl_, blc], 'O_SweepBlade'))
bmb = box(1, .3, .3, (0, 0, 0)); finish(bmb, M_WOOD2, .03)
bms = [finish(box(.06, .34, .34, (x, 0, 0)), M_STRAP, .01) for x in (-.46, -.15, .15, .46)]
bmr = [finish(sphere(.03, (x, 0, .17), 1), M_BRASS) for x in (-.46, -.15, .15, .46)]
pieces.append(join([bmb] + bms + bmr, 'O_SweepBeam'))
# ---- cannon: base carriage (origin bottom, r 1.1, h .4) + barrel (axis y, centred, h 1.6, r .95→.82, rim at the top)
cb = cyl(1.12, .32, 24, (0, .16, 0), 1.02); finish(cb, M_IRON2, .03)
cbr = finish(cyl(1.0, .1, 24, (0, .36, 0)), M_DARK, .02)
cbb = [finish(cyl(.07, .08, 8, (math.cos(k * math.pi / 3) * .9, .34, math.sin(k * math.pi / 3) * .9)), M_BRASS) for k in range(6)]
wheels = []
for sx in (-1, 1):
    bpy.ops.mesh.primitive_torus_add(major_radius=.34, minor_radius=.07, major_segments=20, minor_segments=6, location=G(sx * 1.08, .34, 0)); t = bpy.context.object
    t.rotation_euler = (0, math.pi / 2, 0); bpy.ops.object.transform_apply(rotation=True); finish(t, M_WOOD2); wheels.append(t)
    hub = cyl(.1, .12, 10, (sx * 1.08, .34, 0), axis='x'); finish(hub, M_BRASS); wheels.append(hub)
    wheels.append(finish(cyl(.3, .06, 20, (sx * 1.08, .34, 0), axis='x'), M_WOOD))
pieces.append(join([cb, cbr] + cbb + wheels, 'O_CannonBase'))
ct = cyl(.95, 1.5, 28, (0, -.05, 0), .84)
bm = bmesh.new(); bm.from_mesh(ct.data); top_ = [f for f in bm.faces if f.normal.z > .9]; bmesh.ops.delete(bm, geom=top_, context='FACES'); bm.to_mesh(ct.data); bm.free()
finish(ct, M_RED2, .02); ct.modifiers.new('s', 'SOLIDIFY').thickness = .1; apply_all(ct)
bore = cyl(.76, .05, 24, (0, .55, 0)); finish(bore, M_BORE)
ch = []
for y, r in ((-.6, .97), (.1, .91)):
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=.07, major_segments=32, minor_segments=6, location=G(0, y, 0)); ch.append(finish(bpy.context.object, M_BRASS))
bpy.ops.mesh.primitive_torus_add(major_radius=.9, minor_radius=.09, major_segments=32, minor_segments=8, location=G(0, .76, 0)); crim = bpy.context.object; finish(crim, M_BRASS)
cst = [finish(sphere(.045, (math.cos(k * math.pi / 6) * .95, y, math.sin(k * math.pi / 6) * .95), 1), M_BRASS) for k in range(12) for y in (-.6, .1)]
pieces.append(join([ct, bore, crim] + ch + cst, 'O_CannonTube'))
# ---- gate: bar (axis y, centred, h 3.4, r .09) with a spear tip; top beam 1 m along x, centred (game scales x)
gb_ = cyl(.08, 3.1, 8, (0, -.15, 0)); finish(gb_, M_DARK, .01)
gtip = cyl(.14, .32, 6, (0, 1.56, 0), 0.); finish(gtip, M_STEEL, 0, 1, False)
gcol = [finish(cyl(.12, .08, 8, (0, y, 0)), M_BRASS) for y in (1.36, -1.3)]
pieces.append(join([gb_, gtip] + gcol, 'O_GateBar'))
gbm = box(1, .36, .4, (0, 0, 0)); finish(gbm, M_WOOD2, .03)
gbs = [finish(box(.07, .4, .44, (x, 0, 0)), M_STRAP, .01) for x in (-.45, -.25, -.05, .15, .35)]
gbr = [finish(sphere(.035, (x, .05, .22), 1), M_BRASS) for x in (-.4, -.2, 0, .2, .4)]
pieces.append(join([gbm] + gbs + gbr, 'O_GateBeam'))

for i, o in enumerate(pieces): o.location = (0, 0, 0)
bpy.ops.object.select_all(action='DESELECT')
for o in pieces: o.select_set(True)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_yup=True, export_animations=False)
print('EXPORTED', OUT, os.path.getsize(OUT), [o.name for o in pieces])
if PREVIEW:
    sel = [o for o in pieces if o.name not in ('O_Ram',)] if 'new' not in argv else [o for o in pieces if o.name.startswith(('O_Sweep','O_Cannon','O_Gate'))]
    for o in pieces: o.hide_render = o not in sel
    for i, o in enumerate(sel): o.location = ((i % 7) * 3.2 - 9.6, 0, -(i // 7) * 3 + 5)
    cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); scene.collection.objects.link(co); scene.camera = co
    co.location = (0, -16, 5); co.rotation_euler = (math.radians(80), 0, 0); cam.lens = 30
    if 'new' in argv: co.location = (0, -9, 7); co.rotation_euler = (math.radians(55), 0, 0); [setattr(o, 'location', ((i % 4) * 3.2 - 4.8, 0, -(i // 4) * 2.6 + 1.3)) for i, o in enumerate(sel)]
    sun = bpy.data.lights.new('s', 'SUN'); sun.energy = 4; so = bpy.data.objects.new('s', sun); scene.collection.objects.link(so); so.rotation_euler = (math.radians(50), 0, math.radians(30))
    scene.world = bpy.data.worlds.new('w'); scene.world.use_nodes = True; scene.world.node_tree.nodes['Background'].inputs[0].default_value = (.5, .6, .7, 1)
    scene.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
    scene.render.resolution_x = 1200; scene.render.resolution_y = 700; scene.render.filepath = PREVIEW; bpy.ops.render.render(write_still=True)
