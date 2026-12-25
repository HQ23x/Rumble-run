import bpy
import numpy as np,math
from mathutils.bvhtree import BVHTree
from mathutils import Vector as V
d=np.load('/home/claude/hero/geo.npz');P,F,N=d['P'],d['F'],d['N'];t=BVHTree.FromPolygons(P.tolist(),F.tolist());K=40;out=np.zeros(len(P))
u=[(math.sqrt((i+.5)/K),i*2.399963) for i in range(K)]
for i in range(len(P)):
    n=V(N[i]);a=n.orthogonal().normalized();b=n.cross(a);o=V(P[i])+n*.004;s=0
    for r,ph in u:
        w=a*(r*math.cos(ph))+b*(r*math.sin(ph))+n*math.sqrt(max(0,1-r*r));h=t.ray_cast(o,w,.28)
        s+=1 if h[3] is None else min(1,(h[3]/.28))**.7
    out[i]=s/K
np.save('/home/claude/hero/ao.npy',out)
