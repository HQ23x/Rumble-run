import sys
from fine import *
import labels
_n0=normals
def normals(P,F):
    N=_n0(P,F);k=labels.HN[:,None]
    if len(P)!=len(k):return N
    e=(P-labels.HC)/np.array([.205,.212,.222])**2;e/=np.linalg.norm(e,axis=1,keepdims=True)+1e-9;N=N*(1-k)+e*k;return N/(np.linalg.norm(N,axis=1,keepdims=True)+1e-9)
import xatlas
from scipy.ndimage import map_coordinates,gaussian_filter
d=build();np.savez('geo.npz',P=P,F=F,N=normals(P,F))
import subprocess;subprocess.run(['/tmp/bl/bin/python','ao.py'],check=True);AO=np.load('ao.npy');L1=adj(F,n)
for _ in range(2):AO=.5*AO+.5*np.asarray(L1@AO)
R=2048
at=xatlas.Atlas();at.add_mesh(P.astype(np.float32),F.astype(np.uint32),normals(P,F).astype(np.float32));co=xatlas.ChartOptions();co.max_cost=6.;co.normal_deviation_weight=1.2;co.max_iterations=3;po=xatlas.PackOptions();po.resolution=R;po.padding=6;po.bilinear=True;po.create_image=False
at.generate(co,po);vm,fi,uv=at[0];print('charts',at.chart_count,'util',at.utilization,'verts',len(vm),at.width,at.height);fi=fi.astype(int);uv=uv.astype(float)
# --- which triangle and where in it, for every texel
ID=np.full((R,R),-1,np.int32);U=uv[fi]*R
for t in range(len(fi)):cv2.fillConvexPoly(ID,np.round((U[t]-.5)*256).astype(np.int32),int(t),lineType=8,shift=8)
yy,xx=np.where(ID>=0);T_=ID[yy,xx];a,b,c=U[T_,0],U[T_,1],U[T_,2];q=np.c_[xx+.5,yy+.5];v0=b-a;v1=c-a;v2=q-a;den=v0[:,0]*v1[:,1]-v1[:,0]*v0[:,1];den[abs(den)<1e-9]=1e-9
B1=(v2[:,0]*v1[:,1]-v1[:,0]*v2[:,1])/den;B2=(v0[:,0]*v2[:,1]-v2[:,0]*v0[:,1])/den;BB=np.clip(np.c_[1-B1-B2,B1,B2],0,1);BB/=BB.sum(1,keepdims=True)
# same place on the fine grid (two halvings)
def down(t,b):
    k=np.where(b[:,0]>=.5,0,np.where(b[:,1]>=.5,1,np.where(b[:,2]>=.5,2,3)));o=b*2;r=np.empty_like(b)
    for i in range(3):m=k==i;r[m]=o[m];r[m,i]-=1
    # child 3 = (ab,bc,ca)
    m=k==3;r[m]=np.c_[1-o[m,2],1-o[m,0],1-o[m,1]];return t*4+k,np.clip(r,0,1)
