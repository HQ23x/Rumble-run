/* Rumble Run - frame pacing. Loaded right after the 3D engine, before anything asks for a frame.
   One heartbeat runs every animation loop. On 120 Hz and 144 Hz phones it runs every second refresh, so the game holds a steady 60 or 72 instead of wandering and heating the phone.
   Movement uses the screen's own clock, rounded to whole refreshes, so small timing jitter no longer shows as stutter. */
(function(){ 'use strict';
const P={div:1,iv:16.667,ts:0,js:0,lock:1,on:!/[?&]nopace/.test(location.search),n:0}; window.RRPace=P; if(!P.on) return;
const raf=window.requestAnimationFrame.bind(window); let q=[], id=0, last=0, ran=0; const hist=[];
window.requestAnimationFrame=f=>{ q.push([++id,f]); return id; }; window.cancelAnimationFrame=i=>{ q=q.filter(e=>e[0]!==i); };
raf(function beat(ts){ raf(beat); const d=ts-last; last=ts; if(d>3&&d<40){ hist.push(d); if(hist.length>=90){ hist.sort((a,b)=>a-b); const m=hist[22]; hist.length=0; P.iv=[1000/144,1000/120,1000/90,1000/60].reduce((a,b)=>Math.abs(b-m)<Math.abs(a-m)?b:a); P.div=P.iv<9?2:1; } }
  if(!q.length||ts-ran<P.iv*P.div*P.lock-P.iv*.5) return; ran=ts; const run=q;   // by the clock, not by counting refreshes: a busy phone refreshes less often, and skipping those as well would halve the rate again
  q=[]; P.ts=ts; P.n++; const t0=performance.now(); for(const [,f] of run) try{ f(ts); }catch(e){ setTimeout(()=>{ throw e; }); } P.js=performance.now()-t0; });
P.step=()=>P.iv*P.div*P.lock;
const _gd=THREE.Clock.prototype.getDelta; THREE.Clock.prototype.getDelta=function(){ const raw=_gd.call(this); if(!P.ts) return raw; if(this._rr===undefined){ this._rr=P.ts; return raw; } let d=P.ts-this._rr; this._rr=P.ts; if(d<=0) return Math.min(raw,.05); const v=P.step(), n=Math.round(d/v); if(n>=1&&n<=3&&Math.abs(d-n*v)<v*.35) d=n*v; return d/1000; };
})();
