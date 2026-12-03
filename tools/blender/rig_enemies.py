"""Auto-rig the static beetle / crab / frog enemy models and give them real clips.

Run:  blender -b --factory-startup -P tools/blender/rig_enemies.py -- <enemies_dir> [preview_dir]

Reads <enemies_dir>/<name>.glb, writes <enemies_dir>/<name>_rig.glb with clips Idle, Run, Charge, Defeat
(same names as boar_rig.glb, so the game's rig player drives them). The models are single sculpted meshes,
so weights come from body regions (legs = low band at the sides, claws, head, eye stalks...) with soft
falloff, then the armature moves those regions with keyframed bone rotations.
Models face -Y in Blender (+Z in glTF), base at z=0, about 1 unit tall.
"""
import bpy, sys, os, math
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
DIR = os.path.abspath(argv[0]); PREV = os.path.abspath(argv[1]) if len(argv) > 1 else None
FPS = 24

def ss(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a))) if b != a else float(x >= a)
    return t * t * (3 - 2 * t)

# ---------- per-creature setup: bones (name, head xyz, parent) and region weights ----------
def beetle_bones():
    B = [('body', (0, 0, .42), 'root'), ('head', (0, -.38, .35), 'body')]
    for s, sd in ((-1, 'L'), (1, 'R')):
        for i, y in enumerate((-.28, 0, .28)): B.append(('leg%s%d' % (sd, i), (s * .36, y, .28), 'body'))
    return B
def beetle_w(p):
    x, y, z = p; w = {}
    legband = (1 - ss(.16, .34, z)) * ss(.22, .36, abs(x))
    if legband > 0:
        sd = 'L' if x < 0 else 'R'; i = min(range(3), key=lambda k: abs(y - (-.28, 0, .28)[k]))
        w['leg%s%d' % (sd, i)] = legband
    hd = ss(-.32, -.45, y) * ss(.12, .2, z) * (1 - ss(.55, .7, z)) * (1 - legband)
    if hd > 0: w['head'] = hd
    return w

def crab_bones():
    B = [('body', (0, 0, .45), 'root'), ('eyeL', (-.09, -.2, .62), 'body'), ('eyeR', (.09, -.2, .62), 'body')]
    for s, sd in ((-1, 'L'), (1, 'R')):
        B += [('arm' + sd, (s * .3, -.12, .38), 'body'), ('pinch' + sd, (s * .5, -.32, .42), 'arm' + sd)]
        for i, y in enumerate((-.12, .02, .16)): B.append(('leg%s%d' % (sd, i), (s * .2, y, .22), 'body'))
    return B
def crab_w(p):
    x, y, z = p; w = {}; sd = 'L' if x < 0 else 'R'
    arm = ss(.3, .42, abs(x)) * ss(.12, .2, z) * (1 - ss(.62, .72, z)) * ss(.15, -.05, y)
    if arm > 0:
        tip = ss(.42, .55, abs(x)) * ss(-.25, -.4, y)
        w['pinch' + sd] = arm * tip; w['arm' + sd] = arm * (1 - tip)
    leg = (1 - ss(.12, .26, z)) * (1 - arm)
    if leg > 0:
        i = min(range(3), key=lambda k: abs(y - (-.12, .02, .16)[k])); w['leg%s%d' % (sd, i)] = leg
    eye = ss(.56, .64, z) * ss(-.12, -.22, y) * (1 - ss(.16, .24, abs(x)))
    if eye > 0: w['eye' + sd] = eye
    return w

def frog_bones():
    B = [('body', (0, .05, .3), 'root'), ('head', (0, -.18, .55), 'body')]
    for s, sd in ((-1, 'L'), (1, 'R')):
        B += [('hind' + sd, (s * .32, .18, .25), 'body'), ('fore' + sd, (s * .22, -.25, .25), 'body')]
    return B
def frog_w(p):
    x, y, z = p; w = {}; sd = 'L' if x < 0 else 'R'
    low = 1 - ss(.22, .4, z)
    hind = low * ss(-.02, .12, y) * ss(.2, .34, abs(x))
    fore = low * ss(-.02, -.14, y) * ss(.12, .22, abs(x))
    if hind > 0: w['hind' + sd] = hind
    if fore > 0: w['fore' + sd] = fore
    hd = ss(.5, .66, z) * ss(.1, -.1, y)
    if hd > 0: w['head'] = hd
    return w

# ---------- animation helpers ----------
def key(arm, frame, poses):
    """poses: {bone: (rx, ry, rz, [loc])} in degrees (loc optional, armature units)"""
    for bn, v in poses.items():
        pb = arm.pose.bones[bn]; pb.rotation_mode = 'XYZ'
        pb.rotation_euler = [math.radians(a) for a in v[:3]]; pb.keyframe_insert('rotation_euler', frame=frame)
        if len(v) > 3: pb.location = v[3]; pb.keyframe_insert('location', frame=frame)

