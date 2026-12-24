"""A painted 3D horizon ring per world. The camera always stands in the middle, so light and haze are baked, faces that point away
are dropped and the rest are sorted far to near: one draw call, no depth, no lights. alpha = how much haze covers the vertex."""
import sys; from scenery import *
def ring(R,k,seed,jit=.35):
    q=random.Random(seed); return [((i+q.uniform(-jit,jit))/k*TAU,R*q.uniform(.94,1.06),q) for i in range(k)]
def at(a,r): return math.cos(a)*r,math.sin(a)*r
def face(a): return -a-P2        # yaw that turns +z toward the middle
def V3(a,r,y,dx=0,dz=0): # local offset: dx along the ring, dz toward the middle
    x,z=at(a,r); return (x-math.sin(a)*dx-math.cos(a)*dz,y,z+math.cos(a)*dx-math.sin(a)*dz)
def mount(b,a,r,w,h,paint,seed,base=-14,rug=.34,n=11):
    """faceted mountain"""
    q=random.Random(seed); bm=bmesh.new(); rows=[]
    for t,k in((0,1),(.28,.74),(.55,.46),(.80,.20)):
        rows.append([bm.verts.new((math.cos(i/n*TAU+t)*w*k*q.uniform(1-rug,1+rug),base+(h-base)*(t+q.uniform(-.06,.06)*(t>0)),math.sin(i/n*TAU+t)*w*.75*k*q.uniform(1-rug,1+rug))) for i in range(n)])
    ap=bm.verts.new((w*q.uniform(-.08,.08),h,0))
    for A,B in zip(rows,rows[1:]):
        for i in range(n): j=(i+1)%n; bm.faces.new((A[i],A[j],B[j])); bm.faces.new((A[i],B[j],B[i]))
    for i in range(n): bm.faces.new((rows[-1][i],rows[-1][(i+1)%n],ap))
    b._xf(bm,V3(a,r,0),(0,face(a),0)); return b._add(bm,paint,'matte',1,sub=max(6,w*.16))
def snowcap(c0,c1,y0,y1): A,B=rgb(c0),rgb(c1); return lambda p,n: mix(mix(A,B,.4+.5*n.y+.6*fbm(p,.05)),rgb(0xffffff)*(.86+.14*n.y),((p[1]-y0)/(y1-y0)+.7*fbm(p,.12)+(n.y-.45)*.6)*4)
def lavaveins(c0,c1,s=.09): A,B=rgb(c0),rgb(c1); return lambda p,n: mix(mix(A,B,.35+.5*n.y+.6*fbm(p,.06)),rgb(0xff7a1e),(.10-abs(fbm(p,s)))*9*(p[1]>-6))
def dunes(b,R,h,c0,c1,k=16,seed=1):
    for a,r,q in ring(R,k,seed): b.ball(V3(a,r,-12),(R*.42*q.uniform(.7,1.2),h*q.uniform(.7,1.25)+12,R*.12),duo(c0,c1,.4,.03,.5),rot=(0,face(a),0),u=16,v=8)
