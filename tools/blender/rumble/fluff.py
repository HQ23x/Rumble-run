# modelled fluff: hair, cheeks, nape, ears, elbows, brows, tail.   writes fluff.npz
import numpy as np,cv2
from scipy.spatial import cKDTree
m=np.load('geo.npz');P,F,N=m['P'],m['F'],m['N'];WD=np.load('mesh_w.npz')['WD'];names=list(np.load('mesh_w.npz')['names']);T=cKDTree(P);rng=np.random.default_rng(7)
lin=lambda c:np.where((c:=np.asarray(c,float)/255)<=.04045,c/12.92,((c+.055)/1.055)**2.4)
FUR,FURL,FURD,EAR,EARL,CRM,CRMD=[lin(c) for c in((206,92,20),(236,136,46),(132,44,9),(100,42,25),(150,74,44),(226,188,130),(178,128,74))]
unit=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-12);V=[];NO=[];CO=[];WW=[];FA=[];cnt=0
def add(v,n,c,w,f):
    global cnt;V.append(v);NO.append(n);CO.append(c);WW.append(w);FA.append(np.array(f)+cnt);cnt+=len(v)
def clump(root,d,ln,w,th=.55,bend=(0,0,0),c0=FUR,c1=FURL,cd=FURD,seg=7,ring=8,snap=True,wt=None,nrm=None,sink=.012,blend=.45,ref=None):
    root=np.asarray(root,float);i=T.query(root)[1]
    if snap:root=P[i];
    n0=N[i] if nrm is None else unit(np.asarray(nrm,float));wt=WD[i] if wt is None else wt;d=unit(np.asarray(d,float));b=np.asarray(bend,float)
    p0=root-n0*sink;p1=root+d*ln*.5+n0*ln*.10-b*ln*.5;p2=root+d*ln+b*ln*.6;s=np.linspace(0,1,seg+1)[:,None]
    C=(1-s)**2*p0+2*s*(1-s)*p1+s*s*p2;t=unit(2*(1-s)*(p1-p0)+2*s*(p2-p1));sd=unit(np.cross(t,n0 if ref is None else np.asarray(ref,float)));up=np.cross(sd,t);s=s[:,0];r=w*np.minimum(1,.80+.9*s)*np.clip(1-s**1.9,0,1)**.72;r[-1]=w*.05
    a=np.arange(ring)/ring*2*np.pi;ca,sa=np.cos(a),np.sin(a);lift=np.where(sa>0,1+.35*sa**4,.75)
    v=C[:,None]+sd[:,None]*(r[:,None]*ca)[...,None]+up[:,None]*(r[:,None]*sa*lift*th)[...,None];nn=unit(sd[:,None]*(ca*th)[None,:,None]+up[:,None]*(sa/lift)[None,:,None]+t[:,None]*.25)
    k=np.clip(1-s/.45,0,1)[:,None,None]*blend*1.6;nn=unit(nn*(1-np.clip(k,0,1))+n0*np.clip(k,0,1))
    g=np.clip((s-.15)/.85,0,1)[:,None];st=(.5+.5*np.sin(a*4+rng.random()*6))**2;top=np.clip(sa,0,1);col=c0+(c1-c0)*(g*(.55+.45*top))[...,None];col=col+(cd-col)*(np.clip(-sa,0,1)*.55*np.ones_like(g)+(1-top)*.12*st+.42*st*(1-.5*g))[...,None]*np.minimum(1,s*3)[:,None,None]
    f=[]
    for q in range(seg):
        for u in range(ring):
            A=q*ring+u;B=q*ring+(u+1)%ring;f+=[(A,B,A+ring),(B,B+ring,A+ring)]
    v=v.reshape(-1,3);f=np.array(f);fn=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);
    if (fn*nn.reshape(-1,3)[f[:,0]]).sum()<0:f=f[:,::-1]
    add(v,nn.reshape(-1,3),col.reshape(-1,3),np.tile(wt,(len(v),1)),f)
