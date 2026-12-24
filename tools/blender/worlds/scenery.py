"""World scenery. One mesh + one vertex-coloured material per piece, same names, pivots and footprints as assets/atlas/Trail.glb.
_GLOW marks the parts that light up. Run: python scenery.py [name ...]"""
import sys; sys.path.insert(0,'../bosses')
from kit import *
import kit
P2=math.pi/2
# scenery is instanced dozens of times: single bevels, coarser paint grid than the bosses
_a,_x,_l=Boss._add,Boss.box,Boss.lathe
Boss._add=lambda s,bm,paint,mat,ang=40,rest=None,sub=None: _a(s,bm,paint,mat,ang,rest,sub*2.6 if sub else None)
def _box(s,c,size,paint,mat='metal',rot=(0,0,0),bev=.08,seg=1,taper=(1,1),sub=.45,shear=(0,0)):
    small=max(size)<1.3 or sorted(size)[1]<.3; return _x(s,c,size,paint,mat,rot,0 if small else bev,1,taper,None if small else sub,shear)
Boss.box=_box
def _riv(s,pts,r,paint,mat='metal',dirs=None):
    for p in pts: s.box(p,(r*1.7,)*3,paint,mat,sub=None)
Boss.rivets=_riv
def duo(a,b,y=.5,s=1.2,v=.8): A,B=rgb(a),rgb(b); return lambda p,n: mix(A,B,y+.4*n.y+v*fbm(p,s))
def snowy(base,th=.45,sn=0xf4faff,sh=0xb8d4f0):
    a,b=rgb(sn),rgb(sh); f=base if callable(base) else flat(base)
    return lambda p,n: mix(np.array(f(p,n)),mix(b,a,.55+.6*n.y),(n.y-th+.5*fbm(p,1.6))*6)
def bricks(c0,c1,mortar,h=.5,w=1.0):
    A,B,M=rgb(c0),rgb(c1),rgb(mortar)
    def f(p,n):
        r=math.floor(p[1]/h); u=(p[0] if abs(n.z)>abs(n.x) else p[2])/w+.5*(r%2); q=noise.cell(Vector((math.floor(u),r,3))); return mix(A,B,q*.9+.3*fbm(p,1))
    return f
GO=duo(0xb07a2c,0xf6cc62,.55,1.3,.6); IRON=duo(0x23283a,0x4c5672,.4,1.4); WIN=grad(0xffa83a,0xffe89a,-1,1)
def win(b,c,w,h,rot=0,frame=GO,arch=True):
    """lit window with a frame, facing +z before rot (about y)"""
    R=Matrix.Rotation(rot,3,'Y'); C=Vector(c); poly=[(-w/2,-h/2),(w/2,-h/2),(w/2,h*.2)]+([(math.cos(a)*w/2,h*.2+math.sin(a)*w/2) for a in np.linspace(.3,math.pi-.3,5)] if arch else [(w/2,h/2),(-w/2,h/2)])+[(-w/2,h*.2)]
    b.plate(C,[(x*1.28,y*1.16) for x,y in poly],.12,frame,rot=(0,rot,0),bev=.02,sub=None); b.plate(C+R@Vector((0,0,.06)),poly,.06,flat(0xffcf6a,.12),'glow',rot=(0,rot,0),bev=0,sub=None)
    b.box(C+R@Vector((0,0,.11)),(.06,h,.04),frame,rot=(0,rot,0),bev=0,sub=None); b.box(C+R@Vector((0,0,.11)),(w,.06,.04),frame,rot=(0,rot,0),bev=0,sub=None)
def clockface(b,c,r,rot=0,rim=GO):
    R=Matrix.Rotation(rot,3,'Y'); C=Vector(c); e=(R@Matrix.Rotation(P2,3,'X')).to_euler()
    b.lathe(C,[(0,-.1),(r*1.12,-.1),(r*1.2,.05),(r*1.08,.2),(r,.1),(0,.1)],rim,rot=e,n=18,sub=None); b.cyl(C+R@Vector((0,0,.13)),r,.05,grad(0xffd890,0xfff6da,c[1]-r,c[1]+r),'glow',rot=e,n=18,bev=.01,sub=None)
    for i in range(12): a=i/12*TAU; b.box(C+R@Vector((math.sin(a)*r*.82,math.cos(a)*r*.82,.17)),(r*.07,r*(.24 if i%3==0 else .14),.03),IRON,rot=(R@Matrix.Rotation(-a,3,'Z')).to_euler(),bev=0,sub=None)
    for a,l in((.9,.7),(-1.0,.48)): b.box(C+R@Vector((math.sin(a)*r*l*.45,math.cos(a)*r*l*.45,.2)),(r*.09,r*l,.04),flat(0x2a2036),rot=(R@Matrix.Rotation(-a,3,'Z')).to_euler(),bev=0,sub=None)
def roof(b,y,w,d,h,paint,over=.35,curve=.18,n=4):
    """bell-curved square roof"""
    k=math.sqrt(2)/2; b.lathe((0,0,0),[(0.01,y-.05),((w/2+over)*1.414,y-.05),((w/2+over)*1.414,y+.1),((w/2)*1.05,y+h*.28),((w/2)*.62,y+h*.58),((w/2)*.22,y+h*.88),(0,y+h)],paint,'matte',rot=(0,math.pi/4,0),n=n,sq=(1,1),ang=30,sub=.7)
# ------------------------------------------------------------------ pieces
def Quartz(b):
    RK=duo(0x1e1c44,0x55509a,.42,.9); b.rock((0,-.5,0),(3.6,1.1,1.7),RK,n=30,seed=1); b.rock((-2.2,-.1,.7),(1.2,.8,.9),RK,n=18,seed=2); b.rock((2.5,-.2,-.4),(1.4,.9,1.1),RK,n=18,seed=3)
    L=[(0,0,0,0,7.6,.85,0),(-.9,0,.4,-.32,5.6,.62,1),(1.1,0,.3,.36,6.0,.66,2),(-1.9,0,-.3,-.62,4.4,.5,0),(2.2,0,-.2,.66,4.2,.55,1),(.4,0,.9,.12,3.6,.44,2),(-.6,0,-.8,-.1,5.0,.5,2),(-2.7,-.1,.5,-.9,2.6,.36,1),(3.0,-.1,.4,.95,2.7,.38,0),(1.5,0,1.0,.4,2.4,.32,0),(-1.4,0,1.1,-.35,2.2,.3,2)]
    C=[(0x3a5ae8,0xc8f6ff),(0x7a3ae0,0xf4c8ff),(0x1c9ad8,0xc0fff4)]
    for i,(x,y,z,l,h,r,c) in enumerate(L): b.crystal((x,-.3,z),(l,1,z*.18),h,r,grad(*C[c],-.4,h*.95),tw=i*.7,n=6)
    for i,(x,y,z,l,h,r,c) in enumerate(L[:6]): b.cyl((x*1.03,.32,z+.2),r*.95,.05,flat(C[c][1]),'glow',n=8,sub=None)
