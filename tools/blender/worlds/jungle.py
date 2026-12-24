"""World 1 set: same names, pivots and footprints as the pieces it replaces. python jungle.py"""
from scenery import *
import scenery
def leaf(b,base,d,up,L,W,paint,droop=.5,segs=5,fold=.22,nrm=None,mat='matte'):
    """one arching, V-folded, pointed leaf. d = way it grows (horizontal), up = how steeply it starts"""
    base=Vector(base); d=Vector(d).normalized(); side=d.cross(Vector((0,1,0))).normalized(); bm=bmesh.new(); P=[];p=base.copy(); a=math.atan(up)
    prof={5:[.34,.86,1.0,.80,.46,0],4:[.36,.95,1.0,.62,0],3:[.4,1.0,.7,0]}[segs]
    for i in range(segs+1):
        t=i/segs; P.append((p.copy(),a)); a-=droop*(1.0/segs)*(1+1.4*t); p=p+(d*math.cos(a)+Vector((0,1,0))*math.sin(a))*L/segs
    rows=[]
    for i,(p,a) in enumerate(P):
        w=W*prof[i]*.5; n=(Vector((0,1,0))*math.cos(a)-d*math.sin(a)); 
        rows.append([bm.verts.new(p)] if w<1e-4 else [bm.verts.new(p+side*w+n*w*fold*2),bm.verts.new(p),bm.verts.new(p-side*w+n*w*fold*2)])
    fs=[]
    for A,B in zip(rows,rows[1:]):
        if len(B)==1: fs+=[bm.faces.new((A[0],A[1],B[0])),bm.faces.new((A[1],A[2],B[0]))]
        else: fs+=[bm.faces.new((A[0],A[1],B[1],B[0])),bm.faces.new((A[1],A[2],B[2],B[1]))]
    r=bmesh.ops.duplicate(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:]); nf=[g for g in r['geom'] if isinstance(g,bmesh.types.BMFace)]
    bm.normal_update()
    if sum((f.normal.y for f in fs))<0: bmesh.ops.reverse_faces(bm,faces=fs)
    else: bmesh.ops.reverse_faces(bm,faces=nf)
    for v in set(v for f in nf for v in f.verts): v.co.y-=.012
    q=dict(bm=bm,paint=paint,mat=mat,ang=1.0,node=b.cur,nrm=nrm); bmesh.ops.triangulate(bm,faces=bm.faces[:]); b.parts.append(q)
def lf(c0,c1,c2,base,L):
    A,B,T=rgb(c0),rgb(c1),rgb(c2); base=Vector(base)
    def f(p,n):
        t=min(1,(Vector(p)-base).length/L); return mix(mix(A,B,t*1.25),T,(t-.72)*2.2)*(1.05 if n.y>0 else .72)*(1+.16*fbm(p,2.2))
    return f
ROCK=lambda p,n: mix(rgb(0x4a5560),rgb(0xa8aca0),.40+.42*n.y+.85*fbm(p,1.0))
def mossy(base,k=.42):
    M0,M1=rgb(0x2f7a28),rgb(0x9ad23c); return lambda p,n: mix(np.array(base(p,n)),mix(M0,M1,.35+.5*n.y+.9*fbm(p,2.0)),(n.y-k+.65*fbm(p,1.5))*6)
def Guardian(b):
    totem(b,0x7c7a6a,0xd8ceac,duo(0x1a7c78,0x52d8c0,.5),flat(0xffd45a),duo(0xa8582c,0xf0a050,.45),False)
    for p in b.parts:
        if p['mat']!='glow': p['paint']=mossy(p['paint'],.74)
    for i in range(9): a=i*2.39996; x,z=math.cos(a)*1.35,math.sin(a)*1.1; y=[2.8,6.05,-.2][i%3]; b.ball((x*.92,y,z*.92),(.5,.17,.45),mossy(ROCK,-1),u=9,v=6,f=lambda p:1+.3*fbm(p,3))
    for x,z,y,l in((-1.3,1.05,2.7,1.5),(1.2,1.0,2.7,1.1),(-1.42,-.2,6.0,1.9),(1.42,.3,6.0,1.6),(.7,1.12,6.0,.8)): 
        b.tube([(x,y,z),(x*1.06,y-l*.5,z*1.08),(x*1.02,y-l,z*1.05)],[.05,.045,.02],duo(0x2f7a28,0x6ab83a),n=4,steps=2)
        for k in range(4): yy=y-l*(.2+.25*k); leaf(b,(x*1.05,yy,z*1.07),(x*(1 if k%2 else .3),0,z*(.3 if k%2 else 1)),-.2,.34,.22,lf(0x2f8a28,0x7ccc3a,0xb8e858,(x*1.05,yy,z*1.07),.34),.6,3)
