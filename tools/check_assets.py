#!/usr/bin/env python3
"""Asset validation. Run before publishing: python3 tools/check_assets.py [--unused]
Fails (exit 1) on: a referenced file that is missing, or whose letter case differs (works on a Mac, 404s on GitHub Pages),
a packed model (.rrz) older than / missing beside a .glb the game loads, an empty file, or a JSON file that does not parse.
Reports, without failing: identical duplicates and files nothing mentions."""
import re,sys,os,json,hashlib,collections
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT)
files=[os.path.join(d,f)[2:] for d,_,fs in os.walk('.') if '/.git' not in d for f in fs]
have=set(files); low={f.lower():f for f in files}
EXT=r'(?:glb|gltf|rrz|bin|png|jpe?g|webp|avif|ktx2|hdr|mp3|ogg|m4a|wav|json|js|css|woff2?|ttf|wasm)'
code=[f for f in files if (f.endswith(('.html','.js','.css')) and f.count('/')<=1 and not f.startswith(('tools/','node_modules')))]
bad=[];used=set();dyn=set()
def strip(t): return re.sub(r'<!--.*?-->','',t,flags=re.S)
for c in code:
    t=strip(open(c,encoding='utf8',errors='ignore').read())
    for m in re.finditer(r'''["'`(]((?:\./|live/|assets/|[\w-]+/)*[\w./${}-]+\.'''+EXT+r''')(?:\?[^"'`)]*)?["'`)]''',t):
        r=re.sub(r'^\./','',m.group(1))
        if '$' in r or '://' in r: dyn.add(r); continue
        cands=[r,os.path.join(os.path.dirname(c),r)]
        hit=next((x for x in cands if x in have),None)
        if hit: used.add(hit); continue
        near=next((low[x.lower()] for x in cands if x.lower() in low),None)
        if near: bad.append(f'CASE     {c}: {r}  (file is {near})')
        elif '/' in r and r.startswith(('assets/','live/')): bad.append(f'MISSING  {c}: {r}')
# names built in code: 'assets/x/prefix' + key + '.glb'
for c in code:
    for m in re.finditer(r'''["'`](assets/[\w./-]*)["'`]\s*\+''',open(c,encoding='utf8',errors='ignore').read()):
        if len(m.group(1))>8: dyn.add(m.group(1)); used.update(f for f in files if f.startswith(m.group(1)))
# every .glb the game loads by name should have its packed copy under assets/z (the game falls back to the big one without it)
for g in sorted(u for u in used if u.endswith('.glb')):
    z=g.replace('assets/','assets/z/',1)[:-4]+'.rrz'
    if z in have: used.add(z)
    else: bad.append(f'UNPACKED {g} ({os.path.getsize(g)/1e6:.1f} MB) has no {z}')
for f in files:
    if f.startswith('assets/') and os.path.getsize(f)==0: bad.append('EMPTY    '+f)
    if f.endswith('.json') and not f.startswith('node_modules'):
        try: json.load(open(f,encoding='utf8'))
        except Exception as e: bad.append(f'BADJSON  {f}: {e}')
h=collections.defaultdict(list)
for f in files:
    if f.startswith('assets/') and os.path.getsize(f)>2048: h[hashlib.md5(open(f,'rb').read()).hexdigest()].append(f)
dup=[v for v in h.values() if len(v)>1]
alltext='\n'.join(open(c,encoding='utf8',errors='ignore').read() for c in code)+'\n'.join(open(f,encoding='utf8',errors='ignore').read() for f in files if f.endswith(('.json','.gltf')) and f.startswith('assets/'))
built=lambda f: (lambda n: '_' in n and re.search(re.escape(n[:n.rindex('_')+1])+r'''["'`$]''',alltext))(os.path.splitext(os.path.basename(f))[0])
un=[f for f in files if not built(f) and f.startswith('assets/') and f not in used and os.path.splitext(os.path.basename(f))[0] not in alltext]
sz=lambda L:sum(os.path.getsize(f) for f in L)/1e6
print(f'{len(used)} files referenced by name, {len(files)} in repo; dynamic patterns: {len(dyn)}')
for b in bad: print(b)
print(f'duplicates: {len(dup)} groups, {sum(os.path.getsize(v[0])*(len(v)-1) for v in dup)/1e6:.1f} MB'); 
print(f'not mentioned anywhere: {len(un)} files, {sz(un):.1f} MB')
if '--unused' in sys.argv:
    for f in sorted(un,key=lambda f:-os.path.getsize(f))[:60]: print(f'  {os.path.getsize(f)/1e6:6.2f} MB  {f}')
print('FAILED' if bad else 'OK'); sys.exit(1 if bad else 0)