def Glowcaps(b):
    def cap(x,z,h,r,lean,c0,c1,g):
        top=Vector((x+lean,h,z)); b.tube([(x,-1.3,z),(x-lean*.25,h*.3,z),(x+lean*.55,h*.7,z),top],[r*.26,r*.17,r*.15,r*.2],duo(0xb8a8d8,0xf0e4ff,.5,1.5),n=9)
        b.lathe(top,[(r*.2,-.12*r),(r*.75,-.16*r),(r,-.2*r),(r*1.04,-.08*r),(r*.95,.16*r),(r*.7,.42*r),(r*.36,.6*r),(0,.66*r)],lambda p,n:mix(rgb(c0),rgb(c1),.35+.5*n.y+.5*fbm(p,1.3)),'matte',n=22,ang=70,rot=(0,0,-lean*.12))
        b.lathe(top,[(r*.22,-.15*r),(r*.95,-.23*r),(r*.3,-.42*r)],flat(g,.05),'glow',n=22,rot=(0,0,-lean*.12),sub=None)
        for i in range(9): a=i*2.4; q=.28+.6*((i*.37)%1); b.ball(top+Vector((math.cos(a)*r*q,r*(.62-.62*q*q)+.0,math.sin(a)*r*q)),(r*.1*(1.4-q),r*.045,r*.1*(1.4-q)),flat(0xf4fff8),'glow',u=8,v=5)
        b.lathe(top-Vector((lean*.18,.33*r+.2,0)),[(r*.19,.1),(r*.4,-.12),(r*.33,-.2),(r*.18,-.02)],flat(0xe8daf8),'matte',n=14,sub=None)
    cap(-.4,0,6.0,2.5,.5,0x5a2ab0,0xb06af0,0x5affe0); cap(-3.1,.7,3.6,1.6,-.4,0x1a7a9a,0x58e0d8,0xb8a0ff); cap(2.9,.3,4.3,1.6,.3,0x8a2a9a,0xe878d8,0x7affc8); cap(1.5,1.9,2.0,.95,.2,0x1a7a9a,0x58e0d8,0xffb0f0); cap(-1.7,-1.6,2.6,1.1,-.2,0x5a2ab0,0xa86af0,0x5affe0)
    for i in range(6): a=i*1.05; b.rock((math.cos(a)*3,-.5,math.sin(a)*1.7),(.9,.6,.7),duo(0x1e2a44,0x3c5a7a,.4),n=14,seed=i)
def fir(b,x,z,s,y0=-1.6,seed=0):
    q=random.Random(seed); b.cyl((x,y0+1.3*s,z),.34*s,2.6*s,duo(0x3a2420,0x6a4430),'matte',n=8,sub=None)
    for t in range(5):
        y=y0+(1.5+t*1.55)*s; r=(2.6-t*.46)*s; h=2.3*s; n=11-t; bm=bmesh.new(); ap=bm.verts.new((x,y+h,z)); ring=[];mid=[];inn=[]
        for i in range(n*2):
            a=i/(n*2)*TAU+t*.5+q.uniform(-.05,.05); k=(1 if i%2==0 else .70)*q.uniform(.93,1.07); ring.append(bm.verts.new((x+math.cos(a)*r*k,y-(.42*s if i%2==0 else .02),z+math.sin(a)*r*k))); mid.append(bm.verts.new((x+math.cos(a)*r*.52*(1.06 if i%2==0 else .92),y+h*.40,z+math.sin(a)*r*.52)))
        bot=bm.verts.new((x,y+.35*s,z)); m=n*2
        for i in range(m): j=(i+1)%m; bm.faces.new((ring[i],ring[j],mid[j],mid[i])); bm.faces.new((mid[i],mid[j],ap)); bm.faces.new((ring[j],ring[i],bot))
        G0,G1,S0,S1=rgb(0x123a44),rgb(0x2f7a6a),rgb(0xb4d4f2),rgb(0xffffff)
        def pt(p,n,y=y,h=h,r=r):
            d=math.hypot(p[0]-x,p[2]-z)/r; e=.5+fbm((p[0]*2,p[1],p[2]*2),1.2); g=mix(G0,G1,.35+.5*n.y+.3*e); return mix(g,mix(S0,S1,.5+.6*n.y),((.62-d)+.7*(e-.5))*5*max(0,n.y*2.2))
        b._add(bm,pt,'matte',50,sub=.8*s)
def SnowFirs(b):
    fir(b,0,0,1.02,seed=1); fir(b,-2.7,.5,.66,seed=2); fir(b,2.5,.7,.72,seed=3)
    b.ball((0,-1.35,.3),(4.2,.75,2.8),lambda p,n: mix(rgb(0xb4d0ee),rgb(0xffffff),.5+.5*n.y+.4*fbm(p,1)),u=22,v=8,f=lambda p:1+.12*fbm(p,2)); b.rock((1.0,-.7,1.9),(.8,.6,.6),snowy(duo(0x4a5a7a,0x8098b8)),n=14)
def Snowdrift(b):
    b.rock((0,.2,0),(.9,.85,.7),snowy(duo(0x46587a,0x8aa4c4)),n=18,seed=4); b.rock((-.6,-.05,.3),(.5,.45,.4),snowy(duo(0x46587a,0x8aa4c4)),n=14,seed=5); b.crystal((.35,.1,.1),(.3,1,.1),1.75,.22,grad(0x58b0f0,0xf0fdff,0,1.6)); b.crystal((.6,0,.3),(.6,1,.3),1.1,.16,grad(0x58b0f0,0xf0fdff,0,1),tw=1); b.ball((0,-.2,0),(1.1,.28,.8),flat(0xf4faff,.03),u=14,v=6)
