"""Auto-rig the static beetle / crab / frog enemy models and give them real clips.

Run:  blender -b --factory-startup -P tools/blender/rig_enemies.py -- <enemies_dir> [preview_dir or -] [name,name...]

Reads <enemies_dir>/<name>.glb, writes <enemies_dir>/<name>_rig.glb with clips Idle, Run, Charge, Defeat
(same names as boar_rig.glb, so the game's rig player drives them). The models are single sculpted meshes,
so weights come from body regions (legs = low band at the sides, claws, head, eye stalks...) with soft
falloff, then the armature moves those regions with keyframed bone rotations.
Models face -Y in Blender (+Z in glTF), base at z=0, about 1 unit tall.
"""
import bpy, sys, os, math
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index('--') + 1:]
DIR = os.path.abspath(argv[0]); PREV = os.path.abspath(argv[1]) if len(argv) > 1 and argv[1] != '-' else None
ONLY = argv[2].split(',') if len(argv) > 2 else None   # optional: rig just these names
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

# --- batch 3: owl / penguin / wisp ---
def owl_bones():
    B = [('body', (0, 0, .4), 'root'), ('head', (0, 0, .66), 'body')]
    for s, sd in ((-1, 'L'), (1, 'R')):
        B += [('wing' + sd, (s * .22, 0, .64), 'body'), ('tip' + sd, (s * .46, 0, .62), 'wing' + sd), ('foot' + sd, (s * .1, 0, .08), 'body')]
    return B
def owl_w(p):
    x, y, z = p; w = {}; sd = 'L' if x < 0 else 'R'
    wing = ss(.19, .27, abs(x)) * ss(.28, .38, z)
    if wing > 0:
        tip = ss(.38, .52, abs(x)); w['tip' + sd] = wing * tip; w['wing' + sd] = wing * (1 - tip)
    hd = ss(.6, .68, z) * (1 - wing)
    if hd > 0: w['head'] = hd
    ft = (1 - ss(.06, .13, z)) * (1 - wing)
    if ft > 0: w['foot' + sd] = ft
    return w

def penguin_bones():
    B = [('body', (0, 0, .3), 'root'), ('head', (0, 0, .62), 'body')]
    for s, sd in ((-1, 'L'), (1, 'R')):
        B += [('flip' + sd, (s * .3, 0, .48), 'body'), ('foot' + sd, (s * .17, -.05, .05), 'body')]
    return B
def penguin_w(p):
    x, y, z = p; w = {}; sd = 'L' if x < 0 else 'R'
    fl = ss(.26, .33, abs(x)) * ss(.16, .24, z) * (1 - ss(.5, .58, z))
    if fl > 0: w['flip' + sd] = fl
    ft = 1 - ss(.04, .1, z)
    if ft > 0: w['foot' + sd] = ft
    hd = ss(.56, .66, z) * (1 - fl)
    if hd > 0: w['head'] = hd
    return w

def wisp_bones():
    return [('body', (0, 0, .45), 'root'), ('tail', (0, 0, .28), 'body'), ('tail2', (0, 0, .12), 'tail'),
            ('flame', (0, 0, .7), 'body'), ('flame2', (0, 0, .86), 'flame'),
            ('flickL', (-.18, 0, .55), 'body'), ('flickR', (.18, 0, .55), 'body')]
def wisp_w(p):
    x, y, z = p; w = {}
    t2 = 1 - ss(.1, .2, z); t1 = (1 - ss(.24, .32, z)) * (1 - t2)
    if t2 > 0: w['tail2'] = t2
    if t1 > 0: w['tail'] = t1
    f2 = ss(.8, .9, z); f1 = ss(.66, .74, z) * (1 - f2)
    if f2 > 0: w['flame2'] = f2
    if f1 > 0: w['flame'] = f1
    fk = ss(.15, .2, abs(x)) * ss(.4, .48, z) * (1 - ss(.74, .8, z))
    if fk > 0: w['flick' + ('L' if x < 0 else 'R')] = fk
    return w

# ---------- animation helpers ----------
def key(arm, frame, poses):
    """poses: {bone: (rx, ry, rz, [loc])} in degrees (loc optional, armature units)"""
    for bn, v in poses.items():
        pb = arm.pose.bones[bn]; pb.rotation_mode = 'XYZ'
        pb.rotation_euler = [math.radians(a) for a in v[:3]]; pb.keyframe_insert('rotation_euler', frame=frame)
        if len(v) > 3 and v[3] is not None: pb.location = v[3]; pb.keyframe_insert('location', frame=frame)
        if len(v) > 4: pb.scale = v[4]; pb.keyframe_insert('scale', frame=frame)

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

def owl_anims(bones):
    def flap(t, sp=1, lean=0, amp=38):
        P = zero(bones); a = S(t * T) ; P['root'] = (lean, 0, 0, (0, 0, -a * .05))
        P['body'] = (S(t * T * 2) * 2, 0, 0); P['head'] = (-lean * .6 + S(t * T) * 3, S(t * T * .5) * 6, 0)
        for sd in 'LR':
            s = 1 if sd == 'L' else -1
            P['wing' + sd] = (0, 0, a * amp * sp * s); P['tip' + sd] = (0, 0, S(t * T - .7) * amp * .6 * sp * s)
            P['foot' + sd] = (10 + S(t * T) * 6, 0, 0)
        return P
    def idle(t):
        P = flap(t, .45); P['head'] = (0, S(t * T) * 25, 0); return P   # slow hover, owl head swivel
    def defeat(t):
        P = zero(bones); k = ss(0, .5, t); P['root'] = (k * 70, 0, k * 200, (0, 0, -k * .5))
        for sd in 'LR':
            s = 1 if sd == 'L' else -1; P['wing' + sd] = (0, 0, (40 + S(t * T * 5) * 25) * s * (1 - k * .6))
        return P
    return {'Idle': (48, idle), 'Run': (16, flap), 'Charge': (10, lambda t: flap(t, 1.25, 22)), 'Defeat': (36, defeat)}

def penguin_anims(bones):
    def waddle(t, sp=1, lean=0):
        P = zero(bones); r = S(t * T); P['root'] = (lean, 0, 0, (0, 0, abs(r) * .04))
        P['body'] = (0, r * 6 * sp, r * 9 * sp); P['head'] = (-lean * .5, -r * 4, -r * 6)
        for sd in 'LR':
            s = 1 if sd == 'L' else -1
            P['flip' + sd] = (0, 0, (18 + S(t * T * 2) * 14 * sp) * s)
            P['foot' + sd] = (max(0, r * s) * -28 * sp, 0, 0)
        return P
    def idle(t):
        P = zero(bones); b = S(t * T)
        P['body'] = (b * 2, 0, b * 3); P['head'] = (S(t * T * 2) * 4, S(t * T) * 15, 0)
        for sd in 'LR':
            s = 1 if sd == 'L' else -1; P['flip' + sd] = (0, 0, (6 + max(0, S(t * T * 2 + s)) ** 3 * 22) * s)
        return P
    def defeat(t):
        P = zero(bones); k = ss(0, .45, t); P['root'] = (-k * 90, 0, 0, (0, k * .2, S(min(1, t / .45) * math.pi) * .3 + k * .28))
        for sd in 'LR':
            s = 1 if sd == 'L' else -1; P['flip' + sd] = (0, 0, (30 + S(t * T * 6) * 30) * s * k); P['foot' + sd] = (S(t * T * 6 + s) * 30 * k, 0, 0)
        return P
    return {'Idle': (48, idle), 'Run': (14, waddle), 'Charge': (10, lambda t: waddle(t, 1.4, 25)), 'Defeat': (36, defeat)}

