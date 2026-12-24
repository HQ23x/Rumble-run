"""Packs every .glb the game streams into a small .rrz (gzip) next to it, under assets/z/.
Vertex numbers are rounded to steps far below a pixel so they compress well; textures become webp; rigs and animation are untouched.
Run:  python3 tools/pack/pack.py            (only files that changed)"""
import json,struct,gzip,io,os,sys,glob,math
import numpy as np
from PIL import Image
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CT={5120:np.int8,5121:np.uint8,5122:np.int16,5123:np.uint16,5125:np.uint32,5126:np.float32};N={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
def pack(src,dst):
    b=open(src,'rb').read(); jl=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+jl]); bl=struct.unpack('<I',b[20+jl:24+jl])[0]; bn=bytearray(b[28+jl:28+jl+bl]); bv=j.get('bufferViews',[]); ac=j.get('accessors',[])
    ext=1.; done=set(); prim=[p for m in j.get('meshes',[]) for p in m['primitives']]
    for p in prim:
        a=ac[p['attributes']['POSITION']]
        if 'max' in a: ext=max(ext if ext!=1. else 0,max(x-y for x,y in zip(a['max'],a['min'])))
    pos=min(2.**-10,2.**math.floor(math.log2(max(ext,1e-3)/16384)))
    for p in prim:
        for k,i in list(p['attributes'].items())+[(k,i) for t in p.get('targets',[]) for k,i in t.items()]:
            if i in done: continue
            done.add(i); a=ac[i]
            if a['componentType']!=5126 and not(k.startswith('COLOR') and a['componentType']==5123) or 'bufferView' not in a or k.startswith(('WEIGHTS','JOINTS')): continue
            v=bv[a['bufferView']]; n=N[a['type']]; T=CT[a['componentType']]; st=v.get('byteStride',0) or n*T().nbytes; off=v.get('byteOffset',0)+a.get('byteOffset',0)
            arr=np.ndarray((a['count'],n),T,bytes(bn),off,(st,T().nbytes)).copy()
            if T is np.uint16: arr=((arr.astype(np.uint32)*255+32767)//65535*257).astype(np.uint16)
            else:
                s=pos if k=='POSITION' else 2.**-13 if k.startswith('TEX') else 2.**-8; arr=(np.round(arr.astype(np.float64)/s)*s+0.).astype(np.float32)
            np.ndarray((a['count'],n),T,bn,off,(st,T().nbytes))[:]=arr
            if k=='POSITION': a['min']=[float(x) for x in arr.min(0)]; a['max']=[float(x) for x in arr.max(0)]
    img={}
    for im in j.get('images',[]):
        if 'bufferView' not in im: continue
        v=bv[im['bufferView']]; o=v.get('byteOffset',0); raw=bytes(bn[o:o+v['byteLength']])
        try:
            I=Image.open(io.BytesIO(raw)); alpha=I.mode in('RGBA','LA','P'); f=io.BytesIO(); I.convert('RGBA' if alpha else 'RGB').save(f,'WEBP',quality=90,method=5,exact=True)
            if len(f.getvalue())<len(raw)*.92: img[im['bufferView']]=f.getvalue(); im['mimeType']='image/webp'
        except Exception as e: print('  image kept',src,e)
    out=bytearray()
    for i,v in enumerate(bv):
        o=v.get('byteOffset',0); d=img.get(i) or bytes(bn[o:o+v['byteLength']])
        while len(out)%4: out.append(0)
        v['byteOffset']=len(out); v['byteLength']=len(d); out+=d
    while len(out)%4: out.append(0)
    if j.get('buffers'): j['buffers'][0]['byteLength']=len(out)
    js=json.dumps(j,separators=(',',':')).encode(); js+=b' '*(-len(js)%4)
    g=struct.pack('<4sII',b'glTF',2,12+8+len(js)+8+len(out))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(out),b'BIN\0')+bytes(out)
    os.makedirs(os.path.dirname(dst),exist_ok=True); open(dst,'wb').write(gzip.compress(g,9,mtime=0)); return len(b),os.path.getsize(dst)
if __name__=='__main__':
    want=sys.argv[1:]; A=B=n=0
    for s in sorted(glob.glob(ROOT+'/assets/**/*.glb',recursive=True)):
        r=os.path.relpath(s,ROOT+'/assets')
        if want and not any(w in r for w in want): continue
        d=ROOT+'/assets/z/'+r[:-4]+'.rrz'
        if not want and os.path.exists(d) and os.path.getmtime(d)>os.path.getmtime(s): continue
        a,b=pack(s,d); A+=a; B+=b; n+=1
    print(n,'files',round(A/1e6,1),'MB ->',round(B/1e6,1),'MB')