def SeaGlass(b):
    b.rock((0,-.05,0),(.8,.3,.65),duo(0x1e1c44,0x55509a,.42),n=14,seed=3)
    for i,(x,z,l,h,c) in enumerate([(0,0,.05,1.3,0),(-.3,.1,-.5,.9,1),(.34,.05,.5,1.0,2),(.1,.35,.1,.7,1),(-.15,-.3,-.2,.8,2)]): b.crystal((x,0,z),(l,1,z*.6),h,.17,grad(*[(0x3a5ae8,0xc8f6ff),(0x7a3ae0,0xf4c8ff),(0x1c9ad8,0xc0fff4)][c],0,h),tw=i,n=5)
def Willow(b):
    BK=duo(0x2c1e1c,0x6a4a38,.42,1.6); q=random.Random(8)
    b.blob([[((0,-2.6,0),1.3),((.3,.6,.1),.95),((-.2,3.4,0),.8),((.3,6.2,0),.9)]]+[[((0,-.6,0),.7),((math.cos(a)*2.2,-2.0,math.sin(a)*2.0),.42),((math.cos(a+.2)*3.3,-2.9,math.sin(a+.2)*3.0),.25)] for a in np.linspace(0,TAU,7)[:-1]]+[[((.1,5.0,0),.6),((math.cos(a)*3.2,7.6,math.sin(a)*3.2),.34)] for a in (0.4,1.7,2.9,4.1,5.3)],BK,vox=.24,smooth=3,tris=1500,rough=.22,rs=1.2)
    LF=lambda p,n: mix(mix(rgb(0x123a34),rgb(0x2f7a4c),.4+.5*n.y+.7*fbm(p,.9)),rgb(0x8ad07a),(n.y-.35+.7*fbm(p,1.7))*1.3)
    for x,y,z,r in((0,9.0,0,3.1),(-3.4,7.9,1.0,2.4),(3.3,8.1,.7,2.5),(.6,8.0,3.2,2.3),(-.7,8.0,-3.3,2.4),(3.6,7.6,-2.6,1.9),(-3.6,7.5,-2.4,1.9)): b.ball((x,y,z),(r,r*.72,r),LF,u=16,v=10,f=lambda p,s=x:1+.30*fbm(p+Vector((s,0,s)),2.6)+.14*fbm(p,6))
    for i in range(46):
        a=i*2.39996; r=4.4+1.9*q.random(); x,z=math.cos(a)*r,math.sin(a)*r; y=7.4-.25*(r-4.4); l=q.uniform(1.4,3.0); b.tube([(x,y,z),(x*1.03,y-l*.55,z*1.03),(x*1.01,y-l,z*1.01)],[.16,.11,.0],grad(0x8ad07a,0x1f5a44,y,y-l),n=4,steps=2)
        if i%4==0: b.ball((x*1.01,y-l-.12,z*1.01),(.15,.2,.15),flat(0xffe48a),'glow',u=8,v=6)
def Lanterns(b):
    b.cyl((0,-1.6,0),.32,.3,IRON,n=10); b.tube([(0,-1.7,0),(.08,.6,0),(-.05,2.4,0),(0,3.6,0)],[.16,.11,.1,.08],IRON,'metal',n=8)
    for s in(-1,1): b.tube([(0,3.1,0),(s*.9,3.75,0),(s*1.9,3.5,0),(s*2.1,3.05,0)],[.08,.07,.06,.05],IRON,'metal',n=6); lantern(b,(s*2.1,2.35,0),.9)
def lantern(b,c,s):
    x,y,z=c; b.lathe(c,[(0,.62*s),(.12*s,.55*s),(.46*s,.32*s),(.42*s,.24*s)],GO,n=6,ang=25,sub=None); b.lathe(c,[(.3*s,.26*s),(.38*s,0),(.28*s,-.3*s)],grad(0xff9a2a,0xffeaa0,y-.4*s,y+.3*s),'glow',n=6,ang=25,sub=None); b.lathe(c,[(.28*s,-.28*s),(.36*s,-.34*s),(.2*s,-.46*s),(0,-.6*s)],GO,n=6,ang=25,sub=None)
    for i in range(6): a=i/6*TAU; b.tube([(x+math.cos(a)*.31*s,y+.27*s,z+math.sin(a)*.31*s),(x+math.cos(a)*.40*s,y,z+math.sin(a)*.40*s),(x+math.cos(a)*.30*s,y-.3*s,z+math.sin(a)*.30*s)],[.03*s]*3,IRON,'metal',n=4,steps=1)
def StreetLight(b):
    b.lathe((0,0,0),[(.42,0),(.42,.14),(.28,.24),(.2,.5),(.24,.58),(.13,.7),(.09,2.6),(.16,2.7),(.09,2.8),(.07,3.4),(.15,3.5),(0,3.85)],IRON,n=10,sub=None)
    for s in(-1,1): b.tube([(0,3.0,0),(s*.55,3.4,0),(s*1.1,3.25,0),(s*1.2,2.95,0)],[.06,.055,.05,.04],IRON,'metal',n=6); b.tube([(s*.1,2.65,0),(s*.5,2.8,0),(s*.55,3.3,0)],[.03]*3,GO,'metal',n=5); lantern(b,(s*1.2,2.42,0),.72)
def totem(b,A,B,AC,EY,TR,horn):
    S=duo(A,B,.42,1.1); 
    b.box((0,-2.6,0),(2.9,3.8,2.5),S,bev=.18,taper=(.9,.9)); b.box((0,-.5,0),(3.0,.5,2.6),TR,bev=.1)
    b.box((0,1.0,0),(2.3,2.6,2.0),S,bev=.2,taper=(.92,.92)); b.plate((0,1.0,1.02),[(0,.9),(.62,.25),(.38,-.75),(-.38,-.75),(-.62,.25)],.2,AC,bev=.05,sub=None); b.ball((0,1.05,1.14),(.26,.34,.14),EY,'glow',u=10,v=7)
    for s in(-1,1): b.box((s*1.2,1.0,.25),(.3,2.0,1.3),TR,rot=(0,0,-s*.06),bev=.07)
    b.box((0,2.55,0),(2.9,.46,2.5),TR,bev=.1)
    b.box((0,4.2,-.05),(2.6,2.9,2.1),S,bev=.32); 
    for s in(-1,1):
        b.box((s*.62,4.95,1.02),(1.2,.36,.5),TR,rot=(.1,0,s*.36),bev=.09); b.ball((s*.62,4.55,1.04),(.36,.26,.16),EY,'glow',u=12,v=7); b.ball((s*.56,4.53,1.18),(.1,.17,.05),flat(0x1a1020),u=8,v=5)
        b.plate((s*1.42,4.4,-.1),[(0,-1.3),(s*.55,-.5),(s*.42,.3),(s*.75,1.0),(s*.2,1.5),(0,1.1)][::s],.4,AC,bev=.07,sub=None)
        if horn: b.tube([(s*.9,5.5,0),(s*1.35,6.2,.1),(s*1.25,7.2,.35)],[.34,.25,0],TR,'metal',n=8)
    b.lathe((0,4.05,1.0),[(.5,-.1),(.44,.25),(0,.95)],GO,rot=(P2+.42,0,0),n=6,sq=(1,.8),ang=25,sub=None)
    for k in range(5): b.box(((k-2)*.4,3.2,1.02),(.28,.42,.3),flat(0xf4e8cc,.04),bev=.06)
    b.box((0,5.8,0),(2.9,.42,2.4),TR,bev=.1)
    for k in range(5): a=(k-2)*.42; b.plate((math.sin(a)*1.2,6.0+math.cos(a)*.3,-.1),[(-.26,-.3),(.26,-.3),(.2,.6),(0,1.35-abs(k-2)*.16),(-.2,.6)],.24,AC if k%2 else TR,rot=(0,0,-a),bev=.05,sub=None)