def Bromeliad(b):
    q=random.Random(4)
    for cx,cz,s in((0,0,1.0),(-1.35,.1,.66),(1.4,-.05,.70)):
        for r,(k,up,L,W,dr) in enumerate(((7,.55,2.0,.46,1.5),(7,1.25,2.35,.44,1.15),(5,3.0,2.5,.36,.62))):
            for i in range(k):
                a=(i+.5*r)/k*TAU+q.uniform(-.2,.2); l=L*s*q.uniform(.85,1.12); d=(math.cos(a),0,math.sin(a)*.42); c=[(0x0f5a34,0x2fa04a,0x8ed850),(0x146a3c,0x46b84a,0xb4e45c),(0x0f6a54,0x2cb088,0x98ecb0)][(i+r)%3]
                leaf(b,(cx,-.3,cz),d,up,l,W*s*1.15,lf(*c,(cx,-.3,cz),l),dr)
        if cx<1:
            y=1.35*s; b.tube([(cx,-.2,cz),(cx,y,cz)],[.07*s,.05*s],duo(0x2f7a28,0x6ab83a),n=5,steps=1)
            for t in range(3):
                for i in range(6): a=i/6*TAU+t*.5; leaf(b,(cx,y+t*.26*s-.1,cz),(math.cos(a),0,math.sin(a)),.9+.6*t,(.62-.14*t)*s,.24*s,lf(0xc01c50,0xff4a78,0xffc05a,(cx,y+t*.26*s,cz),.6*s),.8,3)
def Heliconia(b):
    q=random.Random(6)
    for i in range(9): a=i/9*TAU+q.uniform(-.2,.2); l=q.uniform(1.2,1.75); leaf(b,(0,-.1,0),(math.cos(a),0,math.sin(a)),q.uniform(.9,2.4),l,.40,lf(0x14643a,0x3cae48,0xa8e258,(0,-.1,0),l),1.2)
    for x,z,h,l in((.1,.1,2.2,.25),(-.35,.2,1.7,-.3),(.4,-.2,1.5,.35)):
        b.tube([(x*.4,-.1,z*.4),(x,h*.6,z),(x+l,h,z)],[.05,.045,.03],duo(0x3a8a30,0x8acc48),n=5,steps=3)
        for k in range(5): s=1 if k%2 else -1; t=.62+.085*k; y=h*t; p=(x+l*(t-.6)*2.4,y,z); leaf(b,p,(s,0,.25),1.0,.52-.05*k,.20,lf(0xd01c30,0xff5a2c,0xffe04a,p,.5),-.5,3,fold=.5)
