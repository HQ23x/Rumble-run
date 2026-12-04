"""Effect sprite atlas + level-select world postcards for Rumble Run.

Run:  blender -b --factory-startup -P tools/blender/fx_and_thumbs.py -- <repo_dir>

Writes:
  <repo>/assets/fx/fx_atlas.png       4x2 grid of 128px greyscale-shaded sprites (tinted in game):
                                      0 puff, 1 spark, 2 chunk, 3 chip, 4 leaf, 5 flake, 6 drop, 7 ring
  <repo>/assets/ui/world_<theme>.jpg  480x200 postcards built from the game's own Blender kits
"""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, Matrix, noise

argv = sys.argv[sys.argv.index('--') + 1:]
REPO = os.path.abspath(argv[0]); V = Vector
FX = os.path.join(REPO, 'assets', 'fx'); UI = os.path.join(REPO, 'assets', 'ui'); NAT = os.path.join(REPO, 'assets', 'models', 'nature')
os.makedirs(FX, exist_ok=True); os.makedirs(UI, exist_ok=True)

def hexc(h): return V(((h >> 16 & 255) / 255, (h >> 8 & 255) / 255, (h & 255) / 255))
def lin(c): return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c]

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE'
    try: sc.view_settings.view_transform = 'Standard'
    except Exception: pass
    return sc

def flat_mat(name, col, emit=0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*lin(col), 1); b.inputs['Roughness'].default_value = .6
    if emit: b.inputs['Emission Color'].default_value = (*lin(col), 1); b.inputs['Emission Strength'].default_value = emit
    return m

def link(sc, name, bm, m):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    for p in me.polygons: p.use_smooth = True
    me.materials.append(m); return ob

# ---------------- 1. sprite atlas ----------------
sc = reset(); sc.render.film_transparent = True; sc.render.resolution_x = 512; sc.render.resolution_y = 256
W = flat_mat('w', (1, 1, 1)); G = flat_mat('g', (.82, .82, .82)); E = flat_mat('e', (1, 1, 1), 2.5)
cells = []
def cell(i): return V(((i % 4) * 2 - 3, 0, 1 - (i // 4) * 2))   # camera looks along +Y at the XZ plane
random.seed(3)
bm = bmesh.new()   # 0 puff: cloud of spheres
for k in range(7):
    a = k / 7 * math.tau; r = .42 if k else .55
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r, matrix=Matrix.Translation(cell(0) + V((math.cos(a) * .35 * (k > 0), 0, math.sin(a) * .3 * (k > 0)))))
link(sc, 'puff', bm, W)
bm = bmesh.new(); vs = []   # 1 spark: 4-point star, emissive
for k in range(8):
    a = k / 8 * math.tau; r = .85 if k % 2 == 0 else .2
    vs.append(bm.verts.new(cell(1) + V((math.cos(a) * r, -.1, math.sin(a) * r))))
c0 = bm.verts.new(cell(1) + V((0, -.2, 0)))
for k in range(8): bm.faces.new((c0, vs[k], vs[(k + 1) % 8]))
link(sc, 'spark', bm, W)
bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=.6, matrix=Matrix.Translation(cell(2)))   # 2 chunk: faceted rock
for v in bm.verts: v.co += (v.co - cell(2)) * random.uniform(-.25, .2)
ob = link(sc, 'chunk', bm, G)
for p in ob.data.polygons: p.use_smooth = False
bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(cell(3)) @ Matrix.Rotation(.5, 4, 'Y') @ Matrix.Diagonal(V((1.4, .3, .35, 1))))   # 3 chip: splinter
for v in bm.verts:
    if (v.co - cell(3)).x > .3: v.co.z += .1
ob = link(sc, 'chip', bm, G)
for p in ob.data.polygons: p.use_smooth = False
bm = bmesh.new(); N = 10; rows = []   # 4 leaf
for i in range(N + 1):
    t = i / N; w = .38 * math.sin(math.pi * t) ** .7; p = cell(4) + V((-.75 + 1.5 * t, 0, (t - .5) * .5))
    rows.append([bm.verts.new(p + V((0, .08, -w))), bm.verts.new(p + V((0, -.05, 0))), bm.verts.new(p + V((0, .08, w)))])
