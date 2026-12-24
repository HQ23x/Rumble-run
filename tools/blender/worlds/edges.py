"""Path borders, posts and pillars, one matching set per world. python edges.py
K = border, 2 m along x, path side is -z, path level y=0.  A = accent that stands in the border.  P = pillar under a platform, top y=0, 6 m deep, about 1 m radius."""
from jungle import *
SAND=lambda p,n: mix(rgb(0xb06a34),rgb(0xf2c886),.45+.45*n.y+.7*fbm(p,1.2)); TEAL=duo(0x1a7c78,0x5ce0c8,.5); STEEL=duo(0x3a4460,0x8a98b8,.45,1.4); ORNG=duo(0xb8541c,0xff9a3c,.5); BRICK=bricks(0x8a3a30,0xc0604a,0x5a3a3c,.32,.7)
DARK=lambda p,n: mix(rgb(0x241c34),rgb(0x6a4a68),.38+.45*n.y+.8*fbm(p,1.2)); CAVE=lambda p,n: mix(rgb(0x2a2a62),rgb(0x7a74c8),.36+.45*n.y+.8*fbm(p,1.2)); ICE=lambda p,n: mix(rgb(0x4a9ad8),rgb(0xd4f2ff),.4+.45*n.y+.6*fbm(p,1)); COB=lambda p,n: mix(rgb(0x5a4a6a),rgb(0xb09aa4),.4+.42*n.y+.7*fbm(p,1.3)); BARK=lambda p,n: mix(rgb(0x3a2a1c),rgb(0x94683c),.4+.35*n.y+.9*fbm((p[0]*.7,p[1]*2.2,p[2]*2.2),1.5)); LAVA=flat(0xff7a1c,.2)
def stones(b,seed,paint,hs=(.30,.44),n=4,bev=.035,lean=0):
    q=random.Random(seed); x=-1.0
    for i in range(n):
        w=2.0/n*q.uniform(.92,1.12); h=q.uniform(*hs); b.rock((x+1.0/n,-.10,q.uniform(-.05,.07)),(w*.60,h,q.uniform(.27,.36)),paint,n=10,seed=seed*7+i,bev=bev,rot=(q.uniform(-.1,.1)+lean,q.uniform(-.4,.4),q.uniform(-.1,.1))); x+=2.0/n
def tufts(b,seed,n,c=(0x1c7030,0x5cbc3c,0xc0ea58),L=(.35,.6),y=-.02,z=(.1,.34)):
    q=random.Random(seed)
    for i in range(n):
        x=q.uniform(-.95,.95); zz=q.uniform(*z)
        for k in range(3): a=k/3*TAU+q.random(); l=q.uniform(*L); leaf(b,(x,y,zz),(math.cos(a),0,math.sin(a)),2.0,l,.11,lf(*c,(x,y,zz),l),1.0,3)
def blocks(b,seed,paint,n=2,h=.34,d=.5,gap=.03,top=None):
    q=random.Random(seed); 
    for i in range(n):
        w=2.0/n-gap; hh=h*q.uniform(.86,1.1); b.box((-1+(i+.5)*2.0/n,hh/2-.35,q.uniform(-.02,.02)),(w,hh+.7,d),paint,'matte',rot=(q.uniform(-.03,.03),q.uniform(-.04,.04),q.uniform(-.03,.03)),bev=.05)
        if top: b.box((-1+(i+.5)*2.0/n,hh+.01,0),(w*.72,.05,d*.42),top,'matte',bev=0)
def K_jungle0(b): stones(b,1,mossy(ROCK,.25)); tufts(b,1,4)
def K_jungle1(b):
    stones(b,5,mossy(ROCK,.2),(.22,.40),5); b.tube([(-1,-.05,.12),(-.4,.20,-.02),(.3,.12,.10),(1,-.05,.0)],[.10,.12,.10,.08],mossy(BARK,.35),n=6,steps=3); tufts(b,8,3)
def A_jungle(b):
    for x,z,h,r in((0,0,1.0,.34),(-.42,.12,.62,.27),(.40,.08,.46,.27)): b.rock((x,h*.42,z),(r,h*.62,r),mossy(ROCK,.35),n=18,seed=int(h*50),bev=.04)
    tufts(b,3,6,L=(.6,1.0))
    for x,z in((-.7,.0),(.75,.1),(.1,.42)): b.tube([(x,-.05,z),(x,.28,z)],.05,flat(0xf4e6c8),n=6,steps=1); b.lathe((x,.24,z),[(0,-.02),(.20,-.03),(.21,.03),(.12,.13),(0,.17)],duo(0xc02838,0xff6a50),'matte',n=9,sub=None)
