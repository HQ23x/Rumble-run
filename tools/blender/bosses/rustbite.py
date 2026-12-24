from kit import *
import sys
ST=rusty(0x77828e,-.02,.9); RU=rusty(0x96502c,.12,1.0,0xb4652e,0x4e2416); DK=rusty(0x2b2e38,-.18); GO=flat(0xe0a63a,.07); TE=flat(0xf2e6c8,.03); LAVA=flat(0xffa01e,0); HOT=flat(0xffe27a,0); RED=lambda p,n: mix(rgb(0x6a1420),rgb(0xd0302e),.55+.7*fbm(p,1.3)+.2*n.y)
def head(b,y,crown):
    """Rustbite's face: iron skull, furnace grin, bent brow"""
    b.lathe((0,0,-.05),[(.85,y-.75),(1.12,y-.6),(1.2,y),(1.1,y+.5),(.72,y+.85),(0,y+.95)],ST,n=22,sq=(1,.95)); b.tor((0,y+.18,-.05),1.17,.1,GO,sq=(1,.95),n=26)
    b.box((0,y+.05,.95),(1.75,.5,.35),DK,bev=.1); b.rivets([(math.cos(a)*1.18,y+.42,math.sin(a)*1.1-.05) for a in np.linspace(-.2,math.pi+.2,9)],.07,GO)
    for s in(-1,1):
        b.plate((s*.46,y+.06,1.14),[(-.34,-.12*s-.02),(.34,.12*s-.02),(.28,.2*s if s>0 else -.02),(-.28,-.02 if s>0 else .2)],.08,LAVA,'glow',bev=0,sub=None) if False else b.ball((s*.45,y+.02,1.1),(.33,.17,.1),LAVA,'glow',rot=(0,0,s*.28),u=14,v=7); b.ball((s*.41,y+.02,1.19),(.1,.11,.04),flat(0xfffbd0,0),'glow',u=8,v=6)
        b.box((s*.5,y+.32,1.12),(1.0,.24,.34),RU,rot=(.1,0,s*.36),bev=.07)
        b.tube([(s*1.0,y+.45,-.1),(s*1.6,y+.7,-.1),(s*1.95,y+1.3,.1),(s*1.8,y+1.95,.35)],[.34,.3,.2,0],DK,'metal',n=9); b.tor((s*1.12,y+.5,-.1),.36,.09,GO,rot=(0,0,-s*1.1),n=16); b.tor((s*1.66,y+.8,-.06),.27,.07,GO,rot=(0,0,-s*.7),n=14)
    for k in range(6): b.lathe(((k-2.5)*.24,y-.34,.98-abs(k-2.5)*.05),[(.13,0),(.1,.16),(0,.34)],TE,'matte',rot=(math.pi,0,0),n=6,sub=None,ang=80)
    if crown:
        b.lathe((0,y+.62,-.05),[(.98,0),(1.04,.05),(1.02,.34),(.92,.36),(.9,.03)],GO,n=26)
        for i in range(8): a=i/8*TAU+math.pi/2; b.plate((math.cos(a)*.98,y+.96,math.sin(a)*.98-.05),[(-.26,0),(.26,0),(.1,.34),(0,1.0 if i%2==0 else .6),(-.1,.34)],.12,GO,rot=(0,-a+math.pi/2,0),bev=.03,sub=.4)
        for i in range(5): a=i/5*TAU; b.lathe((math.cos(a)*.35,y+.8,math.sin(a)*.35-.05),[(.3,0),(.36,.25),(.2,.7),(0,1.25+.3*(i%2))],grad(0xff5a14,0xffe27a,y+2,y+.9),'glow',n=8,sub=None)
    else:
        for s in(-1,1): b.lathe((s*.5,y+.7,-.45),[(.24,0),(.24,.9),(.32,.95),(.32,1.2),(.2,1.22),(.2,1.0),(0,1.0)],DK,n=14); b.cyl((s*.5,y+1.86,-.45),.2,.03,LAVA,'glow',n=12)
        b.plate((0,y+1.0,-.1),[(-.8,-.2),(.75,-.2),(.6,.35),(.2,.25),(-.1,.75),(-.35,.35),(-.75,.5)],.14,RED,rot=(0,math.pi/2,0),bev=.03)