def Guardian(b): totem(b,0x8a6a48,0xe0bc84,duo(0x147a80,0x3fd0c0,.5),flat(0x8affe8),duo(0xa8442c,0xe8804c,.45),False)
def Warden(b): totem(b,0x2c2c3c,0x5c5a70,duo(0x8a1c24,0xe04438,.5),flat(0xffb43a),duo(0x8a6024,0xe8b04c,.5),True)
def Pennant(b):
    WD=duo(0x5a341e,0xa86a38,.45,1.6); b.cyl((0,-2.2,0),.3,4.6,WD,'matte',n=9); b.lathe((0,0,0),[(.62,-.1),(.66,.1),(.5,.3),(.26,.45)],GO,n=12); b.tube([(0,.3,0),(.05,2.6,0),(0,4.7,0)],[.17,.14,.12],WD,n=9); b.lathe((0,4.65,0),[(.2,0),(.26,.1),(.12,.22),(.2,.36),(0,.56)],GO,n=10,sub=None); b.tube([(-1.35,4.15,0),(0,4.3,.0),(1.35,4.15,0)],[.09,.12,.09],WD,n=7)
    for s in(-1,1): b.ball((s*1.4,4.14,0),.15,GO,'metal',u=9,v=6)
    CL=lambda p,n: mix(rgb(0x0c5a66),rgb(0x2fc0b4),.45+.5*math.sin(p[0]*3.2)*.4+.5*fbm(p,1.4)); bend=lambda v:(v.x,v.y,v.z+.13*math.sin(v.x*3.2+v.y*1.2)*min(1,-v.y*.6))
    b.plate((0,4.12,.14),[(-1.1,0),(1.1,0),(1.05,-2.3),(.55,-1.95),(0,-2.7),(-.55,-1.95),(-1.05,-2.3)],.07,CL,'matte',bend=bend,sub=.4)
    b.ball((0,3.0,.24),(.34,.28,.1),flat(0xfff0cc),u=12,v=7)
    for x,y in((-.42,.32),(-.15,.52),(.15,.52),(.42,.32)): b.ball((x,3.0+y,.24),(.12,.15,.08),flat(0xfff0cc),u=8,v=6)
def tower(b,BR,TR,w,y0,y1):
    b.box((0,(y0+y1)/2,0),(w,y1-y0,w*.94),BR,'matte',bev=.1,sub=.55)
    for sx in(-1,1):
        for sz in(-1,1): b.box((sx*w*.49,(y0+y1)/2,sz*w*.46),(.42,y1-y0+.1,.42),TR,'matte',bev=.08,sub=.8)
def ClockSpire(b):
    BR=bricks(0x5a3a6a,0x8a5a86,0x2a2036,.42,.8); TR=duo(0xc8a070,0xf0d8a8,.45); RF=lambda p,n: mix(rgb(0x0e4a5a),rgb(0x2fa0a0),.4+.4*n.y+.5*fbm(p,1.2)+(.25 if math.floor(p[1]*2.6)%2 else 0))
    b.box((0,-3.0,0),(6.0,3.2,5.4),duo(0x3a3048,0x6e5c7a,.4),'matte',bev=.25,taper=(.92,.92)); tower(b,BR,TR,4.7,-1.6,8.2)
    for y in(-1.3,3.4,8.1): b.box((0,y,0),(5.3,.42,5.0),TR,'matte',bev=.1)
    for r in range(4):
        a=r*P2; R=Matrix.Rotation(a,3,'Y'); clockface(b,R@Vector((0,6.0,2.36 if r%2==0 else 2.44)),1.45,a); win(b,R@Vector((-1.15,4.1 if r else 4.1,2.3)),.55,.9,a,TR) if r else None
        b.plate(R@Vector((0,8.3,2.3)),[(-2.2,0),(2.2,0),(0,2.4)],.5,TR,'matte',rot=(0,a,0),bev=.07,sub=None); b.ball(R@Vector((0,9.15,2.6)),(.4,.4,.14),flat(0xffcf6a),'glow',rot=(0,a,0),u=12,v=6)
    roof(b,8.3,4.6,4.6,5.2,RF,.5); b.lathe((0,13.2,0),[(.3,0),(.42,.15),(.2,.4),(.14,1.0),(.3,1.2),(0,2.8)],GO,n=10,sub=None)
    for sx in(-1,1):
        for sz in(-1,1): b.lathe((sx*2.35,8.2,sz*2.25),[(.42,0),(.42,1.0),(.56,1.1),(0,2.7)],lambda p,n:RF(p,n) if p[1]>9.25 else TR(p,n),'matte',n=8,ang=25,sub=.8)
    b.box((0,-.6,2.35),(1.5,2.6,.3),duo(0x4a2a20,0x7a4a30),'matte',bev=.06); 
