from kit import *
def build():
    b=Boss('tyrant'); random.seed(9)
    BR=lambda p,n: mix(rgb(0xb07a2c),rgb(0xf6cc62),.55+.45*n.y+.7*fbm(p,1.3)); NV=lambda p,n: mix(rgb(0x2a2550),rgb(0x5a50a0),.45+.4*n.y+.7*fbm(p,1.1)); CU=lambda p,n: mix(rgb(0x7a3a26),rgb(0xd87a4a),.5+.4*n.y+.6*fbm(p,1.6)); IV=flat(0xfff2d2,.03); DK=flat(0x1c1a2c,.04); RD=flat(0xc8323e,.08); GL=flat(0xffc83a,0)
    # ---- hub: the pivot of the dial he stands on
    b.node('hub',(0,0,0)); b.lathe((0,0,0),[(1.5,0),(1.5,.2),(1.25,.3),(1.2,.55),(.8,.75),(.62,1.2),(.6,3.0),(.85,3.35),(.85,3.6)],BR,n=28)
    b.rivets([(math.cos(i/12*TAU)*1.38,.24,math.sin(i/12*TAU)*1.38) for i in range(12)],.08,NV)
    for y in(1.5,2.0,2.5): b.tor((0,y,0),.62,.07,CU,n=20)
    b.node('gearA',(0,3.55,0)); b.gear((0,3.55,0),1.9,16,.32,BR,rot=(math.pi/2,0,0),spokes=6)
    b.node('gearB',(0,3.95,0)); b.gear((0,3.95,0),1.4,12,.28,CU,rot=(math.pi/2,0,0),spokes=5)
    # ---- torso: a long-case clock in a coat
    b.node('body',(0,4.1,0))
    b.lathe((0,0,0),[(1.15,4.1),(1.45,4.2),(1.3,4.7),(1.05,5.1),(1.35,5.9),(1.55,6.35),(1.3,6.7),(.6,6.85)],NV,n=26,sq=(1.08,.86))
    b.tor((0,5.08,0),1.08,.13,BR,sq=(1.08,.88),n=26); b.tor((0,4.22,0),1.46,.12,BR,sq=(1.08,.88),n=28)
    b.box((0,5.78,1.0),(1.25,1.25,.3),BR,bev=.1); b.box((0,5.78,1.13),(.98,1.0,.12),DK,bev=.05); 
    for s in(-1,1): b.box((s*.78,5.75,.98),(.3,1.45,.2),RD,rot=(0,s*.35,s*-.16),bev=.05); b.rivets([(s*.95,5.35+k*.32,1.02) for k in range(4)],.075,GL)
    b.gear((-.2,5.95,1.18),.3,9,.08,CU,spokes=4); b.gear((.24,5.66,1.18),.26,8,.08,BR,spokes=4)
    for i in range(9):  # coat tails
        a=math.pi*.62+i/8*math.pi*1.76; d=(math.cos(a),math.sin(a)); b.plate((d[0]*1.32,3.75,d[1]*1.1),[(-.42,.6),(.42,.6),(.5,-.7),(.0,-1.05),(-.5,-.7)],.09,RD if i%2 else NV,'matte',rot=(-.18,-a+math.pi/2,0),bev=.02,sub=.35)
    b.node('pend',(0,6.1,1.25),'body'); b.cyl((0,5.82,1.25),.03,.5,BR,n=8); b.lathe((0,5.5,1.25),[(0,-.04),(.17,-.03),(.17,.03),(0,.04)],GL,rot=(math.pi/2,0,0),n=18)
    # ---- head: the great clock face
    b.node('head',(0,6.8,0),'body')
    b.lathe((0,8.15,0),[(0,-.62),(1.2,-.6),(1.42,-.42),(1.45,.3),(1.6,.36),(1.66,.5),(1.6,.66),(1.42,.7),(1.38,.2),(0,.2)],BR,rot=(math.pi/2,0,0),n=40)
    b.lathe((0,8.15,.50),[(1.40,0),(1.36,.03),(0,.05)],lambda p,n: mix(rgb(0xffeec0),rgb(0xc98e4a),(((p[0]**2+(p[1]-8.15)**2)**.5)-.55)/1.1),'glow',rot=(math.pi/2,0,0),n=36)
    for i in range(12):
        a=i/12*TAU; r=1.18; b.box((math.sin(a)*r,8.15+math.cos(a)*r,.64),(.1 if i%3 else .16,.2 if i%3 else .3,.05),DK if i%3 else RD,rot=(0,0,-a),bev=.01,seg=1)
    b.rivets([(math.sin(i/16*TAU)*1.6,8.15+math.cos(i/16*TAU)*1.6,.64) for i in range(16)],.07,CU)
    for s in(-1,1):   # angry eyes, brass brows, moustache
        b.ball((s*.52,8.34,.62),(.3,.27,.12),DK,u=16,v=8); b.ball((s*.5,8.32,.68),(.2,.18,.1),flat(0xff3a2a,0),'glow',u=14,v=8); b.ball((s*.48,8.32,.77),(.06,.11,.03),flat(0xfff0a0,0),'glow',u=8,v=6)
        b.box((s*.54,8.64,.72),(.78,.17,.16),BR,rot=(0,0,s*.36),bev=.05)
        b.tube([(s*.05,7.74,.78),(s*.45,7.62,.86),(s*.9,7.72,.74),(s*1.12,8.02,.7)],[.14,.17,.1,.02],BR,'metal',n=8)
        b.cyl((s*1.62,8.15,.0),.42,.35,NV,rot=(0,0,math.pi/2),n=18); b.gear((s*1.85,8.15,0),.55,10,.14,BR,rot=(0,math.pi/2,0),spokes=4)
        b.lathe((s*.78,9.42,-.02),[(.26,0),(.3,.08),(.18,.2),(.14,.7),(0,1.25)],BR,rot=(0,0,-s*.32),n=12)
    b.box((0,7.42,.68),(.62,.13,.08),DK,bev=.03); 
    for k in(-1.5,-.5,.5,1.5): b.box((k*.15,7.44,.72),(.11,.13,.06),IV,'matte',bev=.02,seg=1)
    # bell-tower hat
    b.lathe((0,9.45,0),[(1.05,0),(1.15,.08),(1.0,.22),(.72,.3),(.66,.8),(.86,.9),(.9,1.02),(.5,1.5),(.22,2.1),(0,2.7)],NV,n=24); b.tor((0,9.76,0),.74,.09,BR,n=24); b.tor((0,10.4,0),.86,.08,BR,n=24)
    for i in range(4): a=i/4*TAU+math.pi/4; b.ball((math.cos(a)*.64,10.0,math.sin(a)*.64),(.16,.24,.16),flat(0xffd86a,0),'glow',u=10,v=7)
    b.ball((0,12.15,0),.16,GL,'metal',u=12,v=8)
    b.node('hourH',(0,8.15,.7),'head'); b.plate((0,8.42,.72),[(-.07,-.3),(.07,-.3),(.05,.12),(.17,.2),(0,.5),(-.17,.2),(-.05,.12)],.05,DK,bev=.01,sub=None)
    b.node('minH',(0,8.15,.75),'head'); b.plate((0,8.6,.77),[(-.05,-.5),(.05,-.5),(.04,.25),(.13,.32),(0,.62),(-.13,.32),(-.04,.25)],.05,DK,bev=.01,sub=None); b.ball((0,8.15,.78),.1,RD,u=10,v=7)
    # ---- arms: giant clock-hand sword, bell mace
    for s,nm in((-1,'armL'),(1,'armR')):
        b.node(nm,(s*1.7,6.3,0),'body'); b.lathe((s*1.8,6.35,0),[(.2,-.45),(.62,-.32),(.72,0),(.55,.38),(0,.56)],BR,rot=(0,0,-s*.5),n=18); b.tor((s*1.86,6.2,0),.62,.08,RD,rot=(0,0,-s*.5),n=20)
        b.tube([(s*1.95,6.1,0),(s*2.45,5.4,.15),(s*2.6,4.9,.6)],[.26,.2,.22],NV,'metal',n=10); b.ball((s*2.45,5.42,.15),.3,BR,'metal',u=14,v=9); b.lathe((s*2.62,4.85,.68),[(.24,-.25),(.36,-.2),(.3,.25),(.2,.3)],BR,rot=(1.0,0,0),n=14)
        b.ball((s*2.66,4.62,.95),.3,IV,u=14,v=9)
        for k in range(3): b.tube([(s*2.66-.18+k*.18,4.66,1.12),(s*2.66-.18+k*.18,4.42,1.28),(s*2.66-.18+k*.18,4.3,1.08)],[.1,.1,.07],IV,n=7)
        if s>0:
            b.cyl((s*2.66,4.55,1.1),.09,1.3,CU,rot=(math.pi/2,0,0),n=10); b.box((s*2.66,4.55,1.72),(1.1,.16,.18),BR,bev=.05)
            b.plate((s*2.66,4.55,3.0),[(-.16,-1.25),(.16,-1.25),(.13,.15),(.46,.4),(0,1.45),(-.46,.4),(-.13,.15)],.13,flat(0xcfd6ea,.06),rot=(math.pi/2,0,0),bev=.05,sub=.4)
        else:
            b.cyl((s*2.66,4.55,1.2),.09,1.5,CU,rot=(math.pi/2,0,0),n=10); b.lathe((s*2.66,4.55,1.9),[(.0,1.0),(.62,.98),(.7,.85),(.5,.6),(.4,.2),(.2,0),(0,0)],BR,rot=(math.pi/2,0,0),n=22); b.ball((s*2.66,4.55,2.95),.2,DK,u=12,v=8)
    return b
if __name__=='__main__': reset(); build().save('/home/claude/rumble-run/assets/models/bosses/tyrant.glb')
