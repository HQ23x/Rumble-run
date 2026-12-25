from labels import *
def sub(P,F,FU,ext):
    e=np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]);k=np.sort(e,1);u,iv=np.unique(k,axis=0,return_inverse=True);iv=iv.ravel();m=len(P)+iv.reshape(3,-1).T   # m[:,0]=01, 1=12, 2=20
    P2=np.concatenate([P,P[u].mean(1)]);X=[np.concatenate([q,q[u].mean(1)]) for q in ext];a,b,c=F.T;ab,bc,ca=m.T
    F2=np.stack([np.c_[a,ab,ca],np.c_[ab,b,bc],np.c_[ca,bc,c],np.c_[ab,bc,ca]],1).reshape(-1,3);A,B,C=FU[:,0],FU[:,1],FU[:,2];AB,BC,CA=(A+B)/2,(B+C)/2,(C+A)/2
    FU2=np.stack([np.stack([A,AB,CA],1),np.stack([AB,B,BC],1),np.stack([CA,BC,C],1),np.stack([AB,BC,CA],1)],1).reshape(-1,3,2);return P2,F2,FU2,X
def build():
    global names_
    p,f,fu,ext=P,F,FU,[normals(P,F),capv.astype(float)[:,None]]
    for _ in range(2):p,f,fu,ext=sub(p,f,fu,ext)
    n=len(p);S=np.zeros((n,3));cn=np.zeros(n);bad=fu[:,0,0]<-.5;fu_i=f
    for k in range(3):
        b=np.full(3,.15);b[k]=.7;c=samp(np.einsum('i,fij->fj',b,fu));c[bad]=np.where((p[fu_i[bad][:,0]][:,1]>1.3)[:,None],[[232,132,44]],[[96,88,56]]);np.add.at(S,f[:,k],c);np.add.at(cn,f[:,k],1)
    c=S/np.maximum(cn,1)[:,None];A=adj(f,n)
    x,y,z=p.T;ax=abs(x);C=lab(c)
    head=(y>1.24)|((y>1.17)&(z>.12)&(ax<.2));earz=(ax>.13)&(y>1.235)&(z<.12)&~((ax<.23)&(y<1.29));arm=(ax>.15)&(y>.93)&(y<1.29)&~earz;belt=(y>.832)&(y<.925)
    Z=dict(fur=head|arm|((y>1.17)&(ax<.12)),cream=(head&(z>.02)&(y<1.5)&(ax<.24))|(ax>.66),ear=earz,nose=head&(z>.22)&(ax<.08)&(y>1.38),brow=head&False,mouth=head&(z>.08)&(y<1.42)&(ax<.17),eye=head&(z>.1)&(y>1.4)&(y<1.6)&(ax>.02),scarf=((ax<.165)&(y>1.1)&(y<1.3))|((x>.0)&(z>.02)&(y>.85)&(y<1.2)),shirt=(ax<.17)&(y>.91)&(y<1.24),vest=(ax<.26)&(y>.68)&(y<1.24)&((y>.925)|(ax>.125)),glove=(ax>.5)&(y>.9)&(y<1.25)&~earz,pants=(y<.835)&(y>.31),boot=(y<.312)&(y>.062),sole=(y<=.062),metal=(ax<.062)&(z>.1)&(y>.836)&(y<.94))
    names=list(names_);D=np.full((n,len(names)),1e3)
    for i,k in enumerate(names):
        d=np.min([np.sqrt(((C-lab([q]))**2*[.35,1,1]).sum(1)) for q in proto[k]],0);D[:,i]=np.where(Z[k],d,1e3)
    ix=names.index;D[:,ix('eye')]+=3;D[:,ix('vest')]+=3
    # whole ear is one colour, up to where it joins the head
    line=np.interp(y,[1.2,1.35,1.45,1.6,1.72,1.8],[.24,.235,.20,.158,.122,.11]);D[(ax>line)&(z<.04)&(y>1.26),ix('ear')]-=40;D[(z>.03)&(ax<line+.075)&(y>1.26)&(y<1.62),ix('ear')]=1e3;D[(ax<line-.03)&(y>1.26),ix('ear')]=1e3;hair=(z>.03)&(y>1.66);D[hair,ix('ear')]=1e3;D[hair,ix('fur')]=0
    D[(y<.76)&(ax<.13)&(y>.312),ix('vest')]=1e3;D[(ax>.8),ix('cream')]-=25;D[(ax>.5)&(y>.9)&(y<1.25)&~earz,ix('fur')]+=14
    names+=['belt'];D=np.c_[D,np.where(belt&(ax<.2),6.,1e3)];m=(ax<.062)&(z>.1)&(y>.836)&(y<.94);D[m]=1e3;D[m,ix('metal')]=0
    S=np.exp(-np.minimum(D,900)/7)+1e-9;S/=S.sum(1,keepdims=True);Q=S.copy()
    for _ in range(34):Q=S**.35*(.02+np.asarray(A@Q))**1.7;Q/=Q.sum(1,keepdims=True)
    q=Q.argmax(1);ear_=(q==ix('ear'))&(y<1.36)&(ax<.25);q[ear_]=ix('fur');mz=(y>1.25)&(y<1.425)&(z>.08)&(ax<np.interp(y,[1.25,1.30,1.36,1.40,1.425],[.06,.13,.205,.2,.17]))&(q==ix('fur'));q[mz]=ix('cream');q[(q==ix('shirt'))&(ax>.128)]=ix('vest');q[(y>1.58)&(q==ix('cream'))]=ix('fur')
    keepl=np.isin(q,[ix(k) for k in('nose','metal','eye','mouth')]);q0=q.copy()
    for _ in range(7):                      # borders shrink to clean curves
        H=np.eye(len(names))[q]
        for _ in range(9):H=np.asarray(A@H)
        q1=H.argmax(1);q=np.where(keepl|np.isin(q1,[ix(k) for k in('nose','metal','eye','mouth')]),q0,q1)
    bs=np.isin(q,[ix('boot'),ix('sole')]);q[bs]=np.where(y[bs]>.062,ix('boot'),ix('sole'))
    H=np.eye(len(names))[q]
    global HW;HW=H.copy()
    for _ in range(26):HW=.4*HW+.6*np.asarray(A@HW)
    for _ in range(7):H=.4*H+.6*np.asarray(A@H)
    L2=H.argmax(1)
    # colour smoothed inside each region only = "clean" version of what was there; the rest is kept as detail
    G=C.copy();w=np.ones(n);E=sp.coo_matrix(A);keep=L2[E.row]==L2[E.col];A2=sp.csr_matrix((E.data[keep],(E.row[keep],E.col[keep])),(n,n));dg=np.maximum(np.asarray(A2.sum(1)).ravel(),1e-6);A2=sp.diags(1/dg)@A2
    for _ in range(40):G=.4*G+.6*np.asarray(A2@G)
    return dict(p=p,f=f,fu=fu,n=ext[0]/np.linalg.norm(ext[0],axis=1,keepdims=True),cap=ext[1][:,0],H=H,HW=HW,L=L2,G=G,C=C,names=names,A=A)
if __name__=='__main__':
    d=build();pal=np.array([(240,140,44),(250,222,172),(122,58,36),(34,30,34),(20,160,255),(255,0,160),(120,255,120),(214,38,34),(255,255,255),(160,90,255),(0,200,200),(104,104,66),(110,60,36),(255,240,0),(255,160,255),(60,60,255)]);print({k:int((d['L']==i).sum()) for i,k in enumerate(d['names'])})
    p,f=d['p'],d['f'];im=np.zeros((900,1800,3),np.uint8);fn=np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]]);fn/=np.linalg.norm(fn,axis=1,keepdims=True)+1e-12;fl=d['L'][f[:,0]]
    for ox,s in((0,-1),(900,1)):
        o=np.argsort(s*p[f][:,:,2].mean(1));o=o[s*fn[o,2]>0]
        for t in o:cv2.fillConvexPoly(im,np.c_[ox+450+p[f[t],0]*470,870-p[f[t],1]*470].round().astype(np.int32),tuple(int(v*(.55+.45*abs(fn[t,2]))) for v in pal[fl[t]][::-1]))
    cv2.imwrite('lab.png',im);np.savez('fine.npz',**{k:v for k,v in d.items() if k not in('A','names')},names=np.array(d['names']))