def Orchard(b):
    BK=lambda p,n: mix(rgb(0x4a2c1c),rgb(0xb07a48),.36+.35*n.y+1.0*fbm((p[0]*2.2,p[1]*.5,p[2]*2.2),1.5)); q=random.Random(12)
    b.blob([[((0,-2.6,0),1.25),((.2,1.0,0),.86),((-.1,4.0,0),.74),((.2,6.6,0),.82)]]+[[((0,-.9,0),.62),((math.cos(a)*1.9,-2.2,math.sin(a)*1.6),.40),((math.cos(a+.2)*2.9,-3.0,math.sin(a+.2)*2.5),.22)] for a in np.linspace(.3,TAU+.3,7)[:-1]]+[[((.1,5.2,0),.58),((x*.6,6.9,z*.6),.42),((x,8.2,z),.28)] for x,z in((-4.2,.4),(4.2,-.3),(1.6,2.2),(-1.4,-2.2))],BK,vox=.24,smooth=3,tris=1100,rough=.16,rs=1.4)
    LF=lambda p,n: mix(mix(rgb(0x145a2c),rgb(0x4aac34),.34+.55*n.y+.8*fbm(p,.7)),rgb(0xc4ec50),(n.y-.30+.8*fbm(p,1.3))*1.15)
    CL=[(0,10.0,0,3.4,2.0),(-4.4,8.8,.4,2.8,1.65),(4.4,8.9,-.2,2.8,1.65),(1.9,8.7,2.1,2.5,1.5),(-1.7,8.6,-2.1,2.5,1.5),(-2.4,9.5,1.6,2.2,1.4),(2.6,9.7,-1.7,2.2,1.4)]
    for k,(x,y,z,r,h) in enumerate(CL):
        b.ball((x,y,z),(r*.94,h*.94,min(r,2.6)*.94),lambda p,n: np.array(LF(p,n))*.80,u=12,v=7,f=lambda p,k=k:.93+.26*fbm(p+Vector((k*3,0,k)),2.4))
        for i in range(44):
            yy=1-1.6*(i+.5)/44; a=i*2.39996+k; s=math.sqrt(max(0,1-yy*yy)); d=Vector((math.cos(a)*s,yy,math.sin(a)*s)); p=Vector((x+d.x*r*.9,y+d.y*h*.9,z+d.z*min(r,2.6)*.9)); l=q.uniform(1.15,1.75)
            c=lambda p2,n2,dd=d,pp=p,l=l: np.array(LF(pp,Vector((dd.x*.4,dd.y,dd.z*.4))))*(.80+.5*min(1,(Vector(p2)-pp).length/l))
            leaf(b,p,(d.x+q.uniform(-.3,.3),0,d.z+q.uniform(-.3,.3)+.01),d.y*.9,l,l*.60,c,1.1,4,fold=.20,nrm=lambda v,o=Vector((x,y-.6,z)): (Vector(v)-o).normalized())
    for x,z,y,l in((-4.8,1.2,7.9,2.4),(4.9,.6,7.9,1.9),(2.4,3.0,7.6,2.7),(-3.0,-1.8,7.7,1.7),(5.2,-1.3,7.9,2.5)):
        b.tube([(x,y,z),(x+.1,y-l*.5,z),(x,y-l,z)],[.06,.05,.03],duo(0x2f7a28,0x6ab83a),n=4,steps=2)
        for k in range(5): p=(x,y-l*(.15+.18*k),z); a=k*2.2; leaf(b,p,(math.cos(a),0,math.sin(a)),-.1,.5,.3,lf(0x2f8a28,0x7ccc3a,0xb8e858,p,.5),.7,3)
        b.ball((x,y-l-.16,z),(.24,.26,.24),grad(0xff7a1c,0xffd84a,y-l-.4,y-l+.05),u=9,v=7)
def Outcrop(b):
    R=mossy(ROCK,.45)
    for i,(x,y,z,w,h,d) in enumerate([(0,.42,0,.72,.62,.70),(-.55,.22,.28,.44,.42,.46),(.62,.24,-.2,.50,.46,.52),(.25,.14,.62,.42,.30,.36),(-.32,.18,-.58,.46,.36,.44)]): b.rock((x,y,z),(w,h,d),R,n=24,seed=i+2,bev=.03,rot=(.1*i,.9*i,.06*(i-2)))
    for i in range(12): a=i*2.39996; p=(math.cos(a)*.95,.02,math.sin(a)*.95); leaf(b,p,(math.cos(a+.6),0,math.sin(a+.6)),1.6,.42,.12,lf(0x1c7030,0x5cbc3c,0xc0ea58,p,.42),1.1,3)
def Basalt(b):
    R=mossy(lambda p,n: mix(rgb(0x3c4658),rgb(0x8e9aa4),.40+.42*n.y+.8*fbm(p,1.1)),.6)
    for i,(x,z,h,r) in enumerate([(0,0,1.02,.42),(-.52,.12,.78,.36),(.5,.18,.86,.38),(.12,-.55,.70,.38),(-.42,-.48,.52,.34),(.62,-.42,.46,.32),(.1,.6,.50,.36),(-.55,.66,.30,.30)]): b.lathe((x,0,z),[(r*1.04,-.04),(r,h-.06),(r*.86,h),(0,h+.02)],R,'matte',n=6,ang=12,rot=(0,i*.4,.03*(i-3)),sub=None)
    for i in range(8): a=i*2.39996; p=(math.cos(a)*.98,.02,math.sin(a)*.98); leaf(b,p,(math.cos(a+.6),0,math.sin(a+.6)),1.6,.42,.12,lf(0x1c7030,0x5cbc3c,0xc0ea58,p,.42),1.1,3)
if __name__=='__main__':
    items=[]
    for n,f in(('Guardian',Guardian),('Bromeliad',Bromeliad),('Heliconia',Heliconia),('Orchard',Orchard),('Outcrop',Outcrop),('Basalt',Basalt),('Pennant',Pennant)):
        reset(); random.seed(3); b=Boss(n); b.node('m'); f(b); items.append((n,bake(b,14,2.2)))
    write('/home/claude/rumble-run/assets/models/worlds/jungle.glb',items)
