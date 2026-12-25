from glb import *
import cv2
g=G('/home/claude/rumble-run/assets/models/rumble/classic.glb');m=np.load('mesh.npz');W=m['W'];o=np.argsort(-W,1)[:,:4];w=np.take_along_axis(W,o,1);w/=w.sum(1,keepdims=True)
pr=g.j['meshes'][0]['primitives'][0];pr['attributes']=dict(POSITION=g.add(m['P'].astype(np.float32),'VEC3',34962,True),NORMAL=g.add(m['N'].astype(np.float32),'VEC3',34962),TEXCOORD_0=g.add(m['UV'].astype(np.float32),'VEC2',34962),JOINTS_0=g.add(o.astype(np.uint8),'VEC4',34962),WEIGHTS_0=g.add(w.astype(np.float32),'VEC4',34962));pr['indices']=g.add(m['F'].astype(np.uint16 if len(m['P'])<65536 else np.uint32).reshape(-1,1),'SCALAR',34963)
c=cv2.imread('hero_color.png');g.img(1,cv2.imencode('.jpg',c,[1,90])[1].tobytes(),'image/jpeg');g.img(2,cv2.imencode('.jpg',cv2.imread('hero_normal.png'),[1,93])[1].tobytes(),'image/jpeg')
g.views.append(cv2.imencode('.jpg',cv2.imread('hero_orm.png'),[1,90])[1].tobytes());g.j['bufferViews'].append({'buffer':0,'byteLength':0});g.j['images'].append({'name':'hero-orm','mimeType':'image/jpeg','bufferView':len(g.views)-1});g.j['textures'].append({'source':len(g.j['images'])-1});ti=len(g.j['textures'])-1
M=g.j['materials'][0];M['doubleSided']=False;M['normalTexture']={'index':2,'scale':1.0};M['pbrMetallicRoughness']={'baseColorTexture':{'index':1},'metallicRoughnessTexture':{'index':ti},'metallicFactor':1,'roughnessFactor':1};M['occlusionTexture']={'index':ti,'strength':0}
g.save('hero.glb');import os;print(os.path.getsize('hero.glb')/1e6,len(m['P']),len(m['F']))
