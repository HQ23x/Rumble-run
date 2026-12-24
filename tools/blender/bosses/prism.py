from kit import *
def build():
    b=Boss('prism'); random.seed(11); R=random.uniform
    RK=lambda p,n: mix(rgb(0x2c2850),rgb(0x57509a),.5+.9*fbm(p,1.3)+.35*n.y); SEAM=flat(0x7ff2ff,0)
    CY=grad(0x1e7fc4,0xaef6ff,0,1.0); 
    def cr(y0,y1,c0,c1): return grad(c0,c1,y0,y1,.04)
    # ---- hovering shard skirt
    b.node('orbit',(0,1.2,0))
    for i in range(7):
        a=i/7*TAU; r=1.25+.2*(i%2); b.crystal((math.cos(a)*r,1.95+.12*(i%2),math.sin(a)*r),(math.cos(a)*.12,-1,math.sin(a)*.12),1.55+.3*(i%3),.3,cr(.2,2,0xa8f4ff,0x3a5fd8),tw=i)
    b.crystal((0,1.9,0),(0,-1,0),1.7,.55,cr(.2,1.9,0xe8c8ff,0x7a3ae0))
    # ---- torso: rock geode split open over a glowing heart
    b.node('body',(0,2.2,0))
    def facet(p): return Vector([round(q*2.2)/2.2*.35+q*.65 for q in p])
    f=lambda p,n: .16*math.floor(3*(noise.noise(p*1.1)+.5))/3
    b.rock((0,3.6,-.1),(1.45,1.0,.98),RK,n=30,seed=1); b.rock((0,2.6,-.05),(.95,.78,.78),RK,n=22,seed=2)
    for s in(-1,1): b.rock((s*1.25,4.05,-.1),(.78,.66,.78),RK,n=22,seed=3+s)
    b.ball((0,3.45,.78),(.62,.78,.35),flat(0xbdfaff,0),'glow',u=10,v=7)
    for i in range(12):
        a=i/12*TAU; x,y=math.cos(a)*.74,3.45+math.sin(a)*.92; b.crystal((x,y,.62),(math.cos(a)*.9,math.sin(a)*.9,1),.62+.2*(i%2),.19,cr(2.4,4.5,0x7a48e8,0xf0c4ff) if i%2 else cr(2.4,4.5,0x2a8ad8,0xc2faff),tw=i,n=5)
    for i in range(13):  # crest down the back
        t=i/12; b.crystal((R(-.55,.55),4.5-t*2.1,-.75-.15*math.sin(t*3)),(R(-.7,.7),.75-t*.5,-1),1.0+R(0,.75),.24,cr(2,5.4,0x4a3ad8,0xd8a6ff) if i%3 else cr(2,5.4,0x1c88d0,0xb8fbff),tw=i,n=5)
    # glowing cracks
    for s in(-1,1): b.tube([(s*.7,2.5,.62),(s*.95,2.95,.72),(s*.82,3.3,.86)],[.03,.05,.03],SEAM,'glow',n=5); b.tube([(s*1.2,3.55,.62),(s*1.45,3.95,.62),(s*1.3,4.3,.6)],[.03,.05,.03],SEAM,'glow',n=5)
    for s in(-1,1):   # shoulder crowns
        for i in range(6): a=i/6*TAU; b.crystal((s*1.5+math.cos(a)*.3,4.25,math.sin(a)*.35-.1),(s*.65+math.cos(a)*.5,1,math.sin(a)*.6),1.0+.55*(i%2)+.2*(i==0),.26,cr(4,5.8,0x6a3ae0,0xf2ccff) if i%2 else cr(4,5.8,0x2288d8,0xc8fcff),tw=i,n=6)
    # ---- head: faceted skull with one burning eye
    b.node('head',(0,5.05,0),'body')
    b.rock((0,5.62,0),(.82,.8,.74),RK,n=26,seed=6); b.rock((0,5.16,.16),(.55,.36,.52),RK,n=16,seed=7)
    b.tor((0,5.6,.66),.43,.12,cr(5.1,6.1,0x3a2a78,0x8a7ad8),'matte',rot=(math.pi/2,0,0),n=9,m=5)
    for s in(-1,1):
        b.box((s*.36,6.02,.76),(.72,.2,.34),RK,'matte',rot=(.15,0,s*.38),bev=.05,seg=1)
        for k in range(3): b.crystal((s*(.28+k*.28),6.2-k*.18,-.05),(s*(.35+k*.4),1,-.25),1.35-k*.28,.24-.02*k,cr(6,7.6,0x7a3ae8,0xffd6ff) if k%2 else cr(6,7.6,0x2a90e0,0xd0fdff),tw=k)
        for k in range(2): b.crystal((s*(.2+.24*k),5.02,.42-.1*k),(s*.1,-1,.35),.42-.1*k,.1,cr(4.6,5.1,0xe8ffff,0x5ab8f0),n=5)
    b.crystal((0,6.25,-.02),(0,1,-.12),1.75,.3,cr(6.1,8,0x2a90e0,0xe6feff))
    b.node('eye',(0,5.6,.72),'head'); b.ball((0,5.6,.72),(.33,.33,.2),flat(0xffffff,0),'glow',u=14,v=9); b.ball((0,5.6,.86),(.1,.24,.08),flat(0xe02a9a,0),'glow',u=8,v=7)
    # ---- floating arms
    for s,nm in((-1,'armL'),(1,'armR')):
        b.node(nm,(s*1.75,3.9,0),'body')
        b.rock((s*2.22,3.1,.08),(.42,.56,.42),RK,n=16,seed=8+s)
        b.rock((s*2.45,1.8,.28),(.68,.72,.7),RK,n=22,seed=11+s)
        for k in range(5): a=k/5*TAU+.4; b.crystal((s*2.45+math.cos(a)*.38,1.45,.3+math.sin(a)*.38),(math.cos(a)*.5,-1,math.sin(a)*.5+.15),.85,.23,cr(.4,1.6,0xd0fdff,0x2a86dc) if k%2 else cr(.4,1.6,0xf6d2ff,0x7a3ae4),tw=k,n=5)
        for k in range(3): b.crystal((s*2.85,2.0+k*.28,.1-k*.2),(s*1,.55+.2*k,-.35),.75+.12*k,.18,cr(1.8,3.2,0x4a3ad8,0xe0b4ff),tw=k,n=5)
        b.tor((s*2.42,2.42,.2),.46,.06,SEAM,'glow',n=18,m=5)
    return b
if __name__=='__main__': reset(); build().save('/home/claude/rumble-run/assets/models/bosses/prism.glb')