def K_temple0(b): blocks(b,1,SAND,2,top=TEAL)
def K_temple1(b): blocks(b,4,SAND,3,h=.30); b.rock((.62,.16,-.05),(.24,.2,.2),SAND,n=14,seed=3)
def A_temple(b):
    b.box((0,.0,0),(.86,.7,.7),SAND,'matte',bev=.05); b.box((0,.82,0),(.56,1.1,.5),SAND,'matte',taper=(.86,.86),bev=.05); b.box((0,1.44,0),(.74,.2,.66),TEAL,'matte',bev=.04); b.lathe((0,1.54,0),[(.12,0),(.34,.10),(.36,.26),(.28,.28),(0,.2)],GO,n=10,sub=None)
    b.ball((0,1.84,0),(.16,.26,.16),flat(0xffa834,.2),'glow',u=8,v=6); b.plate((0,.86,-.27),[(-.16,-.2),(.16,-.2),(.2,.1),(0,.3),(-.2,.1)],.06,TEAL,'matte',bev=0,sub=None)
def K_factory0(b):
    b.box((0,-.10,0),(2.02,.62,.42),ORNG,'metal',bev=.04); b.box((0,.24,0),(2.02,.08,.54),duo(0x8a94ac,0xdce4f0,.5),'metal',bev=.02); b.box((0,.06,-.22),(2.02,.12,.03),ORNG,'metal',bev=0); b.rivets([(x,.29,z) for x in(-.75,-.25,.25,.75) for z in(-.17,.17)],.035,GO)
def K_factory1(b):
    K_factory0(b); b.tube([(-1,.12,.36),(1,.12,.36)],.11,ORNG,'metal',n=8,steps=1); 
    for x in(-.5,.5): b.tor((x,.12,.36),.12,.035,IRON,rot=(0,0,P2),n=10,m=5)
def A_factory(b):
    b.cyl((0,.1,0),.34,.6,IRON,n=12); b.cyl((0,.75,0),.20,1.0,STEEL,n=10); b.lathe((0,1.22,0),[(.26,0),(.30,.08),(.18,.12)],GO,n=10,sub=None); b.cyl((0,1.46,0),.17,.34,grad(0xff8a1c,0xffe07a,1.3,1.65),'glow',n=10); b.lathe((0,1.62,0),[(.28,0),(.20,.12),(0,.20)],IRON,n=10,sub=None)
    for i in range(4): a=i/4*TAU+.4; b.box((math.cos(a)*.23,1.46,math.sin(a)*.23),(.04,.36,.04),IRON,sub=None)
def shards(b,seed,n,c=(0x5a5ae8,0xc8b4ff),z=(-.1,.3),h=(.3,.75)):
    q=random.Random(seed)
    for i in range(n): x=-.85+1.7*(i+q.random()*.6)/n; H=q.uniform(*h); b.crystal((x,-.12,q.uniform(*z)),(q.uniform(-.5,.5),1,q.uniform(-.2,.5)),H,H*.20,grad(c[0],c[1],0,H),tw=q.random()*3)
def K_crystal0(b): stones(b,2,CAVE,(.24,.36)); shards(b,2,4)
def K_crystal1(b): stones(b,9,CAVE,(.22,.40),5); shards(b,5,3,(0x18a4c8,0xb0fff4))
def A_crystal(b):
    for i in range(5): a=i*2.4; b.rock((math.cos(a)*.42,.02,math.sin(a)*.36),(.32,.28,.3),CAVE,n=14,seed=i)
    for x,z,H,d in((0,0,1.9,(.05,1,0)),(-.3,.1,1.2,(-.35,1,.1)),(.32,.05,1.35,(.4,1,.05)),(.05,-.25,.8,(.1,1,-.5)),(-.1,.3,.95,(-.1,1,.5))): b.crystal((x,0,z),d,H,H*.16,grad(0x5a4ae8,0xe4c8ff,0,1.6),tw=H)
def K_frost0(b): b.blob([((-.7,-.1,0),(.48,.40,.36)),((0,-.08,.04),(.52,.48,.38)),((.7,-.1,0),(.46,.38,.35))],snowy(ICE,-.2),vox=.09,smooth=5,tris=260); b.box((0,-.5,0),(1.9,.5,.5),ICE,'matte',bev=.04)
def K_frost1(b): 
    K_frost0(b); 
    for x,h in((-.45,.42),(.1,.6),(.35,.34)): b.crystal((x,.05,.2),(x*.4,1,.2),h,.10,grad(0x5ab0f0,0xf0fcff,0,.6))
