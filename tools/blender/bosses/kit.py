"""Boss sculpting kit. Shapes are built in GAME axes (x right, y up, z = the way the boss faces), painted per vertex
(colour + noise + baked ambient occlusion + worn edges) and written as a .glb whose nodes are the joints the fight animates."""
import bpy, bmesh, math, json, struct, random, zlib
import numpy as np
from mathutils import Vector, Matrix, Euler, noise
from mathutils.bvhtree import BVHTree
TAU=math.tau
def rgb(h): return np.array([(h>>16&255)/255,(h>>8&255)/255,(h&255)/255])
def lin(c): c=np.clip(c,0,1); return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def mix(a,b,t): return a+(b-a)*np.clip(t,0,1)
def fbm(p,s=1,o=3):
    v=0;a=.5
    for i in range(o): v+=a*noise.noise(Vector(p)*s); a*=.5; s*=2.1
    return v
# paints: (p, n) -> sRGB colour
def flat(h,var=.05,s=1.6):
    c=rgb(h); return lambda p,n: c*(1+var*2*fbm(p,s))
def rusty(h,amount=.0,s=1.1,rust=0x8a4a22,deep=0x5a2a16):
    c,r,d=rgb(h),rgb(rust),rgb(deep)
    def f(p,n):
        k=fbm(p,s)+.35*fbm(p,s*3.3)+amount; q=mix(c*(1+.12*fbm(p,2.4)),r,(k-.12)*7); return mix(q,d,(k-.34)*6)
    return f
def grad(h0,h1,y0,y1,var=.05,axis=1):
    a,b=rgb(h0),rgb(h1); return lambda p,n: mix(a,b,(p[axis]-y0)/(y1-y0))*(1+var*2*fbm(p,1.8))