# --- hair: one big swept quiff with smaller locks round it, and a cowlick that shows from behind
hw=np.zeros(len(names));hw[names.index('Head')]=1
top=P[(abs(P[:,0])<.03)&(P[:,1]>1.6)][:,1].max();print('top',top)
def mound(c,rx,ry,rz):
    a=np.linspace(0,2*np.pi,20,endpoint=False);e=np.linspace(-.35,np.pi/2,8);v=np.array([[(np.cos(q)*np.cos(b),np.sin(q),np.cos(q)*np.sin(b)) for b in a] for q in e]);n=unit(v/np.array([rx,ry,rz]));v=v*np.array([rx,ry,rz])*(1+.05*np.sin(a*5+.6))[None,:,None]+np.asarray(c);f=[]
    for q in range(7):
        for k in range(20):A=q*20+k;B=q*20+(k+1)%20;f+=[(A,A+20,B),(B,A+20,B+20)]
    f=np.array(f);vv=v.reshape(-1,3);nn=n.reshape(-1,3);fn=np.cross(vv[f[:,1]]-vv[f[:,0]],vv[f[:,2]]-vv[f[:,0]]);f=f if (fn*nn[f[:,0]]).sum()>0 else f[:,::-1];add(vv,nn,np.tile(FUR,(len(vv),1)),np.tile(hw,(len(vv),1)),f)
mound((0,top-.022,.025),.092,.052,.105)
BK=(0,.2,-1)
H=[((.004,top+.012,.055),(.18,.86,.40),.200,.070,(.42,.05,.30),BK),((-.052,top+.002,.050),(-.48,.74,.40),.165,.058,(-.34,-.18,.25),BK),((.062,top-.002,.045),(.72,.58,.22),.150,.055,(.22,-.36,.05),BK),
   ((-.024,top-.004,.108),(-.42,.42,.80),.150,.056,(-.26,-.62,.02),None),((.036,top-.006,.104),(.40,.36,.84),.132,.052,(.22,-.60,.0),None),
   ((.002,top+.012,-.005),(.06,.80,-.42),.165,.062,(.12,-.22,-.40),(0,.4,1)),((-.050,top-.006,-.035),(-.42,.48,-.68),.135,.054,(-.14,-.44,-.14),None),((.052,top-.006,-.040),(.44,.44,-.70),.130,.054,(.12,-.44,-.14),None),((.0,top-.010,-.085),(.02,.22,-.92),.115,.054,(0,-.50,0),None)]
for r,d,l,w,b,rf in H:clump(r,d,l,w,.70,b,wt=hw,sink=.03,seg=11,ring=11,blend=.35,snap=False,nrm=unit(np.asarray(r)-np.array([0,1.478,0])),ref=rf)
for sx in(-1,1):
    for (yy,zz,l,w,dy) in((1.415,.055,.072,.042,-.42),(1.362,.075,.066,.038,-.80)):clump((sx*.232,yy,zz),(sx*.62,dy,-.42),l,w,.42,(sx*-.05,-.12,0),c1=lin((226,122,40)),wt=hw,blend=.62,sink=.016,seg=8,ring=9)
# --- tail: a real brush
pts=np.array([(0,.748,-.075),(0,.728,-.20),(.006,.742,-.33),(.03,.80,-.45),(.062,.90,-.535),(.075,1.01,-.545),(.050,1.125,-.485)]);rad=np.array([.030,.040,.062,.088,.094,.060,.003])
u=np.linspace(0,len(pts)-1,44);cr=lambda A,t:(lambda i,f:.5*(2*A[i]+(A[min(i+1,len(A)-1)]-A[max(i-1,0)])*f+(2*A[max(i-1,0)]-5*A[i]+4*A[min(i+1,len(A)-1)]-A[min(i+2,len(A)-1)])*f*f+(3*A[i]-A[max(i-1,0)]-3*A[min(i+1,len(A)-1)]+A[min(i+2,len(A)-1)])*f**3))(min(int(t),len(A)-2),t-min(int(t),len(A)-2))
C=np.array([cr(pts,t) for t in u]);R=np.maximum(np.array([cr(rad,t) for t in u]),.002);tg=unit(np.gradient(C,axis=0));t1,t2,t3=[names.index(k) for k in('Tail1','Tail2','Tail3')];hp=names.index('Hips')
def tw(s):
    w=np.zeros(len(names));z=np.interp(s,np.arange(len(pts)),[-.075,-.20,-.33,-.45,-.56,-.66,-.74]);a=np.interp(z,[-.75,-.40,-.28],[1,1,0][::1]) if False else np.clip((-z-.30)/.16,0,1);b=np.clip((-z-.14)/.15,0,1);h=np.clip((.105+z)/.03,0,1);w[t3]=a;w[t2]=(1-a)*b;w[t1]=(1-a)*(1-b)*(1-h*.5);w[hp]=(1-a)*(1-b)*h*.5;return w
