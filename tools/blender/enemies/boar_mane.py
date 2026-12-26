"""Boar: swaps the ragged card mane for a chunky sculpted one and calms the coat colour. Writes boar_rig.glb and boar.glb."""
import bpy,math,random,sys,numpy as np
from mathutils import Vector,Matrix
R='/home/claude/rumble-run/assets/models/enemies/';random.seed(4)
src=sys.argv[-1] if sys.argv[-1].endswith('.glb') else R+'boar_rig.glb'
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=src)
O=bpy.data.objects;body=O['Boar Body'];rig=O['Boar Rig']
rig.data.pose_position='REST';bpy.context.view_layer.update()
for n in('Boar Tufts','Icosphere'):
    if n in O:bpy.data.objects.remove(O[n])
im=bpy.data.images['boar_color'];w,h=im.size;a=np.array(im.pixels[:],dtype=np.float32).reshape(-1,4);rgb=a[:,:3];l=(rgb*[.3,.59,.11]).sum(1,keepdims=True)
s=rgb.max(1,keepdims=True)-rgb.min(1,keepdims=True);k=np.clip(s*1.6,0,1)
warm=np.array([1.42,.93,.62])*l;out=l+(rgb-l)*.8;out=out*(1-k*.42)+warm*k*.42;a[:,:3]=np.clip(out*1.04,0,1)
M=body.matrix_world;uv=body.data.uv_layers[0].data;T=a.reshape(h,w,4);fill=np.array([.66,.36,.17],dtype=np.float32);nd=0
for p in body.data.polygons:   # dark holes baked between body and legs, and behind the ears
    c=M@p.center
    if not(.3<c.z<1.02 and c.y>-1.0 or c.z>1.55):continue
    u=np.array([uv[i].uv[:] for i in p.loop_indices])%1*[w-1,h-1];lo=np.floor(u.min(0)-1.5).astype(int).clip(0);hi=np.ceil(u.max(0)+2.5).astype(int)
    if (hi-lo).max()>200:continue
    R0=T[lo[1]:hi[1],lo[0]:hi[0],:3];q=R0.sum(2)<.62
    if q.any():
        t=np.clip((.62-R0.sum(2))/.25,0,1)[...,None];R0[:]=R0*(1-t)+fill*(.82 if c.z<1.02 else .7)*t;nd+=1
print('repainted',nd)
Mi=M.inverted()
for v in body.data.vertices:   # the old ragged tuft is pressed flat under the new mane
    c=M@v.co;e=1.80-.9*c.x*c.x-(.25*max(0,-.55-c.y))
    if abs(c.x)<.36 and -.92<c.y<.1 and c.z>e:c.z=e+(c.z-e)*.06;v.co=Mi@c
body.data.update()
im.pixels[:]=a.ravel().tolist();im.update();im.pack()
dg=bpy.context.evaluated_depsgraph_get();inv=body.matrix_world.inverted();V=[];F=[];C=[];G=[]
def clump(base,n,back,L,W,tip):
    up=(n*.75+back*.66).normalized();side=up.cross(back).normalized();S=7;K=8;i0=len(V)
    for i in range(S+1):
        t=i/S;r=W*(math.sin(min(1,t*1.9+.32)*math.pi/2))*(1-t**2.4)**.7 if i<S else 0.004
        c=base+up*(L*t)+back*(L*.55*t*t)-n*.09
        d=(up+back*1.1*t).normalized();s2=side;f2=d.cross(s2).normalized()
        for j in range(K):
            q=j/K*2*math.pi;V.append(c+s2*(math.cos(q)*r)+f2*(math.sin(q)*r*.62));C.append(t);G.append(base.y)
    for i in range(S):
        for j in range(K):F.append((i0+i*K+j,i0+i*K+(j+1)%K,i0+(i+1)*K+(j+1)%K,i0+(i+1)*K+j))
    F.append(tuple(i0+S*K+j for j in range(K)))
back=Vector((0,1,.05)).normalized();N=11
for i in range(N):
    y=-.84+i*.165;t=i/(N-1)
    for x in((0,) if i in(0,N-1) else (-.15,.15) if i%2 else (-.27,0,.27)):
        ok,p,n,_=body.ray_cast(inv@Vector((x*(1-.35*t),y,4)),inv.to_3x3()@Vector((0,0,-1)))
        if not ok:continue
        p=body.matrix_world@p;n=(body.matrix_world.to_3x3()@n).normalized();n=(n*.5+Vector((x*.9,0,1))).normalized()
        L=(.40+.2*math.sin(math.pi*min(1,t*1.15+.18)))*(1 if x==0 or i%2 else .74)*random.uniform(.92,1.08)
        clump(p,n,back,L*(1-.4*t),.2*(1-.35*t),0)
me=bpy.data.meshes.new('Boar Mane');me.from_pydata(V,[],F);me.update()
import bmesh;b=bmesh.new();b.from_mesh(me);bmesh.ops.recalc_face_normals(b,faces=b.faces);b.to_mesh(me);b.free()
for p in me.polygons:p.use_smooth=True
ca=me.color_attributes.new('Color','FLOAT_COLOR','POINT')
for i,t in enumerate(C):
    a0,b0=Vector((.05,.016,.010)),Vector((.30,.085,.03));q=a0.lerp(b0,t**1.3);ca.data[i].color=(*q,1)
m=bpy.data.materials.new('Boar Mane');m.use_nodes=True;nt=m.node_tree;bs=nt.nodes['Principled BSDF'];vc=nt.nodes.new('ShaderNodeVertexColor');vc.layer_name='Color';nt.links.new(vc.outputs[0],bs.inputs['Base Color']);bs.inputs['Roughness'].default_value=.85
me.materials.append(m);o=bpy.data.objects.new('Boar Mane',me);bpy.context.collection.objects.link(o);o.parent=body.parent;o.matrix_parent_inverse=(body.parent.matrix_world.inverted() if body.parent else Matrix())
for n in('Head','Body'):o.vertex_groups.new(name=n)
for i,y in enumerate(G):
    k=min(1,max(0,(-.2-y)/.4));o.vertex_groups['Head'].add([i],k,'REPLACE');o.vertex_groups['Body'].add([i],1-k,'REPLACE')
md=o.modifiers.new('a','ARMATURE');md.object=rig
rig.data.pose_position='POSE';top=max(v.z for v in V);print('mane tris',sum(len(p.vertices)-2 for p in me.polygons),'top',top)
kw=dict(export_format='GLB',export_image_format='JPEG',export_jpeg_quality=88,export_vertex_color='ACTIVE') if 'export_vertex_color' in bpy.ops.export_scene.gltf.get_rna_type().properties else dict(export_format='GLB',export_image_format='JPEG')
bpy.ops.export_scene.gltf(filepath=R+'boar2_rig.glb',export_animations=True,export_animation_mode='ACTIONS',**kw)
rig.data.pose_position='REST';bpy.context.view_layer.update()
for q in[x for x in O if x.type=='MESH']:
    bpy.context.view_layer.objects.active=q
    for md in list(q.modifiers):q.modifiers.remove(md)
    mw=q.matrix_world.copy();q.parent=None;q.matrix_world=mw
for q in[x for x in O if x.type!='MESH']:bpy.data.objects.remove(q)
for q in O:q.data.transform(Matrix.Scale(1/top,4)@q.matrix_world);q.matrix_world=Matrix();q.vertex_groups.clear()
bpy.ops.export_scene.gltf(filepath=R+'boar2.glb',export_animations=False,**kw)
