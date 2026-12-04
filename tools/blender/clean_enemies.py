"""Turn raw TRELLIS GLBs into small game-ready enemy models.

Run:  blender -b --factory-startup -P tools/blender/clean_enemies.py -- <raw_dir> <out_dir> [faces] [tex]

For each <raw_dir>/<name>.glb: join meshes, non-metallic material, decimate to
<faces> (default 4000), texture down to <tex> px (default 512), centre on x/z,
feet at y=0, height 1.0 (the game scales it), front = +Z in glTF. Writes <out_dir>/<name>.glb.
"""
import bpy, sys, os, glob
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index('--') + 1:]
RAW, OUT = os.path.abspath(argv[0]), os.path.abspath(argv[1])
FACES = int(argv[2]) if len(argv) > 2 else 8000
TEX = int(argv[3]) if len(argv) > 3 else 512
os.makedirs(OUT, exist_ok=True)
import math
# TRELLIS sometimes turns a model sideways: degrees about the up axis so it faces front (-Y in Blender = +z in game)
YAW = {'beetle': -90, 'penguin': 180}

for path in sorted(glob.glob(os.path.join(RAW, '*.glb'))):
    name = os.path.splitext(os.path.basename(path))[0]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    for o in meshes:
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
    for o in list(bpy.context.scene.objects):
        if o.type != 'MESH': bpy.data.objects.remove(o)
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes: o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1: bpy.ops.object.join()
    body = bpy.context.object; body.name = body.data.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    for m in body.data.materials:
        if m and m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type == 'BSDF_PRINCIPLED':
                    for key, val in (('Metallic', 0.0), ('Roughness', .7)):
                        for l in list(n.inputs[key].links): m.node_tree.links.remove(l)
                        n.inputs[key].default_value = val

    if YAW.get(name):
        body.data.transform(Matrix.Rotation(math.radians(YAW[name]), 4, 'Z'))
    # weld UV-seam duplicates first, so decimation keeps one closed surface (no cracks / white specks)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.remove_doubles(threshold=.0004); bpy.ops.object.mode_set(mode='OBJECT')
    if len(body.data.polygons) > FACES:
        d = body.modifiers.new('dec', 'DECIMATE'); d.ratio = FACES / len(body.data.polygons)
        bpy.ops.object.modifier_apply(modifier='dec')
    for p in body.data.polygons: p.use_smooth = True

    vs = body.data.vertices   # Blender: Z up, front -Y
    lo = Vector([min(v.co[i] for v in vs) for i in range(3)]); hi = Vector([max(v.co[i] for v in vs) for i in range(3)])
    k = 1.0 / (hi.z - lo.z)
    body.data.transform(Matrix.Scale(k, 4) @ Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z)))
    body.data.update()
    dims = ((hi - lo) * k)

    for img in bpy.data.images:
        if img.size[0] > TEX: img.scale(TEX, TEX * img.size[1] // img.size[0])

    out = os.path.join(OUT, name + '.glb')
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=False, export_yup=True,
                              export_image_format='JPEG', export_image_quality=80, export_animations=False)
    # width (x), height (y), depth (z) in game axes, height normalised to 1
    print('CLEAN', name, os.path.getsize(out), len(body.data.polygons), 'w %.2f d %.2f' % (dims.x, dims.y))
