from base import *
def lab(c):return cv2.cvtColor((np.asarray(c,np.float32).reshape(-1,1,3)/255),cv2.COLOR_RGB2LAB).reshape(-1,3)
# ---- repair 1: leftover old tail off, hole closed
x,y,z=P.T;t=(z<-.1)&(y>.4)&(y<1.0)&(abs(x)<.45)&(VC[:,0]>105)&(VC[:,0]>VC[:,2]*1.75);A1=adj(F,n)
# keep only the piece that contains the far tip
c,lb=sp.csgraph.connected_components(sp.csr_matrix(A1[t][:,t]));idx=np.where(t)[0];big=np.bincount(lb).argmax();t[:]=False;t[idx[lb==big]]=True
far=(z<-.178)&(y>.5)&(y<.95)&(abs(x)<.45)|((x>.22)&(z<-.1)&(y>.55)&(y<.9)&(VC[:,0]>VC[:,2]*1.5)&t);t|=far&(np.asarray(A1@t.astype(float))>0)
for _ in range(2):t=t|(np.asarray(A1@t.astype(float))>.01)&(z<-.06)
rm=t[F].any(1);print('tail faces',rm.sum());F2=F[~rm];FU2=FU[~rm]
def loops(F):
    e=np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]);S={tuple(q) for q in e.tolist()};nx={}
    for a,b in S:
        if (b,a) not in S:nx[a]=b
    out=[]
    while nx:
        s,b=nx.popitem();l=[s]
        while b!=s and b in nx:l.append(b);b=nx.pop(b)
        out.append(l)
    return out
c_,l_=sp.csgraph.connected_components(adj(F2,len(P)));bg=np.bincount(l_).argmax();kk=l_[F2[:,0]]==bg;F2=F2[kk];FU2=FU2[kk]
newP=[P];newF=[];cap=set();N0=len(P);k=N0;src=[]
for l in loops(F2):
    print('hole',len(l),P[l].mean(0).round(2));
    if len(l)<3:continue
    ring=np.array(l);c=P[ring].mean(0);R=max(1,int(len(l)/7)) if len(l)>12 else 0
    prev=ring
    for q in range(1,R+1):
        f=1-q/(R+1);new=c+(P[ring]-c)*f;newP.append(new);cur=np.arange(k,k+len(ring));k+=len(ring);src+=list(ring)
        for i in range(len(ring)):
            j=(i+1)%len(ring);newF+=[(prev[j],prev[i],cur[i]),(prev[j],cur[i],cur[j])]
        prev=cur
    newP.append(c[None]);src.append(ring[0])
    for i in range(len(ring)):newF.append((prev[(i+1)%len(ring)],prev[i],k))
    k+=1
