import json,struct,numpy as np
CT={5120:np.int8,5121:np.uint8,5122:np.int16,5123:np.uint16,5125:np.uint32,5126:np.float32};NC={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
class G:
    def __init__(s,p):
        b=open(p,'rb').read();n=struct.unpack('<I',b[12:16])[0];s.j=json.loads(b[20:20+n]);s.b=b[28+n:]
        s.views=[s.b[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']] for v in s.j['bufferViews']]
    def acc(s,i):
        a=s.j['accessors'][i];v=s.j['bufferViews'][a['bufferView']];d=np.dtype(CT[a['componentType']]);c=NC[a['type']];st=v.get('byteStride',0) or d.itemsize*c;raw=s.views[a['bufferView']]
        o=a.get('byteOffset',0);n=a['count'];r=np.lib.stride_tricks.as_strided(np.frombuffer(raw,np.uint8)[o:],(n,d.itemsize*c),(st,1)).copy().view(d).reshape(n,c);return r
    def add(s,arr,typ,target=None,minmax=False,norm=False):
        arr=np.ascontiguousarray(arr);s.views.append(arr.tobytes());v={'buffer':0,'byteLength':arr.nbytes}
        if target:v['target']=target
        s.j['bufferViews'].append(v);ct=[k for k,d in CT.items() if d==arr.dtype.type][0];a={'bufferView':len(s.views)-1,'componentType':ct,'count':len(arr),'type':typ}
        if norm:a['normalized']=True
        if minmax:a['min']=arr.min(0).tolist();a['max']=arr.max(0).tolist()
        s.j['accessors'].append(a);return len(s.j['accessors'])-1
    def img(s,i,data,mime):
        im=s.j['images'][i];s.views[im['bufferView']]=data;im['mimeType']=mime
    def save(s,p):
        # drop unused accessors' data
        used=set()
        for m in s.j['meshes']:
            for pr in m['primitives']:
                used|=set(pr['attributes'].values());used.add(pr.get('indices'))
                for t in pr.get('targets',[]):used|=set(t.values())
        for k in s.j.get('skins',[]):used.add(k.get('inverseBindMatrices'))
        for a in s.j.get('animations',[]):
            for q in a['samplers']:used|={q['input'],q['output']}
        uv={s.j['accessors'][i]['bufferView'] for i in used if i is not None}|{im['bufferView'] for im in s.j.get('images',[])}
        for i in range(len(s.views)):
            if i not in uv:s.views[i]=b'\0\0\0\0'
        for i,a in enumerate(s.j['accessors']):
            if i not in used:a.update(count=1,componentType=5121,type='SCALAR',byteOffset=0);a.pop('min',0);a.pop('max',0)
        o=0;B=[]
        for v,d in zip(s.j['bufferViews'],s.views):
            v['byteOffset']=o;v['byteLength']=len(d);d=d+b'\0'*(-len(d)%4);B.append(d);o+=len(d)
        B=b''.join(B);s.j['buffers']=[{'byteLength':len(B)}];J=json.dumps(s.j,separators=(',',':')).encode();J+=b' '*(-len(J)%4)
        open(p,'wb').write(struct.pack('<4sII',b'glTF',2,28+len(J)+len(B))+struct.pack('<I4s',len(J),b'JSON')+J+struct.pack('<I4s',len(B),b'BIN\0')+B)
