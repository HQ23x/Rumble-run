"""World 1 rocks, second set: chiselled cliffs in warm stone with moss caps. Same names and footprints as before. python rocks.py"""
from jungle import *
STONE=lambda p,n: mix(mix(rgb(0x4c4a4e),rgb(0xb9ad98),.44+.40*n.y+.95*fbm(p,1.3)),rgb(0x8a6a4c),(.10+1.6*fbm((p[0]*1.1,p[1]*4.2,p[2]*1.1),1.7))*.9)
def moss(base,k=.5):
    A,B=rgb(0x2c6f24),rgb(0xa2d640); return lambda p,n: mix(np.array(base(p,n)),mix(A,B,.32+.52*n.y+.9*fbm(p,2.4)),(n.y-k+.7*fbm(p,2.1))*7)
def tuft(b,p,s,k=4,seed=0):
    for i in range(k): a=(i+seed*.37)/k*TAU; leaf(b,p,(math.cos(a),0,math.sin(a)),1.7,.34*s,.11*s,lf(0x1c7030,0x5cbc3c,0xc6ec60,p,.34*s),1.2,3)
def vine(b,x,y,z,l,s=1):
    o=Vector((x,0,z)).normalized()*.05; b.tube([(x,y,z),(x+o.x,y-l*.5,z+o.z),(x+o.x*.6,y-l,z+o.z*.6)],[.022*s,.018*s,.008*s],duo(0x2f7a28,0x6ab83a),n=4,steps=2)
    for k in range(5): yy=y-l*(.12+.2*k); d=Vector((z,0,-x)).normalized()*(1 if k%2 else -1)+Vector((x,0,z)).normalized()*.6; leaf(b,(x+o.x,yy,z+o.z),(d.x,0,d.z),-.1,.17*s,.12*s,lf(0x2f8a28,0x7ccc3a,0xbcea5c,(x,yy,z),.17),.7,3)
def Outcrop(b):
    R=moss(STONE,.46); q=random.Random(5)
    for i,(x,y,z,w,h,d,t) in enumerate([(0,.40,0,.66,.60,.62,.1),(-.52,.24,.30,.44,.44,.42,-.2),(.60,.26,-.16,.46,.46,.46,.15),(.22,.15,.62,.42,.30,.34,.05),(-.28,.18,-.58,.44,.36,.40,-.1),(.84,.10,.42,.26,.20,.24,.2),(-.90,.08,-.12,.26,.18,.26,-.2)]):
        b.rock((x,y,z),(w,h,d),R,n=17+(i%3)*2,seed=i+11,bev=.035,rot=(t,.9*i,t*.6))
    for i in range(9): a=i*2.39996; tuft(b,(math.cos(a)*1.02,.0,math.sin(a)*1.02),1.0,3,i)
    tuft(b,(.05,.98,.0),.9,4,3); tuft(b,(-.5,.66,.34),.7,3,5)
def Basalt(b):
    """a crag: stands well when it is stretched tall, because every line in it runs upward or is a wide ledge"""
    R=moss(lambda p,n: np.array(STONE((p[0]*1.3,p[1]*2.6,p[2]*1.3),n)),.60); q=random.Random(9)
    cols=[(0,0,1.0,.46),(-.50,.16,.80,.40),(.52,.12,.86,.40),(.10,-.56,.70,.42),(-.46,-.46,.56,.36),(.60,-.44,.48,.34),(.12,.60,.58,.38),(-.62,.62,.34,.30),(.66,.62,.30,.28),(-.96,.02,.24,.24),(1.0,-.02,.22,.22)]
    for i,(x,z,h,r) in enumerate(cols):
        n=5+(i%2); a0=i*.7; bm=bmesh.new(); rings=[]; js=[q.uniform(.80,1.16) for _ in range(n)]
        for t,k in ((-.05,1.06),(.30,1.0),(.33,.90),(.66,.94),(.69,.82),(.93,.86),(1.0,.70)): rings.append([bm.verts.new((x+math.cos(a0+j/n*TAU)*r*k*js[j]*(1+.05*q.uniform(-1,1)),h*t+.012*q.uniform(-1,1),z+math.sin(a0+j/n*TAU)*r*k*js[j]*(1+.05*q.uniform(-1,1)))) for j in range(n)])
        for A,B in zip(rings,rings[1:]):
            for j in range(n): bm.faces.new((A[j],A[(j+1)%n],B[(j+1)%n],B[j]))
        bm.faces.new(rings[-1]); bmesh.ops.bevel(bm,geom=[e for e in bm.edges if abs(e.verts[0].co.y-e.verts[1].co.y)>h*.2],offset=.03,segments=1,affect='EDGES'); b._add(bm,R,'matte',14)
    for i in range(8): a=i*2.39996; tuft(b,(math.cos(a)*1.0,.0,math.sin(a)*1.0),1.0,3,i)
if __name__=='__main__':
    items=[]
    for n,f in(('Outcrop',Outcrop),('Basalt',Basalt)): reset(); random.seed(3); b=Boss(n); b.node('m'); f(b); items.append((n,bake(b,20,1.0)))
    write('/home/claude/rumble-run/assets/models/worlds/rocks.glb',items)
