"""Combine the Mixamo downloads into one game-ready GLB with named animation clips.

Run:  blender -b --factory-startup -P tools/blender/build_mixamo_glb.py -- <mixamo_dir> <out_dir> [render]

Inputs (in <mixamo_dir>):
  rumble_rig.fbx                      the auto-rigged character (with skin, T-pose)
  idle/weight shift.fbx (+ three idle fidgets), run/jump/fall/land/slide/spin/hurt/victory.fbx
                                      animations (with or without skin; the skin is ignored)
Output: <out_dir>/rumble.glb  -  skinned mesh + Mixamo skeleton + one clip per file,
        each clip named after its file (run, jump, ...).
"""
import bpy, sys, os, math

argv = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT = os.path.abspath(argv[0]), os.path.abspath(argv[1])
RENDER = len(argv) > 2 and argv[2] == 'render'
CLIPS = [('idle', 'idle/weight shift.fbx'), ('fidget1', 'idle/happy hand gesture.fbx'), ('fidget2', 'idle/being cocky.fbx'),
         ('fidget3', 'idle/look away gesture.fbx')] + [(n, n + '.fbx') for n in ('run', 'jump', 'fall', 'land', 'slide', 'spin', 'hurt', 'victory')] + [('swing', 'Rope Swinging.fbx'), ('swingoff', 'Swing To Land.fbx'), ('djump', 'Running Forward Flip.fbx')]
FACES = 9000
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

def imp(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path, automatic_bone_orientation=False)
    return [o for o in bpy.data.objects if o not in before]

# ---- character
objs = imp(os.path.join(SRC, 'rumble_rig.fbx'))
rig = next(o for o in objs if o.type == 'ARMATURE')
body = next(o for o in objs if o.type == 'MESH')
rig.name = 'rumble_rig'; body.name = 'rumble_body'
for a in list(bpy.data.actions): bpy.data.actions.remove(a)       # the rig file's 2-frame T-pose
rig.animation_data_clear()

for m in body.data.materials:          # TRELLIS texture exported as metallic=1: looks black in the game
    if m and m.use_nodes:
        for n in m.node_tree.nodes:
            if n.type == 'BSDF_PRINCIPLED':
                for key, val in (('Metallic', 0.0), ('Roughness', .8)):
                    for l in list(n.inputs[key].links): m.node_tree.links.remove(l)
                    n.inputs[key].default_value = val

# slim for phones (decimate before the armature modifier; vertex weights are interpolated)
bpy.ops.object.select_all(action='DESELECT'); body.select_set(True); bpy.context.view_layer.objects.active = body
if len(body.data.polygons) > FACES:
    d = body.modifiers.new('dec', 'DECIMATE'); d.ratio = FACES / len(body.data.polygons)
    bpy.ops.object.modifier_move_to_index(modifier='dec', index=0)
    bpy.ops.object.modifier_apply(modifier='dec')
for p in body.data.polygons: p.use_smooth = True

# ---- extra bones for floppy ears and a 3-part tail (Mixamo's skeleton has none).
# The game drives them with spring physics; here we add the bones and move those
# vertices' weights onto them. Positions are in world space (Z up, 1.8 m tall, front -Y).
from mathutils import Vector
def sm(a, b, t):
    t = (t - a) / (b - a); return 0.0 if t < 0 else 1.0 if t > 1 else t * t * (3 - 2 * t)
mw = body.matrix_world
W = [mw @ v.co for v in body.data.vertices]
ear = {i for i, p in enumerate(W) if abs(p.x) > .226 and 1.27 < p.z < 1.72}
tail = {i for i, p in enumerate(W) if p.x > .2 and p.y > .08 and .5 < p.z < .86}
def mean(ps): return sum(ps, Vector()) / max(1, len(ps))
bones = {}
for side, nm in ((-1, 'EarL'), (1, 'EarR')):
    ids = [i for i in ear if W[i].x * side > 0]
    top = max(W[i].z for i in ids); bot = min(W[i].z for i in ids)
    bones[nm] = (mean([W[i] for i in ids if W[i].z > top - .06]), mean([W[i] for i in ids if W[i].z < bot + .08]), 'mixamorig:Head', top)
tz0 = min(W[i].z for i in tail); tz1 = max(W[i].z for i in tail)
T0 = mean([W[i] for i in tail if W[i].z < tz0 + .06]); T3 = mean([W[i] for i in tail if W[i].z > tz1 - .06])
bones['Tail1'] = (T0, T0.lerp(T3, 1 / 3), 'mixamorig:Hips', None)
bones['Tail2'] = (T0.lerp(T3, 1 / 3), T0.lerp(T3, 2 / 3), 'Tail1', None)
bones['Tail3'] = (T0.lerp(T3, 2 / 3), T3, 'Tail2', None)
inv = rig.matrix_world.inverted()
bpy.ops.object.select_all(action='DESELECT'); rig.select_set(True); bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='EDIT')
eb = rig.data.edit_bones
for nm, (h, t, par, _) in bones.items():
    b = eb.new(nm); b.head = inv @ h; b.tail = inv @ t; b.parent = eb[par]
bpy.ops.object.mode_set(mode='OBJECT')
groups = {nm: (body.vertex_groups.get(nm) or body.vertex_groups.new(name=nm)) for nm in list(bones) + ['mixamorig:Head', 'mixamorig:Hips']}
def reassign(i, w):
    for g in body.vertex_groups: g.remove([i])
    for nm, val in w.items():
        if val > 1e-4: groups[nm].add([i], val, 'REPLACE')