def A_frost(b):
    b.blob([((0,.0,0),(.8,.42,.55)),((.2,.2,.05),(.4,.32,.35))],snowy(ICE,-.2),vox=.1,smooth=5,tris=300)
    for x,z,H,d in((0,0,1.7,(0,1,0)),(-.32,.05,1.05,(-.3,1,.1)),(.36,.05,1.2,(.32,1,0))): b.crystal((x,.1,z),d,H,H*.17,grad(0x4aa0ec,0xf4fdff,0,1.5),tw=H)
MOSS=(0x3f7a28,0x86bc3c,0xd4ea70)
def K_marsh0(b):
    b.tube([(-1.02,.06,0),(-.3,.12,.03),(.4,.07,-.03),(1.02,.10,0)],[.22,.25,.23,.21],mossy(BARK,.45),n=9,steps=3); b.box((0,-.42,.05),(1.9,.6,.5),flat(0x4a3a26),'matte',bev=.03); tufts(b,4,4,MOSS)
def K_marsh1(b): stones(b,6,mossy(duo(0x3a4034,0x8a8a6a),.1),(.24,.38)); tufts(b,9,6,MOSS,(.45,.8))
def A_marsh(b):
    q=random.Random(5); b.rock((0,-.05,0),(.7,.3,.5),mossy(BARK,.2),n=18)
    for i in range(9):
        x,z,h=q.uniform(-.55,.55),q.uniform(-.3,.35),q.uniform(1.0,1.9); X=x*1.3; b.tube([(x,0,z),(X,h,z)],[.03,.02],duo(0x4a7a2c,0xa0c44c),n=4,steps=2)
        if i%2==0: b.tube([(X,h-.05,z),(X*1.01,h+.32,z)],[.07,.06],duo(0x5a3018,0xa86a34),n=6,steps=1)
    tufts(b,7,7,MOSS,(.8,1.4),z=(-.2,.3))
def K_clock0(b): blocks(b,3,COB,3,h=.32,d=.46); b.box((0,.33,0),(2.0,.05,.12),GO,'metal',bev=0)
def K_clock1(b): blocks(b,7,COB,4,h=.30,d=.46)
def A_clock(b):
    b.box((0,.05,0),(.6,.6,.6),COB,'matte',bev=.05); b.lathe((0,.35,0),[(.24,0),(.14,.12),(.10,.3),(.09,1.1),(.16,1.2),(.20,1.28)],IRON,n=10,sub=None); b.box((0,1.86,0),(.30,.42,.30),grad(0xffa83a,0xfff0b0,1.6,2.1),'glow',taper=(1.25,1.25),bev=0,sub=None); b.lathe((0,2.08,0),[(.36,0),(.26,.10),(.07,.26),(.05,.36),(0,.42)],GO,n=8,sub=None)
    for x in(-1,1):
        for z in(-1,1): b.box((x*.17,1.86,z*.17),(.05,.46,.05),IRON,sub=None,rot=(z*.07,0,-x*.07))
def K_core0(b): stones(b,3,DARK,(.28,.46),4); b.tube([(-1,.0,-.12),(-.3,.05,.02),(.4,.0,-.1),(1,.03,.05)],.07,LAVA,'glow',n=5,steps=3)
def K_core1(b): stones(b,8,DARK,(.24,.5),5)
def A_core(b):
    for i in range(5): a=i*2.4; b.rock((math.cos(a)*.4,.05,math.sin(a)*.34),(.34,.34,.32),DARK,n=14,seed=i+4)
    for x,z,H,d in((0,0,1.8,(.06,1,0)),(-.3,.1,1.1,(-.35,1,.1)),(.3,0,1.3,(.38,1,0))): b.crystal((x,0,z),d,H,H*.20,DARK,'matte',tw=H,n=5)
    b.tube([(-.5,.12,-.3),(0,.2,-.32),(.45,.1,-.28)],[.03,.07,.03],LAVA,'glow',n=5,steps=3)
def stack(b,paint,seed,n=7):
    q=random.Random(seed); y=.0
    for i in range(n): h=6.2/n; r=.98+.16*i/n+q.uniform(-.07,.07); b.rock((q.uniform(-.06,.06),y-h*.5,q.uniform(-.06,.06)),(r,h*.62,r),paint,n=20,seed=seed+i,bev=.05,rot=(0,q.random()*3,0)); y-=h