def wisp_anims(bones):
    def drift(t, sp=1, lean=0):
        P = zero(bones); P['root'] = (lean, 0, S(t * T) * 6, (0, 0, S(t * T) * .05))
        P['body'] = (0, 0, S(t * T) * 4 * sp)
        P['tail'] = (S(t * T - .6) * 12 * sp, 0, S(t * T - .8) * 26 * sp); P['tail2'] = (0, 0, S(t * T - 1.6) * 34 * sp)
        P['flame'] = (S(t * T * 2) * 8, 0, S(t * T * 2 + .5) * 14 * sp); P['flame2'] = (0, 0, S(t * T * 2 - .6) * 24 * sp)
        for sd in 'LR':
            s = 1 if sd == 'L' else -1; P['flick' + sd] = (0, 0, S(t * T * 3 + s) * 16 * s)
        return P
    def defeat(t):
        P = drift(t, 2); k = ss(0, .6, t); P['root'] = (0, k * 720, 0, (0, 0, k * .6)); return P
    return {'Idle': (48, lambda t: drift(t, .6)), 'Run': (24, drift), 'Charge': (14, lambda t: drift(t, 1.6, 20)), 'Defeat': (36, defeat)}

# --- batch 4: the remaining TRELLIS enemies, each with clips that sell its own attack ---
def humanoid(sh_x, sh_z, hand_x, hand_z, leg_x, head_z, arm_x0):
    def bones():
        B = [('hips', (0, 0, .3), 'root'), ('chest', (0, 0, .48), 'hips'), ('head', (0, 0, head_z), 'chest')]
        for s, sd in ((-1, 'L'), (1, 'R')):
            B += [('arm' + sd, (s * sh_x, 0, sh_z), 'chest'), ('hand' + sd, (s * hand_x, 0, hand_z), 'arm' + sd), ('leg' + sd, (s * leg_x, 0, .3), 'hips')]
        return B
    def w(p):
        x, y, z = p; w = {}; sd = 'L' if x < 0 else 'R'
        arm = ss(arm_x0 - .05, arm_x0 + .05, abs(x)) * ss(hand_z - .12, hand_z - .04, z) * (1 - ss(sh_z + .04, sh_z + .1, z))
        if arm > 0:
            fore = 1 - ss(hand_z + .06, hand_z + .14, z); w['hand' + sd] = arm * fore; w['arm' + sd] = arm * (1 - fore)
        leg = (1 - ss(.24, .33, z)) * (1 - arm)
        if leg > 0: w['leg' + sd] = leg * ss(.0, .05, abs(x)) * (1 - ss(.03, .1, y))
        hd = ss(head_z - .06, head_z + .02, z) * (1 - arm)
        if hd > 0: w['head'] = hd
        ch = ss(.4, .5, z) * (1 - arm) * (1 - hd)
        if ch > 0: w['chest'] = ch
        return w
    return bones, w

sentinel_bones, sentinel_w = humanoid(.27, .6, .38, .38, .11, .72, .26)
clay_bones, clay_w = humanoid(.19, .58, .32, .34, .1, .64, .18)

def stomper_anims(heavy):
    def walk(t, sp=1):
        P = zero(bones_of[heavy]()); ph = t * T
        P['root'] = (0, 0, S(ph) * 3 * sp, (0, 0, abs(S(ph)) * (.02 if heavy else .035)))
        P['hips'] = (0, S(ph) * 6, 0); P['chest'] = (4 if heavy else 2, -S(ph) * 8, 0)
        for sd, s in (('L', 1), ('R', -1)):
            P['leg' + sd] = (S(ph) * 28 * s * sp, 0, 0)
            P['arm' + sd] = (-S(ph) * (18 if heavy else 30) * s, 0, 0)
            P['hand' + sd] = (-12 - max(0, S(ph) * s) * 10, 0, 0)
        P['head'] = (0, S(ph) * 4, 0); return P
    def idle(t):
        P = zero(bones_of[heavy]()); b = S(t * T)
        P['chest'] = (b * 2, 0, 0, (0, 0, b * .006)); P['head'] = (0, S(t * T) * 12, 0)
        for sd, s in (('L', 1), ('R', -1)): P['arm' + sd] = (b * 3, 0, (4 + b * 2) * s)
        return P
    def slam(t):   # sentinel: both fists up, then pound the ground
        P = zero(bones_of[True]()); up = ss(0, .45, t) * (1 - ss(.55, .65, t)); hit = ss(.55, .65, t) * (1 - ss(.85, 1, t))
        P['root'] = (hit * 14 - up * 8, 0, 0, (0, 0, up * .06 - hit * .04))
        P['chest'] = (-up * 20 + hit * 28, 0, 0)
        for sd, s in (('L', 1), ('R', -1)):
            P['arm' + sd] = (-up * 70 - hit * 20, 0, up * 10 * s); P['hand' + sd] = (-up * 20, 0, 0)
            P['leg' + sd] = (hit * 8, 0, 0)
        P['head'] = (-up * 10 + hit * 6, 0, 0); return P
    def throw(t):  # clay soldier: right arm winds back overhead and hurls
        P = zero(bones_of[False]()); wind = ss(0, .5, t) * (1 - ss(.5, .62, t)); rel = ss(.5, .62, t) * (1 - ss(.8, 1, t))
        P['chest'] = (-wind * 8 + rel * 14, wind * 30 - rel * 25, 0)
        P['armR'] = (-wind * 75 - rel * 40, 0, -wind * 8); P['handR'] = (-wind * 50, 0, 0)
        P['armL'] = (wind * 30 - rel * 20, 0, 10); P['legL'] = (-wind * 10 + rel * 15, 0, 0); P['legR'] = (wind * 12 - rel * 6, 0, 0)
        return P
    def defeat(t):
        P = zero(bones_of[heavy]()); k = ss(0, .5, t)
        P['root'] = (-k * 85, 0, 0, (0, k * .25, S(min(1, t / .5) * math.pi) * .12))
        for sd, s in (('L', 1), ('R', -1)): P['arm' + sd] = (-k * 60, 0, k * 25 * s); P['leg' + sd] = (k * 15 * s, 0, 0)
        P['head'] = (k * 20, 0, 0); return P
    if heavy: return {'Idle': (60, idle), 'Run': (28, lambda t: walk(t)), 'Charge': (30, slam), 'Defeat': (36, defeat)}
    return {'Idle': (48, idle), 'Run': (18, lambda t: walk(t, 1.2)), 'Charge': (24, throw), 'Defeat': (36, defeat)}
bones_of = {True: sentinel_bones, False: clay_bones}
def sentinel_anims(bones): return stomper_anims(True)
def clay_anims(bones): return stomper_anims(False)

def slug_bones():
    return [('body', (0, 0, .3), 'root'), ('head', (0, -.1, .58), 'body'), ('eyeL', (-.12, -.05, .8), 'head'), ('eyeR', (.12, -.05, .8), 'head'), ('tail', (0, .22, .15), 'body')]