t1,b1=down(T_,BB);t2,b2=down(t1,b1);f2=d['f'][t2]
ip=lambda X:(X[f2]*(b2[...,None] if X.ndim>1 else b2)).sum(1);ic=lambda X:(X[F[T_]]*(BB[...,None] if X.ndim>1 else BB)).sum(1)
pos=ic(P);nr=ic(normals(P,F));nr/=np.linalg.norm(nr,axis=1,keepdims=True)+1e-9;H=ip(d['H']);ao=ic(AO);G=ip(d['G']);old=lab(samp(np.einsum('ti,tij->tj',BB,FU[T_])));cap=ip(d['cap'])>.05
nm=d['names'];ix=nm.index;wn=np.arange(H.shape[1])[None]==H.argmax(1)[:,None];s2=np.where(wn,-1,H).max(1)[:,None];W=np.clip((H-np.where(wn,s2,H.max(1)[:,None]))*7+.5,0,1);W/=W.sum(1,keepdims=True)+1e-9;x,y,z=pos.T;ax=abs(x)
P2=normals(P,F);cv=((np.asarray(L1@P)-P)*P2).sum(1);
for _ in range(2):cv=.5*cv+.5*np.asarray(L1@cv)
curv=ic(cv)*400   # + hollow, - edge
pal=dict(fur=(232,116,28),cream=(238,200,142),ear=(108,46,27),nose=(30,25,30),brow=(58,25,14),mouth=(82,18,22),eye=(240,234,222),scarf=(200,24,24),shirt=(222,204,176),vest=(98,56,33),glove=(118,58,32),pants=(92,94,52),boot=(98,49,28),sole=(204,170,116),metal=(222,160,62),belt=(70,37,24))
PL=np.array([pal[k] for k in nm],float);Pl=lab(PL)
# --- 3D noise and combed fur
rng=np.random.default_rng(4);NV=128;noi=rng.random((NV,)*3).astype(np.float32);
def n3(p,f):return map_coordinates(noi,(p*f*1.0).T%NV,order=1,mode='grid-wrap')
def fbm(p,f):return (n3(p,f)+.5*n3(p+3.1,f*2.1)+.25*n3(p+7.7,f*4.3))/1.75
fd=np.zeros_like(pos);hd=(y>1.24)&(ax<.24);fd[:]=(0,-1,-.15)
hh=hd;fd[hh]=np.c_[x[hh]*1.4,-(.35+np.clip((1.62-y[hh])*2.0,-.8,1.3)),-1.0+np.clip((-z[hh]-.05)*7,0,1.2)]
face=hd&(z>.12);fd[face]=np.c_[np.sign(x[face])*(.5+3*ax[face]),(y[face]-1.47)*3.0,-.7+0*x[face]]
arm=(ax>.17)&(y<1.25)&(y>.9);fd[arm]=np.c_[np.sign(x[arm]),-.25+0*x[arm],-.35+0*x[arm]]
tu=(y>1.66)&(z>.0);fd[tu]=np.c_[x[tu]*0+.2,y[tu]*0+1,z[tu]*0+.6]
fd-=nr*(fd*nr).sum(1,keepdims=True);fd+=.35*(np.c_[n3(pos,22),n3(pos+5,22),n3(pos+9,22)]-.5)*2*np.linalg.norm(fd,axis=1,keepdims=True);fd-=nr*(fd*nr).sum(1,keepdims=True);fd/=np.linalg.norm(fd,axis=1,keepdims=True)+1e-9
def comb(f,ln,m=9):
    s=np.zeros(len(pos))
    for k in range(m):s+=n3(pos+fd*(k/(m-1)-.5)*ln,f)
    s/=m;return (s-s.mean())/s.std()