def temple(b):
    S=lambda p,n: mix(rgb(0x9a5a34),rgb(0xf6cc8c),.42+.4*n.y+.5*fbm(p,.08)); D=duo(0x7a3f26,0xc88450,.45,.08)
    def mesa(a,r,w,h,q): b.lathe(V3(a,r,-14),[(w*1.5,0),(w*1.12,h*.35+14*.6),(w*.98,h*.6+8),(w,h*.62+9),(w*.9,h+13),(w*.84,h+14),(0,h+14)],lambda p,n: np.array(S(p,n))*(1+.10*math.sin(p[1]*1.3+2*fbm(p,.05))),n=13,ang=14,sq=(1,.7),rot=(0,q.uniform(0,6),0),sub=4)
    for a,r,q in ring(300,13,1): mesa(a,r,q.uniform(16,32),q.uniform(18,44),q)
    dunes(b,250,9,0xb87848,0xf8d8a0,15,2)
    for i,(a,r,q) in enumerate(ring(215,9,3)):
        w=q.uniform(17,30)
        for t in range(6): b.box(V3(a,r,-7+t*w*.21+w*.1),(w*2*(1-t*.155),w*.2,w*2*(1-t*.155)),S,rot=(0,face(a)+.35*(i%2),0),bev=w*.012,sub=5); b.box(V3(a,r,-7+t*w*.21+w*.205),(w*2.03*(1-t*.155),w*.035,w*2.03*(1-t*.155)),D,rot=(0,face(a)+.35*(i%2),0),bev=0,sub=None)
        b.box(V3(a,r,-7+6*w*.21+w*.12),(w*.42,w*.26,w*.42),D,rot=(0,face(a)+.35*(i%2),0),bev=0); b.ball(V3(a,r,-7+6*w*.21+w*.36,0,0),w*.11,flat(0xffe48a),'glow',u=10,v=7)
    for i,(a,r,q) in enumerate(ring(182,22,4)):
        h=q.uniform(15,30)
        if i%3==0: b.box(V3(a,r,h/2-9),(3.4,h+4,3.4),S,rot=(0,face(a)+.6,0),bev=.3,taper=(.62,.62),sub=5); b.lathe(V3(a,r,h-7),[(1.6,0),(0,3.2)],flat(0xffe08a),n=4,sub=None)
        elif i%3==1:
            for k in range(4): b.cyl(V3(a,r,h*.25-9,(k-1.5)*6),1.4,h*.8*(1 if k!=2 else .6),S,n=8,bev=.2,sub=5)
            b.box(V3(a,r,h*.66-8,-3.4),(13,2.0,4),D,rot=(0,face(a),0),bev=.2)
        else: b.rock(V3(a,r,-6),(q.uniform(7,13),q.uniform(8,15),7),S,n=16,seed=i,bev=0)
    dunes(b,150,5.5,0xc88a54,0xffe0a8,17,5)
def factory(b):
    A=duo(0x2a2c40,0x5c6078,.42,.08); B=duo(0x5a2c34,0x9a5048,.42,.1); Y=flat(0xe8a83a,.06)
    for i,(a,r,q) in enumerate(ring(295,34,1)): w=q.uniform(10,22); h=q.uniform(12,40); b.box(V3(a,r,h/2-14),(w,h+14,10),A,rot=(0,face(a),0),bev=0,sub=9); b.cyl(V3(a,r,h+4,w*.25),1.7,q.uniform(18,34),A,n=8,sub=None)
    def lit(a,r,w,h,n,m,dz,q):
        for x in range(n):
            for y in range(m):
                if q.random()<.62: b.box(V3(a,r,2+y*(h/m),(x-(n-1)/2)*w/n,dz),(w/n*.5,h/m*.45,.3),flat(0xffb84a,.2),'glow',rot=(0,face(a),0),bev=0,sub=None)
    for i,(a,r,q) in enumerate(ring(226,17,2)):
        if i%3==0: # cooling tower
            h=q.uniform(30,46); b.lathe(V3(a,r,-12),[(12,0),(8.6,h*.45),(7.6,h*.72),(8.4,h),(7.4,h),(7,h*.9),(0,h*.9)],A,n=18,sub=6); [b.lathe(V3(a,r,-12+h*t),[(7.75+(1-t)*3.4,0),(7.75+(1-t)*3.4,1.6)],Y,n=18,sub=None) for t in(.62,.8)]
        elif i%3==1:
            w=q.uniform(22,30); h=q.uniform(16,24); b.box(V3(a,r,h/2-10),(w,h+8,12),B,rot=(0,face(a),0),bev=.4,sub=5); lit(a,r,w,h*.7,6,3,6.1,q)
            for k in range(3): b.lathe(V3(a,r,h-2,(k-1)*w*.32,-1),[(2.2,0),(1.7,20+k*7),(2.3,21+k*7),(2.3,23+k*7),(0,23+k*7)],B,n=9,sub=6); b.lathe(V3(a,r,h-2,(k-1)*w*.32,-1),[(2.05,15+k*7),(2.0,17+k*7)],Y,n=9,sub=None)
        else:
            for k in range(3): b.lathe(V3(a,r,-12,(k-1)*13),[(6,0),(6,18+k*3),(4.4,22+k*3),(0,24+k*3)],A,n=14,sub=5); b.tor(V3(a,r,2+k,(k-1)*13),6.05,.5,Y,n=16,m=4)
    for i,(a,r,q) in enumerate(ring(172,18,3)):
        if i%3==0: # crane
            h=q.uniform(26,36); b.box(V3(a,r,h/2-10),(2.2,h+8,2.2),Y,rot=(0,face(a),0),bev=0); b.box(V3(a,r,h,7),(30,1.6,1.6),Y,rot=(0,face(a),0),bev=0); b.box(V3(a,r,h-6,17),(.4,12,.4),A,bev=0); b.box(V3(a,r,h-13,17),(4,3.4,3),B,rot=(0,face(a),0),bev=.2); b.box(V3(a,r,h+2.5,0),(3,5,3),A,rot=(0,face(a),0),bev=0)
        else: w=q.uniform(14,22); h=q.uniform(7,14); b.box(V3(a,r,h/2-9),(w,h+8,9),A if i%2 else B,rot=(0,face(a),0),bev=.3,sub=5); lit(a,r,w,h*.6,5,2,4.6,q); [b.plate(V3(a,r,h-1,(k-1)*w/3),[(-w/6,0),(w/6,0),(w/6,3.4)],8,A,rot=(0,face(a),0),bev=0,sub=None) for k in range(3)]
