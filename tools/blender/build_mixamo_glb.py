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
FACES = 14000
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

# orphan meshes/armatures from the clip files
for me in list(bpy.data.meshes):
    if me.users == 0: bpy.data.meshes.remove(me)
for ar in list(bpy.data.armatures):
    if ar.users == 0: bpy.data.armatures.remove(ar)

glb = os.path.join(OUT, 'rumble.glb')
bpy.ops.object.select_all(action='DESELECT'); rig.select_set(True); body.select_set(True)
bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', use_selection=True, export_yup=True,
                          export_skins=True, export_animations=True, export_animation_mode='NLA_TRACKS',
                          export_image_format='JPEG', export_image_quality=85, export_def_bones=True)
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
