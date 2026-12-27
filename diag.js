/* Rumble Run - performance readout. Only downloaded when the address has ?fps, so it costs nothing otherwise.
   Tap the title to fold it, "Copy" to put a report on the clipboard. */
(function(){ 'use strict'; if(!/[?&]fps/.test(location.search)) return;
const N=600, buf=new Float32Array(N); let bi=0, bn=0, last=0, cpuA=0, box, body, cv, g2, folded=false, t0=0, fails=[], loadMs=0, runs=[];
const P={m:[0,0],s:[0,0],o:[0,0],inst:0}, C={m:[0,0],s:[0,0],o:[0,0],inst:0}; window.RRDiag={P,fails,report};
addEventListener('error',e=>{ const u=e.target&&(e.target.src||e.target.href); if(u) fails.push(String(u).split('/').slice(-1)[0]); },true);
if(window.fetch){ const f=fetch; window.fetch=function(u){ return f.apply(this,arguments).then(r=>{ if(!r.ok&&/assets\//.test(r.url)) fails.push(r.status+' '+r.url.split('/').slice(-1)[0].split('?')[0]); return r; }); }; }
function hook(){ const o=renderer.renderBufferDirect; renderer.renderBufferDirect=function(cam,sc,g,mat,ob,gr){ const ix=g.index, n=ix?ix.count:g.attributes.position?g.attributes.position.count:0; let a=Math.max(0,g.drawRange.start), b=Math.min(n,g.drawRange.start+g.drawRange.count); if(gr){ a=Math.max(a,gr.start); b=Math.min(b,gr.start+gr.count); } const k=ob.isInstancedMesh?ob.count:1; const q=cam===camera?C.m:(typeof sun!=='undefined'&&sun.shadow&&cam===sun.shadow.camera)?C.s:C.o; if(ob.isMesh) q[0]+=Math.max(0,b-a)/3*k; q[1]++; if(ob.isInstancedMesh) C.inst+=k; return o.apply(this,arguments); }; }
const f0=n=>n>=1e6?(n/1e6).toFixed(2)+'M':n>=1e4?(n/1e3).toFixed(0)+'k':String(Math.round(n));
function stats(){ const n=Math.min(bn,N), a=Array.from(buf.subarray(0,n)).sort((x,y)=>y-x); if(!n) return {avg:0,low:0,worst:0}; const s=a.reduce((x,y)=>x+y,0), k=Math.max(1,Math.round(n/100)); return {avg:1000*n/s,low:1000*k/a.slice(0,k).reduce((x,y)=>x+y,0),worst:a[0]}; }
function lines(){ const q=stats(), K=window.RRGfx||{}, hz=window.RRPace?Math.round(1000/RRPace.iv):0, i=renderer.info, G=Game, L=LEVELS[G.levelIdx]; const pool=typeof Particles!=='undefined'&&Particles.pool||[]; const live=pool.filter(p=>p.visible).length;
  return [`fps ${q.avg.toFixed(0)} avg   ${q.low.toFixed(0)} low 1%   worst ${q.worst.toFixed(0)}ms   screen ${hz}Hz`,
  `cpu ${cpuA.toFixed(1)}ms   scale ${(K.scale||0).toFixed(2)} of ${(K.max||0).toFixed(2)}   ${Math.round(innerWidth*(K.scale||1))}x${Math.round(innerHeight*(K.scale||1))}   smooth ${K.samples||'-'}x`,
  `main ${f0(P.m[0])} tris ${P.m[1]} calls   shadow ${f0(P.s[0])} / ${P.s[1]}`,
  `all passes ${f0(P.m[0]+P.s[0]+P.o[0])} tris ${P.m[1]+P.s[1]+P.o[1]} calls   copies ${f0(P.inst)}`,
  `geo ${i.memory.geometries}   tex ${i.memory.textures}   shaders ${(i.programs||[]).length}`,
  `${GFX.tier} (${S.gfx})   ${L?L.name.slice(0,14):'-'}   ${G.state}   ${Math.round(-Player.pos.z)}m`,
  `foes ${(World.enemies||[]).filter(e=>!e.dead).length}   particles ${live}   load ${(loadMs/1000).toFixed(1)}s   missing ${fails.length}${fails.length?' '+fails.slice(-1)[0]:''}`]; }
function report(){ return ['Rumble Run '+(document.title||''),navigator.userAgent,`${innerWidth}x${innerHeight} @${devicePixelRatio}`,...lines(),...runs].join('\n'); }
function ui(){ box=document.createElement('div'); box.id='rrDiag'; box.style.cssText='position:fixed;left:calc(6px + env(safe-area-inset-left));top:64px;z-index:9999;background:rgba(10,6,16,.72);color:#dff;font:600 9px/1.45 ui-monospace,Menlo,monospace;border-radius:8px;padding:4px 7px;white-space:pre;pointer-events:none';
  const h=document.createElement('div'); h.style.cssText='display:flex;gap:10px;pointer-events:auto'; const t=document.createElement('span'), c=document.createElement('span'); t.textContent='PERF ▾'; c.textContent='Copy'; for(const e of[t,c]) e.style.cssText='padding:4px 6px;cursor:pointer;color:#ffe08a'; h.append(t,c); body=document.createElement('div'); cv=document.createElement('canvas'); cv.width=240; cv.height=34; cv.style.cssText='display:block;width:240px;height:34px'; g2=cv.getContext('2d'); box.append(h,cv,body); document.body.appendChild(box);
  t.onclick=()=>{ folded=!folded; body.style.display=cv.style.display=folded?'none':'block'; }; c.onclick=()=>{ const r=report(); const ok=()=>{ c.textContent='Copied'; setTimeout(()=>c.textContent='Copy',1200); }; if(navigator.clipboard) navigator.clipboard.writeText(r).then(ok,()=>prompt('Report',r)); else prompt('Report',r); }; }
function graph(){ const W=240,H=34; g2.clearRect(0,0,W,H); g2.fillStyle='rgba(255,255,255,.25)'; g2.fillRect(0,H-16.7/50*H,W,1); g2.fillRect(0,H-33.3/50*H,W,1); for(let i=0;i<W;i++){ const v=buf[(bi-W+i+N*2)%N]; if(!v) continue; g2.fillStyle=v<18?'#7be04a':v<35?'#ffc93c':'#ff5a4d'; const h=Math.min(H,v/50*H); g2.fillRect(i,H-h,1,h); } }
let lev=-1, seen=0;
(function tick(){ requestAnimationFrame(tick); if(typeof renderer==='undefined'||!renderer||typeof Game==='undefined') return; if(!box){ hook(); ui(); } const n=performance.now(), d=n-last; last=n;
  for(const k of['m','s','o']){ if(C[k][1]||k==='s') { P[k][0]=C[k][0]; P[k][1]=C[k][1]; } C[k][0]=C[k][1]=0; } if(C.inst) P.inst=C.inst; C.inst=0;
  if(window.RRPace) cpuA+=(RRPace.js-cpuA)*.05; const sh=window.RRStream?RRStream.shown:0; if(sh&&(sh!==seen||Game.levelIdx!==lev)){ loadMs=sh; bn=0; lev=Game.levelIdx; seen=sh; }
  if(Game.state==='play'&&d>0&&d<1000&&!document.hidden){ buf[bi]=d; bi=(bi+1)%N; bn++; if(bn&&bn%1800===0){ const q=stats(); runs.push(`${(LEVELS[Game.levelIdx]||{name:'?'}).name.slice(0,5)} ${Math.round(-Player.pos.z)}m ${q.avg.toFixed(0)}/${q.low.toFixed(0)} fps ${f0(P.m[0])} ${P.m[1]}c`); if(runs.length>40) runs.shift(); } }
  if(n-t0>500){ t0=n; if(!folded){ body.textContent=lines().join('\n'); graph(); } } })();
})();