def slug_w(p):
    x, y, z = p; w = {}
    eye = ss(.7, .77, z) * (1 - ss(.2, .26, abs(x)))
    if eye > 0: w['eye' + ('L' if x < 0 else 'R')] = eye
    hd = ss(.46, .58, z) * (1 - eye)
    if hd > 0: w['head'] = hd
    tl = ss(.08, .3, y) * (1 - ss(.35, .5, z))
    if tl > 0: w['tail'] = tl
    return w
def slug_anims(bones):
    def ooze(t, sp=1):
        P = zero(bones); ph = t * T
        P['root'] = (0, 0, 0, (0, -S(ph) * .015, 0), (1 + S(ph) * .06 * sp, 1 - S(ph) * .08 * sp, 1 - S(ph) * .05 * sp))
        P['body'] = (S(ph) * 4, 0, S(ph * 2) * 3); P['tail'] = (0, 0, S(ph - 1) * 14 * sp)
        P['head'] = (-S(ph) * 6, 0, S(ph + .5) * 5)
        for sd, s in (('L', 1), ('R', -1)): P['eye' + sd] = (S(ph * 2 + s) * 14, 0, S(ph + s) * 12 * s)
        return P
    def spit(t):   # rears up, swells, spits a lava glob
        P = zero(bones); up = ss(0, .55, t) * (1 - ss(.6, .7, t)); sp = ss(.6, .68, t) * (1 - ss(.8, 1, t))
        P['root'] = (0, 0, 0, None, (1 + up * .1 - sp * .08, 1 + up * .1, 1 + up * .14 - sp * .1))
        P['head'] = (-up * 25 + sp * 30, 0, 0); P['body'] = (-up * 8 + sp * 10, 0, 0)
        for sd, s in (('L', 1), ('R', -1)): P['eye' + sd] = (-up * 20 + sp * 25, 0, up * 15 * s)
        return P
    def defeat(t):
        P = zero(bones); k = ss(0, .6, t); P['root'] = (0, 0, 0, (0, 0, 0), (1 + k * .5, 1 + k * .5, max(.05, 1 - k * .9)))
        for sd, s in (('L', 1), ('R', -1)): P['eye' + sd] = (k * 60, 0, k * 50 * s)
        return P
    return {'Idle': (48, lambda t: ooze(t, .4)), 'Run': (30, ooze), 'Charge': (30, spit), 'Defeat': (36, defeat)}

def wings_setup(root_x, root_z, tip_x, tip_z, x0, zlo, zhi, extra, extra_w):
    def bones():
        B = [('body', (0, 0, .45), 'root')]
        for s, sd in ((-1, 'L'), (1, 'R')): B += [('wing' + sd, (s * root_x, 0, root_z), 'body'), ('tip' + sd, (s * tip_x, 0, tip_z), 'wing' + sd)]
        return B + extra
    def w(p):
        x, y, z = p; w = {}; sd = 'L' if x < 0 else 'R'
        wing = ss(x0 - .03, x0 + .04, abs(x)) * ss(zlo - .05, zlo + .04, z) * (1 - ss(zhi - .04, zhi + .05, z))
        if wing > 0:
            tp = ss(tip_x - .08, tip_x + .08, abs(x)); w['tip' + sd] = wing * tp; w['wing' + sd] = wing * (1 - tp)
        for k, v in extra_w(x, y, z, wing).items():
            if v > 0: w[k] = v
        return w
    return bones, w

bat_bones, bat_w = wings_setup(.28, .48, .52, .45, .3, .14, .66,
    [('earL', (-.18, 0, .7), 'body'), ('earR', (.18, 0, .7), 'body'), ('footL', (-.1, 0, .08), 'body'), ('footR', (.1, 0, .08), 'body')],
    lambda x, y, z, wg: {('earL' if x < 0 else 'earR'): ss(.6, .68, z) * ss(.06, .14, abs(x)) * (1 - wg), ('footL' if x < 0 else 'footR'): (1 - ss(.06, .12, z)) * (1 - wg)})
scarab_bones, scarab_w = wings_setup(.2, .65, .45, .75, .22, .38, 1.05,
    [('legL', (-.16, 0, .32), 'body'), ('legR', (.16, 0, .32), 'body'), ('horn', (0, 0, .78), 'body')],
    lambda x, y, z, wg: {('legL' if x < 0 else 'legR'): (1 - ss(.3, .38, z)) * (1 - wg), 'horn': ss(.76, .84, z) * (1 - ss(.18, .24, abs(x))) * (1 - wg)})
puffmoth_bones, puffmoth_w = wings_setup(.25, .5, .5, .55, .28, -.1, 1.1,   # wing root moved out: the fluffy body was flapping with the wings
    [('ant', (0, 0, .8), 'body')],
    lambda x, y, z, wg: {'ant': ss(.78, .85, z) * (1 - ss(.18, .24, abs(x))) * (1 - wg)})

def flyer_anims(bones, kind):
    def flap(t, sp=1, amp=40, lean=0, f=1):
        P = zero(bones); a = S(t * T * f)
        P['root'] = (lean, 0, 0, (0, 0, -a * .04 * sp))
        P['body'] = (S(t * T * 2 * f) * 3, 0, 0)
        for sd, s in (('L', 1), ('R', -1)):
            P['wing' + sd] = (0, 0, a * amp * sp * s); P['tip' + sd] = (0, 0, S(t * T * f - .8) * amp * .7 * sp * s)
        if 'earL' in P:
            for sd, s in (('L', 1), ('R', -1)): P['ear' + sd] = (S(t * T * f + .5) * 8, 0, S(t * T * f) * 6 * s); P['foot' + sd] = (20, 0, 0)
        if 'legL' in P:
            for sd, s in (('L', 1), ('R', -1)): P['leg' + sd] = (S(t * T * 2 * f + s) * 10, 0, S(t * T * f) * 6 * s)
            P['horn'] = (S(t * T * f) * 3, 0, 0)
        if 'ant' in P: P['ant'] = (S(t * T * f - 1) * 12, 0, S(t * T * f * .5) * 8)
        return P
    def defeat(t):
        P = zero(bones); k = ss(0, .5, t); P['root'] = (k * 80, 0, k * 300, (0, 0, -k * .4))
        for sd, s in (('L', 1), ('R', -1)): P['wing' + sd] = (0, 0, (30 + S(t * T * 6) * 30) * s * (1 - k * .5))
        return P
    if kind == 'bat':   # dive: wings fold back tight, then snap open
        def dive(t):
            P = flap(t, .3, 30, 35, 2); k = ss(0, .25, t) * (1 - ss(.8, 1, t))
            for sd, s in (('L', 1), ('R', -1)): P['wing' + sd] = (0, -k * 50 * s, -k * 55 * s); P['tip' + sd] = (0, 0, -k * 70 * s); P['ear' + sd] = (k * 40, 0, 0)
            return P
        return {'Idle': (20, lambda t: flap(t, .8)), 'Run': (12, lambda t: flap(t, 1.1)), 'Charge': (24, dive), 'Defeat': (36, defeat)}
    if kind == 'scarab':   # fast buzzing wings, horn-down ram
        return {'Idle': (16, lambda t: flap(t, .5, 30, 0, 2)), 'Run': (12, lambda t: flap(t, .7, 30, 0, 3)),
                'Charge': (12, lambda t: dict(flap(t, .8, 30, 30, 3), horn=(25, 0, 0))), 'Defeat': (36, defeat)}
    # puff moth: slow dreamy flutter; attack = one huge wing clap that releases a spore puff
    def clap(t):
        P = flap(0, 0); up = ss(0, .5, t) * (1 - ss(.5, .6, t)); cl = ss(.5, .6, t) * (1 - ss(.75, 1, t))
        for sd, s in (('L', 1), ('R', -1)): P['wing' + sd] = (0, 0, (up * 70 - cl * 40) * s); P['tip' + sd] = (0, 0, (up * 30 - cl * 30) * s)
        P['root'] = (-up * 10 + cl * 10, 0, 0, (0, 0, up * .08 - cl * .05)); P['ant'] = (up * 20, 0, 0)
        return P
    return {'Idle': (48, lambda t: flap(t, .7, 45)), 'Run': (36, lambda t: flap(t, 1, 45)), 'Charge': (30, clap), 'Defeat': (36, defeat)}