def sky(b):
    MB=duo(0xb4c0e4,0xffffff,.55,.1); GR=duo(0x4aa070,0xb8e888,.5,.1); RK=duo(0x7a6ea4,0xc8b4d8,.45,.08); RF=duo(0x2a6ac0,0x6accf4,.45,.1); CL=lambda p,n: mix(rgb(0xb8caf0),rgb(0xffffff),.55+.55*n.y)
    def isl(a,r,y,w,q,city):
        C=Vector(V3(a,r,y)); p=b.lathe(C,[(0,-w*1.25),(w*.18,-w*1.0),(w*.45,-w*.62),(w*.82,-w*.24),(w,-.4),(w*.95,1.0),(w*.6,1.8),(0,2.2)],lambda p,n:GR(p,n) if n.y>.3 and p[1]>y-1 else RK(p,n),n=13,ang=18,sub=w*.5)
        for v in p['bm'].verts:
            if v.co.y<y-.8: k=1+.4*fbm(v.co,.09); v.co.x=C.x+(v.co.x-C.x)*k; v.co.z=C.z+(v.co.z-C.z)*k
        if city:
            for k in range(5): dx=(k-2)*w*.32; h=w*(.95-.2*abs(k-2)); b.cyl(Vector(V3(a,r,y+h/2+1,dx)),w*.12,h,MB,n=9,bev=.1); b.lathe(V3(a,r,y+h+1,dx),[(w*.17,0),(w*.09,w*.2),(0,w*.5)],RF,n=9,sub=None)
        else:
            for k in range(3): mount(b,a,r,w*.36,y+w*q.uniform(.5,.9),lambda p,n: mix(RK(p,n),rgb(0xffffff),(p[1]-y-w*.4)/w*5),int(a*90)+k,base=y,n=7) if k==1 else b.ball(V3(a,r,y+w*.16,(k-1)*w*.5),(w*.2,w*.2,w*.2),GR,u=8,v=6)
        return C
    for i,(a,r,q) in enumerate(ring(290,12,1)): isl(a,r,q.uniform(2,42),q.uniform(11,19),q,i%3==0)
    for i,(a,r,q) in enumerate(ring(215,9,2)): isl(a,r,q.uniform(-4,34),q.uniform(13,21),q,i%2==0)
    for R,k,h,y in((250,24,17,-22),(185,22,13,-23)):   # cloud sea
        for i,(a,r,q) in enumerate(ring(R,k,R)):
            for j in range(4): s=h*q.uniform(.6,1.1); b.ball(V3(a,r-j*3,y+q.uniform(-2,5),(j-1.5)*h*1.1),(s*1.6,s,s),CL,u=12,v=8,f=lambda p,j=j,i=i:1+.16*fbm(p+Vector((i,j,0)),2.2))
