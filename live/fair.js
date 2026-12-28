/* Rumble Run - fair fights. 1: enemy shots are real things: fireballs, burning clay pots and laser bolts, with a charge-up on the shooter, a burst where they hit and a ring where a thrown one lands.
   2: enemies are spread along the solid stretches: nobody flies over a jump, nobody stands in a crowd, and nobody attacks before Rumble is on the same ground. */
(function(){ 'use strict'; if(typeof buildLevel==='undefined'||typeof makeProjectile==='undefined') return;
const T=THREE, K=window.RRFair={err:null,last:null}, O=new T.Object3D(), V=new T.Vector3(), fail=e=>{ if(!K.err){ K.err=String(e&&e.stack||e); console.warn('[fair]',e); } };
/* ---------- the look of a shot: animated flames and laser bolts, drawn in flat paper-cut bands with a dark rim so they read on snow, sand and lava ---------- */
const N=96, shots=[], winds=[], bits=[], clouds=[]; let FX=null, RG=null; const P4=new T.Vector3(), Q4=new T.Vector3(), UP=new T.Vector3(0,1,0);
const VS=`attribute vec3 iP,iD; attribute vec4 iS; attribute vec2 iA; varying vec2 vP; varying float vL,vK,vR,vA,vB;
void main(){ vec4 c=viewMatrix*vec4(iP,1.); vec3 dv=(viewMatrix*vec4(iD,0.)).xyz; float l=length(dv.xy), r=iS.x; vec2 a=l>.02?dv.xy/l:vec2(0.,1.), s=vec2(a.y,-a.x); float L=iS.y*max(l,.3), pad=1.9; vec2 q=vec2(position.x*pad,mix(-pad,pad*.7+L/r,position.y)); vP=q; vL=L/r; vK=iS.z; vR=iS.w; vA=iA.x; vB=iA.y;
 c.xyz+=vec3(s*q.x*r+a*q.y*r,r*.4); gl_Position=projectionMatrix*c; }`;
const FSH=`varying vec2 vP; varying float vL,vK,vR,vA,vB; uniform float t;
float h(vec2 p){ return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453); }
float n(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y); }
float fb(vec2 p){ return n(p)*.6+n(p*2.1+7.)*.28+n(p*4.3+3.)*.12; }
float st(float e,float v){ float w=max(fwidth(v),.004); return smoothstep(e-w,e+w,v); }
void main(){ vec2 p=vP; vec3 c=vec3(0.); float A=0.;
 if(vK<.5){ /* flame */ float s=t*7.+vR*31., y=p.y/(vL+1.4), up=clamp(p.y,0.,9.); float w1=fb(vec2(p.x*.9+vR*9.,p.y*.75-s*.62)), w2=fb(vec2(p.x*2.1-vR*5.,p.y*1.5-s*1.15)); float x=p.x+(w1-.5)*1.5*smoothstep(-.2,2.2,p.y);
  float wd=p.y<0.?1.:pow(clamp(1.-p.y/(vL+1.1),0.,1.),.62); float d=p.y<0.?length(p):abs(x)/max(wd,.02); float H=1.-d+(w2-.5)*(.34+.75*smoothstep(0.,2.,p.y))-smoothstep(.35,1.05,y)*.55;
  float core=1.-length(vec2(x*1.15,p.y-.05)*vec2(1.,p.y>0.?.52:1.05)); core+=(w2-.5)*.35;
  float glow=exp(-max(0.,length(vec2(p.x,p.y-clamp(p.y,0.,vL*.55)))-.75)*2.6)*.55;
  c=vec3(1.,.22,.02); A=glow; float a0=st(-.02,H); c=mix(c,vec3(.30,.012,.02),a0); A=max(A,a0); c=mix(c,vec3(.93,.05,.012),st(.12,H)); c=mix(c,vec3(1.,.23,.01),st(.27,H)); c=mix(c,vec3(1.,.55,.03),st(.24,core)); c=mix(c,vec3(1.,.87,.22),st(.44,core)); c=mix(c,vec3(1.,1.,.82),st(.66,core)); }
 else if(vK<1.5){ /* laser bolt */ float yy=p.y-clamp(p.y,0.,vL), d=length(vec2(p.x,yy)); float k=.5+.5*sin(p.y*7.-t*46.), z=(n(vec2(p.y*2.6-t*30.,vR*9.))-.5)*.16; d+=z*smoothstep(.2,1.,d); float tp=1.-.35*smoothstep(0.,vL,p.y); d/=tp;
  float flare=max(0.,1.-abs(p.x)*9.)*exp(-abs(p.y)*1.7)+max(0.,1.-abs(p.y)*9.)*exp(-abs(p.x)*1.7); float glow=exp(-max(0.,d-.7)*2.9)*.75; c=vec3(.03,.55,1.); A=glow; float H=1.-d; float a0=st(.12,H); c=mix(c,vec3(.02,.03,.28),a0); A=max(A,a0); c=mix(c,vec3(.0,.33,1.),st(.26,H)); c=mix(c,vec3(.05,.86,1.),st(.40-.05*k,H)); c=mix(c,vec3(1.),st(.62,H)); float q=st(.3,flare); c=mix(c,vec3(.85,1.,1.),q); A=max(A,q); }
 else if(vK<2.5){ /* ember / spark */ float d=length(p)*1.5; A=st(-1.,-d); c=mix(vB>.5?vec3(.0,.4,1.):vec3(.95,.12,.01),vB>.5?vec3(.7,1.,1.):vec3(1.,.72,.1),st(-.62,-d)); }
 else if(vK<3.5){ /* burst */ float k=vA, a=atan(p.y,p.x), d=length(p)/1.75; float sp=.62+.38*abs(sin(a*4.+vR*20.))*(.75+.25*sin(a*9.+vR*7.)); float R=sp*(1.-pow(1.-k,3.)); float H=(R-d)/max(R,.05); float in0=smoothstep(.25,1.,k)*1.05; float hole=st(in0*R,d); vec3 a1=vB>.5?vec3(.02,.05,.4):vec3(.36,.02,.02), a2=vB>.5?vec3(.0,.5,1.):vec3(1.,.2,.01), a3=vB>.5?vec3(.6,1.,1.):vec3(1.,.8,.16); A=st(.0,H)*hole; c=mix(a1,a2,st(.1,H)); c=mix(c,a3,st(.34,H)); c=mix(c,vec3(1.,1.,.94),st(.62,H)); }
 else { /* spore cloud */ float d=length(p)/1.35, w=fb(p*1.3+vec2(vR*9.,-t*.55)), a=atan(p.y,p.x); float H=1.-d+(abs(sin(a*3.+vR*6.+t*.5))-.6)*.16+(w-.5)*.35; A=st(.06,H)*vA; c=mix(vec3(.22,.03,.36),vec3(.62,.16,.86),st(.16,H)); c=mix(c,vec3(.86,.42,1.),st(.26,H+(w-.5)*.6)); c=mix(c,vec3(1.,.80,1.),st(.60,H+(w-.5)*.8+p.y*.12)); }
 if(A<.01) discard; gl_FragColor=vec4(c,A);
#include <encodings_fragment>
}`;
let nq=0; function fx(){ if(FX) return FX; const g=new T.InstancedBufferGeometry(); g.setAttribute('position',new T.Float32BufferAttribute([-1,0,0,1,0,0,1,1,0,-1,1,0],3)); g.setIndex([0,1,2,0,2,3]); for(const [k,s] of[['iP',3],['iD',3],['iS',4],['iA',2]]){ const a=new T.InstancedBufferAttribute(new Float32Array(N*s),s); a.setUsage(T.DynamicDrawUsage); g.setAttribute(k,a); }
  const m=new T.ShaderMaterial({vertexShader:VS,fragmentShader:FSH,uniforms:{t:{value:0}},transparent:true,depthWrite:false,side:T.DoubleSide,extensions:{derivatives:true}}); m.userData.rr44=true; FX=new T.Mesh(g,m); FX.frustumCulled=false; FX.renderOrder=18; FX.name='rrShotFx'; FX.userData.rr44=FX.userData.rr45=true; FX.userData.rrOwn='shot';
  const ring=new T.RingGeometry(.78,1,40,1).rotateX(-Math.PI/2), mk=c=>{ const q=new T.MeshBasicMaterial({color:c,transparent:true,opacity:.95,depthWrite:false,side:T.DoubleSide,toneMapped:false}); q.userData.rr44=true; const o=new T.InstancedMesh(ring,q,12); o.frustumCulled=false; o.renderOrder=15; o.name='rrShotFx'; o.userData.rr44=o.userData.rr45=true; o.count=0; return o; }; RG=[mk(0x4a0a12),mk(0xff5a1e)]; return FX; }
/* made ahead of the first shot, while the loading card is up */ K.warm=()=>{ fx(); potMesh(); if(FX.parent!==scene){ scene.add(FX); RG.forEach(m=>scene.add(m)); } };
const warp=v=>{ const B=RR44.x45&&RR44.x45.bend; return B&&B.warp?B.warp(v):v; };
/* kind, place, tail direction (world), radius, tail length, seed, a, b */
function quad(kind,x,y,z,dx,dy,dz,r,L,seed,a,b){ if(nq>=N) return; const A=FX.geometry.attributes, i=nq++; warp(P4.set(x,y,z)); warp(Q4.set(x+dx*.6,y+dy*.6,z+dz*.6)).sub(P4); const l=Q4.length()||1; A.iP.setXYZ(i,P4.x,P4.y,P4.z); A.iD.setXYZ(i,Q4.x/l,Q4.y/l,Q4.z/l); A.iS.setXYZW(i,r,L,kind,seed); A.iA.setXY(i,a||0,b||0); }
function spark(x,y,z,vx,vy,vz,s,d,b,g){ if(bits.length>46) bits.shift(); bits.push({x,y,z,vx,vy,vz,s,d,b,g:g==null?3:g,t:0}); } const rr=(a,b)=>a+Math.random()*(b-a);
K.burst=function(x,y,z,b,s){ bits.push({burst:1,x,y,z,t:0,d:.34,s:s||1,b,seed:Math.random()}); for(let i=0;i<9;i++){ const a=i/9*6.283+rr(0,.5); spark(x,y,z,Math.cos(a)*rr(2.5,5.5),rr(1.5,5.5),Math.sin(a)*rr(2,4),rr(.07,.14),rr(.35,.6),b,-11); } };
/* o: k 'fire' | 'laser' | 'pot' | 'dart', r = size, mark = {x,y,z,t} where it will land */
let pot=null; function potMesh(){ if(!pot&&window.RRCrush&&RRCrush.kit){ const k=RRCrush.kit(); k.turn(0,0,0,[[0,-.62],[.34,-.6],[.62,-.28],[.70,.05],[.55,.38],[.30,.52],[.30,.62],[.42,.72],[.36,.78],[0,.70]],12,[0x9a3f2a,0xc8553a,0xe06a44,0x1fb5a8,0xe06a44,0xc8553a,0xffc23c,0xffc23c,0x3a1020]); for(let i=0;i<6;i++){ const a=i/6*6.283; k.box(Math.sin(a)*.68,.06,Math.cos(a)*.68,.2,.2,.08,0xffc23c,{ry:a,rz:.785,c:.02}); } pot=k.done(); } return pot; }
K.shot=function(m,o){ try{ o=o||{}; const s={m,k:o.k||'fire',r:o.r||.5,mark:o.mark||null,t:0,seed:Math.random(),px:m.position.x,py:m.position.y,pz:m.position.z,dx:0,dy:0,dz:-1,e:0}; if(s.k==='pot'&&potMesh()){ m.geometry=pot; m.material=RRCrush.mat(); m.scale.setScalar(.56); m.castShadow=true; } else if(s.k!=='dart') m.visible=false; if(shots.length>=16) shots.shift(); shots.push(s); }catch(e){ fail(e); } };
K.cloud=function(m){ m.visible=false; clouds.push({m,seed:Math.random()}); };
K.wind=function(e,k,kind){ let w=winds.find(w=>w.e===e); if(!w){ if(winds.length>=8) return; w={e,k:0,seed:Math.random(),em:0}; winds.push(w); } w.k=k; w.kind=kind||'laser'; w.on=true; };
const far=(x,y,z)=>Math.min(1.7,Math.max(1,camera.position.distanceTo(V.set(x,y,z))/16));   // a far shot is drawn a little bigger, so it can be seen coming
function rings(L){ let i=0; for(const s of L){ if(!s.mark||i>10) continue; const k=Math.min(1,s.t/s.mark.t), z=s.mark; for(const [r,c] of[[1.32-.5*k,0],[1.25-.5*k,1],[.2+.52*k,1]]){ const m=RG[c]; if(m.n>=12) continue; O.position.set(z.x,z.y+.13+c*.02,z.z); O.quaternion.set(0,0,0,1); O.scale.set(r,1,r); O.updateMatrix(); m.setMatrixAt(m.n++,O.matrix); } i++; } }
let clk=0; function draw(dt){ if(!shots.length&&!winds.length&&!bits.length&&!clouds.length){ if(FX) FX.visible=RG[0].visible=RG[1].visible=false; return; } fx(); if(FX.parent!==scene){ scene.add(FX); RG.forEach(m=>scene.add(m)); } clk+=dt; FX.material.uniforms.t.value=clk%1000; nq=0; RG[0].n=RG[1].n=0;
  for(let i=clouds.length-1;i>=0;i--){ const c=clouds[i], p=c.m.position; if(!c.m.parent){ clouds.splice(i,1); continue; } quad(4,p.x,p.y,p.z,0,1,0,c.m.scale.x*.86,0,c.seed,Math.min(1,c.m.material.opacity/.5),0); }
  rings(shots);
  for(let i=shots.length-1;i>=0;i--){ const s=shots[i], p=s.m.position; if(!s.m.parent){ if(s.k!=='dart') K.burst(s.px,s.py,s.pz,s.k==='laser'?1:0,s.k==='pot'?1.25:1); shots.splice(i,1); continue; } s.t+=dt; const g=far(p.x,p.y,p.z), pop=Math.min(1,.5+s.t*5); let dx=s.px-p.x, dy=s.py-p.y, dz=s.pz-p.z; const l=Math.hypot(dx,dy,dz); if(l>.002&&dt>0){ s.dx=dx/l; s.dy=dy/l; s.dz=dz/l; } s.px=p.x; s.py=p.y; s.pz=p.z; const R=s.r*g*pop;
    if(s.k==='laser') quad(1,p.x,p.y,p.z,s.dx,s.dy,s.dz,R*.82,R*5.4,s.seed,0,0);
    else if(s.k==='dart') quad(1,p.x+s.dx*.5,p.y,p.z,s.dx,s.dy,s.dz,.13,1.7,s.seed,0,0);
    else { const u=s.k==='pot'?1.1:.75, q=Math.hypot(s.dx,s.dy+u,s.dz)||1; quad(0,p.x,p.y+(s.k==='pot'?.18:0),p.z,s.dx/q,(s.dy+u)/q,s.dz/q,R*(s.k==='pot'?.78:1),R*3.1,s.seed,0,0); if(s.k==='pot'){ s.m.rotation.x+=dt*7; s.m.rotation.z+=dt*4; } }
    s.e-=dt; if(s.e<=0&&dt>0&&s.k!=='dart'){ s.e=s.k==='laser'?.07:.045; spark(p.x+rr(-.2,.2),p.y+rr(-.15,.25),p.z+rr(-.2,.2),s.dx*2+rr(-.7,.7),s.dy*2+rr(.2,1.6),s.dz*2,rr(.05,.11),rr(.3,.55),s.k==='laser'?1:0,2); } }
  for(let i=winds.length-1;i>=0;i--){ const w=winds[i]; if(!w.on||w.e.dead||!w.e.mesh){ winds.splice(i,1); continue; } if(Game.state==='play') w.on=false; const p=w.e.mesh.position, k=Math.min(1,w.k); V.copy(Player.pos); V.y+=.8; V.sub(p).normalize(); const fly=w.e.info&&w.e.info.fly, x=p.x+V.x*.95, y=p.y+(fly?V.y*.95:.75), z=p.z+V.z*.95, fire=w.kind!=='laser', R=(.12+.34*k)*far(x,y,z)*(1+.1*Math.sin(clk*40)); quad(fire?0:1,x,y,z,0,1,0,R,fire?R*2.2:.01,w.seed,0,0);
    w.em-=dt; if(w.em<=0&&dt>0){ w.em=.04; const a=rr(0,6.28), q=rr(.8,1.3); spark(x+Math.cos(a)*q,y+Math.sin(a)*q,z,-Math.cos(a)*q*3.4,-Math.sin(a)*q*3.4,0,rr(.05,.09),.28,fire?0:1,0); } }
  for(let i=bits.length-1;i>=0;i--){ const b=bits[i]; b.t+=dt; if(b.t>=b.d){ bits.splice(i,1); continue; } const k=b.t/b.d; if(b.burst){ quad(3,b.x,b.y,b.z,0,1,0,b.s*far(b.x,b.y,b.z),0,b.seed,k,b.b); continue; } b.vy+=b.g*dt; b.x+=b.vx*dt; b.y+=b.vy*dt; b.z+=b.vz*dt; quad(2,b.x,b.y,b.z,0,1,0,b.s*(1-k*k)*1.5,0,0,0,b.b); }
  const g=FX.geometry; g.instanceCount=nq; FX.visible=nq>0; for(const k of['iP','iD','iS','iA']) g.attributes[k].needsUpdate=true; for(const m of RG){ m.count=m.n; m.visible=m.n>0; m.instanceMatrix.needsUpdate=true; } }
/* ---------- straight shots: slower, bigger, and always announced ---------- */
const SPEED=8.5, _mp=makeProjectile; makeProjectile=function(){ const r=_mp.apply(this,arguments), p=World.projectiles[World.projectiles.length-1]; if(p){ p.v.setLength(SPEED); p.life=3; K.shot(p.mesh,{k:'laser',r:.62}); } return r; };
const WIND=.7, _ue=updateEnemies; updateEnemies=function(dt){ try{ const P=Player.pos; for(const e of World.enemies){ if(e.dead||e.custom||!e.info||!e.info.fly||!e.info.shoot) continue; const m=e.mesh.position, d=Math.hypot(P.x-m.x,P.z-m.z), ok=m.z<P.z-2&&d<17&&d>4&&K.home(e); if(!ok){ e.shootT=Math.max(e.shootT,WIND+.05); continue; } if(e.shootT<WIND){ if(e.shootT-dt>0) K.wind(e,1-e.shootT/WIND); e.state='charge'; } else e.state='patrol'; } }catch(x){ fail(x); } return _ue.apply(this,arguments); };
/* ---------- nobody starts a fight across a gap ---------- */
K.home=e=>e.rrFrom==null||-Player.pos.z>=e.rrFrom-1.5;
/* ---------- where enemies may stand ---------- */
const FLYH={jelly:2.15,owl:1.75,bat:2.2,puffmoth:2.15}, BASE=2.15;
function floorMap(){ const W=World, len=Math.ceil(W.length||300)+30, G=new Array(len).fill(null);
  for(const s of W.solids){ if(!s.c||!s.h||s.kind==='wall'||s.kind==='crate'||s.kind==='moving'||s.kind==='falling'||s.type==='falling'||s.valley) continue; if(s.h.x<1.5||s.h.z<.4) continue; const t=s.c.y+s.h.y, a=Math.max(0,Math.ceil(-s.c.z-s.h.z)), b=Math.min(len-1,Math.floor(-s.c.z+s.h.z)); if(s.mesh&&s.mesh.userData.conv) continue;
    for(let d=a;d<=b;d++){ const g=G[d]; if(!g) G[d]={t,l:s.c.x-s.h.x,r:s.c.x+s.h.x}; else if(Math.abs(g.t-t)<.35){ if(s.c.x-s.h.x<=g.r+.3&&s.c.x+s.h.x>=g.l-.3){ g.l=Math.min(g.l,s.c.x-s.h.x); g.r=Math.max(g.r,s.c.x+s.h.x); } } else if(t>g.t&&s.h.x*2>=g.r-g.l-.5) G[d]={t,l:s.c.x-s.h.x,r:s.c.x+s.h.x}; } }
  return G; }
K.floorMap=floorMap;
function runsOf(G){ const R=[]; let a=null; for(let d=0;d<=G.length;d++){ const g=G[d], p=G[d-1]; if(a!==null&&(!g||Math.abs(g.t-p.t)>.6)){ R.push([a,d-1]); a=null; } if(g&&a===null) a=d; } return R; }
K.spread=function(){ const W=World, L=LEVELS[Game.levelIdx]||{}; const E=(W.enemies||[]).filter(e=>!e.dead&&e.mesh&&e.custom!=='mine'); if(!E.length) return null; const G=floorMap(), R=runsOf(G), end=W.goal?-W.goal.z:(W.length||300);
  const bad=[]; const no=(a,b)=>bad.push([a,b]); for(const c of W.crates||[]) if(c.type==='checkpoint'){ const d=-c.mesh.position.z; no(d-4,d+9); } for(const h of W.hazards||[]){ const p=h.mesh?h.mesh.position:h.head?h.head.position:null, d=h.d!=null?h.d:p?-p.z:null; if(d!=null) no(d-3.5,d+3.5); } const M=window.RR44&&RR44.x45&&RR44.x45.mech; if(M){ (M.dartWalls||[]).forEach(w=>no(-w.z-4.5,-w.z+4.5)); (M.pistons||[]).forEach(w=>{ if(w.z!=null) no(-w.z-3.5,-w.z+3.5); }); }
  const chase=W.chase; const run=d=>R.find(r=>d>=r[0]&&d<=r[1]); const crate=(x,d)=>(W.crates||[]).some(c=>!c.broken&&Math.abs(-c.mesh.position.z-d)<1.7&&Math.abs(c.mesh.position.x-x)<1.7);
  const fits=(d,fly)=>{ if(d<24||d>end-9) return false; const r=run(Math.round(d)); if(!r) return false; if(fly?(r[1]-r[0]<11||d<r[0]+5||d>r[1]-3.5):(r[1]-r[0]<7||d<r[0]+3.2||d>r[1]-2)) return false; if(bad.some(b=>d>b[0]&&d<b[1])) return false; return true; };
  const GAP=12.5, kept=[], out={was:E.length,moved:0,cut:0}; const clear=(d,x)=>kept.every(k=>Math.abs(k-d)>=x);
  E.sort((a,b)=>b.mesh.position.z-a.mesh.position.z);
  for(const e of E){ const m=e.mesh.position, d0=-m.z, fly=!!e.info.fly, inCh=chase&&d0>chase.startD-2&&d0<chase.endD+2; let at=null; if(inCh&&!fly&&clear(d0,9)){ kept.push(d0); continue; }
    if(fits(d0,fly)&&clear(d0,GAP)) at=d0; else for(let s=1;s<=34&&at===null;s++) for(const d of[d0+s,d0-s]) if(fits(d,fly)&&clear(d,GAP)&&!(chase&&d>chase.startD-4&&d<chase.endD+2)){ at=d; break; }
    if(at===null){ e.dead=true; e.mesh.visible=false; if(e.mesh.parent) e.mesh.parent.remove(e.mesh); W.enemies.splice(W.enemies.indexOf(e),1); out.cut++; continue; }
    const g=G[Math.round(at)], r=run(Math.round(at)), w=Math.max(0,(g.r-g.l)/2-1.3), cx=(g.l+g.r)/2; let x=at===d0?m.x:cx+Math.max(-w,Math.min(w,(kept.length%2?1:-1)*1.2)); x=Math.max(cx-w,Math.min(cx+w,x)); if(!fly) for(const q of[0,1.8,-1.8,2.6,-2.6]) if(Math.abs(x+q-cx)<=w&&!crate(x+q,at)){ x+=q; break; }
    if(Math.abs(at-d0)>.5) out.moved++; const y=fly?g.t+(FLYH[e.rrKind]||BASE):(at===d0?m.y:g.t+(e.half?e.half.y:.8)); m.set(x,y,-at); e.x0=e.startX=e.lastX=x; e.lastZ=-at; e.baseY=y; e.ai=null; if(e.range>w) e.range=Math.max(.8,Math.min(e.range,w)); e.rrFrom=r[0]; kept.push(at); }
  out.now=W.enemies.length; return K.last=out; };
const _bl=buildLevel; buildLevel=function(i){ shots.length=winds.length=bits.length=clouds.length=0; const r=_bl.apply(this,arguments); try{ const L=LEVELS[i]||{}; if(i>0&&i<26&&i!==2&&!L.boss&&!L.arena) K.spread(); else K.last=null; }catch(e){ fail(e); } return r; };
const _uc=updateCamera; let last=performance.now(); updateCamera=function(){ const r=_uc.apply(this,arguments); try{ const t=performance.now(), dt=Math.min(.05,(t-last)/1000); last=t; draw(Game.state==='play'?dt:0); }catch(e){ fail(e); } return r; };
})();