def Foundry(b):
    BR=bricks(0x6a3038,0x9a4a48,0x2a1a24,.4,.75); IR=duo(0x23283a,0x505a78,.42); 
    b.box((0,-3.0,0),(6.0,3.2,4.6),duo(0x2c2c3c,0x565670,.4),'matte',bev=.25,taper=(.94,.94)); b.box((0,1.6,0),(4.9,6.4,4.4),BR,'matte',bev=.12,sub=.55,taper=(.92,.92))
    for y in(-1.3,1.0,4.7): b.box((0,y,0),(5.3,.36,4.8),IR,bev=.08); b.rivets([(x,y,2.42) for x in np.linspace(-2.4,2.4,9)],.08,GO)
    # furnace mouth low on the front, tanks and stacks above
    b.lathe((0,3.0,2.1),[(.0,.05),(1.0,.05),(1.12,.2),(1.0,.36),(.84,.36),(.82,.1)],IR,rot=(P2,0,0),n=18,sub=None); b.cyl((0,3.0,2.22),.82,.06,flat(0xff9a2e,.1),'glow',rot=(P2,0,0),n=16,sub=None)
    for k in(-1,0,1): b.box((k*.42,3.0,2.42),(.1,1.6-.3*abs(k),.1),IR,bev=.02,sub=None)
    b.lathe((0,4.8,0),[(2.1,0),(2.2,.3),(2.1,2.6),(1.6,3.3),(.8,3.6),(.7,4.2)],lambda p,n: rusty(0x4c6a8a,.0,.9)(p,n),n=20,sub=.8); b.tor((0,5.4,0),2.18,.1,GO,n=22); b.tor((0,7.2,0),2.12,.1,GO,n=22)
    for i in range(3): a=P2+(i-1)*.85; win(b,(math.cos(a)*2.14,6.3,math.sin(a)*2.14),.6,.8,-a+P2,GO)
    for x,z,h,r in((-1.6,-1.1,15,.62),(1.5,-1.2,13.2,.56),(.1,.0,11.6,.5)):
        b.lathe((x,0,z),[(r*1.15,4.6),(r,6),(r*.85,h-.9),(r*1.25,h-.7),(r*1.25,h-.2),(r*.95,h),(r*.7,h-.02),(r*.7,h-.4),(0,h-.4)],lambda p,n,h=h: rgb(0xe8a83a)*(1+.1*fbm(p,2)) if h-2.4<p[1]<h-1.7 or p[1]>h-.75 else BR(p,n),'matte',n=12,ang=40,sub=.9); b.cyl((x,h-.32,z),r*.68,.05,flat(0xff8a2a),'glow',n=10,sub=None)
    for s in(-1,1): b.tube([(s*2.3,-1.0,1.4),(s*2.95,1.0,1.4),(s*2.9,4.4,1.0),(s*2.0,5.6,.6)],[.26,.26,.26,.24],rusty(0xc88a3a,-.05),'metal',n=10); b.tor((s*2.93,2.4,1.32),.33,.09,IR,n=12)
def SunTemple(b):
    S=lambda p,n: mix(rgb(0x8a5a34),rgb(0xf0c888),.42+.38*n.y+.7*fbm(p,.7)); D=duo(0x6a3a24,0xb87848,.45); TL=duo(0x147a80,0x3fd0c0,.5)
    for i in range(5):
        w=16.0-i*2.7; y=-1.0+i*2.0; b.box((0,y,0),(w,1.72,w),S,'matte',bev=.16,taper=(.95,.95),sub=1.5); b.box((0,y+.98,0),(w*.97,.3,w*.97),D,'matte',bev=.07,sub=2)
        for r in range(4):
            R=Matrix.Rotation(r*P2,3,'Y')
            for k in range(5-i): x=((k+.5)/(5-i)-.5)*w*.78; 
            for s in(-1,1): b.plate(R@Vector((s*w*.33,y,w*.485)),[(-.5,-.45),(.5,-.45),(.5,.1),(0,.5),(-.5,.1)],.2,TL if i%2 else D,'matte',rot=(-.05,r*P2,0),bev=.03,sub=None)
    for k in range(15): b.box((0,-1.6+k*.66,8.9-k*.44),(3.0,.68,.9),S,'matte',bev=.05,sub=None)
    for s in(-1,1): b.box((s*1.85,3.0,5.7),(.6,1.0,11.4),D,'matte',rot=(math.atan2(.66,.44),0,0),bev=.1,sub=1.5) if False else b.tube([(s*1.85,-1.4,9.2),(s*1.85,3.2,6.2),(s*1.85,7.9,3.0)],[.5,.42,.42],D,n=6); b.lathe((s*1.85,8.1,2.9),[(.4,0),(.6,.4),(.45,.5)],GO,n=8,sub=None); b.lathe((s*1.85,8.5,2.9),[(.35,0),(.4,.3),(0,1.2)],grad(0xff6a1a,0xffe88a,9.6,8.5),'glow',n=8,sub=None)
    b.box((0,9.4,0),(3.9,2.5,3.6),S,'matte',bev=.12,sub=1); b.box((0,9.2,1.85),(1.4,2.0,.2),flat(0x2a1420),'matte',bev=.02); b.box((0,10.8,0),(4.7,.5,4.4),D,'matte',bev=.1)
    b.cyl((0,12.0,.9),1.2,.3,GO,rot=(P2,0,0),n=20); b.cyl((0,12.0,1.08),.72,.12,flat(0xffe07a),'glow',rot=(P2,0,0),n=16,sub=None)
    for i in range(12): a=i/12*TAU; b.lathe((math.cos(a)*1.15,12.0+math.sin(a)*1.0 if False else 12.0+math.sin(a)*1.15,.9),[(.2,0),(0,.62)],GO,rot=(0,0,a-P2),n=4,ang=20,sub=None)
def isle(b,rx,y,dy,top,rock,rz=None,seed=1):
    rz=rz or rx; prof=[(0,y-dy),(rx*.16,y-dy*.86),(rx*.42,y-dy*.55),(rx*.78,y-dy*.24),(rx,y-dy*.06),(rx*1.02,y),(rx*.9,y+.18),(0,y+.3)]
    p=b.lathe((0,0,0),prof,lambda p,n: top(p,n) if p[1]>y-dy*.05 and n.y>-.2 else rock(p,n),'matte',n=20,ang=26,sq=(1,rz/rx),sub=1.0)
    for v in p['bm'].verts:
        if v.co.y<y-.1: k=1+.34*fbm(v.co+Vector((seed,0,0)),.55); v.co.x*=k; v.co.z*=k