def jaw(b,y):
    b.box((0,y-.72,.55),(1.75,.5,1.15),RU,bev=.14,taper=(1.08,1)); b.box((0,y-.72,1.12),(1.35,.22,.1),LAVA,'glow',bev=.02,seg=1)
    for k in range(7): b.box(((k-3)*.2,y-.72,1.17),(.06,.32,.08),DK,bev=.01,seg=1)
    for x,h in((-.72,.62),(-.42,.3),(-.14,.3),(.14,.3),(.42,.3),(.72,.62)): b.lathe((x,y-.5,1.02),[(.14 if h>.4 else .1,0),(.1 if h>.4 else .07,h*.5),(0,h)],TE,'matte',n=7,sub=None,ang=80)
def core(b,c,r):
    b.lathe(c,[(0,-.1),(r*1.25,-.1),(r*1.38,.08),(r*1.25,.24),(r*1.04,.26),(r,.1),(0,.1)],GO,rot=(math.pi/2,0,0),n=28); b.ball((c[0],c[1],c[2]+.1),(r*.96,r*.96,.26),lambda p,n: mix(rgb(0xff6a10),rgb(0xfff0a0),1.25-((p[0]-c[0])**2+(p[1]-c[1])**2)**.5/r*1.2),'glow',u=18,v=10)
    b.rivets([(c[0]+math.cos(i/8*TAU)*r*1.24,c[1]+math.sin(i/8*TAU)*r*1.24,c[2]+.26) for i in range(8)],.08,DK)
    for k in(-1,0,1): b.box((c[0]+k*r*.55,c[1],c[2]+.4),(.09,r*1.9-abs(k)*r*.35,.09),DK,bev=.02,seg=1)
def baron():
    b=Boss('baron'); random.seed(21)
    # hover-throne: boiler hull with thrusters
    b.node('base',(0,1.2,0)); b.lathe((0,0,0),[(.7,.45),(1.4,.75),(2.0,1.35),(2.15,1.8),(1.95,2.1),(1.4,2.25)],RU,n=28); b.tor((0,1.78,0),2.12,.16,GO,n=32); b.rivets([(math.cos(i/20*TAU)*2.06,1.42,math.sin(i/20*TAU)*2.06) for i in range(20)],.08,GO)
    for i in range(4):
        a=i/4*TAU+math.pi/4; x,z=math.cos(a)*1.65,math.sin(a)*1.65; b.lathe((x,0,z),[(.3,1.35),(.42,1.1),(.4,.75),(.62,.25),(.52,.25),(.3,.7),(0,.7)],DK,n=16); b.tor((x,.3,z),.58,.08,GO,n=18)
    for i in range(10): a=i/10*TAU; b.lathe((math.cos(a)*2.05,1.8,math.sin(a)*2.05),[(.17,0),(0,.75)],DK,rot=(math.sin(a)*1.35,0,-math.cos(a)*1.35),n=7,sub=None,ang=80)
    b.node('flames',(0,.4,0),'base')
    for i in range(4): a=i/4*TAU+math.pi/4; b.lathe((math.cos(a)*1.65,.42,math.sin(a)*1.65),[(.38,0),(.42,-.3),(.22,-.95),(0,-1.55)],grad(0xff4a10,0xffe98a,-1.0,.3),'glow',n=12,sub=None)
    b.node('body',(0,2.2,0),'base')
    b.lathe((0,0,0),[(1.3,2.1),(1.55,2.5),(1.85,3.3),(1.95,3.9),(1.6,4.45),(.9,4.65)],ST,n=26,sq=(1.1,.86)); b.tor((0,2.45,0),1.52,.13,GO,sq=(1.1,.88),n=28)
    for s in(-1,1):
        b.plate((s*1.02,3.62,1.25),[(-.5,-.85),(.35,-.7),(.6,.5),(.1,.9),(-.5,.75)] if s>0 else [(-.35,-.7),(.5,-.85),(.5,.75),(-.1,.9),(-.6,.5)],.16,RU,rot=(0,s*.5,0),bev=.05); b.rivets([(s*(1.42-.03*k),3.05+k*.36,1.12) for k in range(4)],.07,GO)
        b.tube([(s*.9,2.6,-1.2),(s*1.35,3.4,-1.5),(s*1.2,4.6,-1.35)],[.17,.2,.17],DK,'metal',n=10); 
    core(b,(0,3.6,1.5),.62)
    for i in range(6): b.box((0,2.7+i*.34,-1.62),(.36-.02*i,.24,.3),DK,rot=(.2,0,0),bev=.05)
    b.node('head',(0,4.6,.1),'body'); head(b,5.55,False); b.node('jaw',(0,5.0,0),'head'); jaw(b,5.55)
    for s,nm in((-1,'armL'),(1,'armR')):
        b.node(nm,(s*2.2,4.1,0),'body')
        b.lathe((s*2.35,4.15,0),[(.3,-.65),(.85,-.45),(1.0,0),(.8,.5),(.3,.78),(0,.8)],RU,rot=(0,0,-s*.4),n=20); b.tor((s*2.42,3.98,0),.92,.1,GO,rot=(0,0,-s*.4),n=24)
        for k in(-1,0,1): b.lathe((s*2.62,4.75-.12*abs(k),k*.5),[(.2,0),(.13,.45),(0,.95)],DK,rot=(k*.4,0,-s*.55),n=8,sub=None,ang=80)
        # missile rack behind the shoulder
        b.box((s*2.1,5.05,-.85),(1.0,.9,1.0),DK,rot=(-.35,0,0),bev=.09)
        for dx in(-.24,.24):
            for dy in(-.2,.2): b.cyl((s*2.1+dx,5.22+dy,-.36+dy*.36),.17,.12,GO,rot=(math.pi/2-.35,0,0),n=12); b.lathe((s*2.1+dx,5.22+dy,-.36+dy*.36),[(.13,0),(.09,.2),(0,.34)],RED,rot=(math.pi/2-.35,0,0),n=10,sub=None)
        b.tube([(s*2.55,3.7,0),(s*2.95,3.0,.1),(s*2.9,2.4,.4)],[.34,.27,.32],DK,'metal',n=10); b.ball((s*2.95,3.0,.1),.4,GO,'metal',u=14,v=9); b.lathe((s*2.9,2.05,.6),[(.36,.55),(.55,.4),(.62,-.2),(.5,-.35)],ST,rot=(.35,0,0),n=16); b.tor((s*2.9,1.9,.55),.6,.09,GO,rot=(.35,0,0),n=20)
        for k in range(3): a=k/3*TAU+.5; d=Vector((math.cos(a),0,math.sin(a))); c=Vector((s*2.9,1.72,.7)); b.tube([c+d*.34,c+d*.75+Vector((0,-.35,.05)),c+d*.62+Vector((0,-.85,.1)),c+d*.12+Vector((0,-1.1,.15))],[.19,.21,.16,.02],RU,'metal',n=8)
    return b