def make_clip(arm, name, frames, fn, cyclic=True):
    arm.animation_data_create(); act = bpy.data.actions.new(name); arm.animation_data.action = act
    for f in range(frames + 1): key(arm, f + 1, fn(f / frames))
    try:   # smooth loops
        for fc in getattr(act, 'fcurves', []) or []:
            for k in fc.keyframe_points: k.interpolation = 'LINEAR'
    except Exception: pass
    tr = arm.animation_data.nla_tracks.new(); tr.name = name
    st = tr.strips.new(name, 1, act); st.name = name
    arm.animation_data.action = None
    return act

S = math.sin; C = math.cos; T = math.tau
def zero(bones): return {b: (0, 0, 0) for b, _, _ in bones}

def beetle_anims(bones):
    def run(t, sp=1, head=0):
        P = zero(bones); P['root'] = (0, 0, 0, (0, 0, abs(S(t * T * 2)) * .025))
        P['body'] = (0, S(t * T * 2) * 3, 0)
        for sd in 'LR':
            for i in range(3):
                ph = t * T + (0 if (i % 2 == 0) == (sd == 'L') else math.pi)   # tripod gait
                swing = S(ph) * 26 * sp; lift = max(0, C(ph)) * 18 * (1 if sd == 'L' else -1)
                P['leg%s%d' % (sd, i)] = (0, swing, lift)
        P['head'] = (head + S(t * T * 2) * 4, 0, 0); return P
    def idle(t):
        P = zero(bones); P['body'] = (S(t * T) * 2, 0, 0); P['head'] = (S(t * T * 2) * 5, S(t * T) * 8, 0)
        for sd in 'LR':
            for i in range(3): P['leg%s%d' % (sd, i)] = (0, S(t * T * 2 + i) * 5, 0)
        return P
    def defeat(t):
        P = zero(bones); k = ss(0, .45, t); P['root'] = (0, k * 180, 0, (0, 0, S(min(1, t / .45) * math.pi) * .35 + k * .55))
        for sd in 'LR':
            for i in range(3): P['leg%s%d' % (sd, i)] = (0, S(t * T * 6 + i) * 30 * k, 0)
        return P
    return {'Idle': (48, idle), 'Run': (16, run), 'Charge': (12, lambda t: run(t, 1.3, 18)), 'Defeat': (36, defeat)}

def crab_anims(bones):
    def run(t, sp=1, snap=1):
        P = zero(bones); P['root'] = (0, 0, 0, (S(t * T * 2) * .02, 0, abs(S(t * T * 2)) * .02)); P['body'] = (0, S(t * T * 2) * 4, 0)
        for sd in 'LR':
            for i in range(3):
                ph = t * T * 2 + i * 2.1 + (0 if sd == 'L' else math.pi)
                P['leg%s%d' % (sd, i)] = (S(ph) * 22 * sp, 0, max(0, C(ph)) * 22 * (1 if sd == 'L' else -1))
            P['arm' + sd] = (S(t * T) * 8 - 6, 0, S(t * T) * 6 * (1 if sd == 'L' else -1))
            P['pinch' + sd] = (0, 0, (abs(S(t * T * 2 * snap)) * 22) * (1 if sd == 'L' else -1))
            P['eye' + sd] = (S(t * T * 2 + (0 if sd == 'L' else 1)) * 10, 0, 0)
        return P
    def idle(t):
        P = zero(bones); P['body'] = (S(t * T) * 2, 0, 0)
        for sd in 'LR':
            s = 1 if sd == 'L' else -1; P['arm' + sd] = (S(t * T + (sd == 'R')) * 10, 0, 0)
            snap = max(0, S(t * T * 2 + (sd == 'R') * 2)) ** 4
            P['pinch' + sd] = (0, 0, snap * 30 * s)
            P['eye' + sd] = (S(t * T * 2 + s) * 12, S(t * T + s) * 14, 0)
            for i in range(3): P['leg%s%d' % (sd, i)] = (S(t * T * 2 + i) * 4, 0, 0)
        return P
    def defeat(t):
        P = zero(bones); k = ss(0, .5, t); P['root'] = (0, k * 180, 0, (0, 0, S(min(1, t / .5) * math.pi) * .3 + k * .62))
        for sd in 'LR':
            for i in range(3): P['leg%s%d' % (sd, i)] = (S(t * T * 5 + i) * 28 * k, 0, 0)
            P['pinch' + sd] = (0, 0, abs(S(t * T * 4)) * 30 * k * (1 if sd == 'L' else -1))
        return P
    return {'Idle': (48, idle), 'Run': (16, run), 'Charge': (12, lambda t: run(t, 1.3, 2)), 'Defeat': (36, defeat)}

