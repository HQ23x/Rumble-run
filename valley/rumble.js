/* A copy of the block in test.html that loads and animates Rumble. The game itself does not use this file. */
/* =====================================================================
   RR50 — Mixamo-animated Rumble (assets/models/rumble/rumble.glb).
   Built by tools/blender/build_mixamo_glb.py from the Mixamo downloads:
   one skinned mesh + Mixamo skeleton + clips (idle, run, jump, fall, land,
   slide, spin, hurt, victory). An AnimationMixer picks the clip from the
   player's state and cross-fades between them. The old pivot rig still runs
   underneath (gameplay reads it) but is hidden. If the file can't load
   (e.g. opened via file://), the built-in model stays.
   ===================================================================== */
(function installRR50Rumble(){
if(typeof Player==='undefined' || !window.THREE || !THREE.GLTFLoader) return;
const URL='assets/models/rumble/rumble_v4.glb';
const HEIGHT=2.85, FOOT_Y=-.114;          // game-space size of the hero (was 2.39; ~20% bigger for readability)
const SRC_HEIGHT=1.8;                     // the Mixamo export is 1.8 m tall, feet at 0 (tools/blender/export_mixamo.py)
let SRC=null, CLIPS={}, holder=null, mixer=null, actions={}, cur=null, curName='', wasAir=false, landT=0, wasVine=false, offT=0, slipW=0, slipT=0, lastAirJ=null, djT=0, idleT=0, fidget='';

function apply(){
  const Pl=Player; if(!SRC || !Pl.model || Pl.model.userData.rr50) return;
  Pl.model.userData.rr50=true;
  // hide the old procedural meshes (keep FX like the spin disc / additive trails)
  Pl.model.traverse(o=>{ if(!o.isMesh || o===Pl.spinDisc) return; const m=o.material;
    if(m && (m.blending===THREE.AdditiveBlending || m.isMeshBasicMaterial && m.transparent)) return; o.visible=false; });
  if(holder && holder.parent) holder.parent.remove(holder);
  holder=new THREE.Group(); holder.add(SRC); Pl.model.add(holder);
  // fit to the game's size: soles on FOOT_Y, HEIGHT tall
  const k=HEIGHT/SRC_HEIGHT;      // skinned-mesh bounds ignore the bones, so use the known export height
  holder.scale.setScalar(k); holder.position.set(0, FOOT_Y, 0);
  // collision radius was 0.55 for the old, smaller hero: at this size his body sank ~0.3 into walls
  Pl.radius=Math.max(Pl.radius||0, .8);
  SRC.traverse(o=>{ if(o.isMesh){ o.frustumCulled=false; o.castShadow=true; o.receiveShadow=true; o.userData.rr49=true; o.userData.rr47skip=true; } });
  if(!mixer){ mixer=new THREE.AnimationMixer(SRC);
    for(const n in CLIPS){ const a=mixer.clipAction(CLIPS[n]); actions[n]=a;
      if(['jump','land','hurt','slide','swingoff','djump'].includes(n) || /^fidget/.test(n)){ a.setLoop(THREE.LoopOnce); a.clampWhenFinished=true; } } }
  cur=null; curName=''; play(actions.idle? 'idle' : 'run', 0);
}

function play(name, fade){
  const a=actions[name]; if(!a || name===curName) return;
  a.reset(); a.setEffectiveTimeScale(1); a.setEffectiveWeight(1); a.play();
  if(name==='djump'){ a.time=.30; a.setEffectiveTimeScale(1.25); }   // skip the clip's run-up: the somersault starts ~0.33 s in
  if(cur) cur.crossFadeTo(a, fade==null? .15 : fade, false);
  cur=a; curName=name;
}

function pick(dt){
  const Pl=Player, v=Pl.vel||{x:0,y:0,z:0}, speed=Math.hypot(v.x,v.z), air=!Pl.grounded;
  if(wasAir && !air) landT=.25; wasAir=air; landT-=dt;
  if(force) return force;
  if(speed>.8 || air) { idleT=0; fidget=''; }
  if(typeof Game!=='undefined' && Game.state==='complete') return 'victory';
  if(Pl.dead || (Pl.hurtT||0)>0) return 'hurt';
  if(Pl.spinning && actions.spin) return 'spin';
  if(Pl.sliding && actions.slide) return 'slide';
  // vine swing (set piece in 1-2 etc.) and skidding on ice (frost levels)
  const R=window.RR44||{}, sp=R.x45&&R.x45.sp, mv=R.move;
  const onVine=!!(sp && sp.vine); if(wasVine && !onVine) offT=.9; wasVine=onVine; offT-=dt;
  if(onVine && actions.swing) return 'swing';
  if(air && offT>0 && actions.swingoff) return 'swingoff';        // letting go of the vine
  const aj=Pl.airJumpsLeft; if(air && lastAirJ!=null && aj<lastAirJ) djT=.7; lastAirJ=air?aj:null; djT-=dt;
  if(air && djT>0 && actions.djump) return 'djump';               // double jump flip
  const st=Pl.standingOn, tex=st&&st.mesh&&st.mesh.userData&&st.mesh.userData.rr44src&&st.mesh.userData.rr44src.tex;
  if(mv && mv.iceOn && !air && tex==='ice' && speed>1.5){ const iv=(typeof Input!=='undefined'&&Input.vector)?Input.vector():{x:0,z:0};
    if(Math.hypot(iv.x,iv.z)<.1 || iv.x*v.x+iv.z*v.z<0) return 'slip'; }
  if(air) return v.y>2 ? 'jump' : 'fall';
  if(landT>.055 && speed<2 && actions.land) return 'land';
  if(speed>.8) return 'run';
  // standing: weight-shift loop, with an occasional fidget after a few idle seconds
  if(fidget){ const a=actions[fidget]; if(a && a.isRunning()) return fidget; fidget=''; idleT=0; }
  idleT+=dt; const fid=['fidget1','fidget2','fidget3'].filter(n=>actions[n]);
  if(idleT>4.6 && fid.length){ fidget=fid[Math.floor(Math.random()*fid.length)]; return fidget; }
  return actions.idle? 'idle' : 'land';
}


/* Hand-made ice slip (Mixamo has no slip clip): on top of the running legs, lean the
   torso back and windmill the arms for balance. Rotations are about model-space axes
   (x = right, y = up, z = forward), so they don't depend on the bones' own axes. */
const _q=new THREE.Quaternion(), _pq=new THREE.Quaternion(), _mq=new THREE.Quaternion(), _ax=new THREE.Vector3();
let BONES=null;
function bone(n){ if(!BONES){ BONES={}; SRC.traverse(o=>{ if(o.isBone) BONES[o.name.replace(/^mixamorig:?/,'')]=o; }); } return BONES[n]; }
function turn(b, x,y,z, ang){ if(!b||!b.parent) return;
  Player.model.getWorldQuaternion(_mq); _ax.set(x,y,z).applyQuaternion(_mq);          // model axis -> world
  b.parent.getWorldQuaternion(_pq); _ax.applyQuaternion(_pq.invert()).normalize();      // world -> parent space
  b.quaternion.premultiply(_q.setFromAxisAngle(_ax, ang)); }

/* Floppy ears + tail: the Mixamo clips don't move these extra bones, so we drive them
   here with simple springs. Ears trail back with speed and lift when falling; the tail
   wags faster when running, and each segment lags the one before it. */
const SEC={ rest:null, wagT:0, hist:[] };
function spring(s, k, target, dt){ s.v+=((target-s.x)*k - s.v*2*Math.sqrt(k))*dt; s.x+=s.v*dt; }
const sp={ back:{x:0,v:0}, out:{x:0,v:0} };
function secondary(dt){
  const names=['EarL','EarR','Tail1','Tail2','Tail3'];
  if(!SEC.rest){ SEC.rest={}; for(const n of names){ const b=bone(n); if(b) SEC.rest[n]=b.quaternion.clone(); } }
  for(const n in SEC.rest) bone(n).quaternion.copy(SEC.rest[n]);       // clips don't touch them: start from rest each frame
  const Pl=Player, v=Pl.vel||{x:0,y:0,z:0}, speed=Math.hypot(v.x,v.z), run=Math.min(1,speed/8), air=!Pl.grounded;
  // ears: back with speed, out/up when falling, a little bounce with the stride
  spring(sp.back, 60, run*.58 + (air? .19:0) + pose.impact*.26, dt);
  spring(sp.out, 45, Math.max(0, Math.min(.9, -v.y*.07)) + (curName==='djump'? .5:0), dt);
  const bob=.11*Math.sin(pose.phase)*run+.035*Math.sin(pose.t*3);
  const perk=curName==='spin'?.74:curName==='victory'?.29:curName==='idle'?.11*Math.pow(Math.max(0,Math.cos(3.3*pose.t)),10):0;
  turn(bone('EarL'),0,0,1,-perk);turn(bone('EarR'),0,0,1,perk*.83);
  turn(bone('EarL'), 1,0,0, sp.back.x+bob); turn(bone('EarL'), 0,0,1, -sp.out.x);
  turn(bone('EarR'), 1,0,0, sp.back.x-bob); turn(bone('EarR'), 0,0,1,  sp.out.x);
  // tail: wag about the up axis; segments replay the base motion a little later
  SEC.wagT+=dt*(5+9*run);
  const wag=Math.sin(SEC.wagT)*(curName==="victory"?.58:.31+.11*run); SEC.hist.push(wag); if(SEC.hist.length>12) SEC.hist.shift();
  const at=k=>SEC.hist[Math.max(0,SEC.hist.length-1-k)];
  turn(bone('Tail1'), 0,1,0, wag); turn(bone('Tail2'), 0,1,0, at(4)*.8); turn(bone('Tail3'), 0,1,0, at(8)*.9);
  if(air) turn(bone('Tail1'), 1,0,0, Math.max(-.5, Math.min(.5, v.y*.04)));            // tail lifts/drops with the jump
}

/* Sounds for the new moves (footsteps/landing already exist in RR44): a whoosh on the
   double-jump flip and when letting go of a vine, and a swish each time the vine swings
   through the bottom of its arc. */
let sndPrev='', swingSide=0;
function whoosh(vol, freq){ try{ if(typeof Audio2!=='undefined' && Audio2.noise) Audio2.noise(.22, vol, freq); }catch(e){} }
function moveSounds(){
  if(curName!==sndPrev){
    if(curName==='djump') whoosh(.3, 1400);
    if(curName==='swingoff') whoosh(.25, 900);
    sndPrev=curName; }
  if(curName==='swing'){ const sp=(window.RR44||{}).x45&&RR44.x45.sp, v=sp&&sp.vine&&sp.vine.v;
    if(v){ const side=Math.sign(v.th); if(side && swingSide && side!==swingSide && Math.abs(v.w)>.6) whoosh(Math.min(.3,.08+Math.abs(v.w)*.08), 700); swingSide=side||swingSide; } }
  else swingSide=0;
}
function slipOverlay(w, t){
  const wob=Math.sin(t*9);
  turn(bone('Spine'),  1,0,0, -0.22*w); turn(bone('Spine1'), 1,0,0, -0.18*w);         // lean back
  turn(bone('Spine1'), 0,0,1, 0.12*wob*w);                                             // sway side to side
  turn(bone('LeftArm'),  0,0,1, -(0.9 + 0.6*Math.sin(t*13))*w);                         // arms out, windmilling
  turn(bone('RightArm'), 0,0,1,  (0.9 + 0.6*Math.sin(t*13+1.7))*w);
  turn(bone('LeftForeArm'),  1,0,0, 0.5*Math.sin(t*13)*w); turn(bone('RightForeArm'), 1,0,0, 0.5*Math.sin(t*13+1.7)*w);
  turn(bone('Head'), 1,0,0, 0.15*w);                                                   // eyes forward while leaning back
}

/* Moving face (tools/blender/build_rumble_face.py): 3D eyes, lids, brows and a mouth with morphs, attached to the
   Head bone, plus a texture with the old painted brows/mouth removed. If either file fails, the old fixed face stays. */
const FACE=window.RR_FACE={on:false, force:null, p:{}, blink:3, blinkT:0, look:{x:0,y:0}, lookT:0, lookAt:{x:0,y:0}, s:{lid:0,wide:0,up:0,ang:0,open:0,O:0,frown:0,grin:0}};
function loadFace(done){
  let left=2, faceScene=null, tex=null; const fin=()=>{ if(--left) return;
    try{ if(faceScene&&tex) attachFace(faceScene,tex); }catch(e){ console.warn('[RR50] face',e); } done(); };
  new THREE.GLTFLoader().load('assets/models/rumble/rumble_face.glb', g=>{ faceScene=g.scene; fin(); }, undefined, e=>{ console.warn('[RR50] face glb',e); fin(); });
  new THREE.TextureLoader().load('assets/models/rumble/rumble_tex.jpg', t=>{ tex=t; fin(); }, undefined, e=>{ console.warn('[RR50] face tex',e); fin(); });
}
// rumble.glb ships fully flat-shaded (every triangle has its own normals), which makes him look faceted and blotchy.
// Rebuild smooth normals: corners at the same position share the normals of all faces within 75 degrees (hard creases stay).
function smoothNormals(g, deg, degHead, yHead){
  const p=g.attributes.position, n=g.attributes.normal, idx=g.index?g.index.array:null; if(!n) return;
  const cnt=idx?idx.length:p.count, T=cnt/3, fn=new Float32Array(T*3), triOf=new Int32Array(p.count).fill(-1), grp=new Map(), cos=Math.cos(deg*Math.PI/180), cosH=Math.cos((degHead||deg)*Math.PI/180);
  const key=i=>Math.round(p.getX(i)*1e4)+','+Math.round(p.getY(i)*1e4)+','+Math.round(p.getZ(i)*1e4);
  const a=new THREE.Vector3(), b=new THREE.Vector3(), c=new THREE.Vector3();
  for(let t=0;t<T;t++){ const i0=idx?idx[3*t]:3*t, i1=idx?idx[3*t+1]:3*t+1, i2=idx?idx[3*t+2]:3*t+2;
    a.fromBufferAttribute(p,i0); b.fromBufferAttribute(p,i1).sub(a); c.fromBufferAttribute(p,i2).sub(a); b.cross(c); fn[3*t]=b.x; fn[3*t+1]=b.y; fn[3*t+2]=b.z;
    for(const i of [i0,i1,i2]){ const k=key(i); let l=grp.get(k); if(!l){ l=[]; grp.set(k,l); } if(l[l.length-1]!==t) l.push(t); triOf[i]=t; } }
  for(let i=0;i<p.count;i++){ const t=triOf[i]; if(t<0) continue; const fx=fn[3*t], fy=fn[3*t+1], fz=fn[3*t+2], fl=Math.hypot(fx,fy,fz)||1; let sx=0, sy=0, sz=0;
    for(const u of grp.get(key(i))){ const ux=fn[3*u], uy=fn[3*u+1], uz=fn[3*u+2], ul=Math.hypot(ux,uy,uz)||1; if((fx*ux+fy*uy+fz*uz)/(fl*ul)>=(p.getY(i)>yHead?cosH:cos)){ sx+=ux; sy+=uy; sz+=uz; } }
    const l=Math.hypot(sx,sy,sz)||1; n.setXYZ(i,sx/l,sy/l,sz/l); }
  n.needsUpdate=true;
}
function attachFace(fs_, tex){
  let body=null; SRC.traverse(o=>{ if(o.isSkinnedMesh&&!body) body=o; }); const head=bone('Head'); if(!body||!head) return;
  // texture without the painted brows / mouth
  const m=body.material, old=m.map; if(old){ tex.flipY=old.flipY; tex.encoding=old.encoding; if('colorSpace' in old) tex.colorSpace=old.colorSpace; tex.wrapS=old.wrapS; tex.wrapT=old.wrapT; tex.anisotropy=old.anisotropy; }
  m.map=tex; m.needsUpdate=true;
  // close the carved mouth slit: move the listed vertices onto the smooth muzzle surface, facing forward
  const mouth=fs_.getObjectByName('mouth'), L=(mouth&&mouth.userData&&mouth.userData.rrFill)||[];
  const pos=body.geometry.attributes.position, nor=body.geometry.attributes.normal; let hit=0;
  for(let i=0;i<pos.count;i++){ const x=pos.getX(i), y=pos.getY(i), z=pos.getZ(i);
    for(let k=0;k<L.length;k+=7) if(Math.abs(x-L[k])<2e-4&&Math.abs(y-L[k+1])<2e-4&&Math.abs(z-L[k+2])<2e-4){ pos.setZ(i,L[k+3]); if(nor) nor.setXYZ(i,L[k+4],L[k+5],L[k+6]); hit++; break; } }
  pos.needsUpdate=true; if(nor) nor.needsUpdate=true;
  try{ smoothNormals(body.geometry, 75, 120, 1.27); }catch(e){ console.warn('[RR50] smooth',e); }   // head fully soft (the old muzzle folds), clothes keep their creases
  // face parts are in the body's mesh space: parent them there at rest, then re-parent onto the Head bone (keeps the world pose)
  // the face file is in the body geometry space; measure where that space really is (skinned positions of 4 head vertices)
  SRC.updateMatrixWorld(true);
  const pick=t=>{ let bi=0,bd=1e9; for(let i=0;i<pos.count;i++){ const d=(pos.getX(i)-t[0])**2+(pos.getY(i)-t[1])**2+(pos.getZ(i)-t[2])**2; if(d<bd){ bd=d; bi=i; } } return bi; };
  const ids=[[-.09,1.5,.13],[.09,1.5,.13],[0,1.66,.02],[0,1.43,.26]].map(pick);
  const A4=new THREE.Matrix4(), B4=new THREE.Matrix4(), cols=ids.map(i=>{ const raw=new THREE.Vector3().fromBufferAttribute(pos,i); const w=body.boneTransform(i,new THREE.Vector3()).applyMatrix4(body.matrixWorld); return [raw,w]; });
  A4.set(cols[0][0].x,cols[1][0].x,cols[2][0].x,cols[3][0].x, cols[0][0].y,cols[1][0].y,cols[2][0].y,cols[3][0].y, cols[0][0].z,cols[1][0].z,cols[2][0].z,cols[3][0].z, 1,1,1,1);
  B4.set(cols[0][1].x,cols[1][1].x,cols[2][1].x,cols[3][1].x, cols[0][1].y,cols[1][1].y,cols[2][1].y,cols[3][1].y, cols[0][1].z,cols[1][1].z,cols[2][1].z,cols[3][1].z, 1,1,1,1);
  const T=B4.multiply(A4.invert());                                   // raw geometry space -> SRC world, at the current pose
  head.add(fs_); fs_.matrix.copy(new THREE.Matrix4().copy(head.matrixWorld).invert().multiply(T)); fs_.matrix.decompose(fs_.position,fs_.quaternion,fs_.scale);
  fs_.traverse(o=>{ if(o.isMesh&&/^(brow_|muzzle)/.test(o.name)) o.material.color.convertLinearToSRGB(); });   // glTF colours were linearised twice
  const P=FACE.p; for(const n of ['eye_L','eye_R','lid_L','lid_R','brow_L','brow_R','mouth','shine_L','shine_R','muzzle']){ const o=fs_.getObjectByName(n); if(o){ P[n]=o; o.userData.base={p:o.position.clone(), r:o.rotation.clone()}; } }
  fs_.traverse(o=>{ if(o.isMesh){ o.castShadow=false; o.receiveShadow=true; o.frustumCulled=false; } });
  FACE.on=!!(P.eye_L&&P.lid_L&&P.mouth); console.log('[RR50] face on', FACE.on, 'mouth fill', hit+'/'+(L.length/7));
}
function builtinFace(){ const P=FACE.p; for(const n of ['eye_L','eye_R','lid_L','lid_R','shine_L','shine_R','Tongue','brow_L','brow_R']){ const o=SRC.getObjectByName(n); if(o){ P[n]=o; o.userData.base={p:o.position.clone(), r:o.rotation.clone()}; } }
  SRC.traverse(o=>{ if(o.isMesh&&!o.isSkinnedMesh){ o.castShadow=false; o.frustumCulled=false; } }); FACE.builtin=true; FACE.lidCol=1; FACE.on=!!(P.eye_L&&P.lid_L); }
const fl=(a,b,k)=>a+(b-a)*k;
function faceTick(dt){
  if(!FACE.on) return; if(!FACE.lidCol){ FACE.lidCol=1; for(const n of ["lid_L","lid_R"]) if(FACE.p[n]) FACE.p[n].traverse(m=>{ if(m.isMesh&&!/lash/.test(m.material.name)){ m.material.color.setRGB(.6,.2,.035); m.material.roughness=1; } }); }   // lids matched to the fur in game light (set after the game has processed materials)
  const P=FACE.p, Pl=Player, v=Pl.vel||{x:0,y:0,z:0}, sp=Math.hypot(v.x,v.z), air=!Pl.grounded, st=(typeof Game!=='undefined'&&Game.state)||'';
  // target expression from what he's doing
  const T={lid:0,wide:0,up:0,ang:0,open:0,O:0,frown:0,grin:0};
  let near=null, nd=7; (World.enemies||[]).forEach(e=>{ if(e.dead||!e.mesh) return; const d=e.mesh.position.distanceTo(Pl.pos); if(d<nd){ nd=d; near=e; } });
  if(st==='complete'){ T.open=.9; T.up=.45; T.lid=.3; }
  else if(Pl.dead||(Pl.hurtT||0)>0){ T.lid=.85; T.up=-.15; T.ang=-.45; T.frown=.8; T.open=.25; }
  else if(Pl.spinning){ T.grin=1; T.ang=.6; T.up=-.25; T.lid=.25; }
  else if(air&&v.y<-11){ T.O=1; T.up=.75; T.wide=1; }
  else if(air&&v.y>2){ T.open=.55; T.up=.35; T.wide=.5; }
  else if(near){ T.ang=.5*(1-nd/7)+.15; T.grin=.45; T.up=-.1; }
  else { T.open=.6+Math.min(.2,sp*.02); T.up=.05; T.idle=1; }   // resting face: a half-open smile
  if((Game.lives||3)<=1&&T.idle) { T.up=Math.max(T.up,.2); T.ang=-.3; T.open=.3; }      // last life: a bit worried
  if(FACE.force) Object.assign(T,{lid:0,wide:0,up:0,ang:0,open:0,O:0,frown:0,grin:0},FACE.force);   // testing aid: RR_FACE.force={grin:1,ang:.6}
  const S=FACE.s, k=Math.min(1,dt*12); delete T.idle; for(const n in T) S[n]=fl(S[n],T[n],k);
  // blinks
  FACE.blink-=dt; if(FACE.blink<=0){ FACE.blinkT=.14; FACE.blink=2.2+Math.random()*3.5; if(Math.random()<.15) FACE.blink=.25; }
  FACE.blinkT-=dt; const bl=FACE.blinkT>0?Math.sin(Math.PI*(1-FACE.blinkT/.14)):0;
  const lid=Math.min(1,Math.max(S.lid,bl));
  // eyes: glance at the nearest enemy, otherwise small idle glances
  FACE.lookT-=dt; if(st==="complete"||st==="pause"){ FACE.lookAt.x=0;FACE.lookAt.y=.015; }else if(near){ const l=Pl.model.worldToLocal(near.mesh.position.clone()); FACE.lookAt.x=Math.max(-.5,Math.min(.5,Math.atan2(l.x,l.z))); FACE.lookAt.y=Math.max(-.3,Math.min(.3,(l.y-2)*.08)); }
  else if(FACE.lookT<=0){ FACE.lookT=1.2+Math.random()*2.5; const idle=sp<.8&&!air; FACE.lookAt.x=idle?(Math.random()-.5)*.7:0; FACE.lookAt.y=idle?(Math.random()-.5)*.3:0; }
  FACE.look.x=fl(FACE.look.x,FACE.lookAt.x,Math.min(1,dt*14)); FACE.look.y=fl(FACE.look.y,FACE.lookAt.y,Math.min(1,dt*14));
  for(const [t,s] of [['L',-1],['R',1]]){
    const e=P['eye_'+t], ld=P['lid_'+t], b=P['brow_'+t];
    if(e){ const B=e.userData.base.r; e.rotation.set(B.x-FACE.look.y*.65, B.y+FACE.look.x*.51, B.z); }
    const sh=P["shine_"+t]; if(sh){ sh.visible=lid<.3;
      const b=sh.userData.base.p;
      sh.position.set(b.x+FACE.look.x*.036,b.y+FACE.look.y*.046,b.z+.002);
    }      // the eye shine must not float over a closed lid
    if(ld){const B=ld.userData.base.r;ld.rotation.x=B.x+lid*1.47-S.wide*.18;}
    if(P.Tongue)P.Tongue.position.y=.006*S.open-.005*S.O-.009*S.frown;
    if(b){ const B=b.userData.base; b.position.y=B.p.y+S.up*.03; b.rotation.z=B.r.z+s*S.ang*.55; }
  }
  const mo=P.mouth, D=mo&&mo.morphTargetDictionary, I=mo&&mo.morphTargetInfluences;
  if(D&&I){ const cl=x=>Math.max(0,Math.min(1,x)); const tot=S.open+S.O+S.frown+S.grin, n=tot>1?1/tot:1;
    if(D.open!=null) I[D.open]=cl(S.open*n); if(D.O!=null) I[D.O]=cl(S.O*n); if(D.frown!=null) I[D.frown]=cl(S.frown*n); if(D.grin!=null) I[D.grin]=cl(S.grin*n); }
}
new THREE.GLTFLoader().load(URL, g=>{ try{
    SRC=g.scene; (g.animations||[]).forEach(c=>{ CLIPS[c.name]=c; });
    // the flip travels forward on its own; the game already moves him, so pin the hips horizontally
    for(const n of ['djump','swingoff']){ const c=CLIPS[n]; if(!c) continue; for(const t of c.tracks){ if(!/Hips.position$/.test(t.name)) continue;
      const v=t.values; for(let i=3;i<v.length;i+=3){ v[i]=v[0]; v[i+1]=v[1]; } } }   // hips track is in the Z-up rig frame: x,y horizontal, z up

    if(SRC.getObjectByName('eye_L')){ try{ apply(); builtinFace(); }catch(e){ console.warn('[RR50] rumble',e); } }   /* rebuilt model (2026-12-07) carries its own eyes/lids/tongue on the Head bone */
    else loadFace(()=>{ try{ apply(); }catch(e){ console.warn('[RR50] rumble',e); } }); }catch(e){ console.warn('[RR50] rumble',e); } },
  undefined, e=>console.warn('[RR50] rumble.glb not loaded, keeping built-in model', e));

const _b=Player.build; Player.build=function(){ const r=_b.apply(this,arguments); try{ apply(); }catch(e){ console.warn('[RR50] rumble',e); } return r; };
// Driven by distance, vertical speed and foot contact. Restore the underlying
// animation before the next mixer step, including on unkeyed bones.
const pose={t:0,phase:0,speed:0,impact:0,peak:0,look:0,rest:[],air:false,win:0};
function accent(name,x,y,z,amount){
 if(Math.abs(amount)<.0001)return;
 const b=bone(name);if(!b)return;
 pose.rest.push([b,b.quaternion.clone()]);turn(b,x,y,z,amount)
}
function animateEmber(dt){
 const a=pose,p=Player,v=p.vel,run=Math.min(1,Math.hypot(v.x,v.z)/9),win=Game.state==='complete';
 a.t+=dt;a.phase+=dt*(5+run*11);
 a.win=win?a.win+dt:0;
 if(!p.grounded){a.peak=Math.max(a.peak,-v.y);a.air=true}
 else if(a.air){a.impact=Math.min(1,a.peak/16);a.air=false;a.peak=0}
 a.impact*=Math.exp(-dt*10);
 const idle=curName==='idle',r=curName==='run',spin=curName==='spin',up=curName==='jump',drop=curName==='fall';
 const look=idle?Math.sin(a.t*1.95)*Math.max(0,Math.cos(a.t*.91))*.27:0;
 a.look+=(look-a.look)*(1-Math.exp(-9*dt));
 accent('Head',0,1,0,a.look);
 accent('Head',0,0,1,idle?.086*Math.sin(a.t*2.3):spin?.16:win?.13*Math.sin(a.t*6):0);
 const drive=r?.11*run:drop?-.1:up?.085:spin?.12:idle?.024*Math.sin(a.t*3):0;
 accent('Spine1',1,0,0,drive+.23*a.impact);
 accent('Head',1,0,0,-drive*.64-.12*a.impact);
 accent('Spine2',0,1,0,r?.063*Math.sin(cur.time/cur.getClip().duration*Math.PI*2):0);
 for(let side of [-1,1]){
  const arm=side<0?'RightArm':'LeftArm';
  accent(arm,0,0,1,side*(drop?.35:up?.18:idle?.055*Math.sin(a.t*2.95):-.13*a.impact))
 }
 const crush=win?.028*Math.sin(10*a.win):up?-.036:spin?.06:a.impact*.115;
 holder.scale.set(1+crush*.48,1-crush,1+crush*.48).multiplyScalar(HEIGHT/SRC_HEIGHT);
 holder.position.y=FOOT_Y+(win?.18*Math.max(0,Math.sin(a.win*5.7)):0);
 a.speed=run;
}
const _ua=Player.updateAnim; Player.updateAnim=function(dt){
 while(pose.rest.length){const [b,q]=pose.rest.pop();b.quaternion.copy(q)}
 const r=_ua.apply(this,arguments);
  try{ if(mixer && Player.model && Player.model.userData.rr50){ dt=Math.min(.05, dt||.016);
      const want=pick(dt); const clip=want==='slip'? 'run' : want;            // ice slip = run legs + balance overlay
      play(clip, clip==='djump'? .04 : clip==='jump'||clip==='spin'? .065 : clip==='land'?.055:.13);
      if(curName==='spin'&&cur)cur.setEffectiveTimeScale(1.19);
      if(curName==='run' && cur){ const v=Player.vel; cur.setEffectiveTimeScale(Math.max(.7, Math.min(1.6, Math.hypot(v.x,v.z)/8))); }
      mixer.update(dt);
      slipW+=((want==='slip'?1:0)-slipW)*Math.min(1,dt*10); slipT+=dt; if(slipW>.01) slipOverlay(slipW, slipT);
      animateEmber(dt);secondary(dt);
      try{ faceTick(dt); }catch(e){ console.warn('[RR50] face',e); FACE.on=false; }
      moveSounds(); } }catch(e){ console.warn('[RR50] anim',e); }
  return r; };
let force='';
const api={ get state(){ return curName; }, get slipW(){ return slipW; }, bone:n=>bone(n), clips:()=>Object.keys(CLIPS), force:s=>{ force=s||''; } };   // force: testing aid, e.g. RR50.force('slip')
window.RR50=api;
})();