for i in range(N): a, b = rows[i], rows[i + 1]; bm.faces.new((a[0], b[0], b[1], a[1])); bm.faces.new((a[1], b[1], b[2], a[2]))
link(sc, 'leaf', bm, W)
bm = bmesh.new()   # 5 snowflake: 6 arms with side ticks
for k in range(6):
    a = k / 6 * math.tau; d = V((math.cos(a), 0, math.sin(a))); s = V((-d.z, 0, d.x))
    bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(cell(5) + d * .42) @ Matrix.Rotation(-a, 4, 'Y') @ Matrix.Diagonal(V((.84, .1, .1, 1))))
    for t in (.45, .65):
        for sg in (-1, 1):
            q = cell(5) + d * t * .85 + (d + s * sg).normalized() * .12
            bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(q) @ Matrix.Rotation(-math.atan2((d + s * sg).z, (d + s * sg).x), 4, 'Y') @ Matrix.Diagonal(V((.3, .08, .08, 1))))
link(sc, 'flake', bm, W)
bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=12, radius=.45, matrix=Matrix.Translation(cell(6) + V((0, 0, -.15))))   # 6 drop
for v in bm.verts:
    z = (v.co - cell(6)).z + .15
    if z > 0: k = max(0, 1 - z / .45); v.co.x = cell(6).x + (v.co.x - cell(6).x) * k; v.co.y *= k; v.co.z += z * .9
link(sc, 'drop', bm, W)
bpy.ops.mesh.primitive_torus_add(major_radius=.65, minor_radius=.1, location=cell(7), rotation=(math.pi / 2, 0, 0)); bpy.context.object.data.materials.append(W)   # 7 ring
l = bpy.data.objects.new('l', bpy.data.lights.new('l', 'SUN')); l.data.energy = 3.5; l.rotation_euler = (math.radians(-60), math.radians(-30), 0); sc.collection.objects.link(l)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.3, .3, .3, 1)
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = 8; cam.location = (0, -10, 0); cam.rotation_euler = (math.pi / 2, 0, 0)
sc.render.filepath = os.path.join(FX, 'fx_atlas.png'); sc.render.image_settings.color_mode = 'RGBA'; bpy.ops.render.render(write_still=True)
print('ATLAS', sc.render.filepath)