print('comb',flush=True);fine_=comb(300,.045);clump=comb(110,.07);big=comb(38,.10)
furm=W[:,[ix('fur'),ix('cream'),ix('ear')]].sum(1)*(1-.0*x);fing=(ax>.6)&(y<1.25);furm=np.where(fing,furm*.25,furm)
Lc=W@Pl;hgt=np.zeros(len(pos));mott=(fbm(pos,14)-.5)*2;res=np.clip(old-G,-28,28);res[cap]=0
# fur
s=clump*.55+big*.35+fine_*.4;Lc[:,0]+=furm*(s*3.4+mott*3);Lc[:,1]+=furm*(-s*1.0);Lc[:,2]+=furm*(s*1.6);hgt+=furm*(fine_*.5+clump*.7)*.0011
wf=W[:,ix('fur')];top=np.clip(nr[:,1],-1,1);Lc[:,0]+=wf*(top*5);Lc+=wf[:,None]*np.clip(-nr[:,1],0,1)[:,None]*np.array([-3,5,2])   # sun-bleached on top, redder underneath
bk=wf*np.clip((-z-.02)*8,0,1)*hd;Lc+=bk[:,None]*np.array([-5,5,3])*np.clip((1.62-y)*4,0,1)[:,None]                                   # deeper colour down the back of the head
we=W[:,ix('ear')];tip=np.clip((1.52-y)/.25,0,1);Lc+=we[:,None]*tip[:,None]*np.array([-9,1,-3]);Lc[:,0]+=we*5*(1-tip)
wc=W[:,ix('cream')];Lc[:,0]+=wc*res[:,0]*.30*(~fing);
# cloth and leather keep the old stitching, straps and pockets as detail
for k,a in dict(scarf=.35,shirt=.35,vest=.85,glove=.75,pants=.8,boot=.8,sole=.6,metal=1.,belt=.6,nose=.4,mouth=.6,eye=.5).items():Lc[:,0]+=W[:,ix(k)]*res[:,0]*a;Lc[:,1:]+=(W[:,ix(k)]*a*.4)[:,None]*res[:,1:]
wv=lambda f:(np.sin(y*f)*np.sin((x+z)*f));cl=W[:,ix('pants')];Lc[:,0]+=cl*(wv(1500)*1.6+mott*4+(fbm(pos,60)-.5)*7);hgt+=cl*wv(1500)*.00035
cl=W[:,ix('shirt')]+W[:,ix('scarf')];Lc[:,0]+=cl*(wv(1300)*1.3+mott*3);hgt+=cl*wv(1300)*.0003
le=W[:,[ix('vest'),ix('glove'),ix('boot'),ix('belt')]].sum(1);gr=fbm(pos,150)-.5;scr=np.clip(fbm(pos*np.array([1,.25,1]),90)-.62,0,1)*4;edge=np.clip(-curv,0,1);Lc[:,0]+=le*(gr*9+mott*5);Lc+=(le*np.clip(edge*1.3+scr*.6,0,1))[:,None]*np.array([17,4,9]);hgt+=le*gr*.0011
cl=W[:,ix('sole')];Lc[:,0]+=cl*(np.where(y<.012,-22,0)+(np.sin(np.arctan2(x-np.sign(x)*.19,z-.05)*46)*2.5)-14*np.clip((.016-abs(y-.034))/.004,0,0)+mott*4);Lc[:,0]-=cl*9*np.exp(-((y-.036)/.0035)**2)
bt=W[:,ix('boot')];mud=np.clip((.13-y)/.07,0,1)*np.clip(fbm(pos,40)*1.8-.55,0,1);Lc+=(bt*mud*.45)[:,None]*(lab([(176,128,82)])-Lc)
# stitching and hems along the edges of cloth and leather
HWt=ip(d['HW']);
for k,lv,col in(('vest',.70,(206,158,98)),('scarf',.70,(150,14,16)),('glove',.72,(196,140,84)),('belt',.66,(170,116,66))):
    v=HWt[:,ix(k)];on=W[:,ix(k)]>.9;gd=np.clip(1-abs(v-lv)/.022,0,1)*on;dash=np.clip((np.sin((y*1.0+x*.8+z*.8)*(430 if k!='scarf' else 0)+(0 if k!='scarf' else 1.6))+.35)*3,0,1);Lc+=(gd*dash*(.8 if k!='scarf' else .5))[:,None]*(lab([col])-Lc);hgt+=gd*dash*.0006
    eg=np.clip(1-abs(v-.56)/.05,0,1)*on;Lc[:,0]+=eg*5;hgt+=on*np.clip((v-.5)/.12,0,1)*.0011
sf=W[:,ix('shirt')];Lc[:,0]+=sf*((fbm(pos*np.array([1,.35,1]),16)-.5)*13);hgt+=sf*fbm(pos*np.array([1,.35,1]),16)*.004
sc=W[:,ix('scarf')];Lc[:,0]+=sc*((fbm(pos*np.array([.6,1,.6]),20)-.5)*10);hgt+=sc*fbm(pos*np.array([.6,1,.6]),20)*.003
# soft dark line where materials meet, and shade in the hollows
mx=H.max(1);seam=np.clip((.86-mx)*2.2,0,1)*np.where(wf+wc>.95,0,1);Lc[:,0]-=seam*13
sh=np.clip((1-ao)*1.25-.12,0,1);Lc[:,0]*=1-sh*.42;Lc[:,1]+=sh*5*(furm>.3);Lc[:,0]-=np.clip(curv,0,1.2)*7
rgb=np.clip(cv2.cvtColor(np.clip(Lc,[0,-120,-120],[100,120,120]).astype(np.float32).reshape(-1,1,3),cv2.COLOR_LAB2RGB).reshape(-1,3),0,1)
rough=.92-.0*x;rough=W@np.array([dict(fur=.86,cream=.86,ear=.84,nose=.22,brow=.9,mouth=.38,eye=.3,scarf=.8,shirt=.92,vest=.58,glove=.6,pants=.93,boot=.46,sole=.8,metal=.30,belt=.42)[k] for k in nm])+gr*.25*le
metal=W[:,ix('metal')]*.75
def img(v,ch):
    I=np.zeros((R,R,ch),np.float32);I[yy,xx]=v.reshape(len(v),ch);return I