for i in ear:
    nm = 'EarL' if W[i].x < 0 else 'EarR'; top = bones[nm][3]
    t = sm(top - .02, top - .12, W[i].z); reassign(i, {nm: t, 'mixamorig:Head': 1 - t})
axis = T3 - T0
for i in tail:
    u = max(0.0, min(1.0, (W[i] - T0).dot(axis) / axis.length_squared))
    w = {'Tail1': 1 - sm(.25, .42, u), 'Tail2': sm(.25, .42, u) * (1 - sm(.58, .75, u)), 'Tail3': sm(.58, .75, u)}
    b = sm(0, .12, u); w = {k: v * b for k, v in w.items()}; w['mixamorig:Hips'] = 1 - b
    reassign(i, w)
print('EXTRA BONES', {k: (tuple(round(c, 2) for c in v[0])) for k, v in bones.items()}, 'ear verts', len(ear), 'tail verts', len(tail))

# ---- clips
found = []
for name, rel in CLIPS:
    path = os.path.join(SRC, rel)
    if not os.path.exists(path): print('MISSING', name); continue
    acts_before = set(bpy.data.actions)
    new = imp(path)
    act = next((a for a in bpy.data.actions if a not in acts_before), None)
    for o in new: bpy.data.objects.remove(o, do_unlink=True)
    if not act: print('NOACTION', name); continue
    act.name = name; act.use_fake_user = True
    # one NLA track per clip so the glTF exporter writes each as its own animation
    rig.animation_data_create()
    tr = rig.animation_data.nla_tracks.new(); tr.name = name
    tr.strips.new(name, int(act.frame_range[0]), act); tr.mute = True
    found.append((name, int(act.frame_range[1] - act.frame_range[0])))
print('CLIPS', found)

# ---- trim animation data for phones: fingers barely read at game scale, and Mixamo
# bakes position/scale tracks on every bone even though only the hips actually move.
FINGERS = ('Thumb', 'Index', 'Middle', 'Ring', 'Pinky')
def fcurves_of(act):
    if hasattr(act, 'fcurves') and act.fcurves is not None and len(act.fcurves): return act.fcurves
    out = []
    for layer in getattr(act, 'layers', []):
        for strip in layer.strips:
            for slot in act.slots:
                cb = strip.channelbag(slot)
                if cb: out.append(cb.fcurves)
    return out
dropped = 0
for name, _ in found:
    act = bpy.data.actions[name]
    groups = fcurves_of(act)
    for fcs in (groups if isinstance(groups, list) else [groups]):
        for fc in list(fcs):
            p = fc.data_path
            bone = p.split('"')[1] if '"' in p else ''
            if any(k in bone for k in FINGERS) or p.endswith('.scale') or (p.endswith('.location') and not bone.endswith('Hips')):
                fcs.remove(fc); dropped += 1
print('TRIMMED fcurves', dropped)

# texture: 1024 px is plenty for a character this size on screen
for img in bpy.data.images:
    if img.size[0] > 1024: img.scale(1024, 1024 * img.size[1] // img.size[0])

# orphan meshes/armatures from the clip files
for me in list(bpy.data.meshes):
    if me.users == 0: bpy.data.meshes.remove(me)
for ar in list(bpy.data.armatures):
    if ar.users == 0: bpy.data.armatures.remove(ar)

glb = os.path.join(OUT, 'rumble.glb')
bpy.ops.object.select_all(action='DESELECT'); rig.select_set(True); body.select_set(True)
bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', use_selection=True, export_yup=True,
                          export_skins=True, export_animations=True, export_animation_mode='NLA_TRACKS',
                          export_image_format='JPEG', export_image_quality=78, export_def_bones=True,
                          export_optimize_animation_size=True)
print('EXPORTED', glb, os.path.getsize(glb), 'faces', len(body.data.polygons))

if RENDER:     # contact sheet: middle frame of each clip, seen from the front-right
    for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
        try: scene.render.engine = eng; break
        except TypeError: pass
    scene.render.resolution_x, scene.render.resolution_y = 360, 460
    w = bpy.data.worlds.new('w'); scene.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[1].default_value = 1.6
    ld = bpy.data.lights.new('s', 'SUN'); ld.energy = 3; lo = bpy.data.objects.new('s', ld)
    lo.rotation_euler = (math.radians(50), 0, math.radians(30)); scene.collection.objects.link(lo)
    cd = bpy.data.cameras.new('c'); cd.type = 'ORTHO'; cd.ortho_scale = 2.6
    cam = bpy.data.objects.new('c', cd); scene.collection.objects.link(cam); scene.camera = cam
    cam.location = (4.2, -4.2, 1.0); cam.rotation_euler = (math.radians(90), 0, math.radians(45))
    for tr in rig.animation_data.nla_tracks: tr.mute = True
    for name, n in found:
        rig.animation_data.action = bpy.data.actions[name]
        scene.frame_set(int(bpy.data.actions[name].frame_range[0] + n * .5))
        scene.render.filepath = os.path.join(OUT, 'clip_' + name + '.png'); bpy.ops.render.render(write_still=True)
    print('RENDERED')
