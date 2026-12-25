# load, weld, repair
from glb import *
import cv2, scipy.sparse as sp
from scipy.spatial import cKDTree
g=G('/home/claude/rumble-run/assets/models/rumble/classic.glb');pr=g.j['meshes'][0]['primitives'][0];A=pr['attributes']
P0=g.acc(A['POSITION']).astype(float);UV=g.acc(A['TEXCOORD_0']);J0=g.acc(A['JOINTS_0']);W0=g.acc(A['WEIGHTS_0']).astype(float);I=g.acc(pr['indices']).reshape(-1,3).astype(int)
names=[g.j['nodes'][i]['name'].replace('mixamorig:','') for i in g.j['skins'][0]['joints']]
T=cv2.imread('/home/claude/audit/rt1.jpg')[:,:,::-1].astype(np.float32)
_,first,inv=np.unique(np.round(P0*2e4).astype(int),axis=0,return_index=True,return_inverse=True);inv=inv.ravel()
P=P0[first].copy();F=inv[I];ok=(F[:,0]!=F[:,1])&(F[:,1]!=F[:,2])&(F[:,0]!=F[:,2]);F=F[ok];FU=UV[I][ok]   # faces on welded points, old uv per corner
n=len(P);WD=np.zeros((n,len(names)));
for k in range(4):WD[np.arange(n),J0[first][:,k]]+=W0[first][:,k]
WD/=WD.sum(1,keepdims=True)
def samp(uv,T=T):
    h=T.shape[0];x=np.clip(uv[...,0]*h-.5,0,h-1.001);y=np.clip(uv[...,1]*h-.5,0,h-1.001);a=x.astype(int);b=y.astype(int);fx=(x-a)[...,None];fy=(y-b)[...,None]
    return ((T[b,a]*(1-fx)+T[b,a+1]*fx)*(1-fy)+(T[b+1,a]*(1-fx)+T[b+1,a+1]*fx)*fy).astype(np.float32)
def adj(F,n):
    e=np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]);e=np.concatenate([e,e[:,::-1]]);M=sp.csr_matrix((np.ones(len(e)),(e[:,0],e[:,1])),(n,n));M.data[:]=1;d=np.maximum(np.asarray(M.sum(1)).ravel(),1);return sp.diags(1/d)@M
# vertex colour = mean of triangle interiors around it (steadier than the corner pixel)
def vcol():
    S=np.zeros((n,3));C=np.zeros(n);B=[(.6,.2,.2),(.2,.6,.2),(.2,.2,.6),(1/3,)*3]
    for b in B:
        c=samp(np.einsum('i,fij->fj',np.array(b),FU))
        for k in range(3):np.add.at(S,F[:,k],c*b[k]);np.add.at(C,F[:,k],b[k])
    return S/np.maximum(C,1e-6)[:,None]
VC=vcol()
def normals(P,F):
    N=np.zeros_like(P);f=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]])
    for k in range(3):np.add.at(N,F[:,k],f)
    return N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12)