def bat_anims(bones): return flyer_anims(bones, 'bat')
def scarab_anims(bones): return flyer_anims(bones, 'scarab')
def puffmoth_anims(bones): return flyer_anims(bones, 'puffmoth')

def drone_bones():
    return [('body', (0, 0, .5), 'root'), ('podTL', (-.55, 0, .9), 'body'), ('podTR', (.55, 0, .9), 'body'), ('podBL', (-.55, 0, .16), 'body'), ('podBR', (.55, 0, .16), 'body')]
def drone_w(p):
    x, y, z = p; w = {}; pod = ss(.38, .45, abs(x))
    if pod > 0: w['pod' + ('T' if z > .5 else 'B') + ('L' if x < 0 else 'R')] = pod
    return w
def drone_anims(bones):
    def hover(t, sp=1, lean=0, shake=0):
        P = zero(bones); P['root'] = (lean + S(t * T) * 3, 0, S(t * T * .5) * 4, (S(t * T * 13) * shake, 0, S(t * T) * .03))
        for i, pn in enumerate(('podTL', 'podTR', 'podBL', 'podBR')): P[pn] = (0, (t * 360 * 4 * sp) * (1 if i % 2 else -1), 0)   # rotors spin
        return P
    def defeat(t):
        P = hover(t, 1 - t); k = ss(0, .6, t); P['root'] = (k * 40, 0, k * 200, (S(t * T * 10) * .03, 0, -k * .5)); return P
    return {'Idle': (24, lambda t: hover(t, 1)), 'Run': (24, lambda t: hover(t, 1, 10)), 'Charge': (24, lambda t: hover(t, 1.6, -8, .012)), 'Defeat': (36, defeat)}

def jelly_bones():
    return [('bell', (0, 0, .75), 'root'), ('tL1', (-.1, 0, .52), 'bell'), ('tL2', (-.1, 0, .28), 'tL1'), ('tR1', (.1, 0, .52), 'bell'), ('tR2', (.1, 0, .28), 'tR1')]
def jelly_w(p):
    x, y, z = p; w = {}; sd = 'L' if x < 0 else 'R'
    t2 = 1 - ss(.26, .36, z); t1 = (1 - ss(.5, .6, z)) * (1 - t2)
    if t2 > 0: w['t%s2' % sd] = t2
    if t1 > 0: w['t%s1' % sd] = t1
    bl = ss(.55, .65, z)
    if bl > 0: w['bell'] = bl
    return w
def jelly_anims(bones):
    def pulse(t, sp=1):
        P = zero(bones); k = S(t * T)
        P['root'] = (0, 0, 0, (0, 0, -k * .05 * sp))
        P['bell'] = (0, t * 40, 0, None, (1 + k * .1 * sp, 1 - k * .08 * sp, 1 + k * .1 * sp))
        for sd, s in (('L', 1), ('R', -1)):
            P['t%s1' % sd] = (S(t * T - .8) * 10, 0, S(t * T - .6) * 14 * s * sp); P['t%s2' % sd] = (S(t * T - 1.6) * 14, 0, S(t * T - 1.4) * 22 * s * sp)
        return P
    def zap(t):   # charges up: bell squeezes, tentacles flare out and crackle
        P = pulse(t, .3); c = ss(0, .6, t) * (1 - ss(.85, 1, t)); z = S(t * T * 12)
        P['bell'] = (0, 0, 0, None, (1 - c * .12, 1 + c * .12, 1 - c * .12))
        for sd, s in (('L', 1), ('R', -1)): P['t%s1' % sd] = (z * 6 * c, 0, c * 40 * s); P['t%s2' % sd] = (z * 10 * c, 0, c * 25 * s)
        return P
    def defeat(t):
        P = pulse(t, 2); k = ss(0, .6, t); P['root'] = (0, k * 400, 0, (0, 0, -k * .3), (1 + k * .3, max(.05, 1 - k * .9), 1 + k * .3)); return P
    return {'Idle': (48, lambda t: pulse(t, .6)), 'Run': (36, pulse), 'Charge': (30, zap), 'Defeat': (36, defeat)}

# --- bosses: one clip per fight move (the fight code picks the clip from its state) ---
def thornback_bones():
    B = [('body', (0, 0, .45), 'root'), ('shell', (0, .05, .66), 'body'), ('head', (0, -.5, .42), 'body'), ('tail', (0, .55, .38), 'body')]
    for s, sd in ((-1, 'L'), (1, 'R')):
        B += [('legF' + sd, (s * .36, -.36, .3), 'body'), ('legB' + sd, (s * .36, .4, .3), 'body')]
    return B
def thornback_w(p):
    x, y, z = p; w = {}; sd = 'L' if x < 0 else 'R'
    leg = (1 - ss(.22, .34, z)) * ss(.1, .2, abs(x))
    if leg > 0: w[('legF' if y < 0 else 'legB') + sd] = leg
    hd = ss(-.4, -.52, y) * (1 - ss(.58, .68, z)) * (1 - leg)
    if hd > 0: w['head'] = hd
    tl = ss(.48, .6, y) * (1 - ss(.5, .6, z)) * (1 - leg)
    if tl > 0: w['tail'] = tl
    sh = ss(.58, .7, z) * (1 - hd)
    if sh > 0: w['shell'] = sh
    return w
