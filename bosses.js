/* Rumble Run - boss models. Loaded after polish.js.
   Swaps the simple shapes of seven bosses and their arena props for sculpted models (assets/models/bosses/*.glb, built by
   tools/blender/bosses) and animates them from the fight's own states. Fight rules, timings and hit areas are not touched. */
(function(){ 'use strict';
const RR=window.RR44||{}, X=RR.x45||{}, AR=X.arena, ARS=X.arenas, BK=X.bk, B={err:null}; window.RRBoss=B;
if(!AR||!ARS||!THREE.GLTFLoader){ console.warn('[bosses] arena kit missing'); return; }
const PATH='assets/models/bosses/', TAU=Math.PI*2, sin=Math.sin, cos=Math.cos, abs=Math.abs;
const FILE={boltjaw:'boltjaw',prism:'prism',yeti:'yeti',croaker:'croaker',tyrant:'tyrant',baron:'baron',rustfinal:'rustfinal'};
const SIZE={boltjaw:.86,prism:.95,yeti:.88,croaker:1,tyrant:.86,baron:.92,rustfinal:.88}, LIFT={prism:.28};
/* ---------- loading: a boss is fetched when its arena opens, the rest quietly once the game is idle ---------- */
const jobs={}; const load=n=>jobs[n]||(jobs[n]=new Promise((ok,no)=>new THREE.GLTFLoader().load(PATH+n+'.glb?v=1',g=>ok(g.scene),undefined,e=>{ delete jobs[n]; no(e); })));
B.prefetch=()=>Object.values(FILE).concat('props').reduce((p,n)=>p.then(()=>load(n)).then(()=>new Promise(r=>setTimeout(r,400))).catch(()=>{}),Promise.resolve());
B.load=load; B.release=keep=>{ const out=[]; for(const n in jobs) if(keep.indexOf(n)<0){ const j=jobs[n]; delete jobs[n]; out.push(n); j.then(s=>s.traverse(o=>{ if(o.geometry) o.geometry.dispose(); [].concat(o.material||[]).forEach(m=>m&&m.dispose&&m.dispose()); })).catch(()=>{}); } return out; }; setTimeout(()=>{ if(!window.RRStream&&!(navigator.connection&&navigator.connection.saveData)) B.prefetch(); },9000);
/* ---------- materials ---------- */
function mats(){ const std=o=>{ const m=new THREE.MeshStandardMaterial(Object.assign({vertexColors:true,color:0xffffff},o)); m.userData.rr44=true; return m; };
  const g=new THREE.MeshBasicMaterial({vertexColors:true,toneMapped:false}); g.userData.rr44=true;
  return {matte:std({roughness:.82}),metal:std({roughness:.4,metalness:.28}),crystal:std({roughness:.14,metalness:.08,emissive:0x2a3a6a,emissiveIntensity:.35}),glow:g}; }
let PM=null;
function dress(root,M){ root.traverse(o=>{ o.userData.rr44=true; o.userData.rr45=true; o.userData.rr47out=true; if(!o.isMesh) return; const k=/(matte|metal|glow|crystal)/.exec(o.material.name||''); o.material=M[k?k[1]:'matte']; o.castShadow=o.material!==M.glow; o.receiveShadow=o.castShadow; o.frustumCulled=false; }); return root; }
function prop(src,name){ PM=PM||mats(); const n=src.children.find(o=>o.name===name)||src.getObjectByName(name); const c=n.clone(true); c.position.set(0,0,0); return dress(c,PM); }
const hide=(g,keep)=>g.traverse(o=>{ if(o.isMesh&&!(keep&&keep.includes(o))) o.visible=false; });
/* ---------- arena props ---------- */
function clockFloor(R){ const N=1024, c=document.createElement('canvas'); c.width=c.height=N; const g=c.getContext('2d'); g.translate(N/2,N/2); g.scale(N/2/R,N/2/R);
  const disc=(r,f)=>{ g.fillStyle=f; g.beginPath(); g.arc(0,0,r,0,TAU); g.fill(); }, ring=(r,w,s)=>{ g.strokeStyle=s; g.lineWidth=w; g.beginPath(); g.arc(0,0,r,0,TAU); g.stroke(); };
  disc(R,'#4a3350'); disc(R-.5,'#d9bd86'); disc(10.3,'#3b3260'); disc(9.9,'#e6cf9e');
  for(let i=0;i<60;i++){ g.save(); g.rotate(i/60*TAU); g.fillStyle=i%5?'#6a4a3a':'#a8322e'; g.fillRect(-.06,-(R-.7),.12,i%5?.5:.9); g.restore(); }
  for(let i=0;i<24;i++){ g.save(); g.rotate(i/24*TAU); g.fillStyle=i%2?'#c79a4e':'#8a5a3a'; g.beginPath(); g.moveTo(-.55,-5.6); g.lineTo(0,-(i%2?8:9.4)); g.lineTo(.55,-5.6); g.closePath(); g.fill(); g.restore(); }
  disc(5.7,'#3b3260'); disc(5.35,'#cba765'); g.fillStyle='#7a4a34'; g.beginPath(); for(let i=0;i<48;i++){ const a=(i+.5)/48*TAU, r=(i>>1)%2?4.7:4.1; g.lineTo(cos(a)*r,sin(a)*r); } g.closePath(); g.fill(); disc(3.3,'#cba765'); disc(2.9,'#3b3260');
  ring(10.1,.14,'#f0cf72'); ring(R-.5,.16,'#f0cf72'); ring(5.55,.1,'#f0cf72'); ring(2.9,.1,'#f0cf72');
  for(let i=0;i<260;i++){ const a=Math.random()*TAU, d=Math.sqrt(Math.random())*(R-.6); g.fillStyle='rgba(60,30,40,'+(.03+Math.random()*.05)+')'; g.beginPath(); g.ellipse(cos(a)*d,sin(a)*d,.2+Math.random()*1.1,.15+Math.random()*.6,a,0,TAU); g.fill(); }
  const t=new THREE.CanvasTexture(c); t.encoding=THREE.sRGBEncoding; t.anisotropy=8; return t; }
function beltRing(){ const c=document.createElement('canvas'); c.width=256; c.height=128; const g=c.getContext('2d'); g.fillStyle='#23282f'; g.fillRect(0,0,256,128); for(let i=0;i<8;i++){ g.fillStyle=i%2?'#2c333c':'#262c34'; g.fillRect(i*32,0,30,128); }
  g.fillStyle='#f0ae22'; for(const x of[20,148]){ g.beginPath(); g.moveTo(x,22); g.lineTo(x+34,22); g.lineTo(x+74,64); g.lineTo(x+34,106); g.lineTo(x,106); g.lineTo(x+40,64); g.closePath(); g.fill(); } g.fillStyle='#8a939e'; g.fillRect(0,0,256,9); g.fillRect(0,119,256,9);
  const t=new THREE.CanvasTexture(c); t.encoding=THREE.sRGBEncoding; t.wrapS=THREE.RepeatWrapping; t.anisotropy=8; const n=96,P=[],U=[],I=[],Nn=[]; for(let i=0;i<=n;i++){ const a=i/n*TAU; for(const [r,v] of[[10.2,0],[12.8,1]]){ P.push(cos(a)*r,0,sin(a)*r); U.push(i/n*14,v); Nn.push(0,1,0); } if(i<n){ const k=i*2; I.push(k,k+2,k+1,k+1,k+2,k+3); } }
  const q=new THREE.BufferGeometry(); q.setAttribute('position',new THREE.Float32BufferAttribute(P,3)); q.setAttribute('uv',new THREE.Float32BufferAttribute(U,2)); q.setAttribute('normal',new THREE.Float32BufferAttribute(Nn,3)); q.setIndex(I);
  const m=new THREE.MeshStandardMaterial({map:t,roughness:.55,metalness:.2,side:THREE.DoubleSide,transparent:true,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-4,polygonOffsetUnits:-4}); m.userData.rr44=true;
  const me=new THREE.Mesh(q,m); me.position.set(AR.c.x,.05,AR.c.z); me.renderOrder=2; me.receiveShadow=true; me.userData.rr44=true; me.userData.rr45=true; me.frustumCulled=false; World.root.add(me); return t; }
function shieldMat(old){ const m=new THREE.ShaderMaterial({transparent:true,depthWrite:false,side:THREE.DoubleSide,blending:THREE.AdditiveBlending,uniforms:{t:{value:0},o:{value:0}},
  vertexShader:'varying vec3 vN,vV,vP; void main(){ vP=position; vec4 q=modelViewMatrix*vec4(position,1.0); vN=normalMatrix*normal; vV=-q.xyz; gl_Position=projectionMatrix*q; }',
  fragmentShader:`uniform float t,o; varying vec3 vN,vV,vP; float hex(vec2 p){ p=abs(p); return max(dot(p,normalize(vec2(1.0,1.73))),p.x); }
   void main(){ float f=pow(1.0-abs(dot(normalize(vN),normalize(vV))),2.2); vec3 d=normalize(vP); vec2 u=vec2(atan(d.z,d.x)*3.2,d.y*4.4)*1.6; vec2 r=vec2(1.0,1.73),h=r*.5; vec2 a=mod(u,r)-h,b=mod(u-h,r)-h; vec2 g=dot(a,a)<dot(b,b)?a:b;
   float e=smoothstep(.40,.5,hex(g)); float w=.5+.5*sin(d.y*7.0-t*3.0); vec3 c=mix(vec3(.12,.5,1.0),vec3(.55,.95,1.0),f); gl_FragColor=vec4(c*(f*1.3+e*(.12+.38*w)+.05),1.0)*o; }`}); m.userData.rr44=true; m.userData.rrBend=true; m.opacity=old.opacity; return m; }
let padM=null; const PADM=()=>{ if(!padM){ padM=new THREE.MeshStandardMaterial({vertexColors:true,color:0xffffff,roughness:.6,emissive:0x3f7a1c,emissiveIntensity:.55}); padM.userData.rr44=true; } return padM; };
const DRESS={
  prism(p){ for(const m of AR.mirrors||[]){ hide(m.m); m.m.add(prop(p,'mirror')); m.pane.add(prop(p,'pane')); const g=prop(p,'paneGlow'); const q=new THREE.MeshBasicMaterial({color:0x5ad8ff,toneMapped:false}); q.userData.rr44=true; g.traverse(o=>{ if(o.isMesh) o.material=q; }); m.pane.add(g); m.rrGlow=q; } },
  baron(p){ AR.isles.forEach((I,i)=>{ hide(I.g); const k=I.r/2.6, s=prop(p,'isle'); s.scale.setScalar(k); s.rotation.y=i*1.7; I.g.add(s); if(I.cannon){ I.cannon.add(prop(p,'cannon')); const b=prop(p,'barrel'); b.position.y=1.45; b.rotation.x=-.28; I.cannon.add(b); const l=prop(p,'lever'); l.position.set(.75,1.0,-.55); I.cannon.add(l); I.rrLever=l; I.rrBarrel=b; } }); },
  tyrant(p){ AR.hours.forEach(h=>{ const g=prop(p,'hour'); h.g.add(g); }); for(const [k,n] of[['minute','minute'],['hour','hourhand']]){ hide(AR[k]); AR[k].add(prop(p,n)); }
    World.root.children.forEach(o=>{ if(o.isMesh&&o.geometry.type==='CircleGeometry'&&o.geometry.parameters.segments===64&&o.material.isMeshStandardMaterial&&!o.material.transparent){ const m=new THREE.MeshStandardMaterial({map:clockFloor(AR.R-.3),color:0xb8a890,roughness:.62}); m.userData.rr44=true; o.material=m; o.receiveShadow=true; } }); },
  rustfinal(p){ AR.pillars.forEach((q,i)=>{ hide(q.g); const g=prop(p,'pillar'); g.rotation.y=i; q.g.add(g); }); AR.hours.forEach(h=>{ const g=prop(p,'hour'); g.scale.set(.86,1,.86); h.g.add(g); }); },
  croaker(p){ AR.pads.forEach((q,i)=>{ hide(q.g); const g=prop(p,'pad'); g.traverse(o=>{ if(o.isMesh) o.material=PADM(); }); g.scale.set(q.r*1.02,1,q.r*1.02); q.g.add(g); if(i%3===1){ const f=prop(p,'flower'); f.position.set(q.r*.62,.02,q.r*.45); f.scale.setScalar(1.25); q.g.add(f); } });
    World.root.children.forEach(o=>{ if(o.isMesh&&o.geometry.type==='CircleGeometry'&&o.material.isMeshStandardMaterial&&o.material.opacity===.85){ o.material.color.setHex(0x14434a).convertSRGBToLinear(); o.material.opacity=.93; o.material.roughness=.3; } }); },
  boltjaw(){ if(AR.stripes) AR.stripes.visible=false; if(AR.belt) AR.belt.visible=false; AR.rrBelt=beltRing(); } };
/* thrown things */
function reskin(fn,name,keep){ return function(){ const n=BK.fx.length, r=fn.apply(this,arguments); if(PROPS_) for(let i=n;i<BK.fx.length;i++){ const o=BK.fx[i].o; if(!o||!o.mesh||o.rrSkin) continue; o.rrSkin=true; hide(o.mesh,keep?[o.fuse]:null); o.mesh.add(prop(PROPS_,name)); if(keep&&o.fuse) o.fuse.position.set(.2,.95,.04); } return r; }; }
let PROPS_=null; ARS.boltjaw.bomb=reskin(ARS.boltjaw.bomb,'bomb',true); ARS.baron.missile=reskin(ARS.baron.missile,'missile');
/* ---------- animation: each boss eases toward a pose chosen by the fight's state ---------- */
const POSE={
  boltjaw(b,s,q,t,u){ const w=s==='walk', th=s==='throw'; q.r('body','z',w?sin(t*7)*.035:0,8); q.y('body',abs(sin(t*(w?7:2.2)))*(w?.09:.04),14); q.r('head','y',sin(t*.9)*.12,4); q.r('head','x',th?-.18:s==='roar'?-.3:0,8);
    q.r('jaw','x',s==='roar'?.42+sin(t*24)*.06:th?.26:.05+.05*sin(t*2.2),12); q.r('armR','x',u.arms?u.arms[0].rotation.x:0,18); q.r('armL','x',s==='roar'?-2.2:w?sin(t*3.5)*.35:.08*sin(t*2),8); q.r('armL','z',s==='roar'?-.5:0,8); if(s==='roar') q.r('armR','z',.5,8); else q.r('armR','z',0,8); q.set('key','z',u.key?u.key.rotation.z:t*3); },
  prism(b,s,q,t){ const ch=s==='charge', fi=s==='fire'; q.set('orbit','y',t*(ch?4:fi?7:1.1)); q.y('body',sin(t*1.7)*.12,10); q.r('body','x',fi?-.16:ch?.1:0,7); q.r('head','z',sin(t*1.3)*.06,5); q.y('head',.05*sin(t*2.6),9);
    for(const [n,k] of[['armL',-1],['armR',1]]){ q.r(n,'z',k*(s==='roar'?1.25:ch?.75:fi?.35:.08+.06*sin(t*1.6+k)),6); q.r(n,'x',ch?-.9:fi?-1.25:s==='roar'?-.5:sin(t*1.4+k)*.12,6); q.y(n,.12*sin(t*2.1+k*1.4),8); } const e=ch?1+.35*sin(t*30):fi?1.5:1; q.N.eye.scale.set(e,s==='blink'?.12:e,1); q.M.crystal.emissiveIntensity=ch?.55+.4*sin(t*26):fi?1.1:.35; },
  yeti(b,s,q,t,u){ const w=s==='walk'; if(u.arms) ['armL','armR'].forEach((n,i)=>{ const a=u.arms[i], k=i?1:-1; q.r(n,'x',a.rotation.x+(w?sin(t*6)*.45*k:0)+(s==='leap'?-2.6:s==='crouch'?.7:0),14); q.r(n,'z',(s==='roar'?k*1.9:s==='sunk'?-a.rotation.z*1.1:s==='leap'?k*.5:k*.07),12); });
    q.r('legL','x',w?sin(t*6)*.5:s==='leap'?-.5:0,12); q.r('legR','x',w?-sin(t*6)*.5:s==='leap'?-.35:0,12); q.y('hips',w?abs(sin(t*6))*.16:s==='crouch'?-.35:.03*sin(t*2),12); q.r('body','x',s==='slamW'?-.3:s==='crouch'?.35:s==='roar'?-.22:.03+.02*sin(t*2),9); q.r('head','x',s==='roar'?-.35:s==='sunk'?.15:0,9); q.r('head','z',s==='sunk'?sin(t*9)*.16:sin(t*1.1)*.05,8); q.r('jaw','x',s==='roar'?.5+.06*sin(t*26):s==='slamW'||s==='leap'?.35:s==='sunk'?.3+.12*sin(t*9):.03+.03*sin(t*2),12); },
  croaker(b,s,q,t,u){ const open=s==='tongue'||s==='stuck'||s==='retract', aim=s==='aim'; q.r('jaw','x',open?.42:s==='roar'?.38+.05*sin(t*22):aim?.06:0,open?26:9); const p=aim?1.28+.05*sin(t*24):1+.13*Math.max(0,sin(t*3.2)); q.sc('sac',p,9); q.r('body','x',s==='flopW'?.14:s==='flop'?-.22:s==='stuck'?.08:0,9); q.y('body',s==='flopW'?-.22:.05*sin(t*1.8),9);
    const bl=(t%3.7)<.14; q.r('lids','x',bl?1.05:s==='stuck'?-.25:aim||s==='roar'?-.12:.1,bl?40:14); const f=s==='flop'; q.r('armL','x',f?-1.1:s==='stuck'?.12*sin(t*20):0,10); q.r('armR','x',f?-1.1:s==='stuck'?-.12*sin(t*20):0,10); q.r('armL','z',f?-.7:0,10); q.r('armR','z',f?.7:0,10); },
  tyrant(b,s,q,t){ q.at('hub',-b.pos.y); q.at('gearA',-b.pos.y*.5); q.set('gearA','y',t*.8); q.set('gearB','y',-t*1.2); q.set('minH','z',-t*2); q.set('hourH','z',-t*.35); q.r('pend','z',sin(t*3.1)*.32,20); q.y('body',.08*sin(t*1.6),8); q.r('head','z',sin(t*3.1)*.05,9);
    const P=Player.pos, want=Math.atan2(P.x-b.pos.x,P.z-b.pos.z)-b.mesh.rotation.y; let d=(want-q.root.rotation.y)%TAU; if(d>Math.PI) d-=TAU; if(d<-Math.PI) d+=TAU; q.root.rotation.y+=d*Math.min(1,q.dt*2.4); const lit=b.hourIdx>=0, hot=lit&&b.timer<2; q.r('armR','x',s==='roar'?-1.9:lit?-.75+.12*sin(t*2):-.1,5); q.r('armR','z',s==='roar'?.5:lit?.25:0,5); q.r('armL','x',hot?-1.5+.5*sin(t*18):s==='roar'?-1.9:-.2+.1*sin(t*2),hot?18:5); q.r('armL','z',s==='roar'?-.5:0,5); q.r('head','x',-.14,4); },
  baron(b,s,q,t,u){ const f=q.N.flames; f.scale.set(1,1+.28*sin(t*31)+.12*sin(t*47),1); q.r('base','x',.05*sin(t*1.3),5); q.r('base','z',.05*sin(t*1.7),5); q.r('head','y',sin(t*.8)*.14,4); const fire=(b.atk||9)<.45, dn=!b.shield&&AR.started; q.r('jaw','x',s==='roar'||fire?.4:dn?.2+.06*sin(t*9):.04,12); q.r('body','x',dn?.12:fire?-.12:0,6); q.r('head','x',dn?.18:fire?-.2:0,7);
    for(const [n,k] of[['armL',-1],['armR',1]]){ q.r(n,'x',s==='roar'?-1.9:fire?-1.2:dn?.25:-.25+.12*sin(t*1.8+k),7); q.r(n,'z',k*(s==='roar'?.7:fire?.35:dn?.12+.06*sin(t*8):.1),7); } },
  rustfinal(b,s,q,t){ const c=s==='charge', st=s==='stunned', wu=s==='windup', bo=s==='bombs', v=c?14:0; q.r('legL','x',c?sin(t*v)*.8:0,14); q.r('legR','x',c?-sin(t*v)*.8:0,14); q.y('hips',c?abs(sin(t*v))*.18:st?-.3:wu?-.25:.04*sin(t*1.9),12); q.r('body','x',c?.42:wu?.3:s==='roar'?-.25:st?.35:.02*sin(t*1.9),8); q.r('head','x',c?.2:s==='roar'?-.35:st?.3+.1*sin(t*7):0,8); q.r('head','z',st?sin(t*6)*.25:sin(t*.9)*.05,8); q.r('jaw','x',s==='roar'?.45+.05*sin(t*24):c||bo?.32:st?.35:.04,11);
    q.r('armR','x',s==='roar'?-2.3:bo?-2.4+(b.st<.2?1.9:0):c?-1.0-sin(t*v)*.6:wu?.7:st?.25:.1*sin(t*1.9),bo?14:8); q.r('armL','x',s==='roar'?-2.3:c?-1.0+sin(t*v)*.6:wu?.7:st?.25:-.1*sin(t*1.9),8); q.r('armR','z',s==='roar'?.55:wu?.4:.05,8); q.r('armL','z',s==='roar'?-.55:wu?-.4:-.05,8); q.r('cape','x',c?.75+.1*sin(t*17):.06+.05*sin(t*2.3),6); q.r('cape','z',.04*sin(t*1.7),6); } };
/* big scenery that hangs over the ring blocks the fight camera: slide it straight back until its crown clears the rim */
function clearRim(){ const g=window.TrailArt&&TrailArt.batch; if(!g||AR.shape) return; const hAt=AR.surfaceHeight||(()=>0), moved=[];
  const go=(q,plan)=>{ if(!q.userData.poses||q.userData.rrRim) return; q.userData.rrRim=true; q.userData.poses.forEach(m=>plan(m.elements,m)); };
  g.children.forEach(q=>{ if(q.name==='Escapement'||!q.geometry) return; q.geometry.boundingBox||q.geometry.computeBoundingBox(); const b=q.geometry.boundingBox, w=Math.max(b.max.x,b.max.z,-b.min.x,-b.min.z);
    go(q,(e,m)=>{ const x=e[12]-AR.c.x, z=e[14]-AR.c.z, d=Math.hypot(x,z)||1, need=AR.R+6.5+w*m.getMaxScaleOnAxis(); if(d>=need||d>AR.R+16) return; const k=need/d, X=AR.c.x+x*k, Z=AR.c.z+z*k, dy=hAt(X,Z)-hAt(e[12],e[14]); moved.push([e[12],e[14],X-e[12],dy,Z-e[14]]); e[12]=X; e[13]+=dy; e[14]=Z; }); });
  g.children.forEach(q=>{ if(q.name==='Escapement') go(q,e=>{ const v=moved.find(v=>Math.hypot(v[0]-e[12],v[1]-e[14])<5); if(v){ e[12]+=v[2]; e[13]+=v[3]; e[14]+=v[4]; } }); }); }   // clock movements ride on their towers
function rig(key,src,b){ const M=mats(), root=src.clone(true); dress(root,M); const N={},base={}; root.traverse(o=>{ if(o.name) { N[o.name]=o; base[o.name]=o.position.clone(); } });
  const q={N,M,root,dt:.016,base}; const e=k=>1-Math.exp(-k*q.dt); q.r=(n,a,v,k)=>{ const o=N[n]; if(o) o.rotation[a]+=(v-o.rotation[a])*e(k); }; q.set=(n,a,v)=>{ const o=N[n]; if(o) o.rotation[a]=v; }; q.y=(n,v,k)=>{ const o=N[n]; if(o) o.position.y+=(base[n].y+v-o.position.y)*e(k); }; q.at=(n,v)=>{ const o=N[n]; if(o) o.position.y=base[n].y+v; }; q.sc=(n,v,k)=>{ const o=N[n]; if(o){ const s=o.scale.x+(v-o.scale.x)*e(k); o.scale.setScalar(s); } };
  root.scale.setScalar(SIZE[key]); root.position.y=LIFT[key]||0; return q; }
function attach(key,b){ const g=b.mesh; if(!g||g.userData.rrRig) return; g.userData.rrRig={pending:true};
  Promise.all([load(FILE[key]),load('props')]).then(([src,props])=>{ if(AR.boss!==b) return; PROPS_=props; const u=g.userData, keep=[]; g.traverse(o=>{ if(o.isMesh&&o.geometry.type==='CircleGeometry'&&o.geometry.parameters.segments===24) keep.push(o); }); if(u.shield) keep.push(u.shield);
    hide(g,keep); const q=rig(key,src,b); g.add(q.root); u.rrRig=q; q.hp=b.hp; q.flash=0; if(u.shield) u.shield.material=q.shield=shieldMat(u.shield.material); try{ DRESS[key]&&DRESS[key](props); }catch(e){ B.err=B.err||e; console.warn('[bosses] props',e); } }).catch(e=>{ g.userData.rrRig=null; console.warn('[bosses] '+key+' keeps its simple model',e); }); }
B.tick=function(key,b,dt){ const g=b&&b.mesh, q=g&&g.userData.rrRig; if(!q||!q.N) return; dt=Math.min(.05,dt||.016); q.dt=dt; q.t=(q.t||0)+dt; const t=q.t;
  if(!q.rim&&q.t>.1){ q.rim=true; clearRim(); }
  if(b.hp<q.hp){ q.flash=1; q.kick=.45; } q.hp=b.hp; q.flash=Math.max(0,q.flash-dt*3.2); q.kick=Math.max(0,(q.kick||0)-dt);
  const st=b.state==='roar'&&(key==='tyrant'||key==='baron')&&b.st<=0?'fight':b.state;   // these two never leave 'roar' in the fight code
  POSE[key](b,b.dead?'dead':st,q,t,g.userData);
  if(q.kick>0){ q.r('body','x',-.5,22); q.r('head','x',-.4,22); q.r('jaw','x',.45,22); } if(b.dead){ q.r('body','x',.55,5); q.r('head','x',.6,5); q.r('jaw','x',.4,6); for(const n of['armL','armR']) q.r(n,'x',.5,5); }
  const f=q.flash*q.flash; for(const k of['matte','metal']){ q.M[k].emissive.setRGB(1,.55,.35); q.M[k].emissiveIntensity=f*.9; } if(f>.01) q.M.crystal.emissiveIntensity=Math.max(q.M.crystal.emissiveIntensity,f*2.5);
  if(q.shield){ q.shield.uniforms.t.value=t; q.shield.uniforms.o.value+=((b.shield&&!b.dead?1:0)-q.shield.uniforms.o.value)*(1-Math.exp(-9*dt)); g.userData.shield.visible=q.shield.uniforms.o.value>.02; }
  if(key==='prism') for(const m of AR.mirrors||[]) if(m.rrGlow) m.rrGlow.color.setHex(m.aim>0?(sin(t*10)>0||m.aim>1.5?0xffd23a:0xff8a2a):0x3a9ad8).convertSRGBToLinear();
  if(key==='baron') for(const I of AR.isles||[]) if(I.rrLever){ I.rrLever.scale.setScalar(!b.shield&&!b.dead&&AR.started?1.12+.14*sin(t*12):1); I.rrBarrel.position.z+=((I.cd>2.7?-.4:0)-I.rrBarrel.position.z)*(1-Math.exp(-14*dt)); }
  if(key==='boltjaw'&&AR.rrBelt) AR.rrBelt.offset.x-=dt*(b.phase===3?.62:.47)*(AR.beltDir||1)*(AR.started?1:.4);
  if(b.beamM&&!b.beamM.userData.fx){ b.beamM.userData.fx=true; const m=new THREE.MeshBasicMaterial({color:0x9a5aff,transparent:true,opacity:.35,depthWrite:false,blending:THREE.AdditiveBlending,toneMapped:false}); m.userData.rr44=true; const h=new THREE.Mesh(b.beamM.geometry,m); h.scale.set(2.4,1,2.4); h.userData.rr44=true; b.beamM.add(h); } };
/* fight framing: tilt up a little so a tall boss is not hidden behind its own health bar */
const TILT={boltjaw:1.5,prism:1.7,yeti:1.5,croaker:.7,tyrant:2.9,baron:2.0,rustfinal:1.8}; let tilt=0; const _l=new THREE.Vector3(), _cam=updateCamera;
updateCamera=function RRBoss_camera(dt){ const r=_cam.apply(this,arguments); try{ const b=AR.on&&AR.boss, key=b&&(LEVELS[Game.levelIdx]||{}).arena, want=b&&AR.started&&!b.dead&&AR.cam.init&&TILT[key]||0; tilt+=(want-tilt)*(1-Math.exp(-2.5*(dt||.016))); if(tilt>.02&&AR.cam.init){ _l.copy(AR.cam.look); _l.y+=tilt; camera.lookAt(_l); } }catch(e){} return r; };
{ const A=ARS.colossus, up=A.update; let seen=null; A.update=function(){ const r=up.apply(this,arguments); if(seen!==AR.boss){ seen=AR.boss; try{ clearRim(); }catch(e){} } return r; }; }
/* a boss model on its own, for story scenes */
B.actor=key=>load(FILE[key]).then(src=>rig(key,src)); B.act=(key,q,state,t,dt)=>{ q.dt=dt||.016; POSE[key]({state,st:1,atk:9,shield:true,pos:{x:0,y:0,z:0},mesh:q.root},state,q,t,{}); };
Object.keys(FILE).forEach(key=>{ const A=ARS[key]; if(!A) return; const up=A.update, bd=A.build;
  A.build=function(){ const r=bd.apply(this,arguments); try{ if(AR.boss) attach(key,AR.boss); }catch(e){ B.err=e; console.warn('[bosses]',e); } return r; };
  A.update=function(dt){ const r=up.apply(this,arguments); try{ if(AR.boss) B.tick(key,AR.boss,dt); }catch(e){ if(!B.err){ B.err=e; console.warn('[bosses] tick',e); } } return r; }; });
})();
