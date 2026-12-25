"""Copies the approved test page to the live page, with its own copies of the scripts under live/.  python3 tools/golive.py"""
import re,shutil,os
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));rd=lambda f:open(os.path.join(R,f)).read()
t=rd('test.html').split('\n');o=rd('index.html').split('\n');f=lambda L,k:[l for l in L if l.lstrip().startswith('function '+k)];out=[]
for l in t:
    if l.startswith('<style>body.rr64 #menu .trailActions .play'):continue
    for k in('lsGet','lsSet'):
        if l.lstrip().startswith('function '+k):a=f(o,k);assert len(a)==1;l=a[0]
    out.append(l)
s='\n'.join(out);s,n=re.subn(r"Play Test \d+","Play",s);assert n;assert 'rr2-test' not in s
js=re.findall(r'src="([a-z]+\.js)',s);os.makedirs(os.path.join(R,'live'),exist_ok=True)
for j in js:shutil.copy(os.path.join(R,j),os.path.join(R,'live',j))
s=re.sub(r'src="([a-z]+\.js)',r'src="live/\1',s);open(os.path.join(R,'index.html'),'w').write(s);print('live:',js)