def SkyPavilion(b):
    MB=lambda p,n: mix(rgb(0xa8b4dc),rgb(0xffffff),.55+.4*n.y+.5*fbm(p,1)); GR=duo(0x3f9a5a,0xa8e070,.5); RF=lambda p,n: mix(rgb(0x1e5ab0),rgb(0x5cc0f0),.4+.4*n.y+.4*fbm(p,1.1)+(.2 if math.floor(math.atan2(p[2],p[0])*16/TAU)%2 else 0))
    isle(b,5.0,.0,6.4,GR,duo(0x6a5a8a,0xc0a8c8,.45,.7)); b.cyl((0,.45,0),3.7,.4,MB,'matte',n=16); b.cyl((0,.8,0),3.3,.34,MB,'matte',n=16)
    for i in range(8): a=(i+.5)/8*TAU; x,z=math.cos(a)*2.75,math.sin(a)*2.75; b.lathe((x,.95,z),[(.42,0),(.42,.2),(.27,.32),(.23,3.6),(.4,3.8),(.42,4.05)],MB,'matte',n=9,sub=None); b.tor((x,4.62,z),.3,.07,GO,n=10,m=5)
    b.cyl((0,5.2,0),3.35,.5,MB,'matte',n=24); b.tor((0,5.45,0),3.36,.12,GO,n=26); b.lathe((0,5.4,0),[(3.5,0),(3.4,.3),(2.5,1.6),(1.4,2.7),(.6,3.5),(.35,4.2)],RF,'matte',n=32,ang=40,sub=.9); b.lathe((0,9.5,0),[(.36,0),(.5,.15),(.2,.4),(.32,.7),(0,1.9)],GO,n=10,sub=None)
    b.ball((0,2.4,0),.62,grad(0x7ad8ff,0xf0ffff,1.8,3.0),'glow',u=12,v=8); b.lathe((0,1.0,0),[(.7,0),(.5,.3),(.3,.7),(.55,.95)],GO,n=10,sub=None)
    for i in range(9): a=i*.72; b.ball((math.cos(a)*4.25,.35,math.sin(a)*4.25),(.55,.42,.5),duo(0x2f7a4a,0x90d868,.5),u=9,v=6,f=lambda p:1+.3*fbm(p,3)); 
    for i in range(6): a=i*1.1+.3; b.tube([(math.cos(a)*4.9,.05,math.sin(a)*4.9),(math.cos(a)*5.05,-1.0,math.sin(a)*5.0),(math.cos(a)*4.6,-2.0-.5*(i%3),math.sin(a)*4.6)],[.12,.1,.0],GR,n=4,steps=2)
def Chalet(b):
    LG=lambda p,n: mix(rgb(0x5a3020),rgb(0xb06a3c),.45+.7*fbm((p[0]*.4,p[1]*3,p[2]*.4),1.4)+.2*n.y); TR=duo(0x3a2030,0x5c3a48,.45); ST=duo(0x56607e,0x98a8c4,.45)
    b.box((0,-1.2,0),(8.0,1.9,6.2),snowy(ST,.6),'matte',bev=.15,sub=1.2)
    for k in range(8):
        y=.05+k*.5; b.box((0,y,0),(7.2,.5,5.5),LG,'matte',bev=.16,seg=2,sub=1.1)
        for sx in(-1,1):
            for sz in(-1,1): b.cyl((sx*3.55,y,sz*2.95),.24,.7,LG,'matte',rot=(P2,0,0),n=8,sub=None)
    b.plate((0,4.0,2.66),[(-3.5,0),(3.5,0),(0,3.4)],.3,LG,'matte',bev=.03,sub=.8); b.plate((0,4.0,-2.66),[(-3.5,0),(3.5,0),(0,3.4)],.3,LG,'matte',bev=.03,sub=1)
    for s in(-1,1):
        a=math.atan2(3.5,3.6); c=Vector((s*2.15,5.55,0)); b.box(c,(5.9,.26,7.0),TR,'matte',rot=(0,0,-s*a),bev=.05,sub=1.4); 
        q=b.box(c+Vector((s*.22,.28,0)),(5.95,.5,7.1),lambda p,n: mix(rgb(0xb0cdec),rgb(0xffffff),.5+.5*n.y+.3*fbm(p,1)),'matte',rot=(0,0,-s*a),bev=.22,seg=2,sub=.9)
        for v in q['bm'].verts: v.co+=Vector((0,.16*fbm(v.co,.9),0))
        for i in range(9): z=-3.1+i*.78; b.lathe((s*4.22,3.55,z),[(.09,0),(0,-.45-.4*((i*7)%5)/5)],grad(0xeafaff,0x8accf4,3.6,2.9),'crystal',n=5,sub=None)
        win(b,(s*2.15,1.9,2.82),1.25,1.35,0,TR,False); b.box((s*2.15,1.05,3.0),(1.7,.22,.4),snowy(TR,.3),'matte',bev=.06)
        b.tube([(s*3.4,3.95,3.0),(s*1.5,3.6,3.05),(0,3.9,3.05)],[.05]*3,flat(0x2f7a4a),n=5); [b.ball((s*(.5+k*.75),3.62-.0*k,3.12),.1,flat([0xff6a5a,0xffd85a,0x6affd0,0x8ab8ff][k%4]),'glow',u=6,v=5) for k in range(4)]
    b.box((0,1.05,2.86),(1.35,2.5,.2),duo(0x1a6a7a,0x36a8b0,.5),'matte',bev=.05); b.box((0,1.05,2.8),(1.7,2.8,.18),TR,'matte',bev=.05); b.ball((.4,1.0,3.0),.09,GO,'metal',u=8,v=5); win(b,(0,5.3,2.86),.9,1.0,0,TR)
    b.box((-2.2,7.0,-1.2),(1.1,3.2,1.1),snowy(ST,.7),'matte',bev=.1); b.ball((-2.2,8.75,-1.2),(.72,.3,.72),flat(0xffffff,.02),u=12,v=6); b.tor((0,3.0,2.98),.36,.12,duo(0x1f5a3a,0x4a9a5a),'matte',rot=(P2,0,0),n=14,m=6)
    for s in(-1,1): b.ball((s*3.6,-1.6,3.0),(1.4,.55,.9),flat(0xf4faff,.04),u=12,v=6)
