"""Copies the approved test page to the live page, with its own copies of the scripts under live/.  python3 tools/golive.py"""
import re,shutil,os,subprocess
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));rd=lambda f:open(os.path.join(R,f)).read()
s=rd('test.html')
s='\n'.join(l for l in s.split('\n') if not l.startswith('<style>body.rr64 #menu .trailActions .play'))
a="const SAVE_NS='rr2-test:';";assert s.count(a)==1;s=s.replace(a,"const SAVE_NS='';")   # the live page uses the players' own saves
src=subprocess.run(['git','-C',R,'rev-parse','--short=10','HEAD'],capture_output=True,text=True).stdout.strip();s,n=re.subn(r'(name="rr-build" content=")([^"]+)',lambda m:m[1]+'live, from '+m[2]+' '+src,s);assert n==1   # what the performance report calls this build
s,n=re.subn(r"Play Test \d+","Play",s);assert n;assert 'rr2-test' not in s
js=re.findall(r'src="([a-z]+\.js)',s);os.makedirs(os.path.join(R,'live'),exist_ok=True)
for j in js:shutil.copy(os.path.join(R,j),os.path.join(R,'live',j))
s=re.sub(r'src="([a-z]+\.js)',r'src="live/\1',s);open(os.path.join(R,'index.html'),'w').write(s);print('live:',js)