def thornback_anims(bones):
    def gait(t, sp=1, amp=22, lean=0, head=0, bob=.015):
        P = zero(bones); ph = t * T
        P['root'] = (lean, 0, S(ph * 2) * 1.5 * sp, (0, 0, abs(S(ph * 2)) * bob))
        P['body'] = (0, S(ph) * 3 * sp, 0); P['shell'] = (S(ph * 2) * 2, 0, 0)
        P['head'] = (head + S(ph * 2) * 4 * sp, S(ph) * 5, 0); P['tail'] = (0, 0, S(ph - 1) * 14 * sp)
        P['legFL'] = (S(ph) * amp * sp, 0, 0); P['legBR'] = (S(ph) * amp * sp, 0, 0)
        P['legFR'] = (-S(ph) * amp * sp, 0, 0); P['legBL'] = (-S(ph) * amp * sp, 0, 0)
        return P
    def idle(t):
        P = zero(bones); b = S(t * T)
        P['body'] = (b * 1.5, 0, 0, (0, 0, b * .006)); P['shell'] = (b * 2, 0, 0); P['head'] = (S(t * T) * 3, S(t * T * .5) * 10, 0); P['tail'] = (0, 0, S(t * T) * 10)
        return P
    def windup(t):   # rears back on its hind legs and scrapes a front foot
        P = zero(bones); k = ss(0, .3, t)
        P['root'] = (-10 * k, 0, 0, (0, .03 * k, 0)); P['head'] = (14 * k, 0, 0); P['tail'] = (0, 0, S(t * T * 3) * 18)
        P['legFL'] = (-30 * k + S(t * T * 3) * 30 * k, 0, 0); P['legFR'] = (-10 * k, 0, 0); P['legBL'] = (12 * k, 0, 0); P['legBR'] = (12 * k, 0, 0)
        return P
    def stunned(t):  # flopped belly-down, legs splayed, head lolling
        P = zero(bones); b = S(t * T)
        P['root'] = (0, 0, b * 4, (0, 0, -.06)); P['head'] = (22 + b * 6, b * 14, 0); P['tail'] = (10, 0, b * 6); P['shell'] = (0, 0, b * 3)
        for sd, s in (('L', 1), ('R', -1)): P['legF' + sd] = (-35, 0, 30 * s); P['legB' + sd] = (35, 0, 30 * s)
        return P
    def roar(t):
        P = zero(bones); k = ss(0, .3, t) * (1 - ss(.85, 1, t)); sh = S(t * T * 9) * k
        P['root'] = (-14 * k, 0, 0, (0, .02 * k, .02 * k)); P['head'] = (-30 * k + sh * 3, sh * 4, 0); P['shell'] = (sh * 4, 0, sh * 3); P['tail'] = (-20 * k, 0, sh * 20)
        for sd in 'LR': P['legF' + sd] = (-15 * k, 0, 0)
        return P
    def dig(t):      # nose down, front feet churning
        P = zero(bones); ph = t * T * 2
        P['root'] = (18, 0, 0, (0, 0, -.03)); P['head'] = (25, S(ph) * 8, 0); P['tail'] = (-15, 0, S(ph) * 16)
        P['legFL'] = (S(ph) * 50 - 20, 0, 0); P['legFR'] = (-S(ph) * 50 - 20, 0, 0); P['legBL'] = (-10, 0, 0); P['legBR'] = (-10, 0, 0)
        return P
    def roots(t):    # rears up, then slams both front feet down to send roots out
        P = zero(bones); up = ss(0, .45, t) * (1 - ss(.5, .62, t)); hit = ss(.5, .62, t) * (1 - ss(.85, 1, t))
        P['root'] = (-26 * up + 6 * hit, 0, 0, (0, .06 * up, .03 * up)); P['head'] = (-15 * up + 20 * hit, 0, 0); P['tail'] = (0, 0, 0)
        for sd in 'LR': P['legF' + sd] = (-45 * up + 10 * hit, 0, 0); P['legB' + sd] = (15 * up, 0, 0)
        return P
    def hurt(t):
        P = zero(bones); k = S(min(1, t / .5) * math.pi)
        P['root'] = (-12 * k, 0, S(t * T * 4) * 5 * k); P['head'] = (-25 * k, S(t * T * 3) * 15 * k, 0); P['shell'] = (S(t * T * 8) * 6 * k, 0, 0)
        return P
    def defeat(t):
        P = zero(bones); k = ss(0, .55, t)
        P['root'] = (0, 0, 0, (0, 0, -.12 * k)); P['body'] = (0, 80 * k, 0); P['head'] = (35 * k, 0, 0)
        for sd, s in (('L', 1), ('R', -1)): P['legF' + sd] = (S(t * T * 4) * 25 * (1 - k), 0, 40 * k * s); P['legB' + sd] = (S(t * T * 4 + 1) * 25 * (1 - k), 0, 40 * k * s)
        return P
    return {'Idle': (60, idle), 'Walk': (32, lambda t: gait(t)), 'Windup': (24, windup), 'Charge': (14, lambda t: gait(t, 1.3, 38, 8, 15, .04)),
            'Stunned': (48, stunned), 'Roar': (40, roar), 'Dig': (16, dig), 'Roots': (30, roots), 'Hurt': (18, hurt), 'Defeat': (40, defeat)}

clay_colossus_bones, clay_colossus_w = humanoid(.27, .8, .45, .48, .2, .86, .3)
def clay_colossus_anims(bones):
    def idle(t):
        P = zero(bones); b = S(t * T)
        P['chest'] = (b * 2, 0, 0, (0, 0, b * .006)); P['head'] = (b * 3, S(t * T * .5) * 14, 0)
        for sd, s in (('L', 1), ('R', -1)): P['arm' + sd] = (b * 4, 0, (6 + b * 2) * s); P['hand' + sd] = (-10, 0, 0)
        return P
    def roar(t):
        P = zero(bones); k = ss(0, .3, t) * (1 - ss(.8, 1, t)); sh = S(t * T * 10) * k
        P['chest'] = (-18 * k, sh * 3, 0); P['head'] = (-22 * k, sh * 5, 0); P['hips'] = (0, 0, 0, (0, 0, -.02 * k))
        for sd, s in (('L', 1), ('R', -1)): P['arm' + sd] = (-30 * k, 0, 70 * k * s); P['hand' + sd] = (-40 * k, 0, 0)
        return P
    def stuck(t):   # arm pinned in the floor: it tugs and strains
        P = zero(bones); tug = max(0, S(t * T * 2)) ** 2
        P['hips'] = (0, 0, 0, (0, .02 * tug, -.01 * tug)); P['chest'] = (18 + tug * 10, S(t * T * 2) * 6, 0); P['head'] = (10 - tug * 20, S(t * T * 5) * 6, 0)
        return P
    def sweep(t):
        P = zero(bones); k = ss(0, .3, t)
        P['chest'] = (8 * k, 25 * k, 0); P['hips'] = (0, 10 * k, 0); P['head'] = (0, -15 * k, 0)
        return P
    def hurt(t):
        P = zero(bones); k = S(min(1, t / .5) * math.pi)
        P['chest'] = (-15 * k, S(t * T * 4) * 8 * k, 0); P['head'] = (-30 * k, S(t * T * 3) * 18 * k, 0)
        for sd, s in (('L', 1), ('R', -1)): P['arm' + sd] = (-20 * k, 0, 25 * k * s)
        return P
    def defeat(t):
        P = zero(bones); k = ss(0, .6, t)
        P['hips'] = (0, 0, 0, (0, 0, -.25 * k)); P['chest'] = (25 * k, 0, 0); P['head'] = (35 * k, 0, 0)
        for sd, s in (('L', 1), ('R', -1)): P['leg' + sd] = (-60 * k, 0, 15 * k * s); P['arm' + sd] = (-10 * k, 0, 45 * k * s)
        return P
    return {'Idle': (60, idle), 'Roar': (40, roar), 'Stuck': (40, stuck), 'Sweep': (24, sweep), 'Hurt': (18, hurt), 'Defeat': (48, defeat)}