def Citadel(b):
    S=lambda p,n: mix(rgb(0x2a1c26),rgb(0x6c4450),.40+.35*n.y+.8*fbm(p,.7)); TR=duo(0x1c1a24,0x40384a,.4); RD=duo(0x8a1420,0xe03a30,.5)
    b.box((0,2.4,0),(12,14,3.2),S,'matte',bev=.2,sub=1.4,taper=(.96,.86)); 
    for k in range(7): b.box((-5.1+k*1.7,9.9,0),(1.0,1.3,3.1),S,'matte',bev=.1); b.lathe((-5.1+k*1.7,10.5,0),[(.28,0),(0,1.2)],TR,n=5,sub=None)
    b.plate((0,-.6,1.62),[(-2.5,-4),(2.5,-4),(2.5,1.6),(1.5,3.6),(0,4.5),(-1.5,3.6),(-2.5,1.6)],.5,TR,bev=.1,sub=None); b.plate((0,-.6,1.86),[(-1.9,-4),(1.9,-4),(1.9,1.4),(1.1,3.0),(0,3.7),(-1.1,3.0),(-1.9,1.4)],.1,grad(0xff4a14,0xffb84a,3,-4),'glow',bev=0,sub=None)
    for k in range(5): b.box(((k-2)*.8,-1.6,1.98),(.16,7.6,.16),TR,bev=.02,sub=None)
    for k in range(3): b.box((0,-3.4+k*2.0,2.0),(3.8,.16,.14),TR,bev=.02,sub=None)
    for s in(-1,1):
        b.lathe((s*8.0,0,0),[(2.4,-4.8),(2.2,-2),(1.9,9.6),(2.35,10.4),(2.4,11.8),(2.0,11.9),(1.9,11.3),(0,11.3)],S,'matte',n=10,ang=28,sub=1.2)
        for i in range(8): a=i/8*TAU; b.lathe((s*8+math.cos(a)*2.2,11.7,math.sin(a)*2.2),[(.3,0),(.2,.6),(0,1.5)],TR,rot=(math.sin(a)*.3,0,-math.cos(a)*.3),n=5,sub=None)
        b.lathe((s*8,11.3,0),[(1.5,0),(1.2,2.0),(.5,4.2),(0,6.3)],RD,'matte',n=8,ang=25,sub=1); 
        for y in(1.5,5.0,8.2): win(b,(s*8,y,2.02+.08*(1 if y<3 else 0)),.6,1.2,0,TR)
        b.tor((s*8,9.7,0),2.2,.16,GO,n=18); bend=lambda v:(v.x,v.y,v.z+.12*math.sin(v.y*1.6+v.x)); b.plate((s*4.2,8.6,1.75),[(-.8,0),(.8,0),(.8,-4.2),(0,-5.2),(-.8,-4.2)],.08,RD,'matte',bend=bend,sub=.7); b.plate((s*4.2,6.6,1.9),[(0,.7),(.5,.2),(.32,-.5),(-.32,-.5),(-.5,.2)],.1,GO,bev=.02,sub=None)
    for i in range(6): x=-4+i*1.6; b.tube([(x,-4.5,1.85),(x+.3,-2.6,1.8),(x-.1,-1.0-.5*(i%2),1.75)],[.12,.08,0],flat(0xff8a1e),'glow',n=4,steps=2) if abs(x)>2.6 else None
def Airship(b):
    C=lambda p,n: mix(rgb(0xb84a28),rgb(0xf0a050),.5+.4*n.y+.3*fbm(p,.8)) if math.floor(math.atan2(p[2],p[1]-.4)/TAU*12+.5)%2 else mix(rgb(0xd8b888),rgb(0xfff0cc),.5+.4*n.y+.3*fbm(p,.8))
    prof=[(0,-7.0),(.9,-6.6),(1.9,-5.2),(2.6,-3),(2.85,-.4),(2.7,2.2),(2.1,4.6),(1.1,6.2),(0,6.8)]; b.lathe((0,.4,0),prof,C,'matte',rot=(0,0,P2),n=24,ang=60,sub=.9)
    for x in(-4.2,-1.4,1.4,4.2): r=np.interp(x,[-6.8,-4.6,-2.2,.4,3,5.2,7],[0,2.1,2.7,2.85,2.6,1.9,0]); b.tor((x,.4,0),r+.03,.1,GO,rot=(0,0,P2),n=24)
    for a in(0,P2,math.pi,-P2): R=Matrix.Rotation(a,3,'X'); c=R@Vector((0,1.9,0)); b.plate(Vector((5.6,.4,0))+c*.7,[(-1.3,-1.0),(1.2,-.9),(1.6,1.3),(.4,1.0)],.16,duo(0x1a6a7a,0x36b0b8,.5),'matte',rot=(a,0,0),bev=.05,sub=None)
    WD=duo(0x5a2c1c,0xb06a38,.45,1.4); b.blob([((0,-4.0,0),(3.2,.85,1.05)),((-2.6,-3.7,0),(1.2,.6,.7))],WD,vox=.18,tris=500); b.box((.2,-3.25,0),(5.6,.22,2.3),GO,bev=.06); b.box((1.4,-2.7,0),(1.9,1.0,1.5),WD,'matte',bev=.08); b.box((1.4,-2.1,0),(2.3,.2,1.9),duo(0x1a6a7a,0x36b0b8),'matte',bev=.05)
    for s in(-1,1):
        for x in(-1.6,-.5,.6,1.7): b.ball((x,-3.9,s*1.0),(.26,.26,.12),flat(0xffe08a),'glow',u=10,v=6); b.tor((x,-3.9,s*1.03),.28,.06,GO,rot=(P2,0,0),n=12,m=5)
        for x in(-2.3,-.6,2.3): b.tube([(x,-3.2,s*1.05),(x*1.05,-1.9,s*1.35)],[.04,.04],WD,n=4,steps=1)
        b.cyl((3.0,-3.4,s*1.5),.3,.9,IRON,rot=(0,0,P2),n=10); [b.box((3.5,-3.4,s*1.5),(.08,2.2,.3),WD,'matte',rot=(k*TAU/3,.3,0),bev=.02,sub=None) for k in range(3)]
def EmberQuartz(b):
    RK=duo(0x1c1216,0x54363a,.42,.9); b.rock((0,-.5,0),(3.6,1.1,1.7),RK,n=30,seed=1); b.rock((-2.2,-.1,.7),(1.2,.8,.9),RK,n=18,seed=2); b.rock((2.5,-.2,-.4),(1.4,.9,1.1),RK,n=18,seed=3)
    L=[(0,0,0,7.2,.85),(-.9,.4,-.30,5.4,.62),(1.1,.3,.34,5.8,.66),(-1.9,-.3,-.6,4.2,.5),(2.2,-.2,.62,4.0,.55),(.4,.9,.12,3.4,.44),(-2.7,.5,-.9,2.5,.36),(3.0,.4,.95,2.6,.38),(1.5,1.0,.4,2.3,.32)]
    for i,(x,z,l,h,r) in enumerate(L): b.crystal((x,-.3,z),(l,1,z*.18),h,r,(lambda h,i: lambda p,n: mix(mix(rgb(0xffd25a),rgb(0xe8401a),p[1]/(h*.45)),rgb(0x3a1420 if i%2 else 0x5a1a1c),(p[1]-h*.35)/(h*.5)))(h,i),tw=i*.7,n=6); b.cyl((x*1.03,.32,z+.2),r*.95,.05,flat(0xffb03a),'glow',n=8,sub=None)
