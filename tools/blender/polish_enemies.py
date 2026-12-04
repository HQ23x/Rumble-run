"""Polish cleaned TRELLIS enemy GLBs so they read as finished, hand-made game models.

Run:  blender -b --factory-startup -P tools/blender/polish_enemies.py -- <in_dir> <out_dir> [name,name...] [--tex-only]

Input is the output of clean_enemies.py (1 unit tall, front +Z). For each model:
  1. drop tiny floating fragments TRELLIS leaves around the body
  2. relax the lumpy scan noise (volume-preserving Laplacian smooth, light) - UVs untouched
  3. weighted normals + smooth shading, so surfaces look sculpted not faceted
  4. bake ambient occlusion (Cycles) and multiply it into the colour texture: crevices,
     armour seams and under-limbs get soft contact shading, which is what makes them look "finished"
  5. grade the texture: a touch more saturation and contrast, unsharp mask to crisp up painted detail
--tex-only skips the geometry steps (for skinned models like boar_rig.glb, whose weights must not move).
"""
import bpy, bmesh, sys, os, glob
import numpy as np

argv = sys.argv[sys.argv.index('--') + 1:]
TEX_ONLY = '--tex-only' in argv; argv = [a for a in argv if a != '--tex-only']
IN, OUT = os.path.abspath(argv[0]), os.path.abspath(argv[1])
ONLY = argv[2].split(',') if len(argv) > 2 and argv[2] else None
os.makedirs(OUT, exist_ok=True)
AO_MIX, SAT, CON, SHARP = .8, 1.14, 1.06, .7

def drop_fragments(ob):
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table()
    seen, islands = set(), []
    for v in bm.verts:
        if v in seen: continue
        st, isl = [v], []
        seen.add(v)
        while st:
            a = st.pop(); isl.append(a)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b not in seen: seen.add(b); st.append(b)
        islands.append(isl)
    big = max(len(i) for i in islands); gone = 0
    for isl in islands:
        if len(isl) < big * .004 and len(isl) < 60: bmesh.ops.delete(bm, geom=isl, context='VERTS'); gone += 1
    bm.to_mesh(ob.data); bm.free(); return gone

def relax(ob):
    # weld UV-seam copies first (UVs live per corner, so they survive); otherwise smoothing pulls the seams open into cracks
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.remove_doubles(threshold=.0015); bpy.ops.object.mode_set(mode='OBJECT')
    m = ob.modifiers.new('sm', 'SMOOTH'); m.factor = .5; m.iterations = 2
    bpy.ops.object.modifier_apply(modifier='sm')

def shade(ob):
    try: bpy.ops.mesh.customdata_custom_splitnormals_clear()   # imported split normals keep TRELLIS facets
    except Exception: pass
    for p in ob.data.polygons: p.use_smooth = True
    for e in ob.data.edges: e.use_edge_sharp = False

def base_image(ob):
    for mat in ob.data.materials:
        if not (mat and mat.use_nodes): continue
        for n in mat.node_tree.nodes:
            if n.type == 'BSDF_PRINCIPLED':
                for l in n.inputs['Base Color'].links:
                    if l.from_node.type == 'TEX_IMAGE': return mat, l.from_node.image
    return None, None

def bake_ao(ob, mat, img):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.cycles.device = 'CPU'
    sc.render.bake.margin = 6; w, h = img.size
    ao = bpy.data.images.new('ao', w, h, alpha=True, float_buffer=False); ao.generated_color = (1, 1, 1, 0)
    nt = mat.node_tree; tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = ao; nt.nodes.active = tn
    sc.world = sc.world or bpy.data.worlds.new('w')
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    sc.render.bake.use_selected_to_active = False
    bpy.ops.object.bake(type='AO', margin=0)
    nt.nodes.remove(tn)
    a = np.empty(w * h * 4, np.float32); ao.pixels.foreach_get(a); a = a.reshape(h, w, 4); m = a[..., 3] > .5; v = np.where(m, a[..., 0], 1.0)
    print('  ao mean %.2f cover %.2f' % (v[m].mean(), m.mean())); return v, m

def blur(x, r):
    k = 2 * r + 1; p = np.pad(x, ((r, r), (r, r), (0, 0)), mode='edge')
    c = np.cumsum(np.cumsum(p, 0), 1); c = np.pad(c, ((1, 0), (1, 0), (0, 0)))
    return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)

def mblur(x, m, r):   # blur that only averages texels inside UV islands (no gutter colour bleeding in)
    mm = m[..., None].astype(np.float32); return blur(x * mm, r) / np.maximum(blur(mm, r), 1e-4)

def grade(img, aom):
    w, h = img.size; px = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(h, w, 4)
    rgb = px[..., :3]; orig = rgb.copy()
    ao, m = aom if aom else (None, np.ones(rgb.shape[:2], bool))
    if ao is not None:   # island-edge texels bake dark (their sample points fall inside the mesh): refill them from 3px inside
        core = blur(m[..., None].astype(np.float32), 2)[..., 0] > .999
        sup = blur(core[..., None].astype(np.float32), 4)[..., 0]
        fill = blur((ao * core)[..., None], 4)[..., 0] / np.maximum(sup, 1e-4)
        ao = np.where(core, ao, np.where(sup > 1e-3, fill, 1.0))
        a = np.clip((ao - .2) / .65, 0, 1)                   # open areas stay 1, crevices darken
        rgb = rgb * (1 - AO_MIX + AO_MIX * a)[..., None]
    soft = mblur(rgb, m, 1)                                    # soften jagged texel steps
    rgb = soft + (soft - mblur(soft, m, 3)) * SHARP            # then sharpen the painted shapes back
    lum = (rgb * [.299, .587, .114]).sum(-1, keepdims=True)
    rgb = lum + (rgb - lum) * SAT                          # saturation
    rgb = (rgb - .5) * CON + .5                            # contrast
    rgb = np.where(m[..., None], rgb, orig)               # gutters untouched
    px[..., :3] = np.clip(rgb, 0, 1); img.pixels.foreach_set(px.ravel()); img.update()
    img.file_format = 'JPEG'

for path in sorted(glob.glob(os.path.join(IN, '*.glb'))):
    name = os.path.splitext(os.path.basename(path))[0]
    if ONLY and name not in ONLY: continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH' and o.data.materials]
    log = [name]
    for ob in meshes:
        mat, img = base_image(ob)
        if not TEX_ONLY:
            bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
            log.append('frag %d' % drop_fragments(ob)); relax(ob); shade(ob)
        if img:
            img.pixels[0]   # force load
            ao = None
            try: ao = bake_ao(ob, mat, img)
            except Exception as e: log.append('ao-fail ' + str(e)[:60])
            grade(img, ao); log.append('tex %dx%d' % tuple(img.size))
    out = os.path.join(OUT, name + '.glb')
    anim = bool(bpy.data.actions)
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_image_format='JPEG', export_image_quality=88,
                              export_animations=anim, **({'export_animation_mode': 'NLA_TRACKS', 'export_force_sampling': True} if anim else {}))
    print('POLISHED', *log, os.path.getsize(out))
