from kit import *
def build():
    b=Boss('croaker'); random.seed(5)
    def SK(p,n):
        k=.5+.5*n.y; c=mix(rgb(0x2c6a2e),rgb(0x86c83e),k*.8+.5*fbm(p,.9)); t=noise.noise(p*1.35+Vector((3,1,7))); return mix(c,rgb(0x1c4a34),(t-.22)*9*max(0,min(1,n.y+.7)))
    BE=lambda p,n: mix(rgb(0xc8c07a),rgb(0xf6efb8),.6+.5*n.y+.6*fbm(p,2)); LIP=flat(0x3c7a30,.06); GO=flat(0xf2bc34,.06); MO=flat(0x7a1c38,.04); WA=flat(0xa8d858,.05); CAPE=lambda p,n: mix(rgb(0x5a1a4a),rgb(0xa8326a),.55+.7*fbm(p,1.4)+.2*n.y); FU=flat(0xf6ecd8,.05)
    b.node('body',(0,.4,0))
    b.blob([((0,1.75,-.35),(2.75,1.75,2.5)),((0,2.65,.35),(2.45,1.15,1.95)),((-1.35,3.55,.55),(.85,.78,.85)),((1.35,3.55,.55),(.85,.78,.85)),((-2.0,1.2,-.7),(1.2,1.2,1.6)),((2.0,1.2,-.7),(1.2,1.2,1.6))],SK,vox=.17,smooth=7,tris=3200)
    b.blob([((0,1.25,.95),(2.15,1.15,1.65))],BE,vox=.16,tris=900)
    # upper lip and mouth cavity
    arc=[(math.sin(a)*2.42,2.32-.18*math.cos(a*2)+.12*abs(math.sin(a))**3*2,math.cos(a)*2.05+.38) for a in np.linspace(-1.45,1.45,15)]
    b.tube(arc,[.12]+[.2]*13+[.12],LIP,n=8,steps=2)
    for s in(-1,1): b.tube([(s*2.35,2.35,.75),(s*2.62,2.6,.45),(s*2.6,2.85,.15)],[.16,.13,.02],LIP,n=7)
    b.ball((0,2.12,.55),(2.05,.34,1.72),MO,u=24,v=8)
    for x in(-1.5,-.75,.75,1.5): b.lathe((x,2.2,math.sqrt(max(0,1-(x/2.42)**2))*2.02+.32),[(.16,0),(.1,.2),(0,.44)],flat(0xfff6dc,.02),'matte',rot=(math.pi,0,0),n=8,sub=None,ang=80)
    for s in(-1,1): b.ball((s*.32,2.92,2.18),(.09,.06,.05),flat(0x16301a,0),u=8,v=6)
    for i in range(44):  # warts
        a=random.uniform(0,TAU); y=random.uniform(.1,.85); q=math.sqrt(1-y*y); r=random.uniform(.09,.23); p=(math.cos(a)*q*2.68,1.75+y*1.72,-.35+math.sin(a)*q*2.42)
        if p[2]<1.0: b.ball(p,(r,r*.62,r),WA if i%3 else SK,u=9,v=6)
    # eyes
    for s in(-1,1): b.ball((s*1.42,3.78,1.02),(.62,.62,.56),flat(0xffc928,.05),u=22,v=14); b.ball((s*1.36,3.78,1.52),(.40,.15,.1),flat(0x1a0e14,0),u=14,v=8); b.ball((s*1.2,4.0,1.6),(.1,.09,.05),flat(0xffffff,0),'glow',u=8,v=6)
    # crown
    b.lathe((0,3.72,-.55),[(1.02,0),(1.1,.06),(1.12,.42),(1.02,.46),(.98,.4),(.94,.05)],GO,n=30,rot=(-.12,0,0)); b.tor((0,3.78,-.55),1.09,.1,GO,rot=(-.12,0,0),n=30); 
    for i in range(7):
        a=i/7*TAU+math.pi/2; c=Vector((math.cos(a)*1.06,4.12,-.55+math.sin(a)*1.06)); c.y-=math.sin(a)*.12
        b.plate(c+Vector((0,.0,0)),[(-.34,0),(.34,0),(.12,.42),(0,.86),(-.12,.42)],.12,GO,rot=(0,-a+math.pi/2,0),bev=.03,sub=.4); b.ball(c+Vector((0,.92,0)),.13,flat(0xff3a5a if i%2 else 0x3ad8ff,0),'crystal',u=8,v=6); b.ball(c+Vector((math.cos(a)*.1,-.12,math.sin(a)*.1)),(.13,.16,.13),flat(0x3ad8ff if i%2 else 0xff3a5a,0),'crystal',u=8,v=6)
    # royal cape and fur collar
    def bend(v):
        a=v.x/2.55; d=1+.05*math.sin(v.x*5)*min(1,-v.y*.7); return (math.sin(a)*2.75*d*(1-.10*v.y),v.y+3.2-.35*abs(math.sin(a)),-.35-math.cos(a)*(2.45-.32*v.y)*d+v.z)
    b.plate((0,0,0),[(-3.0,0),(3.0,0),(3.3,-2.0),(2.6,-2.75),(1.9,-2.35),(1.1,-2.9),(0,-2.5),(-1.1,-2.9),(-1.9,-2.35),(-2.6,-2.75),(-3.3,-2.0)],.09,CAPE,'matte',bend=bend,sub=.3)
    for a in np.linspace(-1.35,1.35,19): b.ball((math.sin(a)*2.68,3.12-.38*abs(math.sin(a)),-.35-math.cos(a)*2.35),(.34,.3,.34),FU,u=9,v=7)
    # lily and reeds on his shoulder
    b.lathe((-2.2,2.95,-.35),[(0,.02),(.75,0),(.78,.05),(0,.09)],flat(0x3f9a4a,.08),'matte',rot=(0,0,.5),n=18)
    for i in range(8): a=i/8*TAU; b.ball((-2.25+math.cos(a)*.24,3.16,-.35+math.sin(a)*.24),(.2,.07,.1),flat(0xff9ad0,.05),rot=(0,-a,.5),u=8,v=6)
    b.ball((-2.27,3.22,-.35),.1,flat(0xffe05a,0),u=8,v=6)
    # hind legs folded, feet
    for s in(-1,1):
        b.blob([((s*2.55,1.0,-.75),(.85,1.0,1.35),(.25,s*.25,0)),[((s*2.9,.4,.1),.42),((s*2.75,.2,.9),.32)]],SK,vox=.13,tris=900)
        for k in(-1,0,1): b.tube([(s*2.75,.16,.8),(s*2.8+k*.35,.16,1.35),(s*2.85+k*.55,.12,1.75)],[.24,.15,.17],SK,n=8); b.ball((s*2.85+k*.55,.12,1.78),(.19,.13,.19),WA,u=9,v=6)
        b.plate((s*2.8,.12,1.25),[(-.5,.45),(.5,.45),(0,-.4)],.06,WA,'matte',rot=(math.pi/2,0,0),sub=None)
    # lower jaw + throat sac
    b.node('jaw',(0,1.95,-.4),'body')
    b.blob([((0,1.72,.62),(2.28,.42,1.88))],BE,vox=.14,tris=800); arc=[(math.sin(a)*2.36,1.98+.1*abs(math.sin(a))**3,math.cos(a)*1.98+.42) for a in np.linspace(-1.4,1.4,15)]
    b.tube(arc,[.1]+[.17]*13+[.1],LIP,n=8,steps=2)
    for x in(-1.1,-.4,.4,1.1): b.lathe((x,2.02,math.sqrt(1-(x/2.36)**2)*1.98+.4),[(.13,0),(.08,.18),(0,.36)],flat(0xfff6dc,.02),'matte',n=8,sub=None,ang=80)
    b.node('sac',(0,1.35,1.7),'jaw'); b.ball((0,1.32,1.55),(1.6,.72,1.0),grad(0xf2c890,0xfff2c4,.6,1.9),u=28,v=16)
    for k in range(3): b.tube([(math.sin(a)*(1.56-.16*k),1.55-.32*k,1.55+math.cos(a)*(.99-.10*k)) for a in np.linspace(-1.1,1.1,9)],[.0]+[.035]*7+[.0],flat(0xd9a468,.03),n=5,steps=3)
    # eyelids
    b.node('lids',(0,3.78,1.02),'body')
    for s in(-1,1): b.lathe((s*1.42,3.78,1.02),[(.69,0),(.66,.2),(.5,.46),(.25,.62),(0,.66)],SK,'matte',rot=(-.32,0,s*.22),n=18,ang=80,sq=(1,.95)); b.tor((s*1.42,3.79,1.02),.67,.07,LIP,'matte',rot=(-.32,0,s*.22),n=20,m=6)
    # front arms
    for s,nm in((-1,'armL'),(1,'armR')):
        b.node(nm,(s*1.95,1.6,.85),'body'); b.blob([[((s*2.0,1.65,.9),.5),((s*2.45,.95,1.5),.38),((s*2.1,.25,2.1),.32)]],SK,vox=.11,tris=600)
        for k in(-1,0,1): b.tube([(s*2.1,.18,2.1),(s*2.1+k*.32,.18,2.5),(s*2.1+k*.45,.12,2.8)],[.2,.12,.14],SK,n=8); b.ball((s*2.1+k*.45,.13,2.83),(.17,.12,.17),WA,u=9,v=6)
        b.tor((s*2.25,.55,1.85),.36,.1,GO,rot=(.7,0,s*.35),n=18)
    return b
if __name__=='__main__': reset(); build().save('/home/claude/rumble-run/assets/models/bosses/croaker.glb')