def CinderRock(b):
    RK=lambda p,n: mix(mix(rgb(0x1e1418),rgb(0x6a4240),.38+.42*n.y+.8*fbm(p,.6)),rgb(0x8a3018),max(0,.35-p[1]*.08)*.8)
    for i,(x,y,z,w,h,d) in enumerate([(0,2.0,0,1.5,4.2,1.35),(-1.5,.6,.4,1.2,2.6,1.1),(1.2,.5,.6,1.1,2.4,1.1),(.5,.6,-1.3,1.3,2.8,1.1),(-.9,-.4,-1.2,1.3,1.6,1.2),(.1,-.7,1.5,1.7,1.2,1.0)]): b.rock((x,y,z),(w,h,d),RK,n=22,seed=i+4,rot=(.06*i,.7*i,.05*(i-2)))
    for a,r in((.4,1.35),(1.9,1.4),(3.6,1.45),(5.1,1.4)): b.tube([(math.cos(a)*r*1.18,-1.0,math.sin(a)*r*1.18),(math.cos(a+.18)*r*1.12,.6,math.sin(a+.18)*r*1.1),(math.cos(a-.1)*r*1.05,2.0,math.sin(a-.1)*r),(math.cos(a+.1)*r*.88,3.6,math.sin(a+.1)*r*.84)],[.2,.15,.12,.0],flat(0xff7a1e,.2),'glow',n=5,steps=3)
    for a in(1.1,2.8,4.4): b.ball((math.cos(a)*2.0,-.9,math.sin(a)*1.9),(.55,.16,.4),flat(0xffa63a),'glow',u=9,v=5)
PIECES=[EmberQuartz,CinderRock,Quartz,Glowcaps,SnowFirs,Snowdrift,SeaGlass,Willow,Lanterns,StreetLight,Guardian,Warden,Pennant,ClockSpire,Foundry,SunTemple,SkyPavilion,Chalet,Citadel,Airship]
OUT='/home/claude/rumble-run/assets/models/worlds/scenery.glb'
def bake(b,rays=16,aod=2.6):
    """same shading as Boss.save, merged into one buffer"""
    tmp='/tmp/%s.glb'%b.name; b.save(tmp,rays=rays,aod=aod); d=open(tmp,'rb').read(); l=struct.unpack('<I',d[12:16])[0]; j=json.loads(d[20:20+l]); B=d[28+l:]; V,N,C,G,I=[],[],[],[],[]; o=0
    def rd(a,t,k): a=j['accessors'][a]; v=j['bufferViews'][a['bufferView']]; return np.frombuffer(B,t,a['count']*k,v['byteOffset']).reshape(-1,k)
    for p in j['meshes'][0]['primitives']:
        q=p['attributes']; v=rd(q['POSITION'],'f4',3); V.append(v); N.append(rd(q['NORMAL'],'f4',3)); C.append(rd(q['COLOR_0'],'u2',4)); g=j['materials'][p['material']]['name']; G.append(np.full((len(v),4),{'Boss_glow':255,'Boss_crystal':70}.get(g,0),'u1')); a=j['accessors'][p['indices']]; I.append(rd(p['indices'],'u2' if a['componentType']==5123 else 'u4',1).astype('u4')+o); o+=len(v)
    return np.vstack(V),np.vstack(N),np.vstack(C),np.vstack(G),np.vstack(I).reshape(-1)
def write(path,items):
    blob=bytearray(); views=[];acc=[];meshes=[];nodes=[]
    def put(a,tg,ct,ty,mm=False,norm=False,stride=0):
        blob.extend(b'\0'*(-len(blob)%4)); views.append(dict(buffer=0,byteOffset=len(blob),byteLength=a.nbytes,target=tg)); 
        if stride: views[-1]['byteStride']=stride
        blob.extend(a.tobytes()); d=dict(bufferView=len(views)-1,componentType=ct,count=len(a),type=ty)
        if mm: d['min']=a.min(0).tolist(); d['max']=a.max(0).tolist()
        if norm: d['normalized']=True
        acc.append(d); return len(acc)-1
    for n,(V,N,C,G,I) in items:
        S=np.sqrt(C/65535.) # stored as sqrt(linear) in 8 bits, squared again on load: no banding in the shadows
        C8=(S*255).round().astype('u1'); C8[:,3]=G[:,0]; N8=np.hstack([(N*127).round().astype('i1'),np.zeros((len(N),1),'i1')])
        a=dict(POSITION=put(V.astype('f4'),34962,5126,'VEC3',True),NORMAL=put(N.astype('f4'),34962,5126,'VEC3'),COLOR_0=put(C8,34962,5121,'VEC4',norm=True)); i=I.astype('u4' if len(V)>65535 else 'u2')
        meshes.append(dict(name=n,primitives=[dict(attributes=a,indices=put(i,34963,5125 if len(V)>65535 else 5123,'SCALAR'),material=0)])); nodes.append(dict(name=n,mesh=len(meshes)-1)); print('%-12s tris %5d'%(n,len(I)//3),V.min(0).round(1),V.max(0).round(1))
    j=dict(asset=dict(version='2.0'),scene=0,scenes=[dict(nodes=list(range(len(nodes))))],nodes=nodes,meshes=meshes,materials=[dict(name='World',pbrMetallicRoughness=dict(metallicFactor=0,roughnessFactor=.8))],accessors=acc,bufferViews=views,buffers=[dict(byteLength=len(blob))])
    J=json.dumps(j,separators=(',',':')).encode(); J+=b' '*(-len(J)%4); blob.extend(b'\0'*(-len(blob)%4)); open(path,'wb').write(struct.pack('<III',0x46546C67,2,28+len(J)+len(blob))+struct.pack('<II',len(J),0x4E4F534A)+J+struct.pack('<II',len(blob),0x4E4942)+bytes(blob)); print(path,(len(J)+len(blob))//1024,'KB')
if __name__=='__main__':
    want=sys.argv[1:]; items=[]
    for f in PIECES:
        if want and f.__name__ not in want: continue
        reset(); random.seed(3); b=Boss(f.__name__); b.node('m'); f(b); items.append((f.__name__,bake(b)))
    write(OUT if not want else '/tmp/part.glb',items)
