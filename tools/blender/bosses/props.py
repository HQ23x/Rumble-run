from kit import *
def build():
    b=Boss('props'); random.seed(4)
    BR=lambda p,n: mix(rgb(0xb07a2c),rgb(0xf6cc62),.55+.45*n.y+.7*fbm(p,1.3)); DK=rusty(0x2b2e38,-.18); ST=rusty(0x77828e,-.02,.9); GO=flat(0xe0a63a,.07); NV=flat(0x3a3468,.12); IV=flat(0xf4e8cc,.04); CU=flat(0xc86a44,.1)
    RK=lambda p,n: mix(rgb(0x2a2024),rgb(0x6a4c46),.35+.55*n.y+.9*fbm(p,1.1)); CR=lambda p,n: mix(rgb(0x2c2850),rgb(0x6a60b0),.5+.9*fbm(p,1.3)+.35*n.y); HOT=flat(0xff8a1e,0); O=(0,0,0)
    cr=lambda y0,y1,c0,c1: grad(c0,c1,y0,y1,.04)
    # mirror: crystal plinth, gem-set swivel frame
    b.node('mirror'); b.rock((0,.3,0),(.85,.45,.85),CR,n=20,seed=2); b.lathe(O,[(.5,.4),(.42,.6),(.26,.8),(.24,1.1),(.42,1.25),(.3,1.3)],BR,n=16)
    for i in range(6): a=i/6*TAU; b.crystal((math.cos(a)*.6,.3,math.sin(a)*.6),(math.cos(a),1,math.sin(a)),.7+.25*(i%2),.17,cr(.2,1.2,0x5a3ae0,0xe8c4ff) if i%2 else cr(.2,1.2,0x2288d8,0xc8fcff),tw=i,n=5)
    b.node('pane'); hx=lambda r,ry: [(math.cos(i/8*TAU+math.pi/8)*r,math.sin(i/8*TAU+math.pi/8)*ry) for i in range(8)]
    b.plate((0,0,-.02),hx(1.45,1.32),.16,BR,bev=.05,sub=.5); b.plate((0,0,.09),hx(1.22,1.1),.06,lambda p,n: mix(rgb(0x9fd8ff),rgb(0xffffff),.5+.5*math.sin((p[0]+p[1])*3.2)),'crystal',bev=.02,sub=.35)
    for i in range(8): a=i/8*TAU+math.pi/8; b.ball((math.cos(a)*1.36,math.sin(a)*1.24,.1),.13,flat(0xc05aff if i%2 else 0x5ad8ff,0),'crystal',u=8,v=6)
    for i in range(5): t=(i-2)*.36; b.crystal((math.sin(t)*1.35,math.cos(t)*1.22,-.04),(math.sin(t),math.cos(t),0),.75-abs(i-2)*.14,.16,cr(1.1,2.1,0x7a3ae0,0xf6d2ff),tw=i,n=5)
    b.node('paneGlow'); b.plate((0,0,-.02),hx(1.53,1.40),.06,flat(0xffffff,0),'glow',bev=0,sub=None)
    # floating lava island (r = 2.6, top at 0) and cannon
    b.node('isle'); top=lambda p,n: mix(rgb(0x1c1214),rgb(0x3e2820),.4+.3*n.y+.9*fbm(p,1.2))
    RK2=lambda p,n: mix(rgb(0x150e10),rgb(0x30201e),.4+.3*n.y+.9*fbm(p,1.4))
    b.lathe(O,[(0,-4.2),(.7,-3.4),(1.5,-2.2),(2.25,-1.1),(2.58,-.45),(2.6,-.14),(2.45,0),(0,.0)],lambda p,n: top(p,n) if p[1]>-.3 else RK(p,n),'matte',n=22,ang=24,sub=.8)
    P=b.parts[-1]['bm']
    for v in P.verts:
        if v.co.y<-.4: k=1+.22*fbm(v.co,.9); v.co.x*=k; v.co.z*=k
    for i in range(16): a=i/16*TAU+random.uniform(-.1,.1); r=2.42; b.rock((math.cos(a)*r,-.08,math.sin(a)*r),(random.uniform(.3,.5),random.uniform(.2,.34),random.uniform(.24,.36)),RK2,rot=(0,-a+math.pi/2,0),n=14,seed=i)
    for i in range(7): a=i/7*TAU+.3; q=[(math.cos(a+.1*math.sin(k*2))*r,y,math.sin(a+.1*math.sin(k*2))*r) for k,(r,y) in enumerate(((2.5,-.5),(2.3,-1.1),(1.85,-1.75),(1.4,-2.4)))]; b.tube(q,[.04,.1,.08,.02],HOT,'glow',n=5,steps=3)
    b.tor((0,.01,0),1.25,.05,flat(0x9a7a5a,.1),'matte',n=26,m=5)
    b.node('cannon'); b.cyl((0,.12,0),.95,.24,DK,n=20); b.tor((0,.24,0),.86,.08,GO,n=22)
    for s in(-1,1): b.plate((s*.56,.85,0),[(-.6,-.7),(.6,-.7),(.35,.35),(.15,.75),(-.15,.75),(-.35,.35)],.16,rusty(0x96502c,.1),rot=(0,math.pi/2,0),bev=.04); b.cyl((s*.7,1.42,0),.2,.14,GO,rot=(0,0,math.pi/2),n=12)
    b.node('barrel',(0,1.45,0)); b.lathe((0,1.45,0),[(0,-.95),(.22,-.9),(.3,-.75),(.52,-.6),(.56,-.2),(.46,.5),(.42,1.15),(.56,1.22),(.58,1.5),(.44,1.55),(.36,1.5),(.34,.8),(0,.8)],DK,rot=(math.pi/2,0,0),n=22)
    for z,r in((-.4,.56),(.35,.5),(1.36,.6)): b.tor((0,1.45,z),r,.07,GO,rot=(math.pi/2,0,0),n=22)
    for k in range(5): a=(k-2)*.45; b.lathe((math.sin(a)*.54,1.45+math.cos(a)*.54,1.36),[(.1,0),(0,.32)],flat(0xf2e6c8,.03),'matte',rot=(0,0,-a),n=6,sub=None)
    b.node('lever',(.75,1.0,-.55)); b.tube([(.75,.9,-.55),(.85,1.6,-.65),(.95,2.15,-.8)],[.07,.06,.06],GO,'metal',n=8); b.ball((.96,2.25,-.82),.24,flat(0xffc21e,0),'glow',u=12,v=8)
    # clock tyrant: numeral plate (disc in the middle is lit by the fight), hands (len 13.8 along +x at y .55, len 9 blade 3.2 tall)
    b.node('hour'); b.gear((0,.05,0),1.72,18,.16,BR,rot=(math.pi/2,0,0),spokes=0,hub=.01,tooth=.12); b.tor((0,.12,0),1.36,.07,CU,n=28); b.rivets([(math.cos(i/9*TAU)*1.55,.14,math.sin(i/9*TAU)*1.55) for i in range(9)],.06,NV)
    b.node('minute'); s=[(.0,-.22),(8.6,-.16),(9.2,-.62),(10.2,-.2),(11.2,-.5),(13.4,0),(11.2,.5),(10.2,.2),(9.2,.62),(8.6,.16),(0,.22)]
    b.plate((0,.55,0),s,.34,BR,rot=(math.pi/2,0,0),bev=.08,sub=.8); b.cyl((0,.55,0),1.02,.44,NV,n=26); b.tor((9.95,.55,0),.42,.1,CU,n=20); b.plate((0,.75,0),[(.9,-.06),(8.4,-.05),(8.4,.05),(.9,.06)],.05,flat(0xff5a3a,0),'glow',rot=(math.pi/2,0,0),bev=0)
    b.node('hourhand'); hh=[(.4,.3),(5.6,.3),(6.2,0.05),(7.3,.35),(9.0,1.6),(7.3,2.85),(6.2,3.15),(5.6,2.9),(.4,2.6)]
    b.plate(O,hh,.42,NV,bev=.1,sub=.6); b.tube([(x,y,0) for x,y in hh[1:8]],[.14]*7,BR,'metal',n=7,steps=2); 
    for y in(.3,2.75): b.box((3,y,0),(5.4,.26,.6),BR,bev=.06)
    for x in(1.4,2.8,4.2): b.gear((x,1.52,0),.62,10,.62,CU if x==2.8 else BR,spokes=4)
    b.ball((6.9,1.6,0),(.55,.7,.32),flat(0xb04aff,0),'glow',u=14,v=9); b.tor((6.9,1.6,0),.66,.1,BR,rot=(math.pi/2,0,0),n=22)
    # citadel pillar r 1.2 h 3.2
    b.node('pillar'); CT=lambda p,n: mix(rgb(0x2a1e24),rgb(0x5a3c3c),.4+.25*n.y+.8*fbm(p,1.2))
    b.lathe(O,[(1.35,0),(1.35,.3),(1.15,.45),(.95,.6),(.9,2.4),(1.1,2.65),(1.3,2.8),(1.3,3.1),(1.15,3.2),(0,3.2)],CT,'matte',n=8,ang=20,sub=.5)
    for i in range(8): a=(i+.5)/8*TAU; b.box((math.cos(a)*.93,1.5,math.sin(a)*.93),(.2,1.8,.14),DK,rot=(0,-a+math.pi/2,0),bev=.03,seg=1); b.lathe((math.cos(a)*1.2,3.0,math.sin(a)*1.2),[(.17,0),(0,.75)],DK,rot=(math.sin(a)*.5,0,-math.cos(a)*.5),n=6,sub=None)
    for i in range(4): a=i/4*TAU; b.tube([(math.cos(a)*.98,.7,math.sin(a)*.98),(math.cos(a+.15)*.96,1.3,math.sin(a+.15)*.96),(math.cos(a-.1)*.97,1.8,math.sin(a-.1)*.97),(math.cos(a+.05)*1.0,2.5,math.sin(a+.05)*1.0)],[.02,.07,.05,.02],HOT,'glow',n=5)
    for y in(.95,2.1): b.tor((0,y,0),1.0,.1,GO,n=24)
    # bomb r .55
    b.node('bomb'); b.ball(O,.56,flat(0x262a36,.05),'metal',u=20,v=14); b.tor(O,.55,.07,GO,n=26,m=6); b.tor(O,.55,.07,GO,rot=(math.pi/2,0,0),n=26,m=6); b.cyl((0,.56,0),.2,.18,GO,n=14); b.tube([(0,.6,0),(.05,.8,0),(.18,.92,.04)],[.05,.045,.04],IV,n=7)
    for s in(-1,1): b.ball((s*.19,.1,.49),(.13,.15,.07),flat(0xff5a2a,0),'glow',u=10,v=7); b.box((s*.2,.28,.5),(.28,.07,.1),GO,rot=(0,0,s*.4),bev=.02,seg=1)
    for k in range(4): b.box(((k-1.5)*.12,-.18,.52),(.1,.14,.06),IV,'matte',bev=.02,seg=1)
    # lily pad r 1, top at 0
    LF=lambda p,n: mix(rgb(0x2a7a34),rgb(0x8fd84e),.35+.75*(p[0]**2+p[2]**2)**.5*.6+.5*fbm(p,2.2)+(.25 if abs(math.sin(math.atan2(p[2],p[0])*4.5))<.12 else 0))
    b.node('pad'); bm=b.lathe(O,[(0,-.05),(.6,-.05),(.98,.02),(1.0,.07),(.95,.06),(.55,.0),(0,.0)],LF,'matte',n=40,arc=TAU*.93,ang=60,sub=.24)
    b.node('flower')
    for r,k,h,c in((.30,8,.10,0xff8ac8),(.2,6,.2,0xffc0e4)):
        for i in range(k): a=i/k*TAU; b.ball((math.cos(a)*r,h,math.sin(a)*r),(.2,.05,.09),flat(c,.05),rot=(0,-a,.55),u=9,v=6)
    b.ball((0,.2,0),(.1,.1,.1),flat(0xffe05a,0),u=9,v=6)
    # missile: points along +y, length 1.6
    b.node('missile'); b.lathe(O,[(0,-.7),(.2,-.68),(.28,-.5),(.3,.2),(.22,.55),(0,.95)],flat(0xd0342e,.08),n=16); b.tor((0,.18,0),.3,.05,GO,n=16)
    for i in range(4): a=i/4*TAU; b.plate((math.cos(a)*.36,-.5,math.sin(a)*.36),[(-.18,-.3),(.22,-.42),(.12,-.05),(-.18,.3)],.07,DK,rot=(0,-a,0),bev=.02,sub=None)
    b.lathe((0,-.7,0),[(.17,0),(.2,-.2),(0,-.8)],grad(0xff5a14,0xffe89a,-1.5,-.7),'glow',n=10,sub=None)
    return b
if __name__=='__main__': reset(); build().save('/home/claude/rumble-run/assets/models/bosses/props.glb')
