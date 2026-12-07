"""Lighter kit: decimate every mesh above MAX triangles (vertex colours are kept; meant for vertex-coloured kits like world_dress.glb).

Run: blender -b --factory-startup -P tools/blender/decimate_kit.py -- in.glb out.glb [max_tris=2000] [min_ratio=.35]
Why: the LVX dress pass places these set pieces 15-25 times per level far out in the valley; at 4-7k triangles each they were
most of a frame's ~1M triangles. From the gameplay camera the decimated versions look the same.
"""
import bpy, sys, os
argv = sys.argv[sys.argv.index('--') + 1:]
src, dst = os.path.abspath(argv[0]), os.path.abspath(argv[1])
MAX = int(argv[2]) if len(argv) > 2 else 2000
MINR = float(argv[3]) if len(argv) > 3 else .35
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
before = after = 0
for ob in list(bpy.context.scene.objects):
    if ob.type != 'MESH': continue
    me = ob.data; me.calc_loop_triangles(); t = len(me.loop_triangles); before += t
    if t > MAX:
        md = ob.modifiers.new('dec', 'DECIMATE'); md.decimate_type = 'COLLAPSE'; md.ratio = max(MINR, MAX / t); md.use_collapse_triangulate = True
        bpy.context.view_layer.objects.active = ob; bpy.ops.object.modifier_apply(modifier=md.name)
        me = ob.data; me.calc_loop_triangles(); print('DEC', ob.name, t, '->', len(me.loop_triangles))
    after += len(ob.data.loop_triangles)
kw = dict(filepath=dst, export_format='GLB', export_yup=True, export_apply=True, export_animations=False)
try: bpy.ops.export_scene.gltf(export_vertex_color='ACTIVE', **kw)
except TypeError: bpy.ops.export_scene.gltf(**kw)
print('DONE tris', before, '->', after, os.path.getsize(dst))
