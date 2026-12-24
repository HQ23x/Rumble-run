"""Small animals that live beside the paths. Front = +z, feet at y=0. python animals.py"""
from scenery import *
EYE=flat(0x140c14,.0); WH=flat(0xffffff,.02)
def eyes(b,x,y,z,r):
    for s in(-1,1): b.ball((s*x,y,z),(r,r*1.15,r),WH,u=8,v=6); b.ball((s*x*1.08,y+.005,z+r*.62),(r*.55,r*.66,r*.5),EYE,u=6,v=5)
def Frog(b):
    G=lambda p,n: mix(rgb(0xf2f0b0),mix(rgb(0x3aa040),rgb(0xa0e048),.45+.6*fbm(p,5)),(n.y+.35)*3)
    b.blob([((0,.20,0),(.22,.17,.26)),((0,.30,.16),(.20,.12,.16)),((-.12,.40,.18),.075),((.12,.40,.18),.075),((-.21,.13,-.10),(.10,.12,.18)),((.21,.13,-.10),(.10,.12,.18))],G,vox=.035,smooth=3,tris=520)
    eyes(b,.13,.43,.21,.055)
    for s in(-1,1): b.tube([(s*.26,.10,-.16),(s*.34,.03,.0),(s*.36,.02,.14)],[.05,.035,.05],G,n=5,steps=2); b.tube([(s*.15,.18,.18),(s*.20,.05,.24),(s*.20,.02,.30)],[.04,.03,.045],G,n=5,steps=2)
def Lizard(b):
    G=lambda p,n: mix(rgb(0xffe2a0),mix(rgb(0xd86a2c),rgb(0xffb04a),.5+.8*fbm(p,6)),(n.y+.3)*3)
    b.tube([(0,.13,.42),(0,.16,.26),(0,.14,.05),(0,.12,-.2),(.06,.08,-.5),(-.05,.05,-.85),(.08,.05,-1.1)],[.06,.10,.12,.10,.06,.03,.008],G,n=8,steps=2,flat_=.8); b.ball((0,.17,.42),(.10,.075,.15),G,u=9,v=6); eyes(b,.075,.22,.46,.032)
    for s in(-1,1):
        for z in(.18,-.16): b.tube([(s*.08,.12,z),(s*.24,.12,z+.05),(s*.28,.01,z+.10)],[.035,.028,.035],G,n=4,steps=1)
    for i in range(6): z=.25-.12*i; b.lathe((0,.23-.012*i,z),[(.03,0),(0,.08)],flat(0x2aa8a0),n=4,sub=None)
def Bunny(b):
    W=lambda p,n: mix(rgb(0xc4d8f0),rgb(0xffffff),.6+.5*n.y)
    b.blob([((0,.24,-.06),(.20,.21,.26)),((0,.44,.18),(.15,.14,.16)),((-.13,.12,-.14),(.09,.11,.16)),((.13,.12,-.14),(.09,.11,.16)),((0,.26,-.33),.09)],W,vox=.035,smooth=3,tris=460); eyes(b,.095,.47,.28,.032); b.ball((0,.42,.34),(.025,.02,.02),flat(0xff8a9c),u=6,v=4)
    for s in(-1,1): b.tube([(s*.06,.54,.14),(s*.09,.74,.08),(s*.11,.92,.0)],[.045,.06,.02],W,n=6,steps=2,flat_=.5); b.tube([(s*.09,.14,.16),(s*.09,.03,.22)],[.045,.05],W,n=5,steps=1)
def Mouse(b):
    G=lambda p,n: mix(rgb(0xe0b890),rgb(0x9a7a74),(n.y+.5)*1.6); br=GO
    b.blob([((0,.17,-.04),(.15,.14,.24)),((0,.19,.20),(.10,.09,.13))],G,vox=.03,smooth=3,tris=300); eyes(b,.06,.24,.26,.024); b.ball((0,.18,.34),(.025,.022,.025),flat(0xff8a9c),u=6,v=4); b.tube([(0,.12,-.26),(.10,.08,-.45),(-.06,.06,-.66),(.05,.10,-.82)],[.025,.02,.016,.008],flat(0xe89a9a),n=5,steps=2)
    for s in(-1,1): b.lathe((s*.10,.30,.12),[(0,-.012),(.085,-.01),(.09,.012),(0,.02)],flat(0xf0a8a0),rot=(P2-.3,0,s*.4),n=10,sub=None)
def Fish(b):
    G=lambda p,n: mix(rgb(0xfff0c8),mix(rgb(0xff6a2c),rgb(0xffb83c),.5+.7*fbm(p,5)),(n.y+.25)*3)
    b.ball((0,0,.05),(.11,.17,.34),G,u=12,v=8); eyes(b,.085,.05,.26,.034); b.plate((0,0,-.40),[(0,.05),(-.22,.20),(-.14,0),(-.22,-.20),(0,-.05)],.03,flat(0xff5a2c),rot=(0,P2,0),bev=0,sub=None); b.plate((0,.18,.0),[(-.16,-.03),(.14,-.03),(-.08,.13)],.025,flat(0xff5a2c),rot=(0,P2,0),bev=0,sub=None)
def Moth(b):
    b.tube([(0,0,-.16),(0,.01,0),(0,.02,.14)],[.012,.03,.026],duo(0x3a2a3a,0x7a5a6a),n=5,steps=1)
    for s in(-1,1): b.tube([(s*.01,.03,.15),(s*.06,.10,.24)],[.006,.004],flat(0x3a2a3a),n=3,steps=1)
def MothWing(b):
    P=lambda p,n: mix(rgb(0xffffff),rgb(0x6a6a7a),(math.hypot(p[0]-.16,p[2])-.13)*9)
    b.plate((0,0,0),[(.0,.10),(.12,.24),(.30,.24),(.32,.08),(.18,.0),(.26,-.10),(.20,-.22),(.08,-.18),(0,-.05)],.012,P,'matte',rot=(P2,0,0),bev=0,sub=.09)
items=[]
for f in(Frog,Lizard,Bunny,Mouse,Fish,Moth,MothWing): reset(); random.seed(2); b=Boss(f.__name__); b.node('m'); f(b); items.append((f.__name__,bake(b,10,.4)))
write('/home/claude/rumble-run/assets/models/worlds/animals.glb',items)