P=np.concatenate(newP);src=np.array(src,int);WD=np.concatenate([WD,WD[src]]);VC=np.concatenate([VC,np.tile([[96,88,56]],(len(src),1))]);newF=np.array(newF,int);capv=np.arange(len(P))>=N0
F=np.concatenate([F2,newF]);FU=np.concatenate([FU2,np.full((len(newF),3,2),-1.)]);n=len(P)
use=np.unique(F);mp=-np.ones(n,int);mp[use]=np.arange(len(use));P=P[use];WD=WD[use];VC=VC[use];capv=capv[use];F=mp[F];n=len(P);A1=adj(F,n)
cg=capv.astype(float)
for _ in range(5):cg=np.maximum(cg,np.asarray(A1@cg))
for _ in range(60):P+=((A1@P)-P)*(cg>.02)[:,None]*.5
# ---- repair 2: ridge round the back of the head, lumps on the face sides, creased shoulders
x,y,z=P.T;ax=abs(x);sm=lambda e0,e1,v:(lambda t:t*t*(3-2*t))(np.clip((v-e0)/(e1-e0),0,1))
eline=np.interp(y,[1.2,1.35,1.45,1.6,1.72,1.8],[.24,.235,.20,.158,.122,.11])
back=sm(.03,-.05,z)*sm(1.255,1.30,y)*sm(1.70,1.62,y)*sm(eline+.02,eline-.015,ax);P1=P.copy()
for _ in range(220):P1+=((A1@P1)-P1)*back[:,None]*.6
# the smoothing pulls the skull in a little: push it back out so the head keeps its size
N1=normals(P1,F);dl=((P-P1)*N1).sum(1);dl=np.where(back>.02,dl,0)
for _ in range(60):dl+=((A1@dl)-dl)*(back>.02)*.6
P=P1+N1*(dl*back)[:,None]
sh=sm(.10,.15,ax)*sm(.30,.24,ax)*sm(1.0,1.06,y)*sm(1.30,1.24,y);
for _ in range(10):P+=((A1@P)-P)*sh[:,None]*.45
q=sm(.12,.17,ax)*sm(.36,.30,ax)*sm(.95,1.0,y)*sm(1.32,1.26,y)   # softer bending where the arm meets the vest
for _ in range(14):WD+=((A1@WD)-WD)*q[:,None]*.5
# ---- repair 3: the lumpy hair comes off (new hair is modelled in fluff.py); the skull closes over smoothly
import scipy.sparse.linalg as sla
x,y,z=P.T;ax=abs(x);el=np.sqrt((x/.205)**2+((y-1.478)/.212)**2+((z+.004)/.222)**2);eline=np.interp(y,[1.2,1.35,1.45,1.6,1.72,1.8],[.24,.235,.20,.158,.122,.11])
hr=(y>1.583)&(el>1.02)&(ax<np.where(y>1.62,eline+.012,eline-.004))|(y>1.70)&(ax<.135)|(y>1.568)&(z>.06)&(ax<.135);
for _ in range(4):hr=hr|(np.asarray(A1@hr.astype(float))>.01)&(y>1.575)&(ax<eline+.002)
c,lb=sp.csgraph.connected_components(sp.csr_matrix(A1[hr][:,hr]));ii=np.where(hr)[0];hr|=(y>1.722)|((y>1.57)&(y<1.66)&(z>.10)&(ax<.12))
cen=np.array([0,1.478,-.004]);RD=np.array([.205,.212,.222]);hr|=np.linalg.norm(P-np.array([-.078,1.61,.19]),axis=1)<.034
hr|=np.asarray(A1@hr.astype(float))>.34;F2=F[~hr[F].any(1)];FU2=FU[~hr[F].any(1)]
c_,l_=sp.csgraph.connected_components(adj(F2,n));bg=np.bincount(l_[F2[:,0]]).argmax();kk=l_[F2[:,0]]==bg;F2=F2[kk];FU2=FU2[kk]
newP=[P];newF=[];k=n;HNx=[np.zeros(n)];ap=np.array([0,1.69,.01]);proj=lambda q,f:cen+(q-cen)*(1+(1/np.linalg.norm((q-cen)/RD,axis=-1,keepdims=True)-1)*f)
for l in loops(F2):
    ring=np.array(l);c=P[ring].mean(0)
    if len(l)<3:continue
    big=len(l)>40;R=26 if big else max(1,len(l)//6);prev=ring;print('skull loop',len(l),c.round(2));ce=ap if big else c;B0=P[ring].copy()
    for q in range(1,R+1):
        f=1-q/(R+1);g_=1-f
        if big:
            B0=.5*B0+.25*(np.roll(B0,1,0)+np.roll(B0,-1,0));d0=(B0-cen)/RD;d1=(ce-cen)/RD;d=d0*f+d1/np.linalg.norm(d1)*g_*np.linalg.norm(d0,axis=1,keepdims=True);e0=np.linalg.norm(d0,axis=1,keepdims=True);d=d/np.linalg.norm(d,axis=1,keepdims=True)*(e0+(1-e0)*min(1,g_*3.2));new=cen+d*RD
        else:new=c+(P[ring]-c)*f
        newP.append(new);HNx.append(np.full(len(ring),min(1,g_*4)));cur=np.arange(k,k+len(ring));k+=len(ring)
        for a in range(len(ring)):
            b=(a+1)%len(ring);newF+=[(prev[b],prev[a],cur[a]),(prev[b],cur[a],cur[b])]
        prev=cur
    newP.append((cen+(ap-cen)/np.linalg.norm((ap-cen)/RD) if big else c)[None]);HNx.append(np.ones(1))
    for a in range(len(ring)):newF.append((prev[(a+1)%len(ring)],prev[a],k))
    k+=1
P=np.concatenate(newP);ad=len(P)-n;hd1=np.zeros((ad,len(names)));hd1[:,names.index('Head')]=1;WD=np.concatenate([WD,hd1]);VC=np.concatenate([VC,np.tile([[232,132,44]],(ad,1))]);capv=np.concatenate([capv,np.ones(ad,bool)]);w=np.concatenate(HNx);newF=np.array(newF,int);F=np.concatenate([F2,newF]);FU=np.concatenate([FU2,np.full((len(newF),3,2),-1.)]);n=len(P)
use=np.unique(F);mp=-np.ones(n,int);mp[use]=np.arange(len(use));P=P[use];WD=WD[use];VC=VC[use];capv=capv[use];w=w[use];F=mp[F];n=len(P);A1=adj(F,n)
sw=((w>0)&(P[:,1]>1.5)).astype(float)
for _ in range(4):sw=np.maximum(sw,np.asarray(A1@sw)*.9)
for _ in range(30):P+=((A1@P)-P)*sw[:,None]*.5
HN=np.where(P[:,1]>1.5,w*0,0);HC=cen
# ---- regions
x,y,z=P.T;ax=abs(x)
names_=['fur','cream','ear','nose','brow','mouth','eye','scarf','shirt','vest','glove','pants','boot','sole','metal']
proto=dict(fur=[(238,138,46),(190,90,22),(130,62,18),(215,110,30)],cream=[(236,196,140),(200,150,96),(250,220,170),(225,170,95)],ear=[(110,57,39),(80,40,28),(135,72,50)],nose=[(34,33,36),(60,58,62)],brow=[(70,32,16)],mouth=[(60,14,12),(110,40,34)],eye=[(225,222,215),(60,110,50),(20,24,20),(170,170,165)],scarf=[(150,28,20),(100,18,12),(180,40,32)],shirt=[(200,176,146),(160,135,108),(225,205,180)],vest=[(90,60,42),(60,40,28),(115,84,60),(150,120,90)],glove=[(121,61,36),(85,42,24),(150,84,52)],pants=[(93,86,54),(62,56,34),(125,116,80),(40,36,22)],boot=[(85,46,32),(55,30,20),(120,70,48)],sole=[(190,150,100),(150,110,70)],metal=[(190,150,90),(160,120,70)])
head=(y>1.24)|((y>1.17)&(z>.12)&(ax<.2));earz=(ax>.17)&(y>1.2)&(z<.12);arm=(ax>.215)&(y>.9)&(y<1.25)&~earz
Z=dict(fur=head|arm|((ax>.15)&(y>.95)&(y<1.25)),cream=(head&(z>.02)&(y<1.5)&(ax<.24))|(ax>.66),ear=earz,nose=head&(z>.22)&(ax<.08)&(y>1.38),brow=head&(z>.1)&(y>1.52)&(y<1.66)&(ax>.03),mouth=head&(z>.1)&(y<1.42)&(ax<.16),eye=head&(z>.1)&(y>1.4)&(y<1.6)&(ax>.02),scarf=(y>.85)&(y<1.3)&(ax<.3),shirt=(ax<.16)&(y>.86)&(y<1.24),vest=(ax<.26)&(y>.6)&(y<1.24),glove=(ax>.5)&(y>.9)&(y<1.25)&~earz,pants=(y<.92)&(y>.3),boot=(y<.42),sole=(y<.085),metal=(ax<.09)&(z>.1)&(y>.78)&(y<.96))
C=lab(VC);D=np.full((n,len(names_)),1e3)
for i,k in enumerate(names_):
    d=np.min([np.sqrt(((C-lab([p]))**2*[.35,1,1]).sum(1)) for p in proto[k]],0);D[:,i]=np.where(Z[k],d,1e3)
D[:,names_.index('vest')]+=2;D[:,names_.index('brow')]+=5;D[:,names_.index('eye')]+=2
S=np.exp(-D/7)+1e-9;S/=S.sum(1,keepdims=True)
Q=S.copy()
for _ in range(14):Q=S**.6*(.12+np.asarray(A1@Q))**1.6;Q/=Q.sum(1,keepdims=True)
for i,k in enumerate(names_):
    if k in('fur','ear','pants','boot'):pass
E=np.eye(len(names_))[Q.argmax(1)];B=E.copy()
for _ in range(2):B=.5*B+.5*np.asarray(A1@B)
LAB_=Q.argmax(1)
if __name__=='__main__':
    print({k:int((LAB_==i).sum()) for i,k in enumerate(names_)})
    pal=np.array([(240,140,44),(250,222,172),(122,58,36),(34,30,34),(20,160,255),(255,0,160),(120,255,120),(214,38,34),(255,255,255),(160,90,255),(0,200,200),(104,104,66),(110,60,36),(255,240,0),(255,160,255)])
    N=normals(P,F);im=np.zeros((900,2700,3),np.uint8)
    for ox,a,b,s in((0,0,2,-1),(900,0,2,1),(1800,2,0,1)):
        o=np.argsort(s*P[F].mean(1)[:,b]);
        for f in o:
            if s*N[F[f]].mean(0)[b]<0:continue
            q=np.c_[ox+450+(P[F[f],a]*(1 if s>0 or a==2 else 1))*470,870-P[F[f],1]*470].astype(np.int32);sh=.55+.45*N[F[f]].mean(0)[b]*s;cv2.fillConvexPoly(im,q,tuple(int(v*sh) for v in pal[np.bincount(LAB_[F[f]]).argmax()][::-1]))
    cv2.imwrite('lab.png',im)