def final():
    b=Boss('rustfinal'); random.seed(33)
    b.node('hips',(0,1.9,0)); b.lathe((0,0,0),[(.9,1.45),(1.35,1.7),(1.4,2.1),(1.15,2.35)],DK,n=24,sq=(1.1,.85)); b.tor((0,2.12,0),1.38,.15,GO,sq=(1.1,.86),n=28); b.ball((0,2.05,1.2),(.4,.36,.2),GO,'metal',u=14,v=9); b.ball((0,2.05,1.36),(.18,.18,.1),LAVA,'glow',u=10,v=7)
    for i,(x,w) in enumerate(((-.85,.7),(0,.85),(.85,.7))): b.plate((x,1.35,1.08-abs(x)*.25),[(-w/2,.6),(w/2,.6),(w*.42,-.5),(0,-.85),(-w*.42,-.5)],.13,RED if i==1 else RU,rot=(-.08,x*.4,0),bev=.03)
    for s,nm in((-1,'legL'),(1,'legR')):
        b.node(nm,(s*.85,1.8,0),'hips'); b.cyl((s*.95,1.4,0),.42,.8,DK,n=16); b.ball((s*.98,1.05,.12),(.46,.46,.5),RU,'metal',u=16,v=10); b.lathe((s*.98,1.1,.52),[(.2,0),(0,.55)],GO,rot=(math.pi/2-.3,0,0),n=8,sub=None)
        b.lathe((s*1.0,0,.0),[(.72,.0),(.74,.3),(.58,.55),(.5,1.0)],ST,n=20); b.box((s*1.02,.26,.62),(1.05,.5,1.0),RU,bev=.14,taper=(.8,.7)); b.tor((s*1.0,.6,0),.6,.09,GO,n=20)
        for k in(-1,0,1): b.lathe((s*1.02+k*.32,.18,1.08),[(.14,0),(.1,.18),(0,.4)],DK,rot=(math.pi/2,0,0),n=7,sub=None,ang=80)
    b.node('body',(0,2.3,0),'hips')
    b.lathe((0,0,0),[(1.1,2.3),(1.3,2.6),(1.75,3.4),(2.05,4.2),(1.95,4.75),(1.4,5.15),(.7,5.25)],ST,n=28,sq=(1.14,.84))
    for s in(-1,1):
        b.plate((s*.98,4.1,1.42),[(-.62,-1.0),(.3,-.95),(.72,.3),(.35,.95),(-.62,.7)] if s>0 else [(-.3,-.95),(.62,-1.0),(.62,.7),(-.35,.95),(-.72,.3)],.18,RU,rot=(-.08,s*.45,0),bev=.05); b.rivets([(s*(1.5-.02*k),3.35+k*.4,1.28) for k in range(4)],.08,GO)
        b.tube([(s*.45,3.1,1.35),(s*.85,2.85,1.2),(s*1.2,3.1,.95)],[.03,.06,.03],LAVA,'glow',n=5); b.tube([(s*1.5,4.9,.7),(s*1.2,4.72,1.2),(s*.95,4.9,1.25)],[.02,.05,.02],LAVA,'glow',n=5)
        b.tube([(s*.7,3.2,-1.3),(s*1.0,4.3,-1.55),(s*.95,5.6,-1.35),(s*1.1,6.5,-1.3)],[.2,.24,.24,.28],DK,'metal',n=12); b.tor((s*1.1,6.5,-1.3),.28,.09,GO,n=16); b.cyl((s*1.1,6.52,-1.3),.2,.04,LAVA,'glow',n=12)
    core(b,(0,3.85,1.62),.66)
    b.node('cape',(0,5.0,-1.15),'body')
    def bend(v): a=v.x/2.3; f=min(1,max(0,-v.y/4)); return (math.sin(a)*2.05*(1+.35*f),v.y+5.1-.25*abs(math.sin(a)),-math.cos(a)*(1.35+.55*f)-.12+.16*f*math.sin(v.x*4.2)+v.z)
    b.plate((0,0,0),[(-2.3,0),(2.3,0),(2.7,-3.6),(2.2,-3.2),(1.7,-4.2),(1.1,-3.5),(.55,-4.35),(0,-3.6),(-.55,-4.4),(-1.1,-3.5),(-1.7,-4.2),(-2.2,-3.2),(-2.7,-3.6)],.09,RED,'matte',bend=bend,sub=.32)
    b.node('head',(0,5.2,.15),'body'); head(b,6.05,True); b.node('jaw',(0,5.5,0),'head'); jaw(b,6.05)
    for s,nm in((-1,'armL'),(1,'armR')):
        b.node(nm,(s*2.3,4.6,0),'body')
        b.lathe((s*2.5,4.7,0),[(.3,-.75),(1.0,-.5),(1.2,0),(1.0,.55),(.4,.9),(0,.95)],RU,rot=(0,0,-s*.35),n=22); b.lathe((s*2.6,4.35,0),[(.9,-.35),(1.08,-.25),(1.0,.15)],ST,rot=(0,0,-s*.35),n=22); b.tor((s*2.58,4.5,0),1.12,.12,GO,rot=(0,0,-s*.35),n=26)
        for k in range(5): a=(k-2)*.6; b.lathe((s*(2.75+.12*math.cos(a)),5.35-.16*abs(k-2),math.sin(a)*.85),[(.26,0),(.17,.6),(0,1.25-.15*abs(k-2))],DK,rot=(math.sin(a)*.6,0,-s*.5),n=8,sub=None,ang=80); b.tor((s*(2.76+.12*math.cos(a)),5.4-.16*abs(k-2),math.sin(a)*.86),.24,.06,GO,rot=(math.sin(a)*.6,0,-s*.5),n=12,m=5)
        b.tube([(s*2.7,4.1,0),(s*3.05,3.3,.05),(s*3.0,2.6,.3)],[.42,.34,.4],DK,'metal',n=12); b.ball((s*3.05,3.3,.05),.48,GO,'metal',u=16,v=10); b.lathe((s*3.02,2.45,.35),[(.45,.5),(.68,.35),(.74,-.35),(.6,-.5)],RU,rot=(.15,0,0),n=18); b.tor((s*3.02,2.12,.3),.72,.11,GO,rot=(.15,0,0),n=22)
        b.box((s*3.02,1.45,.42),(1.3,1.05,1.3),ST,bev=.2); b.box((s*3.02,1.45,1.02),(1.05,.8,.2),DK,bev=.06)
        for k in range(4): b.box((s*3.02+(k-1.5)*.29,1.2,1.08),(.26,.5,.34),RU,bev=.07); b.lathe((s*3.02+(k-1.5)*.29,1.72,1.06),[(.12,0),(0,.36)],GO,rot=(math.pi/2,0,0),n=7,sub=None)
        b.box((s*3.02,1.45,1.0),(1.0,.07,.3),LAVA,'glow',bev=.01,seg=1)
    return b
if __name__=='__main__':
    O='/home/claude/rumble-run/assets/models/bosses/'
    reset(); baron().save(O+'baron.glb'); reset(); final().save(O+'rustfinal.glb')
