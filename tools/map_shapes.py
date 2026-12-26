# top view of every route, drawn from the game's own table
import re,math,json
from PIL import Image,ImageDraw,ImageFont
t=open('/home/claude/rumble-run/test.html').read();s=t[t.index('const ROUTES={')+13:];s=s[:s.index('\n};')+2]
R=dict((k,json.loads(v.replace("'",'"').replace('[.','[0.').replace(',.',',0.').replace('-.','-0.'))) for k,v in re.findall(r"'(\d-\d)':(\[.*?\]\]),?\n",s))
LEN={'1-1':1660,'1-3':546};N={'1':'Jungle','2':'Temple','3':'Factory','4':'Sky','5':'Caves','6':'Snow','7':'Swamp','8':'City'};C={'1':'#5fbf4a','2':'#e8a23c','3':'#e06a3a','4':'#5aa9e6','5':'#a66be0','6':'#7fd0e8','7':'#3f9b6e','8':'#d86aa0'}
S=2;W,H,L=1080,1000*2//1,0;im=Image.new('RGB',(1080*S,2060*S),'#17141f');d=ImageDraw.Draw(im);f=lambda z:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',z*S)
for n,k in enumerate(sorted(R)):
    r=28;seg=[]
    for q in R[k]:
        if isinstance(q,str):r=float(q[1:]);continue
        l=abs(q[0])*math.pi/180*r
        if l:seg.append((l,math.radians(q[0])/l,q[2]/(l+q[1])))
        seg.append((q[1],0,q[2]/(l+q[1])))
    x=z=th=h=0;P=[(0,0,0)];i=0;a=0
    for u in range(LEN.get(k,730)):
        while u>=a+seg[i][0]:
            a+=seg[i][0];i+=1
            if i>=len(seg):i=2
        th+=seg[i][1];h+=seg[i][2];x+=math.sin(th);z-=math.cos(th);P.append((x,z-h*.9,h))
    X=[p[0] for p in P];Z=[p[1] for p in P];ox,oy=(n%3)*360*S,(n//3)*256*S;w,hh=330*S,200*S;sc=min((w-50*S)/max(1,max(X)-min(X)),(hh-40*S)/max(1,max(Z)-min(Z)))
    d.rounded_rectangle((ox+10*S,oy+8*S,ox+350*S,oy+250*S),16*S,fill='#231f2e');d.text((ox+24*S,oy+16*S),f'{k}  {N[k[0]]}',font=f(15),fill='white')
    cx,cy=ox+180*S,oy+142*S;Q=[(cx+(a-(max(X)+min(X))/2)*sc,cy+(b-(max(Z)+min(Z))/2)*sc) for a,b,_ in P]
    d.line(Q,fill='#0d0b12',width=13*S,joint='curve');d.line(Q,fill=C[k[0]],width=8*S,joint='curve')
    for q,c in((Q[0],'white'),(Q[-1],'#ff4d4d')):d.ellipse((q[0]-7*S,q[1]-7*S,q[0]+7*S,q[1]+7*S),fill=c)
im.resize((1080,2060),Image.LANCZOS).save('Map shapes.png')
