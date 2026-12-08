"""Front + side orthographic renders of 1-unit-tall enemy GLBs on a 0.1 grid (for placing rig bones).
Run: blender -b --factory-startup -P tools/blender/enemy_views.py -- <dir> <out_dir> [name,name...]
Front view looks along +Y (the model's front faces -Y), side view looks along -X. Grid lines every 0.1, darker every 0.5.
"""
import bpy, sys, os, glob, math
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
DIR, OUT = os.path.abspath(argv[0]), os.path.abspath(argv[1]); ONLY = argv[2].split(',') if len(argv) > 2 else None
os.makedirs(OUT, exist_ok=True)
for path in sorted(glob.glob(os.path.join(DIR, '*.glb'))):
    name = os.path.splitext(os.path.basename(path))[0]
    if name.endswith('_rig') or (ONLY and name not in ONLY): continue
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    bpy.ops.import_scene.gltf(filepath=path)
    ms = [o for o in sc.objects if o.type == 'MESH']
    vs = [o.matrix_world @ v.co for o in ms for v in o.data.vertices]
    mn = Vector([min(v[k] for v in vs) for k in range(3)]); mx = Vector([max(v[k] for v in vs) for k in range(3)])
    s = 1 / (mx.z - mn.z); ctr = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))
    root = bpy.data.objects.new('root', None); sc.collection.objects.link(root)
    for o in ms:
        if o.parent is None: o.parent = root
    root.scale = (s, s, s); root.location = -ctr * s
    gm = bpy.data.materials.new('g'); gm.use_nodes = False; gm.diffuse_color = (.55, .6, .7, 1)
    gk = bpy.data.materials.new('gk'); gk.use_nodes = False; gk.diffuse_color = (.15, .2, .3, 1)
    def line(p, d, L, mat, w):
        bpy.ops.mesh.primitive_cube_add(size=1, location=p); c = bpy.context.object
        c.scale = (L if d == 'x' else w, L if d == 'y' else w, L if d == 'z' else w); c.data.materials.append(mat); return c
    for i in range(-8, 9):
        v = i / 10; m = gk if i % 5 == 0 else gm; w = .004 if i % 5 else .007
        line((v, 1.5, .5), 'z', 1.6, m, w); line((0, 1.5, v + .5), 'x', 1.6, m, w)      # front-view grid behind the model
        line((-1.5, v, .5), 'z', 1.6, m, w); line((-1.5, 0, v + .5), 'y', 1.6, m, w)    # side-view grid
    l = bpy.data.objects.new('l', bpy.data.lights.new('l', 'SUN')); l.data.energy = 3.5; l.rotation_euler = (.7, .2, .5); sc.collection.objects.link(l)
    w = bpy.data.worlds.new('w'); w.color = (.9, .9, .9); sc.world = w
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = 1.6
    sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x = sc.render.resolution_y = 480
    for tag, loc, rot in (('front', (0, -3, .5), (math.radians(90), 0, 0)), ('side', (3, 0, .5), (math.radians(90), 0, math.radians(90)))):
        cam.location = loc; cam.rotation_euler = rot; sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (name, tag)); bpy.ops.render.render(write_still=True)
    print('VIEW', name, 'w %.2f d %.2f' % ((mx.x - mn.x) * s, (mx.y - mn.y) * s))
