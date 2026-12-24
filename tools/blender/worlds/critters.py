"""Small animals: a bird (or bat/moth by colour) with separate flapping wings marked in _GLOW (r = wing side). python critters.py"""
from scenery import *
def Bird(b):
    B=lambda p,n: mix(rgb(0xffffff),rgb(0x9a9a9a),.5-.5*n.y); 
    b.ball((0,.2,0),(.13,.13,.24),B,u=10,v=7); b.ball((0,.34,.17),(.1,.1,.11),B,u=9,v=6); b.lathe((0,.33,.27),[(.045,0),(0,.13)],flat(0xffb02a),rot=(P2,0,0),n=5,sub=None)
    b.plate((0,.2,-.3),[(-.05,.12),(.05,.12),(.11,-.14),(0,-.08),(-.11,-.14)],.03,B,'matte',rot=(P2,0,0),bev=0,sub=None)
    for s in(-1,1): b.ball((s*.075,.37,.22),(.025,.03,.02),flat(0x140c14),u=6,v=4); b.tube([(s*.05,.1,0),(s*.06,.0,.02)],[.014,.012],flat(0xffb02a),n=3,steps=1)
def Wing(b): b.plate((.27,.24,0),[(-.18,.09),(.05,.13),(.32,.02),(.16,-.05),(.0,-.12),(-.18,-.1)],.025,lambda p,n: mix(rgb(0xffffff),rgb(0xb0b0b0),p[0]*1.4),'matte',rot=(P2,0,0),bev=0,sub=None)
items=[]
for f in(Bird,Wing): reset(); b=Boss(f.__name__); b.node('m'); f(b); items.append((f.__name__,bake(b,8,.6)))
write('/home/claude/rumble-run/assets/models/worlds/critters.glb',items)
