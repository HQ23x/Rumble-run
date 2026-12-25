/* Rumble Run - streaming. Loaded right after the model loader, before anything asks for a model.
   1. every model comes from its packed copy in assets/z (about a third of the size); the full .glb is the fallback
   2. models that belong to one world wait until that world is about to start; the next level is fetched quietly while you play
   3. a level never starts half-dressed: the loading card stays up until its models are in */
(function(){ 'use strict';
const S={held:{},reg:{},want:new Set(),jobs:{},misses:[],bytes:0,files:0,on:!/[?&]nostream/.test(location.search)}; window.RRStream=S;
const P=THREE.GLTFLoader.prototype, raw=P.load, M=THREE.DefaultLoadingManager, canZip=typeof DecompressionStream!=='undefined';
const group=n=>{ let m; if(m=/models\/enemies\/([a-z]+?)(_rig)?\.glb/.exec(n)) return 'e:'+m[1]; if(m=/models\/bosses\/(thornback|clay_colossus)(_rig)?\.glb/.exec(n)) return 'b:'+m[1]; if(/levels\/l13_art/.test(n)) return 'l13'; return null; };
const LIM=4; window.RR_NOBITMAP=!/[?&]bitmap/.test(location.search);   // ordinary images: the browser may drop the decoded copy once it is on the graphics chip
const unzip=b=>new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
/* a few at a time: unpacking dozens of models at once is what pushes a phone's memory over the edge */
let busy=0; const wait=[]; const slot=()=>busy<LIM?(busy++,Promise.resolve()):new Promise(r=>wait.push(r)), free=()=>{ const n=wait.shift(); if(n) n(); else busy--; };
function run(ld,url,ok,prog,err){ return slot().then(()=>run1(ld,url,ok,prog,err)).then(v=>{ free(); return v; }); }
function run1(ld,url,ok,prog,err){ const name=url.split('?')[0]; return new Promise(done=>{ const fin=g=>{ try{ ok&&ok(g); }catch(e){ console.warn('[stream] '+name,e); } done(true); }, bad=e=>{ try{ err&&err(e); }catch(_){} done(false); }, plain=()=>raw.call(ld,url,fin,prog,bad);
  if(!canZip||!/^(\.\/)?assets\/.*\.glb$/.test(name)) return plain(); const z=name.replace(/^(\.\/)?assets\//,'assets/z/').replace(/\.glb$/,'.rrz')+'?v='+(window.ASSET_VER||'1'); M.itemStart(z);
  fetch(z).then(r=>{ if(!r.ok) throw new Error(r.status); return r.arrayBuffer(); }).then(b=>{ S.bytes+=b.byteLength; S.files++; const h=new Uint8Array(b,0,2); return h[0]===0x1f&&h[1]===0x8b?unzip(b):b; }).then(b=>ld.parse(b,name.replace(/[^/]*$/,''),g=>{ fin(g); M.itemEnd(z); },e=>{ M.itemEnd(z); plain(); })).catch(()=>{ M.itemEnd(z); plain(); }); }); }
const track=(g,p)=>{ (S.jobs[g]=S.jobs[g]||[]).push(p); p.then(()=>{ p.done=true; }); return p; };
P.load=function(url,ok,prog,err){ const g=S.on&&typeof url==='string'?group(url):null; if(g){ const f=()=>track(g,run(this,url,ok,prog,err)); (S.reg[g]=S.reg[g]||[]).push(f); if(!S.want.has(g)){ (S.held[g]=S.held[g]||[]).push(f); return; } f(); return; } if(typeof url!=='string'||!S.on) return raw.apply(this,arguments); track(g||'core',run(this,url,ok,prog,err)); };
function need(gs){ const out=[]; for(const g of gs){ S.want.add(g); const h=S.held[g]; if(h){ delete S.held[g]; h.forEach(f=>f()); } (S.jobs[g]||[]).forEach(p=>{ if(!p.done) out.push(p); }); } return out; }
S.need=need; S.miss=n=>{ if(S.misses.indexOf(n)<0){ S.misses.push(n); console.info('[stream] late model '+n); } need(['e:'+n]); };
/* ---------- what a level needs ---------- */
const MIX={beetle:'boar',clay:'sentinel'}, ALT={beetle:'boar',clay:'sentinel',buzzdrone:'drone',puffmoth:'drone',scarab:'drone',kite:'drone',jelly:'drone',owl:'drone',wisp:'drone',gearcopter:'drone',crab:'sentinel',sheep:'boar',penguin:'boar',knight:'sentinel'};
const BOSS={'3-B':'boltjaw','5-B':'prism','6-B':'yeti','7-B':'croaker','8-B':'tyrant','Bar':'baron','9-1':'rustfinal'};
S.art=(k)=>{ const A=window.RR63&&RR63.ART; if(!A||!RR63.artLoad||A.cache[k]) return null; const id='lv:'+k; return track(id,new Promise(r=>RR63.artLoad(k,()=>r(true)))); };
function list(i){ const L=LEVELS[i], out=new Set(); if(!L) return out; const k=L.name.slice(0,3), R=(window.RR44&&RR44.ROSTER)||{}, th=[L.theme]; if(k==='9-1'||k==='Bar') th.push('citadel','core'); for(const t of th){ const r=R[t]; if(r) for(const s of['walk','fly']) if(r[s]&&r[s][1]) out.add('e:'+r[s][1]).add('e:'+(MIX[r[s][1]]||r[s][1])); }
  if(L.graybox){ out.add('l13'); out.add('e:sentinel'); out.add('e:bat'); } if(k==='1-B') out.add('b:thornback'); if(k==='2-B') out.add('b:clay_colossus'); return out; }
S.list=list;
function prep(i,wait){ const L=LEVELS[i]; if(!L) return []; const k=L.name.slice(0,3), jobs=need(list(i)); if(i!==0&&!L.delta&&!L.graybox&&!L.arena&&!L.boss&&/^[1-8]-[1-3]$/.test(k)&&!(window.RR63&&RR63.noArt)){ const a=S.art(k); if(a) jobs.push(a); }
  if(BOSS[k]&&window.RRBoss&&RRBoss.load) for(const n of[BOSS[k],'props']){ const id='boss:'+n; if(!(S.jobs[id]||[]).length) track(id,RRBoss.load(n).catch(()=>{ S.jobs[id]=[]; })); (S.jobs[id]||[]).forEach(p=>{ if(!p.done) jobs.push(p); }); }
  return jobs; }
S.prep=prep;
/* ---------- keep only the stretch of campaign you are on ---------- */
function tidy(i){ const A=window.RR63&&RR63.ART; if(!A) return; const n=window.RR_nextOf?RR_nextOf(i):i+1, keep=[i,n].map(q=>LEVELS[q]&&LEVELS[q].name.slice(0,3)); for(const k in A.cache) if(keep.indexOf(k)<0){ const s=A.cache[k]; delete A.cache[k]; try{ s.traverse(o=>{ if(o.geometry) o.geometry.dispose(); [].concat(o.material||[]).forEach(m=>{ for(const q in m) if(m[q]&&m[q].isTexture) m[q].dispose(); }); }); }catch(e){} } }
/* models of worlds you have left are let go; they come back from the browser's own cache in a moment if you return */
function toss(root){ root&&root.traverse(o=>{ if(o.geometry) o.geometry.dispose(); [].concat(o.material||[]).forEach(m=>{ if(!m) return; for(const q in m) if(m[q]&&m[q].isTexture) m[q].dispose(); m.dispose&&m.dispose(); }); }); }
S.drop=function(i){ const n=window.RR_nextOf?RR_nextOf(i):i+1, keep=new Set([...list(i),...(LEVELS[n]?list(n):[])]); let c=0; const E=window.RR51; if(E&&E.rig) for(const g in S.reg){ if(g.slice(0,2)!=='e:'||keep.has(g)||!S.want.has(g)||(S.jobs[g]||[]).some(p=>!p.done)) continue; const k=g.slice(2); if(E.src[k]) toss(E.src[k]); if(E.rig[k]) toss(E.rig[k].scene); delete E.src[k]; delete E.rig[k]; S.want.delete(g); S.jobs[g]=[]; S.held[g]=S.reg[g].slice(); c++; }
  if(window.RRBoss&&RRBoss.release) for(const nm of RRBoss.release([BOSS[(LEVELS[i]||{name:''}).name.slice(0,3)],BOSS[(LEVELS[n]||{name:''}).name.slice(0,3)],'props'])) { S.jobs['boss:'+nm]=[]; c++; } return c; };
let tok=0, later=0; const $=id=>document.getElementById(id);
function card(on,i){ const t=$('levelTransition'); if(!t) return; if(on){ if(!t.classList.contains('rrHold')){ try{ showLevelTransition(i); }catch(e){} t.classList.add('rrHold'); let b=$('rrBar'); if(!b){ b=document.createElement('div'); b.id='rrBar'; b.innerHTML='<i></i>'; t.appendChild(b); } b.firstChild.style.width='4%'; } } else t.classList.remove('rrHold'); }
S.install=function(){ if(!S.on||S.in) return; S.in=true; const st=document.createElement('style'); st.textContent='#levelTransition.rrHold{opacity:1!important;pointer-events:all!important;transition:none!important}#rrBar{position:absolute;left:50%;bottom:9%;width:min(46vw,320px);height:10px;margin-left:calc(min(46vw,320px)/-2);border-radius:9px;background:rgba(20,8,30,.45);overflow:hidden;opacity:0;transition:opacity .2s}#levelTransition.rrHold #rrBar{opacity:1}#rrBar i{display:block;height:100%;border-radius:9px;background:linear-gradient(#ffe08a,#ffb01e);transition:width .25s}'; document.head.appendChild(st);
  const _b=Game.beginLevel; Game.beginLevel=function(fly){ const i=this.levelIdx, me=++tok, jobs=prep(i,true), go=()=>{ if(me!==tok) return; card(false); const r=_b.call(this,fly); clearTimeout(later); later=setTimeout(()=>{ tidy(i); try{ S.drop(i); }catch(e){ console.warn('[stream] drop',e); } ahead(i); },5000); return r; }; if(!jobs.length) return go();
    let n=0; const t0=performance.now(); this.state='loading'; card(true,i); jobs.forEach(p=>p.then(()=>{ n++; const b=$('rrBar'); if(b) b.firstChild.style.width=Math.round(8+92*n/jobs.length)+'%'; })); Promise.race([Promise.all(jobs),new Promise(r=>setTimeout(r,30000))]).then(()=>setTimeout(go,Math.max(0,250-(performance.now()-t0)))); }; };
function ahead(i){ if(S.tight||navigator.connection&&navigator.connection.saveData) return; const n=window.RR_nextOf?RR_nextOf(i):i+1; if(LEVELS[n]&&Game.state!=='menu') prep(n); }
/* if the browser killed the page last time (phones do this when memory runs out), start lighter instead of failing again */
{ const KEY='rr-alive', T='rr-tight', get=k=>{ try{ return localStorage.getItem(k); }catch(e){ return null; } }, set=(k,v)=>{ try{ v===null?localStorage.removeItem(k):localStorage.setItem(k,v); }catch(e){} }; const was=+get(KEY)||0; if(was&&Date.now()-was<120000) set(T,String(Math.min(2,(+get(T)||0)+1))); S.tight=/[?&]tight/.test(location.search)?2:+get(T)||0; const beat=()=>{ if(!document.hidden) set(KEY,String(Date.now())); }; beat(); setInterval(beat,5000); const off=()=>set(KEY,null); addEventListener('pagehide',off); document.addEventListener('visibilitychange',()=>document.hidden?off():beat()); setTimeout(()=>{ if(S.tight) set(T,String(S.tight-1)||null); },480000); }
/* the first level is fetched while the home screen is up */
S.boot=function(){ S.install(); prep(0); };
})();
