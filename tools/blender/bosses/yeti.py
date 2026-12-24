from kit import *
def fur(b,pts,L,w,paint,down=.75,n=4):
    """layered fur clumps: flat curved tufts lying along the coat"""
    for p,nr in pts:
        p,nr=Vector(p),Vector(nr).normalized(); g=(Vector((0,-1,0))*down+nr*.55+Vector((random.uniform(-.25,.25),0,random.uniform(-.25,.25)))).normalized(); l=L*random.uniform(.75,1.3)
        b.tube([p-nr*.12,p+g*l*.45+nr*.10,p+g*l],[w,w*.72,.0],paint,'matte',n=n,steps=2,ang=70,flat_=.5)
def ell(c,r,k,y0=-1,y1=1,skip=None):
    out=[]
    for i in range(k):
        y=1-2*(i+.5)/k; a=i*2.39996
        if not y0<=y<=y1: continue
        q=math.sqrt(1-y*y); d=(math.cos(a)*q,y,math.sin(a)*q); p=(c[0]+d[0]*r[0],c[1]+d[1]*r[1],c[2]+d[2]*r[2])
        if skip and skip(p): continue
        out.append((p,(d[0]/r[0],d[1]/r[1],d[2]/r[2])))
    return out
def build():
    b=Boss('yeti'); random.seed(7)
    F=lambda p,n: mix(rgb(0x9fc0e6),rgb(0xffffff),.62+.35*n.y+.5*fbm(p,1.2)); SK=lambda p,n: mix(rgb(0x3d6ea6),rgb(0x7fb4dc),.5+.4*n.y+.6*fbm(p,2)); IC=grad(0x4aa6ee,0xeafcff,3.5,7.5); DK=flat(0x23344e,.03); TU=flat(0xfff4dc,.03); TE=flat(0xffffff,.02)
    b.node('hips',(0,1.4,0))
    # legs
    for s,nm in((-1,'legL'),(1,'legR')):
        b.node(nm,(s*.85,1.5,0),'hips'); b.blob([((s*.95,1.15,0),(.82,.95,.85)),((s*1.0,.55,.1),(.66,.5,.7))],F,vox=.13,tris=700); fur(b,ell((s*.98,.95,.02),(.82,.95,.84),46,-.75,.5),.55,.19,F)
        b.blob([((s*1.05,.26,.42),(.6,.27,.86))],SK,vox=.09,tris=420)
        for k in(-1,0,1): b.ball((s*1.05+k*.34,.24,1.2),(.2,.2,.24),SK,u=10,v=7); b.lathe((s*1.05+k*.34,.2,1.36),[(.09,0),(.06,.12),(0,.26)],DK,'matte',rot=(1.9,0,0),n=7,sub=None)
    # torso
    b.node('body',(0,1.6,0),'hips')
    b.blob([((0,2.45,0),(1.6,1.25,1.3)),((0,3.7,-.12),(1.95,1.3,1.4)),((-1.35,4.35,-.1),(.95,.8,.95)),((1.35,4.35,-.1),(.95,.8,.95)),((0,4.75,-.35),(1.2,.7,.95))],F,vox=.16,tris=1500)
    b.blob([((0,2.65,.70),(1.14,1.1,.74)),((0,3.65,.72),(1.18,.72,.66))],SK,vox=.11,smooth=9,tris=1000)
    belly=lambda p:(p[2]>.55 and abs(p[0])<1.15 and p[1]<4.25)
    fur(b,ell((0,3.55,-.1),(2.0,1.75,1.42),250,-.8,.75,belly),.8,.26,F); fur(b,ell((0,2.3,0),(1.65,1.2,1.32),110,-.75,.3,belly),.7,.24,F)
    fur(b,[((math.cos(a)*1.25,2.55+1.45*math.sin(a) if False else 3.0+1.35*math.sin(a),1.05-.25*abs(math.cos(a))),(math.cos(a),0,.6)) for a in np.linspace(-.6,math.pi+.6,24)],.62,.2,F); fur(b,[((x,4.35-abs(x)*.12,1.3-abs(x)*.25),(x*.4,.1,.8)) for x in np.linspace(-1.1,1.1,15)],.75,.2,F)
    # ice growing out of the back
    for i,(x,y,z,l) in enumerate([(0,4.9,-1.1,1.9),(-.8,4.7,-1.05,1.5),(.8,4.7,-1.05,1.5),(-.4,3.9,-1.35,1.3),(.45,3.8,-1.35,1.35),(-1.35,4.75,-.55,1.25),(1.35,4.75,-.55,1.25),(0,3.0,-1.4,1.0)]): b.crystal((x,y,z),(x*.35,.95,-.85),l,.3,IC,tw=i); b.crystal((x+.22,y-.1,z),(x*.35+.5,.8,-.9),l*.55,.18,IC,tw=i+2,n=5)
    # ---- head
    b.node('head',(0,4.95,.35),'body')
    b.blob([((0,5.65,.3),(1.12,1.05,1.0)),((0,6.15,.1),(.8,.65,.75))],F,vox=.13,tris=700)
    b.blob([((0,5.62,1.0),(.8,.62,.42)),((0,5.25,1.12),(.78,.36,.42)),((0,6.02,1.1),(.78,.2,.32)),((0,5.6,1.42),(.24,.2,.2))],SK,vox=.075,smooth=4,tris=1200)
    fc=lambda p:p[2]>.75 and abs(p[0])<.85 and p[1]<6.15
    fur(b,ell((0,5.7,.22),(1.14,1.12,1.05),130,-.8,.9,fc),.55,.19,F); fur(b,[((x,6.3,1.0),(x*.5,.9,.7)) for x in np.linspace(-.6,.6,7)],.42,.16,F,down=-.4)
    fur(b,[((s*(.82+.05*k),5.8-k*.22,1.0),(s*1,0,.7)) for s in(-1,1) for k in range(5)],.55,.18,F)
    for s in(-1,1):
        b.ball((s*.36,5.74,1.32),(.24,.2,.16),flat(0xd8f8ff,0),'glow',u=14,v=9); b.ball((s*.33,5.73,1.45),(.08,.12,.05),flat(0x0a3a8a,0),'matte',u=8,v=6)
        b.tube([(s*.06,5.86,1.42),(s*.38,5.98,1.42),(s*.78,6.16,1.2)],[.1,.16,.08],DK,'matte',n=8)
        b.ball((s*.1,5.52,1.6),(.06,.05,.05),DK,u=8,v=6)
        b.tube([(s*.8,6.25,.1),(s*1.5,6.45,.05),(s*1.85,7.0,.25),(s*1.75,7.6,.55)],[.36,.31,.2,.0],IC,'crystal',n=9); b.tor((s*.95,6.3,.08),.36,.1,F,'matte',rot=(0,0,s*1.25),n=14,m=6)
    # jaw: underbite with tusks
    b.node('jaw',(0,5.2,.75),'head'); b.ball((0,5.1,1.22),(.62,.1,.32),flat(0x5a1830,.02),u=16,v=8)
    b.blob([((0,4.88,1.12),(.76,.25,.5)),((-.55,4.98,1.05),(.25,.24,.35)),((.55,4.98,1.05),(.25,.24,.35))],SK,vox=.075,tris=600)
    for x,h in((-.52,.55),(-.28,.24),(-.08,.2),(.12,.2),(.3,.24),(.52,.55)): b.lathe((x,5.02,1.46-abs(x)*.25),[(.12 if h>.4 else .08,0),(.09 if h>.4 else .06,h*.55),(0,h)],TU if h>.4 else TE,'matte',rot=(.1,0,-x*.35),n=8,sub=None,ang=80)
    fur(b,[((x,4.78,1.25-abs(x)*.3),(x*.6,-.3,.8)) for x in np.linspace(-.65,.65,11)],.62,.17,F,down=1)
    # ---- arms
    for s,nm in((-1,'armL'),(1,'armR')):
        b.node(nm,(s*1.9,4.35,0),'body'); b.blob([[((s*2.0,4.3,0),.72),((s*2.45,3.2,.1),.62),((s*2.5,2.1,.35),.66)]],F,vox=.14,tris=900)
        fur(b,ell((s*2.3,3.25,.12),(.72,1.35,.72),105,-.95,.9),.68,.21,F); fur(b,[((s*2.5+math.cos(a)*.6,1.95,.35+math.sin(a)*.6),(math.cos(a),0,math.sin(a))) for a in np.linspace(0,TAU,16)],.5,.18,F)
        b.blob([((s*2.52,1.35,.45),(.58,.6,.6)),((s*2.05,1.35,.78),(.22,.36,.24),(.3,0,s*.4))]+[((s*2.52+k*.3,.92,.72),(.18,.38,.22),(-.25,0,0)) for k in(-1,0,1)],SK,vox=.085,smooth=3,tris=1000)
        for k in(-1,0,1): b.lathe((s*2.52+k*.3,.66,.84),[(.1,0),(.07,.16),(0,.36)],DK,'matte',rot=(2.6,0,0),n=7,sub=None)
    return b
if __name__=='__main__': reset(); build().save('/home/claude/rumble-run/assets/models/bosses/yeti.glb')
