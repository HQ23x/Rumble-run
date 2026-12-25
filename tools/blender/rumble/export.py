from glb import *
import cv2
g=G('/home/claude/rumble-run/assets/models/rumble/classic.glb');m=np.load('mesh.npz');W=m['W'];o=np.argsort(-W,1)[:,:4];w=np.take_along_axis(W,o,1);w/=w.sum(1,keepdims=True)
pr=g.j['meshes'][0]['primitives'][0];pr['attributes']=dict(POSITION=g.add(m['P'].astype(np.float32),'VEC3',34962,True),NORMAL=g.add(m['N'].astype(np.float32),'VEC3',34962),TEXCOORD_0=g.add(m['UV'].astype(np.float32),'VEC2',34962),JOINTS_0=g.add(o.astype(np.uint8),'VEC4',34962),WEIGHTS_0=g.add(w.astype(np.float32),'VEC4',34962));import json,subprocess
json.dump(dict(p=m['P'].ravel().round(5).tolist(),a=np.c_[m['N']*1.0,m['UV']].ravel().round(4).tolist(),i=m['F'].ravel().tolist(),st=5,w=[.35,.35,.35,.6,.6],target=22000*3),open('slim_in.json','w'));subprocess.run(['node','slim.mjs'],check=True);SF=np.array(json.load(open('slim_out.json')),int).reshape(-1,3);un=np.unique(SF);mpp=np.zeros(len(m['P']),int);mpp[un]=np.arange(len(un))
m=dict(P=m['P'][un],N=m['N'][un],UV=m['UV'][un],W=m['W'][un],F=mpp[SF]);W=m['W'];o=np.argsort(-W,1)[:,:4];w=np.take_along_axis(W,o,1);w/=w.sum(1,keepdims=True)
pr=g.j['meshes'][0]['primitives'][0];pr['attributes']=dict(POSITION=g.add(m['P'].astype(np.float32),'VEC3',34962,True),NORMAL=g.add(m['N'].astype(np.float32),'VEC3',34962),TEXCOORD_0=g.add(m['UV'].astype(np.float32),'VEC2',34962),JOINTS_0=g.add(o.astype(np.uint8),'VEC4',34962),WEIGHTS_0=g.add(w.astype(np.float32),'VEC4',34962));pr['indices']=g.add(m['F'].astype(np.uint16 if len(m['P'])<65536 else np.uint32).reshape(-1,1),'SCALAR',34963)
c=cv2.imread('hero_color.png');g.img(1,cv2.imencode('.jpg',c,[1,90])[1].tobytes(),'image/jpeg');g.img(2,cv2.imencode('.jpg',cv2.imread('hero_normal.png'),[1,93])[1].tobytes(),'image/jpeg')
g.views.append(cv2.imencode('.jpg',cv2.imread('hero_orm.png'),[1,90])[1].tobytes());g.j['bufferViews'].append({'buffer':0,'byteLength':0});g.j['images'].append({'name':'hero-orm','mimeType':'image/jpeg','bufferView':len(g.views)-1});g.j['textures'].append({'source':len(g.j['images'])-1});ti=len(g.j['textures'])-1
M=g.j['materials'][0];M['doubleSided']=False;M['normalTexture']={'index':2,'scale':1.0};M['pbrMetallicRoughness']={'baseColorTexture':{'index':1},'metallicRoughnessTexture':{'index':ti},'metallicFactor':1,'roughnessFactor':1};M['occlusionTexture']={'index':ti,'strength':0}
f=np.load('fluff.npz');W=f['W'];o=np.argsort(-W,1)[:,:4];w=np.take_along_axis(W,o,1);w/=w.sum(1,keepdims=True);V34=lambda a:g.add(a.astype(np.float32),'VEC3',34962)
nd=[x for x in g.j['nodes'] if x.get('name')=='Brush'][0];bp=g.j['meshes'][nd['mesh']]['primitives'][0]
bp['attributes']=dict(POSITION=g.add(f['V'].astype(np.float32),'VEC3',34962,True),NORMAL=V34(f['N']),COLOR_0=V34(f['C']),JOINTS_0=g.add(o.astype(np.uint8),'VEC4',34962),WEIGHTS_0=g.add(w.astype(np.float32),'VEC4',34962));bp['indices']=g.add(f['F'].astype(np.uint16).reshape(-1,1),'SCALAR',34963)
# brows, as movable parts of the face
b=np.load('brows.npz');g.j['materials'].append({'name':'Brow','pbrMetallicRoughness':{'metallicFactor':0,'roughnessFactor':.85}});feat=[x for x in g.j['nodes'] if x.get('name')=='Rumble facial features'][0]
for x in g.j['nodes']:
    if x.get('name') in('brow_L','brow_R'):x['name']='old_'+x['name']
for k in'LR':
    g.j['meshes'].append({'name':'brow_'+k,'primitives':[{'attributes':dict(POSITION=g.add(b[k+'v'].astype(np.float32),'VEC3',34962,True),NORMAL=V34(b[k+'n']),COLOR_0=V34(b[k+'c'])),'indices':g.add(b[k+'f'].astype(np.uint16).reshape(-1,1),'SCALAR',34963),'material':len(g.j['materials'])-1}]});g.j['nodes'].append({'name':'brow_'+k,'mesh':len(g.j['meshes'])-1,'translation':b[k+'o'].tolist()});feat['children'].append(len(g.j['nodes'])-1)
# eyes: depth in the iris, a dark ring round it, and the shade of the lid on the white
for mi,mm in enumerate(g.j['meshes']):
    if mm['name'] not in('Sphere','Sphere.003'):continue
    wh,ir=mm['primitives'];p=g.acc(ir['attributes']['POSITION']);c=g.acc(ir['attributes']['COLOR_0']).astype(float);ct=(p.min(0)+p.max(0))/2;h=np.maximum((p.max(0)-p.min(0))/2,1e-6);r=np.hypot((p[:,0]-ct[0])/h[0],(p[:,1]-ct[1])/h[1]);pu=c.sum(1)<.13;rp=np.quantile(r[pu],.97) if pu.any() else .5;q=np.clip((r-rp)/(1-rp),0,1);a=np.arctan2(p[:,1]-ct[1],p[:,0]-ct[0]);yy=(p[:,1]-ct[1])/h[1]
    k=lambda *v:np.array(v)[None];col=k(.085,.36,.022)*(1-q[:,None])+k(.008,.125,.022)*q[:,None];col*=(1-.42*np.clip(yy*.9+.1,0,1))[:,None]*(1+.75*np.clip(-yy-.05,0,1))[:,None]*(1+.13*np.sin(a*17))[:,None];rg=np.clip((q-.74)/.16,0,1)[:,None];col=col*(1-rg)+k(.004,.035,.012)*rg;col[pu]=k(.002,.004,.004);ir['attributes']['COLOR_0']=g.add(col.astype(np.float32),'VEC3',34962)
    p=g.acc(wh['attributes']['POSITION']);yy=p[:,1]/.054;e=np.hypot(p[:,0],p[:,1])/.054;sh=np.clip((yy-.12)/.75,0,1);sh=sh*sh*(3-2*sh);c=1-sh[:,None]*k(.50,.52,.44)-np.clip((e-.75)/.25,0,1)[:,None]*k(.10,.20,.20);wh['attributes']['COLOR_0']=g.add(np.clip(c,0,1).astype(np.float32),'VEC3',34962)
g.save('hero.glb');import os;print(os.path.getsize('hero.glb')/1e6,len(m['P']),len(m['F']))