def frog_anims(bones):
    def hop(t, hgt=.45):
        # 0-.25 crouch, .25-.4 launch, .4-.8 air, .8-1 land
        P = zero(bones)
        crouch = ss(0, .22, t) * (1 - ss(.22, .32, t)) + ss(.82, .92, t) * (1 - ss(.92, 1, t))
        air = S(max(0, min(1, (t - .28) / .58)) * math.pi)
        ext = ss(.24, .34, t) * (1 - ss(.6, .85, t))
        P['root'] = (-ext * 12 + crouch * 6, 0, 0, (0, 0, air * hgt - crouch * .06))
        P['body'] = (-ext * 6, 0, 0)
        for sd in 'LR':
            s = 1 if sd == 'L' else -1
            P['hind' + sd] = (-ext * 45 + crouch * 20, 0, ext * 10 * s)
            P['fore' + sd] = (ext * 30 - crouch * 10, 0, 0)
        P['head'] = (ext * 10 - crouch * 6, 0, 0); return P
    def idle(t):
        P = zero(bones); b = S(t * T * 2)
        P['body'] = (b * 2, 0, 0, (0, 0, 0)); P['head'] = (max(0, S(t * T)) * 6, S(t * T) * 6, 0)
        P['root'] = (0, 0, 0, (0, 0, b * .01))
        return P
    def defeat(t):
        P = zero(bones); k = ss(0, .4, t); P['root'] = (0, k * 180, 0, (0, 0, S(min(1, t / .4) * math.pi) * .4 + k * .5))
        for sd in 'LR':
            P['hind' + sd] = (S(t * T * 5) * 35 * k, 0, 0); P['fore' + sd] = (S(t * T * 5 + 1) * 25 * k, 0, 0)
        return P
    return {'Idle': (48, idle), 'Run': (20, hop), 'Charge': (16, lambda t: hop(t, .6)), 'Defeat': (36, defeat)}

SETUP = {'beetle': (beetle_bones, beetle_w, beetle_anims), 'crab': (crab_bones, crab_w, crab_anims), 'frog': (frog_bones, frog_w, frog_anims)}

for name, (bfn, wfn, afn) in SETUP.items():
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = FPS
    bpy.ops.import_scene.gltf(filepath=os.path.join(DIR, name + '.glb'))
    meshes = [o for o in sc.objects if o.type == 'MESH']
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes: o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1: bpy.ops.object.join()
    me_ob = bpy.context.view_layer.objects.active
    bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM'); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for o in list(sc.objects):
        if o.type != 'MESH': bpy.data.objects.remove(o)
    # normalise: centred, base at 0, 1 tall (region numbers above assume this)
    vs = me_ob.data.vertices; mn = Vector([min(v.co[k] for v in vs) for k in range(3)]); mx = Vector([max(v.co[k] for v in vs) for k in range(3)])
    s = 1 / (mx.z - mn.z); ctr = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))
    for v in vs: v.co = (v.co - ctr) * s
    bones = [('root', (0, 0, 0), None)] + bfn()
    ad = bpy.data.armatures.new(name + '_arm'); arm = bpy.data.objects.new(name + '_rig', ad); sc.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode='EDIT')
    eb = {}
    for bn, h, par in bones:
        b = ad.edit_bones.new(bn); b.head = h; b.tail = (h[0], h[1], h[2] + .08); b.roll = 0
        if par: b.parent = eb[par]
        eb[bn] = b
    bpy.ops.object.mode_set(mode='OBJECT')
    # weights
    groups = {bn: me_ob.vertex_groups.new(name=bn) for bn, _, _ in bones}
    for v in vs:
        w = wfn(v.co); tot = sum(w.values())
        if tot > 1: w = {k: x / tot for k, x in w.items()}; tot = 1
        for k, x in w.items():
            if x > .001: groups[k].add([v.index], x, 'REPLACE')
        if 1 - tot > .001: groups['body'].add([v.index], 1 - tot, 'REPLACE')
    me_ob.parent = arm; md = me_ob.modifiers.new('arm', 'ARMATURE'); md.object = arm
    for clip, (frames, fn) in afn(bones).items(): make_clip(arm, clip, frames, fn)
    out = os.path.join(DIR, name + '_rig.glb')
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_yup=True, export_animations=True,
                              export_animation_mode='NLA_TRACKS', export_force_sampling=True)
    print('RIGGED', name, os.path.getsize(out), [t.name for t in arm.animation_data.nla_tracks])

    if PREV:   # contact sheet: each clip at a few moments, side + 3/4 view
        os.makedirs(PREV, exist_ok=True)
        cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
        cam.data.type = 'ORTHO'; cam.data.ortho_scale = 2.0; cam.location = (2.6, -3.2, 1.6); cam.rotation_euler = (math.radians(70), 0, math.radians(39))
        l = bpy.data.objects.new('l', bpy.data.lights.new('l', 'SUN')); l.data.energy = 4; l.rotation_euler = (.8, .3, .4); sc.collection.objects.link(l)
        w = bpy.data.worlds.new('w'); w.color = (.75, .75, .75); sc.world = w
        sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x = sc.render.resolution_y = 300
        for tr in arm.animation_data.nla_tracks:
            for tr2 in arm.animation_data.nla_tracks: tr2.mute = tr2 is not tr
            n = int(tr.strips[0].frame_end)
            for j, fr in enumerate((1, n * .25 + 1, n * .5 + 1, n * .75 + 1)):
                sc.frame_set(int(fr)); sc.render.filepath = os.path.join(PREV, '%s_%s_%d.png' % (name, tr.name, j)); bpy.ops.render.render(write_still=True)