# ---------------- 2. world postcards ----------------
WORLDS = {   # sky top, horizon, ground, path, trees, props
    'jungle':  (0x6ab4f0, 0xcfe8f0, 0x4f9a34, 0xd8b880, ['CartoonTree_Round', 'CartoonTree_Layered', 'CartoonTree_Umbrella', 'CartoonBush'], ['Rock_Grey_1']),
    'temple':  (0xf0a060, 0xffe0b0, 0xe0b880, 0xc8a070, ['CartoonTree_Palm'], ['Ruin_Column', 'Ruin_Broken', 'Ruin_Arch', 'Rock_Sand_1']),
    'factory': (0x4a5260, 0xb0a090, 0x6a707a, 0x8a9098, [], ['Tank', 'Chimney', 'Crates', 'Rock_Grey_2']),
    'sky':     (0x5aa8f0, 0xe8f4ff, 0x9ad070, 0xe0e8f0, ['CartoonTree_Round'], ['Rock_Grey_3']),
    'core':    (0x3a1a14, 0xd05a2a, 0x3a2a24, 0x5a3a2a, [], ['Spire_1', 'Spire_2', 'Rock_Basalt_1']),
    'crystal': (0x1a1a40, 0x6a5aa8, 0x2e3450, 0x4a5272, [], ['Crystal_1', 'Crystal_2', 'Crystal_3', 'Mushroom_Glow_1', 'Mushroom_Glow_2']),
    'frost':   (0x7ab0e0, 0xe8f4ff, 0xf0f6fc, 0xd0e4f4, ['CartoonTree_SnowPine'], ['IceShards', 'Rock_Ice_1']),
    'marsh':   (0x3a5a56, 0x8aa49a, 0x4a6a3a, 0x6a6a4a, ['CartoonTree_Swamp'], ['Reeds', 'Log_Mossy', 'Rock_Moss_1']),
    'clock':   (0x4a3a5a, 0xe0b880, 0x7a6048, 0x9a7a58, [], ['Tank', 'Crates', 'Rock_Grey_1']),
    'citadel': (0x1a1430, 0x7a5a9a, 0x3a3048, 0x5a4a6a, [], ['Building_1', 'Building_2', 'Rock_Cave_2']),
}
for theme, (top, hor, ground, path, treeN, propN) in WORLDS.items():
    sc = reset(); sc.render.resolution_x, sc.render.resolution_y = 480, 200; sc.render.film_transparent = False
    for f in ('cartoon_trees.glb', 'world_kit.glb', 'polish_kit.glb'): bpy.ops.import_scene.gltf(filepath=os.path.join(NAT, f))
    for o in sc.objects:   # the kits are vertex coloured: wire the colour attribute into untextured materials
        if o.type != 'MESH' or not o.data.color_attributes: continue
        ca = o.data.color_attributes[0].name
        for m in o.data.materials:
            if not m or not m.use_nodes or m.get('vc'): continue
            b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            if not b or b.inputs['Base Color'].is_linked: continue
            vc = m.node_tree.nodes.new('ShaderNodeVertexColor'); vc.layer_name = ca
            m.node_tree.links.new(vc.outputs['Color'], b.inputs['Base Color']); m['vc'] = 1
            if 'Glow' in m.name:
                m.node_tree.links.new(vc.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.5
    lib = {o.name: o for o in sc.objects if o.parent is None}
    for o in lib.values(): o.hide_render = True
    random.seed(hash(theme) % 1000)
    def place(n, x, y, s=1, rz=None):
        src = lib.get(n)
        if not src: return
        c = src.copy(); c.data = src.data; sc.collection.objects.link(c); c.hide_render = False
        c.location = (x, y, 0); c.scale = (s, s, s); c.rotation_euler = (math.pi / 2, 0, rz if rz is not None else random.uniform(0, math.tau))
    bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 150, 0)); gp = bpy.context.object; gp.data.materials.append(flat_mat('gr', hexc(ground)))
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 40, .01)); pp = bpy.context.object; pp.scale = (5, 90, 1); pp.data.materials.append(flat_mat('pa', hexc(path)))
    for k in range(18):
        side = -1 if k % 2 else 1; y = 6 + k * 5 + random.uniform(-2, 2); x = side * random.uniform(5, 18)
        pool = treeN if (treeN and random.random() < .6) else propN
        place(random.choice(pool), x, y, random.uniform(.8, 1.3))
    b = lib.get('Back_' + theme)
    if b:
        for x in (-70, 50):
            c = b.copy(); c.data = b.data; sc.collection.objects.link(c); c.hide_render = False; c.location = (x, 190, 0); c.rotation_euler = (math.pi / 2, 0, 0)
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); ramp = nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], ramp.inputs[0])
    ramp.color_ramp.elements[0].position = .5; ramp.color_ramp.elements[0].color = (*lin(hexc(hor)), 1)
    ramp.color_ramp.elements[1].position = .7; ramp.color_ramp.elements[1].color = (*lin(hexc(top)), 1)
    nt.links.new(ramp.outputs[0], nt.nodes['Background'].inputs[0])
    sc.world.mist_settings.start = 30; sc.world.mist_settings.depth = 220
    sun = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); sun.data.energy = 3.2; sun.rotation_euler = (math.radians(55), 0, math.radians(-30)); sc.collection.objects.link(sun)
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
    cam.location = (0, -6, 6); cam.rotation_euler = (math.radians(78), 0, 0); cam.data.lens = 24; cam.data.clip_end = 600
    try: sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'
    except Exception: pass
    sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 82
    sc.render.filepath = os.path.join(UI, 'world_%s.jpg' % theme); bpy.ops.render.render(write_still=True)
    print('THUMB', theme)