M=(ID>=0).astype(np.float32)
def dil(I,it=9):
    I=I.copy();m=M.copy()
    for _ in range(it):
        s=cv2.blur(I*m[...,None],(3,3));w=cv2.blur(m,(3,3));s=s.reshape(I.shape);k=(m<.5)&(w>1e-4);I[k]=s[k]/w[k][:,None];m[k]=1
    return I
C_=dil(img(rgb,3));bgm=cv2.blur(C_,(64,64));C_[(cv2.dilate(M,np.ones((21,21)))<.5)]=rgb.mean(0);cv2.imwrite('hero_color.png',(C_[...,::-1]*255+.5).astype(np.uint8))
h=dil(img(hgt,1))[...,0];wpt=np.sqrt(np.linalg.norm(np.cross(P[F][:,1]-P[F][:,0],P[F][:,2]-P[F][:,0]),axis=1).sum()/np.abs((U[:,1,0]-U[:,0,0])*(U[:,2,1]-U[:,0,1])-(U[:,2,0]-U[:,0,0])*(U[:,1,1]-U[:,0,1])).sum());print('texel',wpt)
h=cv2.GaussianBlur(h,(0,0),.8);gx=cv2.Sobel(h,cv2.CV_32F,1,0,scale=1/8)/wpt;gy=cv2.Sobel(h,cv2.CV_32F,0,1,scale=1/8)/wpt;m=cv2.dilate(M,np.ones((9,9)));gx*=m;gy*=m
nn=np.dstack([-gx,gy,np.ones_like(gx)]);nn/=np.linalg.norm(nn,axis=2,keepdims=True);nn=cv2.resize(nn,(1024,1024),interpolation=cv2.INTER_AREA);cv2.imwrite('hero_normal.png',((nn[...,::-1]*.5+.5)*255+.5).astype(np.uint8))
orm=np.c_[furm*np.clip(ao*1.3,0,1),np.clip(rough,.12,1),metal];O=dil(img(orm,3));cv2.imwrite('hero_orm.png',cv2.resize((O[...,::-1]*255+.5).astype(np.uint8),(1024,1024),interpolation=cv2.INTER_AREA))
# whole ear hangs from its own joint: nothing of it stays stuck to the skull, and it bends smoothly at the top
el=(d['L'][:n]==ix('ear')).astype(float);ear=el.copy()
for _ in range(3):ear=.5*ear+.5*np.asarray(L1@ear)
ear=np.where(el>.5,np.maximum(ear,.85),ear*.5)
Y=P[:,1];AX=abs(P[:,0]);far=np.clip(((1.70-Y)/.17),0,1);far=np.maximum(far,np.clip((AX-.20)/.07,0,1));far=far*far*(3-2*far);k=np.clip(ear*far,0,1)
for _ in range(6):k=.5*k+.5*np.asarray(L1@k)
k*=np.where(ear>.02,1,0);iL,iR,iH=names.index('EarL'),names.index('EarR'),names.index('Head');lside=np.sign(P[WD[:,iL]>.3,0].mean());hd_=(Y>1.235)&(WD[:,[iL,iR,iH]].sum(1)>.3)
e=np.zeros_like(WD);e[:,iH]=1-k;m=np.sign(P[:,0])==lside;e[m,iL]=k[m];e[~m,iR]=k[~m];hh=hd_&((ear>.02)|(WD[:,[iL,iR]].sum(1)>.02));WD[hh]=e[hh]
np.savez('mesh_w.npz',WD=WD,names=np.array(names));np.savez('geo.npz',P=P,F=F,N=normals(P,F));np.savez('mesh.npz',P=P[vm],N=normals(P,F)[vm],UV=uv,F=fi,W=WD[vm]);print('done')
