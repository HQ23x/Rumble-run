"""Build a slim, phone-friendly nature kit GLB from the Quaternius Stylized Nature MegaKit (CC0).

Run:  blender -b --factory-startup -P tools/blender/build_nature_kit.py -- <megakit glTF dir> <out.glb> [tex px]

Each chosen model becomes one node named after its file (CommonTree_1, Grass_Common_Tall, ...),
at the origin, base on y=0, real-world size (metres). Materials are kept (bark / leaves / rock),
normal maps dropped, textures shrunk, heavy meshes decimated.
"""
import bpy, sys, os
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT = os.path.abspath(argv[0]), os.path.abspath(argv[1])
TEX = int(argv[2]) if len(argv) > 2 else 512

PICK = {  # name: max triangles
    'CommonTree_1': 99999, 'CommonTree_2': 99999, 'CommonTree_3': 99999, 'CommonTree_4': 99999, 'CommonTree_5': 99999,
    'Pine_1': 99999, 'Pine_2': 99999, 'Pine_3': 99999, 'TwistedTree_1': 1600, 'TwistedTree_2': 1600,
    'Bush_Common': 700, 'Bush_Common_Flowers': 900, 'Fern_1': 600, 'Plant_1_Big': 600, 'Plant_7_Big': 600,
    'Grass_Common_Short': 300, 'Grass_Common_Tall': 300, 'Grass_Wispy_Tall': 300,
    'Flower_3_Group': 500, 'Flower_4_Group': 500, 'Mushroom_Common': 400, 'Clover_1': 300,
    'Rock_Medium_1': 600, 'Rock_Medium_2': 600, 'Rock_Medium_3': 600,
    'Pebble_Round_1': 120, 'Pebble_Round_2': 120, 'Pebble_Round_3': 120,
    'RockPath_Round_Small_1': 200, 'RockPath_Round_Small_2': 200,
}

bpy.ops.wm.read_factory_settings(use_empty=True)
keep = []
for key, cap in PICK.items():
    src = key.split('@')[0]; name = key.replace('@', '_')
    path = os.path.join(SRC, src + '.gltf')
    if not os.path.exists(path): print('MISSING', name); continue
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == 'MESH']
    for o in meshes:
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
    for o in new:
        if o.type != 'MESH': bpy.data.objects.remove(o)
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes: o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1: bpy.ops.object.join()
    ob = bpy.context.object; ob.name = ob.data.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    if 'Tree' in name or 'Pine' in name:
        # trees: the cap applies to the bark only. Leaves are alpha cards and decimating them leaves bald trees.
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.mesh.separate(type='MATERIAL'); bpy.ops.object.mode_set(mode='OBJECT')
        pieces = list(bpy.context.selected_objects)
        for p in pieces:
            mat = p.data.materials[0].name if p.data.materials else ''
            t = sum(len(f.vertices) - 2 for f in p.data.polygons)
            if mat.startswith('Bark') and t > cap:
                bpy.ops.object.select_all(action='DESELECT'); p.select_set(True); bpy.context.view_layer.objects.active = p
                d = p.modifiers.new('dec', 'DECIMATE'); d.ratio = cap / t; bpy.ops.object.modifier_apply(modifier='dec')
        bpy.ops.object.select_all(action='DESELECT')
        for p in pieces: p.select_set(True)
        bpy.context.view_layer.objects.active = pieces[0]; bpy.ops.object.join()
        ob = bpy.context.object; ob.name = ob.data.name = name
    elif tris > cap:
        d = ob.modifiers.new('dec', 'DECIMATE'); d.ratio = cap / tris
        bpy.ops.object.modifier_apply(modifier='dec')
    vs = ob.data.vertices   # Blender Z up: base on z=0, centred on x/y
    lo = Vector([min(v.co[i] for v in vs) for i in range(3)]); hi = Vector([max(v.co[i] for v in vs) for i in range(3)])
    ob.data.transform(Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z)))
    ob.location = (0, 0, 0)
    keep.append(ob)
    print('KIT', name, 'h %.2f w %.2f' % (hi.z - lo.z, max(hi.x - lo.x, hi.y - lo.y)), 'tris', sum(len(p.vertices) - 2 for p in ob.data.polygons), [m.name for m in ob.data.materials])

# every import brought its own copy of the shared materials (Leaves.003, Bark_NormalTree.004 ...): point all at one
import re
for o in keep:
    for slot in o.material_slots:
        m = slot.material
        if not m: continue
        base = re.sub(r'\.\d{3}$', '', m.name)
        if base != m.name and base in bpy.data.materials: slot.material = bpy.data.materials[base]
for m in list(bpy.data.materials):
    if m.users == 0: bpy.data.materials.remove(m)
for img in list(bpy.data.images):
    if img.users == 0: bpy.data.images.remove(img)
print('MATERIALS', sorted(m.name for m in bpy.data.materials), 'IMAGES', sorted((i.name, i.size[0]) for i in bpy.data.images))

# materials: no normal maps (phones), keep base colour + alpha; non-metallic
for m in bpy.data.materials:
    if not m.use_nodes: continue
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type == 'NORMAL_MAP': nt.nodes.remove(n)
    for n in list(nt.nodes):     # the normal-map images are left dangling: drop them so they are not exported
        if n.type == 'TEX_IMAGE' and n.image and n.image.name.endswith('_Normal'): nt.nodes.remove(n)
    for n in nt.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            n.inputs['Metallic'].default_value = 0.0
for img in bpy.data.images:
    if img.size[0] > TEX: img.scale(TEX, max(1, TEX * img.size[1] // img.size[0]))
    if any(k in img.name for k in ('Bark', 'Rocks', 'PathRocks', 'Mushrooms')):   # opaque: store as JPEG, much smaller
        import tempfile
        p = os.path.join(tempfile.gettempdir(), 'rrkit_' + img.name + '.jpg')
        img.save(filepath=p, quality=82) if bpy.app.version >= (4, 0, 0) else img.save_render(p)
        new = bpy.data.images.load(p); new.name = img.name + '_jpg'; img.user_remap(new)

bpy.ops.object.select_all(action='DESELECT')
for o in keep: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_yup=True,
                          export_image_format='AUTO', export_animations=False, export_materials='EXPORT')
print('EXPORTED', OUT, os.path.getsize(OUT), 'models', len(keep))
