/* RR70 — enemies: three different defeats (stomp flattens, spin launches, slide bowls over), a startled hop before they attack,
   weight in their movement, soft cartoon puffs and stars. ?oldfoes turns it off. */
(function(){ if(/oldfoes/.test(location.search)||typeof killEnemy==='undefined') return;
const K=window.RRFoes={err:null,n:0}, V=(x,y,z)=>new THREE.Vector3(x,y,z), cl=(v,a,b)=>v<a?a:v>b?b:v, TAU=Math.PI*2; const fail=e=>{ if(!K.err){ K.err=String(e&&e.stack||e); console.warn('[RR70]',e); } };
/* ---------- puffs and stars: two small instanced pools ---------- */
const NP=40, NS=30, O=new THREE.Object3D(), puffs=[], stars=[]; let PM=null, SM=null, wakeP=0, wakeS=0;
function pools(){ if(PM) return; const m=new THREE.MeshStandardMaterial({color:0xfff6e6,roughness:1,emissive:0x8a7f70,emissiveIntensity:.35}); m.userData.rr44=true; PM=new THREE.InstancedMesh(new THREE.IcosahedronGeometry(1,2),m,NP);
  const s=new THREE.Shape(); for(let i=0;i<10;i++){ const a=i/10*TAU+Math.PI/2, r=i%2?.46:1; s[i?'lineTo':'moveTo'](Math.cos(a)*r,Math.sin(a)*r); } const g=new THREE.ExtrudeGeometry(s,{depth:.22,bevelEnabled:true,bevelSize:.12,bevelThickness:.12,bevelSegments:2}); g.translate(0,0,-.11);
  const q=new THREE.MeshStandardMaterial({color:0xffc62e,emissive:0xff9a10,emissiveIntensity:.55,roughness:.45}); q.userData.rr44=true; SM=new THREE.InstancedMesh(g,q,NS);
  [PM,SM].forEach(x=>{ x.frustumCulled=false; x.castShadow=false; x.receiveShadow=false; x.userData.rr44=true; x.visible=false; x.name='rrFoeFx'; }); for(let i=0;i<NP;i++) puffs.push({t:1,d:1}); for(let i=0;i<NS;i++) stars.push({t:1,d:1}); }
function puff(x,y,z,n,sp,sz,up){ pools(); for(const p of puffs){ if(n<=0) break; if(p.t<p.d) continue; const a=Math.random()*TAU, r=sp*(.6+Math.random()*.6); Object.assign(p,{t:0,d:.34+Math.random()*.2,x,y,z,vx:Math.cos(a)*r,vz:Math.sin(a)*r,vy:(up||0)*(.4+Math.random()*.8),s:sz*(.7+Math.random()*.6)}); n--; } wakeP=1; }
function star(x,y,z,n,sp,sz){ pools(); for(const p of stars){ if(n<=0) break; if(p.t<p.d||p.own) continue; const a=Math.random()*TAU, r=sp*(.6+Math.random()*.5); Object.assign(p,{t:0,d:.5+Math.random()*.2,x,y,z,vx:Math.cos(a)*r,vz:Math.sin(a)*r*.6+1,vy:3.5+Math.random()*4,s:sz*(.7+Math.random()*.6),r:Math.random()*6}); n--; } wakeS=1; }
function fx(dt){ if(!PM) return; if(PM.parent!==scene){ scene.add(PM); scene.add(SM); }
  if(wakeP){ let i=0; for(const p of puffs){ if(p.t>=p.d) continue; p.t+=dt; const k=cl(p.t/p.d,0,1), f=Math.pow(.02,dt); p.vx*=f; p.vz*=f; p.vy*=f; p.x+=p.vx*dt; p.y+=p.vy*dt; p.z+=p.vz*dt; const s=p.s*Math.min(1,.45+k*4)*(1-Math.pow(k,2.6)); O.position.set(p.x,p.y,p.z); O.rotation.set(0,0,0); O.scale.set(s,s*.86,s); O.updateMatrix(); PM.setMatrixAt(i++,O.matrix); } PM.count=i; PM.visible=i>0; wakeP=i; PM.instanceMatrix.needsUpdate=true; }
  if(wakeS){ let i=0; for(const p of stars){ if(p.t>=p.d) continue; p.t+=dt; const k=cl(p.t/p.d,0,1); if(p.own){ const o=p.own, a=o.t*7+p.i/o.stars*TAU; p.x=o.m.position.x+Math.cos(a)*o.rad; p.z=o.m.position.z+Math.sin(a)*o.rad*.8; p.y=o.m.position.y+o.top+.28+Math.sin(a*2)*.06; p.r=0; } else { p.vy-=17*dt; p.x+=p.vx*dt; p.y+=p.vy*dt; p.z+=p.vz*dt; }
      const s=p.s*Math.min(1,k*8)*(1-Math.pow(k,4)); O.position.set(p.x,p.y,p.z); O.scale.setScalar(s); O.rotation.set(0,p.own?Math.sin(p.t*8)*.5:p.t*9+p.r,p.own?0:p.t*5); O.updateMatrix(); SM.setMatrixAt(i++,O.matrix); } SM.count=i; SM.visible=i>0; wakeS=i; SM.instanceMatrix.needsUpdate=true; } }
K.puff=puff; K.star=star;
/* made ahead of the first hit, while the loading card is up */ K.warm=()=>{ pools(); if(PM.parent!==scene){ scene.add(PM); scene.add(SM); } for(let i=bangs.length;i<5;i++) bang({mesh:null}); for(const b of bangs){ if(b.s.parent!==scene) scene.add(b.s); b.t=0; b.e=null; b.s.visible=false; } };
/* ---------- "!" ---------- */
let bangT=null; const bangs=[]; function bang(e){ if(!bangT){ const c=document.createElement('canvas'); c.width=64; c.height=128; const g=c.getContext('2d'); g.lineJoin='round'; const d=()=>{ g.beginPath(); g.moveTo(20,16); g.lineTo(44,16); g.lineTo(38,76); g.lineTo(26,76); g.closePath(); }; g.lineWidth=18; g.strokeStyle='#3a1a24'; d(); g.stroke(); g.beginPath(); g.arc(32,102,10,0,7); g.stroke(); g.fillStyle='#ffd23c'; g.lineWidth=8; g.strokeStyle='#ffd23c'; d(); g.stroke(); g.fill(); g.beginPath(); g.arc(32,102,11,0,7); g.fill(); bangT=new THREE.CanvasTexture(c); }
  let b=bangs.find(b=>b.t<=0); if(!b){ if(bangs.length>4) return; const m=new THREE.SpriteMaterial({map:bangT,transparent:true,depthWrite:false,toneMapped:false}); m.userData.rr44=true; b={s:new THREE.Sprite(m),t:0}; b.s.renderOrder=19; b.s.userData.rr44=true; bangs.push(b); } b.e=e; b.t=.62; if(b.s.parent!==scene) scene.add(b.s); b.s.visible=true; }
/* ---------- defeats ---------- */
const out=[]; function how(e){ const P=Player; if(P.spinning) return 'spin'; if(P.sliding) return 'slide'; if(P.vel.y<-1) return 'stomp'; return 'spin'; }
function floorAt(m,h){ let g=-99; for(const s of World.solids||[]) if(Math.abs(m.x-s.c.x)<=s.h.x&&Math.abs(m.z-s.c.z)<=s.h.z){ const t=s.c.y+s.h.y; if(t<=m.y-h+.6&&t>g) g=t; } return g; }
K.take=function(e){ try{ if(!e.mesh||e.custom==='mine'||!e.half) return false; const m=e.mesh, p=m.position, md=e.rrModel, u=md&&md.userData, dx=p.x-Player.pos.x, dz=p.z-Player.pos.z, d=Math.hypot(dx,dz)||1, k=how(e);
  const o={e,m,md,u,k,t:0,h:e.half.y,top:e.half.y,s:m.scale.clone(),r:m.rotation.clone(),rad:Math.max(.42,e.half.x*.8),stars:4,b:0,base:u&&u.body?u.body.scale.clone():null,q0:md?md.rotation.clone():null};
  m.visible=true; if(e.info.fly) o.h=Math.min(o.h,.7);
  const g=floorAt(p,o.h); o.g=g;
  if(k==='stomp'){ o.y0=p.y; o.vy=e.info.fly?-14:0; star(p.x,p.y+o.h,p.z,5,4,.2); if(g<-90){ o.k='spin'; o.vx=0; o.vz=-3; o.vy=-6; } }
  if(o.k!=='stomp'){ const sp=k==='spin'?15:10; o.vx=o.vx!=null?o.vx:dx/d*sp*.55; o.vz=o.vz!=null?o.vz:Math.min(-5,dz/d*sp); o.vy=o.vy||(k==='spin'?10.5:7.5); o.w=(k==='spin'?19:13)*(o.vx>0?-1:1); star(p.x,p.y+.3,p.z,k==='spin'?7:5,6,.22); puff(p.x,p.y-.2,p.z,5,5,.27,1.2); }
  if(u&&u.play&&k!=='stomp') u.play(u.act.Hit?'Hit':'Defeat',.05);
  out.push(o); K.n++; return true; }catch(x){ fail(x); return false; } };
function done(o,i){ const p=o.m.position; o.m.visible=false; o.m.scale.copy(o.s); o.m.rotation.copy(o.r); if(o.md&&o.q0) o.md.rotation.copy(o.q0); stars.forEach(s=>{ if(s.own===o){ s.own=null; s.t=s.d; } }); out.splice(i,1); }
function gone(o,i,n){ const p=o.m.position; puff(p.x,p.y+.1,p.z,n||9,3.6,.5,2.2); star(p.x,p.y+.3,p.z,4,3.4,.17); done(o,i); }
function tick(dt){ for(let i=out.length-1;i>=0;i--){ const o=out[i], m=o.m, p=m.position; o.t+=dt; if(!m.parent){ done(o,i); continue; } if(o.u&&o.u.mixer&&o.k!=='stomp') o.u.mixer.update(dt*1.6);
  if(o.k==='stomp'){ if(o.vy&&!o.land){ o.vy-=30*dt; o.y0+=o.vy*dt; if(o.y0-o.h<=o.g){ o.y0=o.g+o.h; o.land=1; o.vy=0; o.t=0; } else { p.y=o.y0; m.scale.set(o.s.x*.9,o.s.y*1.15,o.s.z*.9); continue; } }
      if(!o.b){ o.b=1; puff(p.x,o.y0-o.h+.15,p.z,8,6.5,.27,.4); }
      const t=o.t, f=1-Math.exp(-t*34), sq=.2+.16*Math.exp(-t*7)*Math.sin(t*34), y=1+(sq-1)*f, w=1+(1/Math.sqrt(Math.max(.2,y))-1)*.62; m.scale.set(o.s.x*w,o.s.y*y,o.s.z*w); p.y=o.y0-o.h*(1-y); o.top=o.h*y;
      if(o.b===1&&t>.1){ o.b=2; let n=0; pools(); for(const s of stars) if(n<o.stars&&s.t>=s.d){ Object.assign(s,{t:0,d:.62,own:o,i:n,s:.15}); n++; } wakeS=1; }
      if(t>.72){ p.y=o.y0-o.h*.7; gone(o,i,8); } continue; }
  o.vy-=27*dt; p.x+=o.vx*dt; p.y+=o.vy*dt; p.z+=o.vz*dt;
  if(o.k==='spin'){ m.rotation.y+=o.w*1.25*dt; m.rotation.z=Math.sin(o.t*9)*.5; m.rotation.x-=5*dt; } else m.rotation.x-=o.w*Math.sign(o.w)*dt;
  const st=1+.16*Math.exp(-o.t*9)*Math.cos(o.t*30); m.scale.set(o.s.x*(2-st),o.s.y*st,o.s.z*(2-st));
  if(o.vy<0){ const g=floorAt(V(p.x,p.y+.8,p.z),0); if(g>-90&&p.y-o.h*.55<g){ if(o.b){ gone(o,i,10); continue; } o.b=1; p.y=g+o.h*.55; o.vy=o.k==='spin'?6.2:5; o.vx*=.6; o.vz*=.6; puff(p.x,g+.1,p.z,6,4,.3,.4); } }
  o.tr=(o.tr||0)-dt; if(o.tr<=0){ o.tr=.055; puff(p.x,p.y,p.z,1,.4,.26,.2); }
  if(o.t>1.15) gone(o,i,8); }
  for(const b of bangs) if(b.t>0){ b.t-=dt; const e=b.e, a=.62-b.t, s=Math.min(1,a*9)*(1+.35*Math.exp(-a*9)*Math.sin(a*26))*Math.min(1,b.t*8); if(!e.mesh||e.dead||!e.mesh.visible||b.t<=0){ b.t=0; b.s.visible=false; continue; } const p=e.mesh.position; b.s.position.set(p.x,p.y+e.half.y+.95,p.z); b.s.scale.set(.55*s,1.1*s,1); }
  fx(dt); }
/* ---------- living enemies: startle, lean, squash ---------- */
function alive(dt){ const P=Player.pos; for(const e of World.enemies||[]){ if(e.dead||!e.rrModel||!e.mesh.visible) continue; const m=e.mesh.position; if(Math.abs(m.z-P.z)>40) continue; const u=e.rrModel.userData, b=u.body; if(!b||!u.mixer) continue;
  if(!e.foe) for(const c of e.mesh.children.slice()) if(c!==e.rrModel&&!c.visible) e.mesh.remove(c);   // the old code-built body under each sculpted model
  const f=e.foe||(e.foe={by:b.position.y,s:b.scale.x,x:m.x,y:m.y,z:m.z,l:0,ly:0,sq:0,v:0,hop:1,cd:0,st:'',sp:0}); const vx=(m.x-f.x)/Math.max(dt,.001), vy=(m.y-f.y)/Math.max(dt,.001), vz=(m.z-f.z)/Math.max(dt,.001); f.x=m.x; f.y=m.y; f.z=m.z; if(Math.abs(vx)+Math.abs(vy)+Math.abs(vz)>60) continue;
  const st=e.state==='charge'?'charge':'calm'; f.cd-=dt; if(st==='charge'&&f.st!=='charge'&&f.cd<=0&&m.z<P.z+4){ f.hop=0; f.cd=2.5; f.v+=3.2; bang(e); } f.st=st;
  const sp=Math.hypot(vx,vz), ac=(sp-f.sp)/Math.max(dt,.001); f.sp+=(sp-f.sp)*Math.min(1,dt*9);
  f.v+=(-f.sq*210-f.v*13+cl(vy,-8,8)*(e.info.fly?.8:0))*dt; f.sq=cl(f.sq+f.v*dt,-.3,.3); let up=0; if(f.hop<1){ const w=f.hop; f.hop=Math.min(1,f.hop+dt/.3); up=Math.sin(f.hop*Math.PI)*.42; if(f.hop===1){ f.v-=4.2; puff(m.x,m.y-e.half.y+.1,m.z,3,2.4,.16,.3); } }
  const y=1+f.sq, w=1/Math.sqrt(y); b.scale.set(f.s*w,f.s*y,f.s*w); b.position.y=f.by+up;
  const a=e.mesh.rotation.y, fw=vx*Math.sin(a)+vz*Math.cos(a), sd=vx*Math.cos(a)-vz*Math.sin(a), q=e.info.fly?1.6:1; f.l+=(cl(fw*.03*q,-.32,.32)-f.l)*Math.min(1,dt*8); f.ly+=(cl(-sd*.035*q,-.35,.35)-f.ly)*Math.min(1,dt*8); if(!K.nolean){ b.rotation.x=f.l; b.rotation.z=f.ly; } } }
const _uc=updateCamera; let last=performance.now(); updateCamera=function(){ const r=_uc.apply(this,arguments); try{ const n=performance.now(), dt=K.dt||Math.min(.05,(n-last)/1000); last=n; if(Game.state!=='pause'){ alive(dt); tick(dt); } }catch(e){ fail(e); } return r; };
const _bl=buildLevel; buildLevel=function(){ out.length=0; stars.forEach(s=>{ s.own=null; s.t=s.d; }); puffs.forEach(s=>{ s.t=s.d; }); wakeP=wakeS=1; bangs.forEach(b=>{ b.t=0; b.s.visible=false; }); return _bl.apply(this,arguments); };
})();