def core(b):
    V=lavaveins(0x1e1016,0x5a302c)
    for i,(a,r,q) in enumerate(ring(295,17,1)): mount(b,a,r,q.uniform(26,40),q.uniform(26,56),V,i)
    for i,(a,r,q) in enumerate(ring(235,5,2)): # volcanoes with a lit crater and lava rivers
        w=q.uniform(36,46); h=q.uniform(44,58); p=b.lathe(V3(a,r,-14),[(w*1.25,0),(w*.72,h*.42),(w*.42,h*.8),(w*.26,h*1.15),(w*.2,h*1.17),(w*.15,h*1.08),(0,h*1.05)],lavaveins(0x24121a,0x64342e,.05),n=18,ang=12,sub=6)
        b.cyl(V3(a,r,h*1.09-14),w*.17,.6,flat(0xffc84a),'glow',n=14,sub=None)
        for k in(-1,0,1): b.tube([V3(a,r,h*1.17-14,k*w*.12,w*.2),V3(a,r,h*.8-13,k*w*.18+2,w*.44),V3(a,r,h*.42-13,k*w*.34,w*.75),V3(a,r,-10,k*w*.5+3,w*1.2)],[1.6,1.3,1.8,2.6],grad(0xff5a14,0xffd05a,-10,h),'glow',n=5,steps=4)
    BZ=duo(0x201620,0x54383c,.4,.1)
    for i,(a,r,q) in enumerate(ring(175,26,3)):
        for k in range(5): h=q.uniform(8,26); b.lathe(V3(a,r+k%2*3,-10,(k-2)*4.4),[(2.9,0),(2.7,h+9),(0,h+10)],BZ,n=6,ang=15,sub=7)
        if i%2==0: b.box(V3(a,r,-7,0,5),(24,3.2,1),flat(0xff7a1e,.25),'glow',rot=(0,face(a),0),bev=0,sub=4)
def crystal(b):
    RK=duo(0x1c1c48,0x4c4a92,.42,.06); C=[(0x3040b8,0x9ae8ff),(0x5a2ac0,0xe6a8ff),(0x147aa8,0x98fff0)]
    for i,(a,r,q) in enumerate(ring(300,16,1)): mount(b,a,r,q.uniform(26,42),q.uniform(20,42),RK,i)
    for i,(a,r,q) in enumerate(ring(232,13,2)):
        b.rock(V3(a,r,-9),(24,10,12),RK,n=20,seed=i,bev=0)
        for k in range(7): d=(k-3); h=(46-abs(d)*8)*q.uniform(.7,1.15); c=C[(i+k)%3]; v=Vector((-math.sin(a)*d*.22,1,math.cos(a)*d*.22)); b.crystal(V3(a,r,-6,d*4.6,q.uniform(-4,4)),v,h,q.uniform(2.8,5.2),grad(c[0],c[1],-6,h*.85),tw=k)
    for i,(a,r,q) in enumerate(ring(176,20,3)):
        if i%2: 
            for k in range(4): c=C[(i+k)%3]; h=q.uniform(9,20); b.crystal(V3(a,r,-7,(k-1.5)*4),Vector((-math.sin(a)*(k-1.5)*.35,1,math.cos(a)*(k-1.5)*.35)),h,q.uniform(1.4,2.4),grad(c[0],c[1],-5,h),tw=k,n=5)
        else: # giant caps
            h=q.uniform(12,20); b.tube([V3(a,r,-10),V3(a,r,h*.4,1.5),V3(a,r,h)],[2.2,1.4,1.7],duo(0x6a5aa8,0xb8a8e8,.5,.1),n=8); b.lathe(V3(a,r,h),[(1.6,-1.5),(9,-2.2),(9.4,-1),(7.4,2.4),(3.6,4.4),(0,5)],duo(0x4a22a0,0xa066e8,.45,.1),n=16,sub=4); b.lathe(V3(a,r,h),[(1.7,-1.7),(8.6,-2.4),(2,-3.4)],flat(0x6affe0),'glow',n=16,sub=None)