# --- batch 5: boltbot (factory walker), buzzdrone (factory flyer), sheep (sky walker) ---
def boltbot_bones():
    B = [('body', (0, 0, .38), 'root'), ('head', (0, 0, .54), 'body'), ('ant', (0, 0, .86), 'head')]
    for s, sd in ((-1, 'L'), (1, 'R')):
        B += [('arm' + sd, (s * .21, 0, .47), 'body'), ('hand' + sd, (s * .3, 0, .33), 'arm' + sd), ('leg' + sd, (s * .085, 0, .22), 'root')]
    return B
def boltbot_w(p):
    x, y, z = p; w = {}; sd = 'L' if x < 0 else 'R'
    arm = ss(.2, .23, abs(x)) * (1 - ss(.5, .55, z))
    if arm > 0:
        fore = 1 - ss(.34, .4, z); w['hand' + sd] = arm * fore; w['arm' + sd] = arm * (1 - fore)
    leg = (1 - ss(.19, .23, z)) * (1 - arm)
    if leg > 0: w['leg' + sd] = leg
    hd = ss(.51, .55, z) * (1 - arm)
    an = ss(.86, .9, z) * (1 - ss(.06, .09, abs(x)))
    if an > 0: w['ant'] = an
    if hd * (1 - an) > 0: w['head'] = hd * (1 - an)
    return w
def boltbot_anims(bones):
    def walk(t, sp=1):   # stiff little robot march: whole body rocks side to side, feet stamp
        P = zero(bones); ph = t * T
        P['root'] = (0, 0, S(ph) * 6 * sp, (0, 0, abs(S(ph)) * .03 * sp))
        for sd, s in (('L', 1), ('R', -1)):
            P['leg' + sd] = (S(ph) * 30 * s * sp, 0, 0); P['arm' + sd] = (-S(ph) * 35 * s * sp, 0, 8 * s * -1); P['hand' + sd] = (-20, 0, 0)
        P['head'] = (0, S(ph) * 6, 0); P['ant'] = (S(ph * 2) * 18, 0, S(ph) * 14); return P
    def idle(t):
        P = zero(bones); b = S(t * T)
        P['body'] = (0, 0, 0, (0, 0, b * .008)); P['head'] = (0, S(t * T) * 25, 0); P['ant'] = (S(t * T * 3) * 10, 0, S(t * T * 2) * 10)
        for sd, s in (('L', 1), ('R', -1)): P['arm' + sd] = (b * 4, 0, -6 * s); P['hand' + sd] = (-10, 0, 0)
        return P
    def zap(t):   # arms thrust forward and buzz with sparks, antenna whips
        P = zero(bones); up = ss(0, .3, t) * (1 - ss(.85, 1, t)); bz = S(t * T * 9) * up
        P['root'] = (up * 8, 0, bz * 3, (0, 0, abs(bz) * .02))
        for sd, s in (('L', 1), ('R', -1)): P['arm' + sd] = (-up * 85 + bz * 8, 0, 0); P['hand' + sd] = (-up * 10, bz * 20, 0)
        P['head'] = (up * 6, bz * 8, 0); P['ant'] = (bz * 35, 0, S(t * T * 7) * 25 * up); return P
    def defeat(t):
        P = zero(bones); k = ss(0, .45, t)
        P['root'] = (k * 90, 0, 0, (0, k * .2, S(min(1, t / .45) * math.pi) * .1))
        for sd, s in (('L', 1), ('R', -1)): P['arm' + sd] = (-k * 140, 0, k * 40 * s); P['leg' + sd] = (k * 25 * s, 0, 0)
        P['head'] = (0, S(t * T * 4) * 30 * k, 0); P['ant'] = (S(t * T * 5) * 50 * k, 0, 0); return P
    return {'Idle': (48, idle), 'Run': (20, walk), 'Charge': (36, zap), 'Defeat': (36, defeat)}

def buzzdrone_bones():
    return [('body', (0, 0, .5), 'root'), ('propL', (-.47, 0, .66), 'body'), ('propR', (.47, 0, .66), 'body'), ('lamp', (0, 0, .86), 'body')]
def buzzdrone_w(p):
    x, y, z = p; w = {}
    pr = ss(.33, .37, abs(x)) * ss(.62, .66, z)
    if pr > 0: w['prop' + ('L' if x < 0 else 'R')] = pr
    lp = ss(.84, .88, z) * (1 - ss(.08, .12, abs(x)))
    if lp > 0: w['lamp'] = lp
    return w
def buzzdrone_anims(bones):
    def hover(t, sp=1, lean=0, shake=0):
        P = zero(bones); P['root'] = (lean + S(t * T) * 4, 0, S(t * T * .5) * 5, (S(t * T * 13) * shake, 0, S(t * T) * .035))
        P['propL'] = (0, -t * 360 * 6 * sp, 0); P['propR'] = (0, t * 360 * 6 * sp, 0)
        P['lamp'] = (0, t * 360 * 2, 0); return P
    def lunge(t):   # winds back, then rams forward with rotors screaming
        P = hover(t, 1.8, 0, .015); bk = ss(0, .4, t) * (1 - ss(.4, .55, t)); go = ss(.4, .55, t) * (1 - ss(.8, 1, t))
        P['root'] = (-bk * 18 + go * 30, 0, 0, (0, bk * .12 - go * .25, 0)); return P
    def defeat(t):
        P = hover(t, 1 - t); k = ss(0, .6, t); P['root'] = (k * 50, 0, k * 260, (S(t * T * 10) * .03, 0, -k * .5)); return P
    return {'Idle': (24, lambda t: hover(t, 1)), 'Run': (24, lambda t: hover(t, 1, 12)), 'Charge': (36, lunge), 'Defeat': (36, defeat)}

SHEEP_LEGS = (('FL', -1, -.2), ('FR', 1, -.2), ('BL', -1, .15), ('BR', 1, .15))
def sheep_bones():
    B = [('body', (0, 0, .45), 'root'), ('head', (0, -.25, .55), 'body')]
    for n, s, y in SHEEP_LEGS: B.append(('leg' + n, (s * .16, y, .16), 'root'))
    return B
def sheep_w(p):
    x, y, z = p; w = {}
    leg = 1 - ss(.11, .16, z)
    if leg > 0: w['leg' + ('F' if y < -.03 else 'B') + ('L' if x < 0 else 'R')] = leg
    hd = ss(-.24, -.32, y) * ss(.36, .44, z) * (1 - leg)
    if hd > 0: w['head'] = hd
    return w