def P_jungle(b):
    stack(b,mossy(ROCK,.3),3); 
    for i in range(5): a=i*1.3; x,z=math.cos(a)*1.0,math.sin(a)*1.0; b.tube([(x,.0,z),(x*1.1,-1,z*1.1),(x*1.04,-2.2+.3*i,z*1.05)],[.05,.05,.02],duo(0x2f7a28,0x6ab83a),n=4,steps=2)
def P_temple(b):
    for i in range(4): b.box((0,-.7-1.5*i,0),(1.7+.06*i,1.46,1.7+.06*i),SAND,'matte',rot=(0,.03*(i%2*2-1),0),bev=.07)
    b.box((0,-.34,0),(1.86,.22,1.86),TEAL,'matte',bev=.04)
def P_factory(b):
    for x in(-.7,.7):
        for z in(-.7,.7): b.box((x,-3,z),(.2,6,.2),STEEL,'metal',bev=0)
    for y in(-.12,-2.0,-4.0): b.box((0,y,0),(1.75,.2,1.75),IRON,'metal',bev=0)
    for i,y in enumerate((-1.05,-3.0)):
        for z in(-.7,.7): b.box((0,y,z),(.1,2.25,.08),ORNG,'metal',rot=(0,0,.68*(1 if i else -1)),bev=0,sub=None)
    b.cyl((0,-3,0),.34,6,ORNG,n=10)
def P_crystal(b): stack(b,CAVE,5,6); [b.crystal((math.cos(a)*.8,-1.2-.8*i,math.sin(a)*.8),(math.cos(a),.5,math.sin(a)),1.0,.2,grad(0x5a5ae8,0xd8c8ff,-3,0)) for i,a in enumerate((.5,2.3,4.0,5.4))]
def P_frost(b):
    b.lathe((0,0,0),[(0,-6.2),(1.2,-6.1),(1.0,-4),(1.08,-2.6),(.86,-1.4),(1.0,-.1),(0,0)],snowy(ICE,.5),'matte',n=9,ang=20,sub=None)
    for i in range(9): a=i/9*TAU; b.crystal((math.cos(a)*.88,-.1,math.sin(a)*.88),(0,-1,0),.5+.5*(i%3)*.6,.12,grad(0xf0fcff,0x5ab0f0,-1.2,0),n=4)
def P_marsh(b):
    for i in range(6): a=i/6*TAU; b.tube([(math.cos(a)*.62,.0,math.sin(a)*.62),(math.cos(a)*.7,-3,math.sin(a)*.7),(math.cos(a)*.78,-6.1,math.sin(a)*.78)],[.26,.28,.30],mossy(BARK,.9),n=7,steps=2)
    for y in(-.7,-2.4): b.tor((0,y,0),.92,.08,duo(0x8a6a3a,0xd4b070),n=14,m=5)
def P_clock(b):
    b.box((0,-3.1,0),(1.6,6,1.6),BRICK,'matte',bev=.06,sub=.5); b.box((0,-.16,0),(1.86,.3,1.86),COB,'matte',bev=.05); b.box((0,-2.4,0),(1.76,.22,1.76),COB,'matte',bev=.04)
def P_core(b):
    for i,(x,z,r,t) in enumerate([(0,0,.62,0),(.62,.1,.46,-.25),(-.6,.18,.48,-.18),(.12,.64,.46,-.3),(-.1,-.64,.46,-.22),(.55,-.52,.36,-.6),(-.52,-.48,.36,-.8)]): b.lathe((x,0,z),[(0,-6.1),(r*1.2,-6),(r*1.05,t-.1),(r*.9,t),(0,t+.01)],DARK,'matte',n=6,ang=12,rot=(0,i*.5,0),sub=None)
    b.tube([(.3,-6,-.95),(.1,-4.5,-.98),(.3,-3,-.95),(.15,-1.9,-.92)],[.12,.09,.07,.02],LAVA,'glow',n=5,steps=3)
if __name__=='__main__':
    items=[]
    for w in('jungle','temple','factory','crystal','frost','marsh','clock','core'):
        for k in('K_%s0','K_%s1','A_%s','P_%s'):
            n=k%w; reset(); random.seed(3); b=Boss(n); b.node('m'); globals()[n](b); items.append((n,bake(b,12,1.6)))
    write('/home/claude/rumble-run/assets/models/worlds/edges.glb',items)