def frost(b):
    for i,(a,r,q) in enumerate(ring(300,15,1)): h=q.uniform(38,74); mount(b,a,r,q.uniform(32,50),h,snowcap(0x4a689c,0x9cbce4,h*.12,h*.55),i)
    for i,(a,r,q) in enumerate(ring(232,12,2)): h=q.uniform(20,42); mount(b,a,r,q.uniform(24,36),h,snowcap(0x3c5a90,0x86aad8,h*.05,h*.5),i+40)
    dunes(b,196,9,0xb4d0f0,0xffffff,16,3); G=lambda p,n: mix(mix(rgb(0x1c4a5c),rgb(0x3f8488),.4+.4*n.y),rgb(0xf4faff),(n.y-.10+.7*fbm(p,.3))*2.6)
    for i,(a,r,q) in enumerate(ring(178,84,4)):
        h=q.uniform(8,15); [b.lathe(V3(a,r+q.uniform(-7,7),-6+t*h*.25),[(h*.30*(1-t*.24),0),(0,h*.48)],G,n=7,ang=30,sub=None) for t in range(3)]
def marsh(b):
    HL=duo(0x10302c,0x2e6a50,.42,.05); LF=lambda p,n: mix(rgb(0x103830),rgb(0x4a9a62),.38+.42*n.y+.8*fbm(p,.12)); BK=duo(0x20181c,0x4c3a38,.42,.15)
    for i,(a,r,q) in enumerate(ring(300,16,1)): b.ball(V3(a,r,-14),(q.uniform(44,66),q.uniform(26,52),20),HL,rot=(0,face(a),0),u=16,v=9,f=lambda p,i=i:1+.2*fbm(p+Vector((i,0,0)),2))
    def tree(a,r,h,q,k):
        b.tube([V3(a,r,-10),V3(a,r,h*.3,h*.05),V3(a,r,h*.75,-h*.04)],[h*.10,h*.055,h*.07],BK,n=7,steps=3)
        for s in(-1,1): b.tube([V3(a,r,h*.12-2,s*h*.03),V3(a,r,-3,s*h*.13),V3(a,r,-10,s*h*.2)],[h*.035,h*.03,h*.02],BK,n=5,steps=2)
        for j in range(5): b.ball(V3(a,r,h*(.82+.12*(j%2)),(j-2)*h*.21,q.uniform(-3,3)),(h*.24,h*.15,h*.2),LF,u=11,v=7,f=lambda p,j=j:1+.32*fbm(p+Vector((k,j,0)),2.6))
        for j in range(7): x=(j-3)*h*.15; l=h*q.uniform(.12,.34); b.tube([V3(a,r,h*.76,x,2),V3(a,r,h*.76-l,x,2)],[h*.012,0],LF,n=3,steps=1)
        if k%3==0: b.ball(V3(a,r,h*.5,h*.15,2),h*.022,flat(0xffe48a),'glow',u=7,v=5)
    for i,(a,r,q) in enumerate(ring(235,17,2)): tree(a,r,q.uniform(36,54),q,i)
    for i,(a,r,q) in enumerate(ring(176,17,3)): tree(a,r,q.uniform(17,28),q,i+50)