ring=30;a=np.arange(ring)/ring*2*np.pi;sd=unit(np.cross(tg,(1,0,0)));bn=np.cross(tg,sd);v=C[:,None]+(sd[:,None]*np.cos(a)[None,:,None]+bn[:,None]*np.sin(a)[None,:,None])*(R[:,None]*(1+np.clip(u/2.2,0,1)[:,None]*(.115*(1-2*np.abs(np.sin(a[None]*2.5+u[:,None]*.8)))*-1+.035*np.cos(a[None]*11-u[:,None]*1.7))))[...,None];nn=unit(v-C[:,None]);tipk=np.clip((u[:,None]-3.35-.42*np.abs(((a[None]/np.pi*3.5)%2)-1))/.14,0,1);gv=(.84+.24*np.abs(np.sin(a[None]*2.5+u[:,None]*.8)))[...,None];col=(FUR+(CRM-FUR)*tipk[...,None])*gv
f=[]
for q in range(len(u)-1):
    for k in range(ring):A=q*ring+k;B=q*ring+(k+1)%ring;f+=[(A,B,A+ring),(B,B+ring,A+ring)]
f=np.array(f);vv=v.reshape(-1,3);fn=np.cross(vv[f[:,1]]-vv[f[:,0]],vv[f[:,2]]-vv[f[:,0]]);f=f if (fn*nn.reshape(-1,3)[f[:,0]]).sum()>0 else f[:,::-1];add(vv,nn.reshape(-1,3),col.reshape(-1,3),np.repeat(np.array([tw(t) for t in u]),ring,0),f)
# true surface normals, so the grooves catch the light
vv=V[-1];q=vv.reshape(len(u),ring,3);du=np.gradient(q,axis=0);dv=(np.roll(q,-1,1)-np.roll(q,1,1));nq=unit(np.cross(du,dv));nq*=np.sign((nq*unit(q-C[:,None])).sum(-1,keepdims=True)+1e-9);NO[-1]=unit(nq*.8+unit(q-C[:,None])*.2).reshape(-1,3)
np.savez('fluff.npz',V=np.concatenate(V),N=np.concatenate(NO),C=np.concatenate(CO),W=np.concatenate(WW),F=np.concatenate(FA));print('fluff',cnt,sum(map(len,FA)))
# --- brows: solid, on their own joints so they move with his expression
fr=(P[:,2]>.05)&(abs(P[:,0])<.2)&(P[:,1]>1.5)&(P[:,1]<1.75);TF=cKDTree(P[fr][:,:2]);PF,NF=P[fr],N[fr];B={}
for nm,sx in(('L',-1),('R',1)):
    ss=np.linspace(0,1,13);px=sx*(.040+.112*ss);py=1.622+.026*np.sin(ss*np.pi*.92)-.012*ss;j=TF.query(np.c_[px,py],k=6)[1];zz=PF[j][:,:,2].mean(1);no=unit(NF[j].mean(1));c=np.c_[px,py,zz];c[1:-1,2]=(c[:-2,2]+c[1:-1,2]*2+c[2:,2])/4;t=unit(np.gradient(c,axis=0));up=unit(np.cross(no,t))*sx;hh=.0140*np.clip(np.minimum(ss*7+.55,1)*(1-ss**2.6)**.7,.04,1);a=np.arange(10)/10*2*np.pi
    v=c[:,None]+no[:,None]*.004+(up[:,None]*(hh[:,None]*np.cos(a))[...,None]+no[:,None]*(hh[:,None]*.62*np.sin(a))[...,None]);n_=unit(up[:,None]*np.cos(a)[None,:,None]*.62+no[:,None]*np.sin(a)[None,:,None]);f=[]
    for q in range(12):
        for k in range(10):A=q*10+k;D=q*10+(k+1)%10;f+=[(A,D,A+10),(D,D+10,A+10)]
    f+=[(0,k,k+1) for k in range(1,9)]+[(120,120+k+1,120+k) for k in range(1,9)];f=np.array(f);vv=v.reshape(-1,3);nn=n_.reshape(-1,3);fn=np.cross(vv[f[:,1]]-vv[f[:,0]],vv[f[:,2]]-vv[f[:,0]]);bad=(fn*nn[f[:,0]]).sum(1)<0;f[bad]=f[bad][:,::-1];ctr=c[6];col=np.tile(lin((74,32,16)),(130,1))*(.75+.5*np.clip(n_.reshape(-1,3)[:,1:2],0,1));B[nm+'v']=vv-ctr;B[nm+'n']=nn;B[nm+'f']=f;B[nm+'c']=col;B[nm+'o']=ctr
np.savez('brows.npz',**B)