class Boss:
    def __init__(s,name): s.name=name; s.nodes={}; s.order=[]; s.parts=[]; s.cur=None
    def node(s,name,pos=(0,0,0),parent=None): s.nodes[name]=(Vector(pos),parent); s.order.append(name); s.cur=name; return name   # pos = joint in boss space
    def on(s,name): s.cur=name
    def _add(s,bm,paint,mat,ang=40,rest=None,sub=None):
        if sub:
            for _ in range(4):
                e=[e for e in bm.edges if e.calc_length()>sub]
                if not e: break
                bmesh.ops.subdivide_edges(bm,edges=e,cuts=1,use_grid_fill=True)
        bmesh.ops.triangulate(bm,faces=bm.faces[:]); bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
        s.parts.append(dict(bm=bm,paint=paint if callable(paint) else flat(paint),mat=mat,ang=math.radians(ang),node=s.cur)); return s.parts[-1]
    def _xf(s,bm,c,rot): bmesh.ops.transform(bm,matrix=Matrix.Translation(Vector(c))@Euler(rot).to_matrix().to_4x4(),verts=bm.verts[:])
    def box(s,c,size,paint,mat='metal',rot=(0,0,0),bev=.08,seg=2,taper=(1,1),sub=.45,shear=(0,0)):
        bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1)
        for v in bm.verts:
            t=v.co.y+.5; v.co=Vector((v.co.x*size[0]*(1+(taper[0]-1)*t)+shear[0]*t,v.co.y*size[1],v.co.z*size[2]*(1+(taper[1]-1)*t)+shear[1]*t))
        if bev: bmesh.ops.bevel(bm,geom=bm.edges[:],offset=min(bev,min(size)*.45),segments=seg,profile=.6,affect='EDGES')
        s._xf(bm,c,rot); return s._add(bm,paint,mat,35,sub=sub)
    def lathe(s,c,prof,paint,mat='metal',rot=(0,0,0),n=24,sq=(1,1),arc=TAU,ang=38,sub=.6):
        """profile [(radius,y)...] spun round y"""
        bm=bmesh.new(); rings=[]
        for r,y in prof: rings.append([bm.verts.new((0,y,0))] if r<1e-4 else [bm.verts.new((math.cos(i/n*arc)*r*sq[0],y,math.sin(i/n*arc)*r*sq[1])) for i in range(n)])
        for a,b in zip(rings,rings[1:]):
            for i in range(n if arc==TAU else n-1):
                j=(i+1)%n
                q=[a[i%len(a)],a[j%len(a)],b[j%len(b)],b[i%len(b)]]; q=list(dict.fromkeys(q))
                if len(q)>2:
                    try: bm.faces.new(q)
                    except ValueError: pass
        for k in (0,-1):
            if len(rings[k])>1 and arc==TAU:
                try: bm.faces.new(rings[k])
                except ValueError: pass
        s._xf(bm,c,rot); return s._add(bm,paint,mat,ang,sub=sub)
    def cyl(s,c,r,h,paint,mat='metal',rot=(0,0,0),r2=None,bev=.05,n=20,**k):
        r2=r if r2 is None else r2; b=min(bev,h*.4,max(r,r2)*.5)
        return s.lathe(c,[(max(0,r-b),-h/2),(r,-h/2+b),(r2,h/2-b),(max(0,r2-b),h/2)],paint,mat,rot,n,**k)
    def ball(s,c,r,paint,mat='matte',rot=(0,0,0),u=20,v=12,f=None,sub=None):
        r=(r,r,r) if not hasattr(r,'__len__') else r; bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=u,v_segments=v,radius=1)
        for q in bm.verts:
            p=Vector((q.co.x,q.co.z,q.co.y)); 
            if f: p=p*f(p)
            q.co=Vector((p.x*r[0],p.y*r[1],p.z*r[2]))
        s._xf(bm,c,rot); return s._add(bm,paint,mat,80,sub=sub)
    def tor(s,c,R,r,paint,mat='metal',rot=(0,0,0),n=28,m=8,sq=(1,1)):
        """ring lying flat in xz"""
        bm=bmesh.new(); g=[[bm.verts.new(((R+math.cos(j/m*TAU)*r)*math.cos(i/n*TAU)*sq[0],math.sin(j/m*TAU)*r,(R+math.cos(j/m*TAU)*r)*math.sin(i/n*TAU)*sq[1])) for j in range(m)] for i in range(n)]
        for i in range(n):
            for j in range(m): bm.faces.new((g[i][j],g[(i+1)%n][j],g[(i+1)%n][(j+1)%m],g[i][(j+1)%m]))
        s._xf(bm,c,rot); return s._add(bm,paint,mat,60)
    def tube(s,pts,rad,paint,mat='matte',n=8,steps=5,ang=60,flat_=1):
        """tapered tube through points (horns, pipes, limbs)"""
        P=[Vector(p) for p in pts]; R=rad if hasattr(rad,'__len__') else [rad]*len(P); C=[];Q=[]
        for i in range(len(P)-1):
            a,b,c,d=P[max(i-1,0)],P[i],P[i+1],P[min(i+2,len(P)-1)]
            for k in range(steps):
                t=k/steps; C.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3)); Q.append(R[i]+(R[i+1]-R[i])*t)
        C.append(P[-1]);Q.append(R[-1]); bm=bmesh.new(); rings=[]; up=None
        for i,p in enumerate(C):
            d=(C[min(i+1,len(C)-1)]-C[max(i-1,0)]).normalized()
            if up is None: up=Vector((0,0,1)) if abs(d.z)<.9 else Vector((0,1,0))
            x=d.cross(up).normalized(); up=x.cross(d).normalized()
            rings.append([bm.verts.new(p)] if Q[i]<.004 else [bm.verts.new(p+(x*math.cos(j/n*TAU)+up*math.sin(j/n*TAU)*flat_)*Q[i]) for j in range(n)])
        for a,b in zip(rings,rings[1:]):
            for j in range(n):
                q=list(dict.fromkeys([a[j%len(a)],a[(j+1)%n%len(a)],b[(j+1)%n%len(b)],b[j%len(b)]]))
                if len(q)>2: bm.faces.new(q)
        for k in (0,-1):
            if len(rings[k])>2: bm.faces.new(rings[k])
        return s._add(bm,paint,mat,ang)
    def plate(s,c,poly,th,paint,mat='metal',rot=(0,0,0),bev=.04,holes=None,sub=.6,bend=None):
        """2D outline (x,y) pushed th thick along z"""
        bm=bmesh.new(); f=bm.faces.new([bm.verts.new((x,y,-th/2)) for x,y in poly]); r=bmesh.ops.extrude_face_region(bm,geom=[f])
        bmesh.ops.translate(bm,vec=(0,0,th),verts=[v for v in r['geom'] if isinstance(v,bmesh.types.BMVert)])
        if bev: bmesh.ops.bevel(bm,geom=[e for e in bm.edges if abs(e.verts[0].co.z-e.verts[1].co.z)<1e-5],offset=min(bev,th*.4),segments=1,affect='EDGES')
        bmesh.ops.triangulate(bm,faces=bm.faces[:],ngon_method='EAR_CLIP')
        if sub:
            for _ in range(3):
                e=[e for e in bm.edges if e.calc_length()>sub]
                if not e: break
                bmesh.ops.subdivide_edges(bm,edges=e,cuts=1); bmesh.ops.triangulate(bm,faces=bm.faces[:])
        if bend:
            for v in bm.verts: v.co=Vector(bend(v.co))
        s._xf(bm,c,rot); return s._add(bm,paint,mat,35)
    def gear(s,c,R,teeth,th,paint,rot=(0,0,0),tooth=.16,hub=.3,spokes=5,mat='metal'):
        poly=[]
        for i in range(teeth):
            for a,r in ((-.28,R),(-.17,R*(1+tooth)),(.17,R*(1+tooth)),(.28,R)): t=(i+a)/teeth*TAU; poly.append((math.cos(t)*r,math.sin(t)*r))
        M=Matrix.Translation(Vector(c))@Euler(rot).to_matrix().to_4x4(); bm=bmesh.new(); inner=[(math.cos(t)*R*.74,math.sin(t)*R*.74) for t in [(i//4+[-.28,-.17,.17,.28][i%4])/teeth*TAU for i in range(teeth*4)]]
        n=len(poly); L=[[bm.verts.new((x,y,z)) for x,y in q] for q,z in ((poly,th/2),(poly,-th/2),(inner,-th/2),(inner,th/2))]
        for k in range(4):
            for i in range(n): bm.faces.new((L[k][i],L[k][(i+1)%n],L[(k+1)%4][(i+1)%n],L[(k+1)%4][i]))
        bmesh.ops.transform(bm,matrix=M,verts=bm.verts[:]); s._add(bm,paint,mat,30)
        E=M.to_3x3()
        for i in range(spokes):
            a=i/spokes*TAU; p=M@Vector((math.cos(a)*R*.42,math.sin(a)*R*.42,0)); s.box(p,(R*.8,R*.15,th*.7),paint,mat,rot=(E@Matrix.Rotation(a,3,'Z')).to_euler(),bev=.02,seg=1)
        s.cyl(c,R*hub,th*1.5,paint,mat,rot=(E@Matrix.Rotation(math.pi/2,3,'X')).to_euler(),n=14)
    def rivets(s,pts,r,paint,mat='metal',dirs=None):
        bm=bmesh.new()
        for i,p in enumerate(pts):
            b2=bmesh.ops.create_icosphere(bm,subdivisions=1,radius=r); bmesh.ops.translate(bm,vec=Vector(p),verts=b2['verts'])
        return s._add(bm,paint,mat,80)
    def blob(s,prims,paint,mat='matte',vox=.12,smooth=6,tris=4000,rough=0,rs=2.5,f=None):
        """melt ellipsoids (c, r, rot) and tubes (list of (p, r)) into one skin"""
        bm=bmesh.new()
        for q in prims:
            if isinstance(q[0],(tuple,list)) and len(q)>=2 and isinstance(q[1],(tuple,list,float,int)) and not isinstance(q[0][0],(tuple,list)):
                c,r=q[0],q[1]; rot=q[2] if len(q)>2 else (0,0,0); r=(r,r,r) if not hasattr(r,'__len__') else r
                g=bmesh.ops.create_icosphere(bm,subdivisions=3,radius=1); bmesh.ops.transform(bm,matrix=Matrix.Translation(Vector(c))@Euler(rot).to_matrix().to_4x4()@Matrix.Diagonal((*r,1)),verts=g['verts'])
            else:
                for (p0,r0),(p1,r1) in zip(q,q[1:]):
                    n=max(2,int((Vector(p1)-Vector(p0)).length/(min(r0,r1)*.45))+1)
                    for k in range(n+1): g=bmesh.ops.create_icosphere(bm,subdivisions=2,radius=r0+(r1-r0)*k/n); bmesh.ops.translate(bm,vec=Vector(p0).lerp(Vector(p1),k/n),verts=g['verts'])
        me=bpy.data.meshes.new('b'); bm.to_mesh(me); bm.free(); ob=bpy.data.objects.new('b',me); bpy.context.scene.collection.objects.link(ob)
        m=ob.modifiers.new('r','REMESH'); m.mode='VOXEL'; m.voxel_size=vox; m=ob.modifiers.new('s','SMOOTH'); m.factor=.5; m.iterations=smooth
        ob.update_tag(); bpy.context.view_layer.update(); e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); me2=bpy.data.meshes.new_from_object(e); bm=bmesh.new(); bm.from_mesh(me2)
        if f or rough:
            bm.normal_update()
            for v in bm.verts:
                d=(f(v.co,v.normal) if f else 0)+(rough*fbm(v.co,rs) if rough else 0); v.co+=v.normal*d
        n=sum(len(q.verts)-2 for q in bm.faces)
        if n>tris:
            me3=bpy.data.meshes.new('d'); bmesh.ops.triangulate(bm,faces=bm.faces[:]); bm.to_mesh(me3); bm.free(); o2=bpy.data.objects.new('d',me3); bpy.context.scene.collection.objects.link(o2)
            m=o2.modifiers.new('d','DECIMATE'); m.ratio=tris/n; bpy.context.view_layer.update(); me4=bpy.data.meshes.new_from_object(o2.evaluated_get(bpy.context.evaluated_depsgraph_get())); bm=bmesh.new(); bm.from_mesh(me4); bpy.data.objects.remove(o2)
        bpy.data.objects.remove(ob); return s._add(bm,paint,mat,75)
    def rock(s,c,r,paint,mat='matte',n=26,rot=(0,0,0),seed=0,bev=.05):
        """chunky cut boulder: hull of a few points on an ellipsoid"""
        q=random.Random(seed*97+int(abs(c[0])*50)+n); bm=bmesh.new()
        for i in range(n):
            y=1-2*(i+.5)/n; a=i*2.39996+q.uniform(-.35,.35); k=math.sqrt(1-y*y); m=q.uniform(.86,1.08); bm.verts.new((math.cos(a)*k*r[0]*m,y*r[1]*m,math.sin(a)*k*r[2]*m))
        h=bmesh.ops.convex_hull(bm,input=bm.verts[:]); bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS'); bmesh.ops.dissolve_limit(bm,angle_limit=.16,verts=bm.verts[:],edges=bm.edges[:])
        if bev: bmesh.ops.bevel(bm,geom=bm.edges[:],offset=bev,segments=1,affect='EDGES')
        s._xf(bm,c,rot); return s._add(bm,paint,mat,12)
    def crystal(s,base,d,h,r,paint,mat='crystal',n=6,tip=.72,tw=0):
        """faceted shard growing from base along d"""
        d=Vector(d).normalized(); q=Vector((0,1,0)).rotation_difference(d).to_matrix(); bm=bmesh.new(); rows=[]
        for t,k in ((0,.72),(.3,1),(tip,.8)): rows.append([bm.verts.new(Vector(base)+q@Vector((math.cos(i/n*TAU+tw)*r*k*(1+.16*math.sin(i*2.4+tw)),h*t*(1+.05*math.cos(i*1.9)),math.sin(i/n*TAU+tw)*r*k))) for i in range(n)])
        ap=bm.verts.new(Vector(base)+q@Vector((r*.12,h,0)))
        for a,b in zip(rows,rows[1:]):
            for i in range(n): bm.faces.new((a[i],a[(i+1)%n],b[(i+1)%n],b[i]))
        for i in range(n): bm.faces.new((rows[-1][i],rows[-1][(i+1)%n],ap))
        bm.faces.new(rows[0]); return s._add(bm,paint,mat,1)
    # ------------------------------------------------------------------
    def save(s,path,ao=.62,aod=1.6,rays=28,wear=.35):
        rnd=random.Random(5); allv=[];allf=[]
        for p in s.parts:
            if p['mat']=='glow': continue
            o=len(allv); p['bm'].verts.index_update(); allv+=[v.co.copy() for v in p['bm'].verts]; allf+=[[o+v.index for v in f.verts] for f in p['bm'].faces]
        tree=BVHTree.FromPolygons(allv,allf); dirs=[]
        for i in range(rays): z=1-2*(i+.5)/rays; a=i*2.39996; r=math.sqrt(1-z*z); dirs.append(Vector((r*math.cos(a),z,r*math.sin(a))))
        bufs={}; tris=0
        for p in s.parts:
            bm=p['bm']; bm.normal_update(); jp=s.nodes[p['node']][0]; glow=p['mat']=='glow'; vc={}
            for v in bm.verts:
                n=v.normal if v.normal.length>.1 else Vector((0,1,0)); c=np.array(p['paint'](v.co,n),float)
                if not glow:
                    o=v.co+n*.03; hit=tot=0
                    for d in dirs:
                        k=d.dot(n)
                        if k<=.05: continue
                        tot+=k; h=tree.ray_cast(o,d,aod)
                        if h[0] is not None: hit+=k*(1-.6*h[3]/aod)
                    a=1-ao*(hit/max(tot,.01)); c=c*(a*np.array([1,1,1])+(1-a)*np.array([.10,.05,.16]))   # shade toward violet, not black
                    if p['mat'] in('metal','matte') and wear:
                        cv=sum(1 for e in v.link_edges if len(e.link_faces)==2 and e.is_convex and e.calc_face_angle(0)>.35); 
                        if cv: c=mix(c,np.minimum(c*1.5+.10,1),wear*min(1,cv/3)*(a**2)*(1 if p['mat']=='metal' else .35))
                    c=c*(1+.07*n.y)
                vc[v]=lin(c)
            P,N,C,I=bufs.setdefault((p['node'],p['mat']),([],[],[],[])); idx={}
            for f in bm.faces:
                for v in f.verts:
                    n=Vector((0,0,0))
                    for g in v.link_faces:
                        if g is f or f.normal.angle(g.normal,0)<p['ang']: n+=g.normal*g.calc_area()
                    n=n.normalized() if n.length>1e-9 else f.normal; n=p['nrm'](v.co) if p.get('nrm') else n; col=vc[v]
                    k=(v.index,round(n.x,2),round(n.y,2),round(n.z,2))
                    if p['ang']<.1: # facets: each face takes its own shade
                        k=(v.index,f.index); t=.82+.36*((zlib.crc32(b'%d'%(f.index*7+13))%100)/100); col=np.minimum(vc[v]*t*t,1)
                    if k not in idx: idx[k]=len(P); P.append(v.co-jp); N.append(n); C.append(col)
                    I.append(idx[k])
                tris+=1
        blob=b'';views=[];acc=[]
        def put(a,target,ct,ty,mm=False,norm=False):
            nonlocal blob
            blob+=b'\0'*(-len(blob)%4); views.append(dict(buffer=0,byteOffset=len(blob),byteLength=a.nbytes,target=target)); blob+=a.tobytes(); d=dict(bufferView=len(views)-1,componentType=ct,count=len(a),type=ty)
            if mm: d['min']=a.min(0).tolist(); d['max']=a.max(0).tolist()
            if norm: d['normalized']=True
            acc.append(d); return len(acc)-1
        mats=['matte','metal','glow','crystal']; meshes=[];nodes=[]
        for nm in s.order:
            pr=[]
            for (n,m),(P,N,C,I) in bufs.items():
                if n!=nm: continue
                a=dict(POSITION=put(np.array(P,'f4'),34962,5126,'VEC3',True),NORMAL=put(np.array(N,'f4'),34962,5126,'VEC3'),COLOR_0=put(np.hstack([np.array(C)*65535,np.full((len(C),1),65535)]).round().astype('u2'),34962,5123,'VEC4',norm=True))
                pr.append(dict(attributes=a,indices=put(np.array(I,'u4' if len(P)>65535 else 'u2').reshape(-1),34963,5125 if len(P)>65535 else 5123,'SCALAR'),material=mats.index(m)))
            pos,par=s.nodes[nm]; d=dict(name=nm,translation=list(pos-(s.nodes[par][0] if par else Vector())))
            if pr: meshes.append(dict(name=nm,primitives=pr)); d['mesh']=len(meshes)-1
            ch=[s.order.index(q) for q in s.order if s.nodes[q][1]==nm]
            if ch: d['children']=ch
            nodes.append(d)
        roots=[i for i,q in enumerate(s.order) if s.nodes[q][1] is None]
        M=[dict(name='Boss_'+m,pbrMetallicRoughness=dict(metallicFactor=0,roughnessFactor=r)) for m,r in zip(mats,(.8,.42,1,.12))]
        j=dict(asset=dict(version='2.0',generator='rumble bosses'),scene=0,scenes=[dict(nodes=roots)],nodes=nodes,meshes=meshes,materials=M,accessors=acc,bufferViews=views,buffers=[dict(byteLength=len(blob))])
        J=json.dumps(j,separators=(',',':')).encode(); J+=b' '*(-len(J)%4); blob+=b'\0'*(-len(blob)%4)
        open(path,'wb').write(struct.pack('<III',0x46546C67,2,28+len(J)+len(blob))+struct.pack('<II',len(J),0x4E4F534A)+J+struct.pack('<II',len(blob),0x4E4942)+blob)
        print(s.name,'tris',tris,'KB',(len(J)+len(blob))//1024)
def reset(): bpy.ops.wm.read_factory_settings(use_empty=True)
