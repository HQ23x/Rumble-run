"""Export the TRELLIS Rumble as an FBX ready for Mixamo auto-rigging.

Run:  blender -b --factory-startup -P tools/blender/export_mixamo.py -- <out.fbx>

T-pose, facing front, feet on the ground, ~1.8 m tall, texture embedded,
non-metallic material (TRELLIS exports metallic=1).
"""
import bpy, sys, os
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(argv[0])
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'source', 'rumble_trellis.glb')
os.makedirs(os.path.dirname(OUT), exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
for o in bpy.context.scene.objects:
    if o.type == 'MESH':
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
for o in list(bpy.context.scene.objects):
    if o.type != 'MESH': bpy.data.objects.remove(o)
bpy.ops.object.select_all(action='DESELECT')
for o in meshes: o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1: bpy.ops.object.join()
body = bpy.context.object; body.name = body.data.name = 'Rumble'
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

for m in body.data.materials:
    if m and m.use_nodes:
        for n in m.node_tree.nodes:
            if n.type == 'BSDF_PRINCIPLED':
                for key, val in (('Metallic', 0.0), ('Roughness', .8)):
                    for l in list(n.inputs[key].links): m.node_tree.links.remove(l)
                    n.inputs[key].default_value = val

# Blender Z-up, front = -Y (glTF import convention). Feet on z=0, centred, 1.8 m tall.
vs = body.data.vertices
lo = Vector([min(v.co[i] for v in vs) for i in range(3)]); hi = Vector([max(v.co[i] for v in vs) for i in range(3)])
k = 1.8 / (hi.z - lo.z)
body.data.transform(Matrix.Scale(k, 4) @ Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z)))
body.data.update()

# A-pose: lower the arms ~66 deg so the whole character fits Mixamo's marker view
# (a T-pose this wide gets the hands cropped there). Mixamo rigs A-poses fine.
import math
def sm(a, b, t):
    t = (t - a) / (b - a); return 0.0 if t < 0 else 1.0 if t > 1 else t * t * (3 - 2 * t)
P = [v.co for v in vs]
far = [p for p in P if abs(p.x) > .6]
SZ = sum(p.z for p in far) / len(far)
chest = [p for p in P if SZ - .2 < p.z < SZ - .1 and abs(p.y) < .3]
SX = sorted(abs(p.x) for p in chest)[int(len(chest) * .97)] + .015
DROP = math.radians(66)
for v in vs:
    if not (SZ - .17 < v.co.z < SZ + .13): continue
    w = sm(SX - .03, SX + .06, abs(v.co.x))
    if w <= 0: continue
    s = 1 if v.co.x > 0 else -1
    piv = Vector((s * SX, 0, SZ))
    R = Matrix.Rotation(s * DROP, 3, 'Y')          # +x arm rotates down for s=1, -x arm for s=-1
    v.co = v.co.lerp(piv + R @ (v.co - piv), w)
body.data.update()
print('A-POSE shoulder', round(SX, 3), round(SZ, 3))

# Mixamo copes better with a single connected-ish, moderately dense mesh: merge near-duplicate vertices.
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=.0005); bpy.ops.object.mode_set(mode='OBJECT')

bpy.ops.export_scene.fbx(filepath=OUT, use_selection=True, path_mode='COPY', embed_textures=True,
                         axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_ALL', add_leaf_bones=False)
print('EXPORTED', OUT, os.path.getsize(OUT), 'faces', len(body.data.polygons))