def sheep_anims(bones):
    def trot(t, sp=1):   # bouncy cloud trot: legs in diagonal pairs, wool body bobs and squashes
        P = zero(bones); ph = t * T; b = abs(S(ph))
        P['root'] = (0, 0, 0, (0, 0, b * .06 * sp))
        P['body'] = (S(ph * 2) * 3, 0, S(ph) * 3, None, (1 + (1 - b) * .04 * sp, 1, 1 - (1 - b) * .05 * sp))
        for n, s, y in SHEEP_LEGS: P['leg' + n] = (S(ph + (0 if (n in ('FL', 'BR')) else math.pi)) * 35 * sp, 0, 0)
        P['head'] = (S(ph * 2) * 5, 0, S(ph) * 4); return P
    def idle(t):
        P = zero(bones); b = S(t * T)
        P['body'] = (0, 0, 0, None, (1 + b * .025, 1 + b * .025, 1 - b * .015)); P['head'] = (b * 4, S(t * T * .5) * 22, 0); return P
    def ram(t):   # paws the ground, drops its horns and charges
        P = trot(t * 3 % 1, 1.4); dn = ss(0, .25, t)
        P['head'] = (dn * 28, 0, 0); P['body'] = (dn * 8, 0, 0); P['root'] = (dn * 6, 0, 0, (0, -dn * .03, abs(S(t * T * 3)) * .05)); return P
    def defeat(t):
        P = zero(bones); k = ss(0, .5, t)
        P['root'] = (0, k * 180, k * 30, (0, 0, S(min(1, t / .5) * math.pi) * .25), (1 + k * .15, 1 + k * .15, 1 - k * .45))
        for n, s, y in SHEEP_LEGS: P['leg' + n] = (S(t * T * 3 + s) * 30 * k, 0, 0)
        return P
    return {'Idle': (60, idle), 'Run': (18, trot), 'Charge': (30, ram), 'Defeat': (36, defeat)}

# --- batch 6: soldier (clockwork walker), knight (citadel walker), kite (sky flyer), gearcopter (clock flyer) ---
_sold_b, _sold_w = humanoid(.14, .58, .27, .32, .065, .63, .155)
def soldier_bones(): return _sold_b() + [('key', (0, .14, .55), 'chest')]
def soldier_w(p):
    x, y, z = p; w = _sold_w(p)
    k = ss(.08, .12, y) * ss(.45, .5, z) * (1 - ss(.62, .67, z)) * (1 - ss(.1, .14, abs(x)))
    if k > 0: w = {a: b * (1 - k) for a, b in w.items()}; w['key'] = k
    return w
def soldier_anims(bones):
    def march(t, sp=1):   # stiff toy-soldier march: knees high, arms locked straight, key spinning
        P = zero(bones); ph = t * T
        P['root'] = (0, 0, 0, (0, 0, abs(S(ph)) * .025 * sp)); P['hips'] = (0, S(ph) * 4, 0); P['chest'] = (0, -S(ph) * 4, 0)
        for sd, s in (('L', 1), ('R', -1)):
            P['leg' + sd] = (-max(0, S(ph) * s) * 38 * sp + max(0, -S(ph) * s) * 12 * sp, 0, 0)
            P['arm' + sd] = (S(ph) * 30 * s * sp, 0, 0); P['hand' + sd] = (0, 0, 0)
        P['head'] = (0, S(ph) * 3, 0); P['key'] = (0, t * 720, 0); return P
    def idle(t):
        P = zero(bones); b = S(t * T)
        P['chest'] = (b * 1.5, 0, 0, (0, 0, b * .004)); P['head'] = (0, S(t * T) * 10, 0); P['key'] = (0, t * 360, 0)
        for sd, s in (('L', 1), ('R', -1)): P['arm' + sd] = (0, 0, (2 + b) * s)
        return P
    def salute_charge(t):   # raises its right arm like a drum major, then marches double-time
        P = march((t * 2) % 1, 1.4); up = ss(0, .2, t) * (1 - ss(.85, 1, t))
        P['armR'] = (-up * 80, 0, 0); P['handR'] = (-up * 12, 0, 0); P['chest'] = (up * 8, 0, 0); P['key'] = (0, t * 1440, 0); return P
    def defeat(t):
        P = zero(bones); k = ss(0, .5, t)
        P['root'] = (k * 88, 0, 0, (0, -k * .2, S(min(1, t / .5) * math.pi) * .08))
        for sd, s in (('L', 1), ('R', -1)): P['arm' + sd] = (-k * 60, 0, k * 25 * s)
        P['key'] = (0, t * 200 * (1 - k * .8), 0); P['head'] = (0, 0, k * 15); return P
    return {'Idle': (48, idle), 'Run': (20, march), 'Charge': (30, salute_charge), 'Defeat': (36, defeat)}

_kn_b, _kn_w = humanoid(.2, .57, .3, .42, .07, .76, .21)
def knight_bones(): return _kn_b() + [('cape', (0, .1, .72), 'chest')]
def knight_w(p):
    x, y, z = p; w = _kn_w(p)
    c = ss(.06, .12, y) * (1 - ss(.7, .76, z)) * (1 - ss(.16, .22, abs(x)))   # the cape hangs behind: the legs must not drag it
    if c > 0: w = {a: b * (1 - c) for a, b in w.items()}; w['cape'] = c
    return w
def knight_anims(bones):
    def walk(t, sp=1):
        P = zero(bones); ph = t * T
        P['root'] = (0, 0, S(ph) * 2 * sp, (0, 0, abs(S(ph)) * .02 * sp)); P['hips'] = (0, S(ph) * 5, 0); P['chest'] = (3, -S(ph) * 6, 0)
        for sd, s in (('L', 1), ('R', -1)):
            P['leg' + sd] = (S(ph) * 18 * s * sp, 0, 0); P['arm' + sd] = (-S(ph) * 12 * s * sp, 0, 0); P['hand' + sd] = (-6, 0, 0)
        P['cape'] = (4 * sp + S(ph * 2 - .8) * 4, S(ph - .6) * 3, 0); P['head'] = (0, S(ph) * 3, 0); return P
    def idle(t):
        P = zero(bones); b = S(t * T)
        P['chest'] = (b * 2, 0, 0, (0, 0, b * .005)); P['head'] = (0, S(t * T) * 8, 0); P['cape'] = (S(t * T - .6) * 4, 0, 0)
        P['armL'] = (b * 3 - 6, 0, 4); P['handL'] = (-8, 0, 0); return P
    def smash(t):   # mace overhead, steps in and brings it down
        P = zero(bones); up = ss(0, .4, t) * (1 - ss(.5, .6, t)); hit = ss(.5, .6, t) * (1 - ss(.85, 1, t))
        P['root'] = (hit * 8 - up * 4, 0, 0, (0, -hit * .08, up * .03 - hit * .03)); P['chest'] = (-up * 18 + hit * 26, up * 15, 0)
        P['armL'] = (-up * 70 - hit * 20, 0, -up * 8); P['handL'] = (-up * 25, 0, 0)
        P['armR'] = (up * 20, 0, -12); P['legL'] = (-hit * 20, 0, 0); P['legR'] = (hit * 10, 0, 0)
        P['cape'] = (4 + up * 6 + hit * 10, 0, 0); return P
    def defeat(t):
        P = zero(bones); k = ss(0, .5, t)
        P['root'] = (-k * 85, 0, 0, (0, k * .22, S(min(1, t / .5) * math.pi) * .1))
        for sd, s in (('L', 1), ('R', -1)): P['arm' + sd] = (-k * 55, 0, k * 25 * s); P['leg' + sd] = (k * 15 * s, 0, 0)
        P['cape'] = (-k * 8, 0, 0); P['head'] = (k * 20, 0, 0); return P
    return {'Idle': (60, idle), 'Run': (26, walk), 'Charge': (32, smash), 'Defeat': (36, defeat)}

