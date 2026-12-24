from kit import *
def build():
    b=Boss('boltjaw'); random.seed(3)
    ST=rusty(0x7f93a6,-.06); DK=rusty(0x2c3642,-.16); YL=rusty(0xf0ae22,-.08,1.4); RU=rusty(0x9a5226,.05); BR=flat(0xd9a43a); BL=flat(0x1b2027,.03); TE=flat(0xf0ead8,.03)
    # ---- tracks
    b.node('base',(0,0,0))
    b.box((0,1.0,-.1),(2.6,.9,2.6),DK,bev=.16)
    for s in(-1,1):
        x=s*1.75; loop=[]
        for i in range(26):
            t=i/26*TAU; z=1.75*max(-1,min(1,1.35*math.cos(t))); y=.92+.74*math.sin(t); loop.append((z,y,math.atan2(math.cos(t)*.74,-math.sin(t)*1.75*1.35 if abs(1.35*math.cos(t))<1 else -math.sin(t)*.3)))
        for z,y,a in loop: b.box((x,y,z),(1.02,.17,.40),BL,'matte',rot=(-a if False else math.atan2(-(y-.92)/.55,z/1.75)*0+math.atan2(z/1.75*(abs(z)>1.2),(y-.92)/.74),0,0),bev=.04,seg=1,sub=None)
        for z,r in((-1.25,.5),(1.25,.5),(0,.42)): b.cyl((x,.92,z),r,.8,ST,rot=(0,0,math.pi/2),n=16); b.cyl((x+s*.43,.92,z),r*.45,.12,YL,rot=(0,0,math.pi/2),n=12); b.rivets([(x+s*.42,.92+math.sin(k)*r*.72,z+math.cos(k)*r*.72) for k in(0,1.05,2.1,3.14,4.2,5.25)],.05,BR)
        b.box((x,1.86,0),(1.16,.14,3.3),YL,bev=.05); b.box((x,1.8,1.7),(1.16,.12,.6),YL,rot=(.75,0,0),bev=.04)
    # ---- barrel body
    b.node('body',(0,1.5,0),'base')
    b.lathe((0,0,0),[(1.5,1.4),(1.72,1.55),(2.0,2.3),(2.08,3.0),(1.98,3.7),(1.6,4.1),(1.2,4.2)],ST,n=32)
    for y,r in((1.75,1.9),(3.72,2.04)): b.tor((0,y,0),r-.02,.13,YL,n=36); b.rivets([(math.cos(i/18*TAU)*(r+.1),y,math.sin(i/18*TAU)*(r+.1)) for i in range(18)],.075,BR)
    for a in(.62,2.52,3.9,5.5): 
        b.rivets([(math.cos(a)*2.09,1.95+k*.3,math.sin(a)*2.09) for k in range(6)],.055,BR)
    # bolted repair plate, furnace grille
    b.box((-1.2,2.5,1.62),(.95,.8,.12),RU,rot=(0,-.63,.12),bev=.04); b.rivets([(-1.2+dx*.8-(.0),2.5+dy,1.72+dx*.55) for dx,dy in((-.42,.3),(.42,.3),(-.42,-.3),(.42,-.3))],.06,BR)
    b.lathe((.35,2.15,1.86),[(0,.0),(.62,.0),(.66,.1),(.56,.2),(.48,.12),(0,.12)],BR,rot=(math.pi/2,0,0),n=20); b.cyl((.35,2.15,2.0),.47,.05,flat(0xff8a1e),'glow',rot=(math.pi/2,0,0),n=16)
    for k in range(5): b.box((.35+(k-2)*.2,2.15,2.06),(.055,.92-.1*abs(k-2)**2*.5,.06),BL,bev=.01,seg=1)
    # shoulder boiler pipes + stacks
    for s in(-1,1):
        b.tube([(s*1.0,3.6,-1.5),(s*1.25,4.4,-1.75),(s*1.05,5.2,-1.5),(s*1.05,6.0,-1.45)],[.2,.2,.24,.24],RU,'metal',n=12)
        b.lathe((s*1.05,6.0,-1.45),[(.26,0),(.38,.06),(.4,.5),(.32,.62),(.22,.62),(.22,.2),(0,.2)],YL,n=16)
        b.tor((s*1.17,4.8,-1.66),.27,.06,BR,n=16)
        b.ball((s*1.95,3.35,0),(.62,.62,.62),DK,'metal',u=16,v=10); b.tor((s*2.08,3.35,0),.5,.1,YL,rot=(0,0,math.pi/2),n=20)
    # ---- wind-up key
    b.node('key',(0,2.9,-2.0),'body'); b.cyl((0,2.9,-2.4),.17,.9,BR,rot=(math.pi/2,0,0),n=12)
    for s in(-1,1): b.tor((s*.58,2.9,-2.85),.46,.15,BR,rot=(math.pi/2,0,0),n=22)
    b.ball((0,2.9,-2.85),.24,BR,'metal',u=12,v=8)
    # ---- head: visor, brow, hard hat
    b.node('head',(0,4.1,0),'body')
    b.lathe((0,0,0),[(1.25,4.05),(1.62,4.15),(1.72,4.6),(1.66,5.05),(1.3,5.3)],ST,n=28,sq=(1,.92))
    b.box((0,4.78,1.32),(2.35,.72,.5),BL,bev=.14); 
    for s in(-1,1):
        b.ball((s*.56,4.76,1.52),(.36,.33,.2),flat(0xffd84a),'glow',u=16,v=10); b.ball((s*.50,4.74,1.68),(.13,.17,.08),flat(0x7a1400,.0),'matte',u=10,v=8)
        b.box((s*.60,5.08,1.62),(1.05,.24,.42),YL,rot=(.15,0,s*.30),bev=.07)
        b.cyl((s*1.68,4.6,.1),.42,.3,DK,rot=(0,0,math.pi/2),n=16); b.cyl((s*1.86,4.6,.1),.24,.14,BR,rot=(0,0,math.pi/2),n=12)
    b.lathe((0,5.2,0),[(1.98,0),(2.06,.05),(1.98,.13),(1.72,.18),(1.66,.55),(1.42,.98),(.95,1.28),(.4,1.42),(0,1.44)],YL,n=32,sq=(1,1.03))
    b.box((0,5.32,1.95),(1.7,.1,.75),YL,rot=(.18,0,0),bev=.05)
    b.tube([(0,5.62,1.68),(0,6.25,1.2),(0,6.66,.2),(0,6.5,-.9),(0,5.75,-1.62)],[.12,.2,.22,.2,.12],YL,'metal',n=10)
    b.cyl((0,5.85,1.62),.3,.3,DK,rot=(math.pi/2,0,0),n=16); b.ball((0,5.85,1.74),(.24,.24,.12),flat(0xfff3b8),'glow',u=14,v=8)
    b.rivets([(math.cos(i/12*TAU)*1.74,5.45,math.sin(i/12*TAU)*1.78) for i in range(12)],.07,BR)
    for k in range(7): b.plate(((k-3)*.32,4.33,1.52-abs(k-3)*.05),[(-.15,0),(.15,0),(0,-.4)],.14,TE,'matte',bev=.03,sub=None)
    # ---- the bear-trap jaw
    b.node('jaw',(0,3.95,.2),'body')
    arc=[(math.cos(a)*1.72,math.sin(a)*1.5+.55) for a in np.linspace(math.pi*1.0,0,13)]
    b.tube([(x,3.62,z) for x,z in arc],[.36]*13,DK,'metal',n=10,steps=2); b.tube([(x*1.07,3.42,z*1.06) for x,z in arc],[.17]*13,YL,'metal',n=8,steps=2)
    for i,a in enumerate(np.linspace(math.pi*.93,math.pi*.07,11)):
        x,z=math.cos(a)*1.72,math.sin(a)*1.5+.55; h=.62 if i%2==0 else .42; b.lathe((x,3.85,z),[(.19,0),(.15,h*.5),(0,h)],TE,'matte',rot=(-.05,0,0),n=6,ang=80,sub=None)
    b.rivets([(math.cos(a)*2.1,3.62,math.sin(a)*1.86+.56) for a in np.linspace(math.pi*.96,math.pi*.04,10)],.085,BR)
    for s in(-1,1): b.cyl((s*1.86,3.82,.42),.42,.42,YL,rot=(0,0,math.pi/2),n=18); b.cyl((s*2.1,3.82,.42),.17,.16,BR,rot=(0,0,math.pi/2),n=6)
    # ---- arms: hammer fist (left), claw (right)
    for s,nm in((-1,'armL'),(1,'armR')):
        b.node(nm,(s*2.35,3.35,0),'body'); X=s*2.6
        b.ball((X-s*.1,3.35,0),(.52,.52,.52),YL,'metal',u=16,v=10); b.cyl((X+s*.12,2.65,.05),.27,1.2,DK,n=14); b.cyl((X+s*.12,2.6,.38),.09,1.0,BR,n=8)
        b.ball((X+s*.14,2.0,.08),.36,ST,'metal',u=14,v=9); b.tor((X+s*.14,1.98,.08),.3,.09,YL,rot=(0,0,math.pi/2),n=16)
        b.lathe((X+s*.18,0,.3),[(.3,1.95),(.42,1.8),(.52,1.25),(.46,1.05)],ST,n=16)
        if s<0:
            b.box((X+s*.18,.78,.35),(1.15,.85,1.25),RU,bev=.16); b.box((X+s*.18,.78,.98),(.95,.65,.14),ST,bev=.05); b.rivets([(X+s*.18+dx,.78+dy,1.07) for dx in(-.34,.34) for dy in(-.2,.2)],.08,BR)
        else:
            b.cyl((X+s*.18,.98,.32),.5,.3,YL,n=16)
            for k in range(3):
                a=k/3*TAU+.5; d=Vector((math.cos(a),0,math.sin(a))); c=Vector((X+s*.18,.95,.32)); b.tube([c+d*.34,c+d*.78+Vector((0,-.3,0)),c+d*.72+Vector((0,-.72,0)),c+d*.2+Vector((0,-1.0,0))],[.17,.2,.16,.03],ST,'metal',n=8)
    return b
if __name__=='__main__': reset(); build().save('/home/claude/rumble-run/assets/models/bosses/boltjaw.glb')