def clock(b):
    W=[duo(0x2e2850,0x5c4c80,.42,.1),duo(0x4a2c4c,0x84506c,.42,.1),duo(0x243a5c,0x4a6c94,.42,.1)]; RF=[duo(0x164c5c,0x34909a,.42,.1),duo(0x5a2438,0xa84a4c,.42,.1)]; TR=duo(0xa88460,0xe8cc9c,.45,.1)
    def house(a,r,dx,w,h,q,k):
        b.box(V3(a,r,h/2-10,dx),(w,h+10,w),W[k%3],rot=(0,face(a),0),bev=0,sub=6)
        if k%3==2: b.lathe(V3(a,r,h-5.2,dx),[(w*.78,0),(w*.5,w*.35),(0,w*1.15)],RF[k%2],rot=(0,face(a)+math.pi/4,0),n=4,ang=25,sub=None)
        else: b.plate(V3(a,r,h-5.1,dx),[(-w*.6,0),(w*.6,0),(0,w*.85)],w*1.08,RF[k%2],rot=(0,face(a),0),bev=0,sub=None); b.plate(V3(a,r,h-5.1,dx,w*.52),[(-w*.46,0),(w*.46,0),(0,w*.66)],.5,W[k%3],rot=(0,face(a),0),bev=0,sub=None)
        nx=max(2,int(w/3.2)); ny=max(2,int(h/4.2))
        for x in range(nx):
            for y in range(ny):
                if q.random()<.6: b.box(V3(a,r,-1.5+y*(h-3)/ny,dx+(x-(nx-1)/2)*w/nx,w/2+.1),(w/nx*.42,1.9,.2),flat(0xffc45a,.25),'glow',rot=(0,face(a),0),bev=0,sub=None)
    for i,(a,r,q) in enumerate(ring(298,46,1)): house(a,r,0,q.uniform(13,20),q.uniform(16,42),q,i)
    for i,(a,r,q) in enumerate(ring(230,9,2)):  # great clock towers and domes
        h=q.uniform(40,54); w=11
        if i%3<2:
            b.box(V3(a,r,h/2-10),(w,h+10,w),W[i%3],rot=(0,face(a),0),bev=.3,sub=6); b.box(V3(a,r,h-4.6),(w*1.16,1.4,w*1.16),TR,rot=(0,face(a),0),bev=0); b.lathe(V3(a,r,h-4),[(w*.86,0),(w*.5,w*.5),(w*.18,w*1.5),(0,w*2.3)],RF[i%2],rot=(0,face(a)+math.pi/4,0),n=4,ang=25,sub=5)
            b.cyl(V3(a,r,h-12,0,w/2+.2),4.6,.5,TR,rot=(P2,0,-face(a)) if False else (Matrix.Rotation(face(a),3,'Y')@Matrix.Rotation(P2,3,'X')).to_euler(),n=20,sub=None); b.cyl(V3(a,r,h-12,0,w/2+.5),3.9,.4,flat(0xfff0c0,.03),'glow',rot=(Matrix.Rotation(face(a),3,'Y')@Matrix.Rotation(P2,3,'X')).to_euler(),n=20,sub=None)
            for g,l in((.7,3.2),(-1.2,2.2)): b.box(V3(a,r,h-12+math.cos(g)*l/2,math.sin(g)*l/2,w/2+.9),(.5,l,.2),flat(0x2a2036),'matte',rot=(Matrix.Rotation(face(a),3,'Y')@Matrix.Rotation(g,3,'Z')).to_euler(),bev=0,sub=None)
        else: b.cyl(V3(a,r,8),12,34,W[1],n=18,sub=7); b.lathe(V3(a,r,25),[(12.6,0),(12.4,2),(10.6,7),(6.4,11.4),(1.6,13.4),(1.6,16),(0,19)],RF[0],n=18,sub=5); [b.box(V3(a+k*.0,r,12,(k-2)*4.2,12.2-abs(k-2)**2*.8),(1.9,8,.4),flat(0xffc45a,.1),'glow',rot=(0,face(a),0),bev=0,sub=None) for k in range(5)]
    for i,(a,r,q) in enumerate(ring(232,20,5)): house(a,r+6,0,q.uniform(10,14),q.uniform(12,24),q,i)
    for i,(a,r,q) in enumerate(ring(174,40,3)): house(a,r,0,q.uniform(9,14),q.uniform(5,15),q,i)
def citadel(b):
    V=lavaveins(0x1a0c12,0x50282a); S=duo(0x26161e,0x643c46,.42,.08); RD=duo(0x6a101c,0xc8322c,.45,.1)
    for i,(a,r,q) in enumerate(ring(300,17,1)): mount(b,a,r,q.uniform(26,42),q.uniform(34,72),V,i,rug=.4)
    def tw(a,r,dx,w,h):
        b.lathe(V3(a,r,-12,dx),[(w*1.2,0),(w,8),(w*.88,h+8),(w*1.16,h+11),(w*1.18,h+14),(0,h+14)],S,n=9,ang=20,sub=6); b.lathe(V3(a,r,h+2,dx),[(w*.98,0),(w*.5,w*1.6),(0,w*3.4)],RD,n=8,ang=20,sub=6)
        for k in range(3): b.box(V3(a,r,h*.25+k*h*.26,dx,w*.98),(w*.3,w*.8,.5),flat(0xffa03a,.1),'glow',rot=(0,face(a),0),bev=0,sub=None)
    for i,(a,r,q) in enumerate(ring(230,10,2)):
        b.box(V3(a,r,2),(46,24,8),S,rot=(0,face(a),0),bev=.4,sub=6); [b.box(V3(a,r,15.4,(k-5)*4.2),(2.4,3,8),S,rot=(0,face(a),0),bev=0,sub=None) for k in range(11)]
        tw(a,r,-17,5,q.uniform(26,34)); tw(a,r,17,5,q.uniform(24,32)); tw(a,r+7,q.uniform(-4,4),8,q.uniform(44,58)); b.box(V3(a,r,-1,0,4.2),(8,14,.5),flat(0xff6a1e,.1),'glow',rot=(0,face(a),0),bev=0,sub=None)
    for i,(a,r,q) in enumerate(ring(174,30,3)): 
        for k in range(3): h=q.uniform(10,24); b.lathe(V3(a,r,-10,(k-1)*6),[(4.4,0),(2.2,h*.6+6),(0,h+10)],V,n=6,ang=10,rot=(q.uniform(-.15,.15),q.uniform(0,3),q.uniform(-.15,.15)),sub=5)