def kite_bones():
    return [('body', (0, 0, .62), 'root'), ('wingL', (-.2, 0, .65), 'body'), ('wingR', (.2, 0, .65), 'body'),
            ('tail1', (0, 0, .36), 'body'), ('tail2', (0, 0, .18), 'tail1')]
def kite_w(p):
    x, y, z = p; w = {}
    t2 = 1 - ss(.14, .2, z); t1 = (1 - ss(.3, .37, z)) * (1 - t2)
    if t2 > 0: w['tail2'] = t2
    if t1 > 0: w['tail1'] = t1
    wg = ss(.17, .3, abs(x)) * ss(.36, .44, z)
    if wg > 0: w['wing' + ('L' if x < 0 else 'R')] = wg
    return w
def kite_anims(bones):
    def fly(t, sp=1, lean=0):   # bobbing on the wind: wing tips flutter, tail ripples in an S
        P = zero(bones); ph = t * T
        P['root'] = (lean, 0, S(ph) * 6, (S(ph) * .02, 0, S(ph * 2) * .02))
        P['wingL'] = (0, S(ph * 2) * 14 * sp, 0); P['wingR'] = (0, -S(ph * 2) * 14 * sp, 0)
        P['tail1'] = (S(ph - .8) * 6, 0, S(ph - .8) * 18 * sp); P['tail2'] = (S(ph - 1.6) * 8, 0, S(ph - 1.6) * 28 * sp); return P
    def dive(t):   # tilts nose-down and swoops
        P = fly(t * 2 % 1, 1.6); d = ss(0, .3, t) * (1 - ss(.8, 1, t)); P['root'] = (d * 35, 0, S(t * T) * 10, (0, -d * .15, -d * .08)); return P
    def defeat(t):
        P = fly(t, 2); k = ss(0, .6, t); P['root'] = (k * 40, k * 540, k * 30, (0, 0, -k * .5)); return P
    return {'Idle': (48, lambda t: fly(t, .7)), 'Run': (30, lambda t: fly(t, 1, 10)), 'Charge': (36, dive), 'Defeat': (36, defeat)}

GC_WINGS = (('wE', (.36, 0, .6)), ('wW', (-.36, 0, .6)), ('wN', (0, .36, .6)), ('wS', (0, -.36, .6)))
def gearcopter_bones():
    return [('body', (0, 0, .45), 'root'), ('rotor', (0, 0, .82), 'body')] + [(n, h, 'body') for n, h in GC_WINGS]
def gearcopter_w(p):
    x, y, z = p; w = {}
    ro = ss(.78, .82, z)
    if ro > 0: w['rotor'] = ro
    r = math.hypot(x, y); wg = ss(.33, .4, r) * ss(.42, .48, z) * (1 - ss(.76, .8, z))
    if wg > 0:
        n = ('wE' if x > 0 else 'wW') if abs(x) >= abs(y) else ('wN' if y > 0 else 'wS'); w[n] = wg
    return w
def gearcopter_anims(bones):
    def hover(t, sp=1, lean=0):
        P = zero(bones); ph = t * T
        P['root'] = (lean + S(ph) * 3, 0, S(ph * .5) * 4, (0, 0, S(ph) * .03)); P['rotor'] = (0, t * 360 * 4 * sp, 0)
        f = S(ph * 4) * 22 * sp
        P['wE'] = (0, 0, f); P['wW'] = (0, 0, -f); P['wN'] = (-f, 0, 0); P['wS'] = (f, 0, 0); return P
    def strafe(t):   # dips its nose, cannons forward, rotor howls
        P = hover(t, 2); d = ss(0, .3, t) * (1 - ss(.8, 1, t)); P['root'] = (d * 22, 0, 0, (0, -d * .12, -d * .04)); return P
    def defeat(t):
        P = hover(t, 1 - t * .9); k = ss(0, .6, t); P['root'] = (k * 30, 0, k * 300, (0, 0, -k * .55)); return P
    return {'Idle': (24, lambda t: hover(t, 1)), 'Run': (24, lambda t: hover(t, 1.2, 10)), 'Charge': (30, strafe), 'Defeat': (36, defeat)}

SETUP = {'beetle': (beetle_bones, beetle_w, beetle_anims), 'crab': (crab_bones, crab_w, crab_anims), 'frog': (frog_bones, frog_w, frog_anims),
         'owl': (owl_bones, owl_w, owl_anims), 'penguin': (penguin_bones, penguin_w, penguin_anims), 'wisp': (wisp_bones, wisp_w, wisp_anims),
         'sentinel': (sentinel_bones, sentinel_w, sentinel_anims), 'clay': (clay_bones, clay_w, clay_anims), 'slug': (slug_bones, slug_w, slug_anims),
         'bat': (bat_bones, bat_w, bat_anims), 'scarab': (scarab_bones, scarab_w, scarab_anims), 'puffmoth': (puffmoth_bones, puffmoth_w, puffmoth_anims),
         'drone': (drone_bones, drone_w, drone_anims), 'jelly': (jelly_bones, jelly_w, jelly_anims),
         'thornback': (thornback_bones, thornback_w, thornback_anims), 'clay_colossus': (clay_colossus_bones, clay_colossus_w, clay_colossus_anims),
         'boltbot': (boltbot_bones, boltbot_w, boltbot_anims), 'buzzdrone': (buzzdrone_bones, buzzdrone_w, buzzdrone_anims), 'sheep': (sheep_bones, sheep_w, sheep_anims),
         'soldier': (soldier_bones, soldier_w, soldier_anims), 'knight': (knight_bones, knight_w, knight_anims), 'kite': (kite_bones, kite_w, kite_anims), 'gearcopter': (gearcopter_bones, gearcopter_w, gearcopter_anims)}
CUT_WEBS = {'sentinel', 'clay', 'knight', 'soldier'}   # humanoids: cut fused hand-thigh / cape-hip / leg-leg bridges
YAW = {'clay_colossus': -90}   # degrees about up: the colossus sculpt came out facing +X

for name, (bfn, wfn, afn) in SETUP.items():
    if ONLY and name not in ONLY: continue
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
    if name in YAW: me_ob.data.transform(Matrix.Rotation(math.radians(YAW[name]), 4, 'Z'))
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
        if 1 - tot > .001: groups[bones[1][0]].add([v.index], 1 - tot, 'REPLACE')   # remainder -> main body bone
    if name in CUT_WEBS:
        # TRELLIS fuses parts that touch (hands to thighs, capes to hips, the two legs): faces bridging two bones that are not
        # parent/child stretch like rubber when either moves. Delete those bridge faces; the contact spot hides the cut.
        par = {bn: p for bn, _, p in bones}
        def dom(v):
            best, bw = bones[1][0], -1
            for g in v.groups:
                if g.weight > bw: bw, best = g.weight, me_ob.vertex_groups[g.group].name
            return best
        dv = [dom(v) for v in vs]
        import bmesh
        bm = bmesh.new(); bm.from_mesh(me_ob.data); bm.faces.ensure_lookup_table()
        kill = []
        for f in bm.faces:
            bs = {dv[v.index] for v in f.verts}
            if len(bs) > 1 and any(a != b and par.get(a) != b and par.get(b) != a for a in bs for b in bs): kill.append(f)
        bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(me_ob.data); bm.free(); me_ob.data.update()
        print('CUT', name, len(kill), 'bridge faces')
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