HZ={1:(.62,.95),2:(.40,.85),3:(.16,.72)}
def bake_sky(b,wide):
    P=[];C=[];keys=[]; q=random.Random(1); eye=Vector((0,6,0))
    for p in b.parts:
        bm=p['bm']; bm.normal_update(); glow=p['mat']=='glow'; col={}
        for f in bm.faces:
            c=f.calc_center_median()
            if (eye-c).dot(f.normal)<=0: continue
            R=math.hypot(c.x,c.z); t=max(0,min(1,(R-165)/(300-165))); sh=.92+.16*((zlib.crc32(b'%d'%(f.index*5+1))%100)/100) if p['ang']<.3 else 1; tri=[]
            for v in f.verts:
                n=f.normal if p['ang']<.45 else v.normal; tan=Vector((-c.z,0,c.x)).normalized(); k=v.index if p['ang']>=.45 else (v.index,f.index)
                if k not in col:
                    o=np.array(p['paint'](v.co,n),float); 
                    if not glow: o=o*(.80+.26*n.y+.24*n.dot(tan)*(1))*sh; o=mix(np.array([.12,.09,.24])*.6+o*.55,o,.45+.55*max(-.3,n.dot(tan)*.6+n.y*.7+.35))
                    y=(v.co.y+8)/34; hz=(.10+.50*t)+(.62-.2*t)*max(0,1-y)**1.6; hz=min(.97,hz*(.55 if glow else 1)); col[k]=(*np.sqrt(lin(np.clip(o,0,1))),hz)
                tri.append(((round(v.co.x,1),round(v.co.y,1),round(v.co.z,1)),tuple(int(x*255) for x in col[k])))
            keys.append(-R); P.append(tri)
    o=sorted(range(len(P)),key=lambda i:keys[i]); idx={};V=[];K=[];I=[]
    for i in o:
        for vc in P[i]:
            if vc not in idx: idx[vc]=len(V); V.append(vc[0]); K.append(vc[1])
            I.append(idx[vc])
    return np.array(V,'f4'),np.array(K,'u1'),np.array(I)
def wr(path,V,K,I):
    blob=b'';vw=[]
    for a,t in((np.round(V*10).astype('i2'),34962),(K,34962),(I.astype('u2' if len(V)<65536 else 'u4'),34963)):
        if a.dtype==np.int16: a=np.hstack([a,np.zeros((len(a),1),'i2')])
        blob+=b'\0'*(-len(blob)%4); vw.append((len(blob),a.nbytes)); blob+=a.tobytes()
    open(path,'wb').write(struct.pack('<4I',0x534B5931,len(V),len(I),2 if len(V)<65536 else 4)+blob); print(path.split('/')[-1],'verts',len(V),'tris',len(I)//3,'KB',len(blob)//1024)
if __name__=='__main__':
    for f in(temple,factory,sky,core,crystal,frost,marsh,clock,citadel):
        if sys.argv[1:] and f.__name__ not in sys.argv[1:]: continue
        reset(); random.seed(2); b=Boss(f.__name__); b.node('m'); f(b); wr('/home/claude/rumble-run/assets/models/worlds/sky_%s.bin'%f.__name__,*bake_sky(b,1))
