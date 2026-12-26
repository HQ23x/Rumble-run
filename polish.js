/* =====================================================================
   RUMBLE RUN — polish layer (loaded last, after every engine script)
   1. MEMORY   free skeleton / light-shaft / old level-art textures between stages
   2. CULLING  draw only the stretch of the level the camera can see
   3. LIGHT    per-world shadow fill, highlight roll-off and grade (Jungle is the reference and is untouched)
   Visual only: no collision, physics, progression or save changes.
   ===================================================================== */
(function installPolish(){
if(typeof THREE==='undefined'||typeof World==='undefined'||typeof buildLevel!=='function') return;
const RR=window.RR44||{}, P={}; window.RRPolish=P;
const themeOf=()=>{ const L=LEVELS[Game.levelIdx]||{}; return /^9-/.test(L.name||'')?'citadel':(L.theme||'jungle'); };

/* ---------- 1. memory ---------- */
const TEX=['map','normalMap','roughnessMap','metalnessMap','alphaMap','emissiveMap','aoMap','bumpMap'];
const eachMat=(o,f)=>{ if(o.material) (Array.isArray(o.material)?o.material:[o.material]).forEach(m=>m&&f(m)); };
function freeStage(){
  // a cloned enemy owns its skeleton, and three.js never frees the bone texture by itself
  if(World.root) World.root.traverse(o=>{ if(o.isSkinnedMesh&&o.skeleton) o.skeleton.dispose(); });
  (World.enemies||[]).forEach(e=>e.mesh&&e.mesh.traverse(o=>{ if(o.isSkinnedMesh&&o.skeleton) o.skeleton.dispose(); }));
  // light shafts paint a new gradient canvas per stage
  const g=RR.ENV&&RR.ENV.group; if(g) g.traverse(o=>eachMat(o,m=>{ if(m.map&&m.map.isCanvasTexture&&m.map.image&&m.map.image.width===64&&m.map.image.height===256){ m.map.dispose(); m.dispose(); } }));
}
const recent=[];
function freeArt(key){ // keep the level art of the last two stages; older ones reload from the browser cache
  const A=window.RR63&&RR63.ART; if(!A) return; const i=recent.indexOf(key); if(i>=0) recent.splice(i,1); recent.unshift(key); recent.length=Math.min(recent.length,2);
  for(const k of Object.keys(A.cache)){ if(recent.includes(k)) continue; A.cache[k].traverse(o=>{ if(o.geometry) o.geometry.dispose(); eachMat(o,m=>{ TEX.forEach(t=>m[t]&&m[t].dispose()); m.dispose(); }); }); delete A.cache[k]; delete A.man[k]; }
}

/* ---------- 2. culling window ---------- */
const CULL=P.cull={on:true,ims:new Map(),lo:0,hi:0,t:0,scan:0,age:0,hidden:0};
const v=new THREE.Vector3(), dirv=new THREE.Vector3(), m4=new THREE.Matrix4(), sph=new THREE.Sphere();
function viewWindow(){ camera.getWorldDirection(dirv); const far=camera.far+15, z=camera.position.z;
  return dirv.z<-.55?[z-far,z+26]:dirv.z>.55?[z-26,z+far]:[z-far,z+far]; }
function adopt(im){ // remember a static scatter, sorted along the level
  const n=im.count, src=im.instanceMatrix.array, col=im.instanceColor&&im.instanceColor.array; im.updateMatrixWorld();
  if(!im.geometry.boundingSphere) im.geometry.computeBoundingSphere(); const br=im.geometry.boundingSphere.radius+im.geometry.boundingSphere.center.length();
  const rows=[]; let lo=1e9,hi=-1e9; for(let i=0;i<n;i++){ m4.fromArray(src,i*16).premultiply(im.matrixWorld); const z=m4.elements[14]; rows.push([z,i,br*m4.getMaxScaleOnAxis()]); lo=Math.min(lo,z); hi=Math.max(hi,z); }
  const rad=rows.reduce((a,b)=>Math.max(a,b[2]),0); if(!n) return null; if(hi-lo<90||n<6) return {im,whole:true,a:lo-rad,b:hi+rad,ver:im.instanceMatrix.version}; rows.sort((a,b)=>a[0]-b[0]);
  const mats=new Float32Array(n*16), cols=col?new Float32Array(n*3):null, z=new Float32Array(n), r=new Float32Array(n);
  rows.forEach(([zz,i,rad],k)=>{ mats.set(src.subarray(i*16,i*16+16),k*16); if(cols) cols.set(col.subarray(i*3,i*3+3),k*3); z[k]=zz; r[k]=rad; });
  return {im,n,mats,cols,z,r,maxR:r.reduce((a,b)=>Math.max(a,b),0),lo:1,hi:0,ver:0}; }
function windowIm(E,lo,hi){ const {im}=E; let a=0,b=E.n; while(a<E.n&&E.z[a]<lo-E.maxR) a++; while(b>a&&E.z[b-1]>hi+E.maxR) b--;
  if(window.RRChunks){ const A=im.instanceMatrix.array, C=E.cols&&im.instanceColor.array; for(let i=b-1,k=0;i>=a;i--,k++){ A.set(E.mats.subarray(i*16,i*16+16),k*16); if(C) C.set(E.cols.subarray(i*3,i*3+3),k*3); } im.userData.rrDesc=true; } else { im.instanceMatrix.array.set(E.mats.subarray(a*16,b*16)); if(E.cols) im.instanceColor.array.set(E.cols.subarray(a*3,b*3)); } im.instanceMatrix.needsUpdate=true; if(E.cols) im.instanceColor.needsUpdate=true;
  im.count=b-a; E.lo=lo; E.hi=hi; E.ver=im.instanceMatrix.version; }
function restore(E){ E.im.instanceMatrix.array.set(E.mats); E.im.instanceMatrix.needsUpdate=true; if(E.cols){ E.im.instanceColor.array.set(E.cols); E.im.instanceColor.needsUpdate=true; } E.im.count=E.n; }
const skipGroup=o=>/BACKDROP|ENVIRONMENT/.test(o.name||'');
function scanScene(){ // find scatters that have stopped changing
  const L=LEVELS[Game.levelIdx]||{}; if(L.arena) return;
  const walk=o=>{ if(skipGroup(o)) return; if(o.isInstancedMesh&&!o.frustumCulled&&!CULL.ims.has(o)&&!o.userData.current&&!o.userData.rrDyn&&o.instanceMatrix.usage===THREE.StaticDrawUsage){
      const ver=o.instanceMatrix.version; if(o.userData.rrSeen===ver){ const attrs=o.geometry.attributes; let inst=false; for(const k in attrs) if(attrs[k].isInstancedBufferAttribute) inst=true; CULL.ims.set(o,inst?null:adopt(o)); } else o.userData.rrSeen=ver; }
    for(const c of o.children) walk(c); };
  walk(scene);
}
function cullMeshes(lo,hi){ // plain meshes: use render layers so gameplay 'visible' flags stay untouched
  let hid=0; const small=window.RRChunks&&Game.state==='play'&&dirv.z<-.55; const walk=o=>{ if(o.isMesh&&!o.userData.rrNoLod&&!o.isInstancedMesh){ const g=o.geometry; let on=true; if(g){ if(!g.boundingSphere) g.computeBoundingSphere(); sph.copy(g.boundingSphere).applyMatrix4(o.matrixWorld); const r=sph.radius*(o.isSkinnedMesh?1.6:1)+4; if(r<60){ on=sph.center.z+r>lo&&sph.center.z-r<hi; if(on&&small){ const dz=camera.position.z-sph.center.z, q=sph.radius; if(q<4.5&&dz>(q<1.3?66:q<2.6?84:112)) on=false; } } }
      if(on!==!o.userData.rrFar){ o.userData.rrFar=!on; on?o.layers.enable(0):o.layers.disable(0); } if(!on) hid++; }
    for(const c of o.children) walk(c); };
  if(World.root) walk(World.root); CULL.hidden=hid; }
function cullTick(dt){ if(!CULL.on||!World.root||Game.state==='menu') return; CULL.age+=dt; if(CULL.age<(window.RRChunks?.2:.7)) return; CULL.scan-=dt; if(CULL.scan<=0){ CULL.scan=.6; scanScene(); fixSurfaces(); }
  const [lo,hi]=viewWindow(); const PAD=18;
  CULL.ims.forEach((E,im)=>{ if(!E) return; if(E.ver&&im.instanceMatrix.version!==E.ver){ if(E.whole) im.layers.enable(0); im.userData.rrDyn=true; CULL.ims.set(im,null); return; }
    if(!im.parent){ CULL.ims.delete(im); return; }
    if(E.whole){ const on=E.b>lo-6&&E.a<hi+6; on?im.layers.enable(0):im.layers.disable(0); return; }
    // refresh when the view leaves the loaded stretch, or when it has become needlessly long
    if(lo<E.lo||hi>E.hi||E.lo<lo-PAD*3||E.hi>hi+PAD*3) windowIm(E,lo-PAD,hi+PAD); });
  CULL.t-=dt; if(CULL.t<=0||lo<CULL.lo-10||hi>CULL.hi+10){ CULL.t=.2; CULL.lo=lo; CULL.hi=hi; cullMeshes(lo-10,hi+10); } }
P.restoreAll=()=>{ CULL.on=false; CULL.ims.forEach(E=>E&&(E.whole?E.im.layers.enable(0):restore(E))); if(World.root) World.root.traverse(o=>{ if(o.userData.rrFar){ o.userData.rrFar=false; o.layers.enable(0); } }); };

/* ---------- 3. light and grade ----------
   fill: opens dark tones (0 = off)   roll: calms near-white areas   cool: tint of the rolled highlights */
const LOOK=P.LOOK={
  temple:{fill:.10,roll:.10,vig:.30},
  factory:{fill:.30,roll:0,vig:.26,sat:1.14,hemi:1.55,ground:0x3a3440},
  sky:{fill:.04,roll:.30,vig:.22},
  core:{fill:.36,roll:0,vig:.24,sat:1.1,hemi:2.5,sky:0x9a8cc8,ground:0x6a3426,gain:[1.02,.99,.99]},
  crystal:{fill:.28,roll:.05,vig:.24,hemi:1.45,ground:0x3a2a70},
  frost:{fill:.04,roll:.42,vig:.24,exp:.68},
  marsh:{fill:.26,roll:.05,vig:.24,sat:.98,hemi:1.35,ground:0x2c4030},
  clock:{fill:.28,roll:.08,vig:.24,hemi:1.4,ground:0x40304c},
  citadel:{fill:.28,roll:0,vig:.24,sat:.96,hemi:1.7,sky:0x8a7cb0,ground:0x4a2830},
};
const TH=RR.THEMES||{};
for(const k in LOOK){ const t=TH[k], l=LOOK[k]; if(!t) continue; if(l.hemi) t.hemiI*=l.hemi; if(l.ground!=null) t.hemiGround=l.ground; if(l.sky!=null) t.hemiSky=l.sky; if(l.gain) t.grade.gain=l.gain; if(l.exp) t.exp=l.exp; if(l.vig!=null) t.grade.vig=l.vig; if(l.sat) t.grade.sat=l.sat; }
const MO=window.RR63&&RR63.MOOD; if(MO&&MO['4-3']) Object.assign(MO['4-3'],{top:0x2a1026,hor:0xd8562e,fog:0x6a2a28,tint:0xffb487,light:1});
if(MO&&MO['3-3']) MO['3-3'].light=.95;
const uFill={value:0}, uRoll={value:0};
function patchGrade(){ const f=RR.POST&&RR.POST.final; if(!f||f.rrPolish) return; f.rrPolish=true; const m=f.material; m.uniforms.fill=uFill; m.uniforms.roll=uRoll;
  m.fragmentShader=m.fragmentShader.replace('uniform vec2 res;','uniform vec2 res; uniform float fill,roll;').replace('c=c*gain+lift*(1.-c);',
   `float pl=max(dot(c,vec3(.2126,.7152,.0722)),.004); float up=min(pow(pl,1.-fill)/pl,3.2); c*=mix(up,1.,smoothstep(.12,.62,pl)); c=mix(c,c*vec3(.80,.87,.95),roll*smoothstep(.70,1.,pl)); c=c*gain+lift*(1.-c);`);
  m.needsUpdate=true; }

/* Rumble: a soft edge light in the dark worlds only, so he never sinks into the background */
const uHero={value:0};
function heroLight(){ if(!Player.group) return; Player.group.traverse(o=>{ if(!o.isMesh) return; eachMat(o,m=>{ if(m.userData.rrHero||!(m.isMeshStandardMaterial||m.isMeshPhysicalMaterial)) return; m.userData.rrHero=true; const prev=m.onBeforeCompile, pk=m.customProgramCacheKey?m.customProgramCacheKey():'';
    m.onBeforeCompile=function(s,r){ if(prev) prev.call(this,s,r); s.uniforms.uHero=uHero; s.fragmentShader='uniform float uHero;\n'+s.fragmentShader.replace('#include <dithering_fragment>','#include <dithering_fragment>\n{ float rf=pow(1.-clamp(dot(normalize(normal),normalize(vViewPosition)),0.,1.),3.); gl_FragColor.rgb+=(gl_FragColor.rgb*.35+vec3(.16,.12,.09)*rf)*uHero; }'); };
    m.customProgramCacheKey=()=>pk+'|hero'; m.needsUpdate=true; }); }); }
const HERO={factory:.8,core:1.5,crystal:.7,marsh:.9,clock:.7,citadel:1};

function tuneStage(){ const t=themeOf(), l=LOOK[t]||{}; uFill.value=l.fill||0; uRoll.value=l.roll||0; uHero.value=HERO[t]||0;
  const bd=scene.getObjectByName('RR45_BACKDROP'); if(bd&&(t==='frost'||t==='sky')) bd.children.forEach(o=>{ if(o.isSprite&&o.renderOrder===-435){ o.material.opacity=t==='frost'?.32:.5; o.scale.set(80,80,1); } });
  if((LEVELS[Game.levelIdx]||{}).arena==='tyrant') World.root.traverse(o=>{ if(o.isMesh&&o.geometry.type==='CircleGeometry'&&o.material.color&&o.material.color.getHex()===0xe8dcc0){ o.material.color.setHex(0x8f7a58); o.material.roughness=.75; } });
}

/* props with near-black baked colours, and surface relief so strong it sparkles */
const sameKey=k=>()=>k;
const lifted=new WeakMap(), calmed=new WeakSet();
function darkSum(g){ if(g.userData.rrLum!=null) return g.userData.rrLum; const a=g.attributes.color; if(!a) return g.userData.rrLum=9; const n=a.count, st=Math.max(1,n/240|0), k=a.normalized&&!a.isInterleavedBufferAttribute?1/(a.array instanceof Uint8Array?255:a.array instanceof Uint16Array?65535:1):1; let t=0,c=0; for(let i=0;i<n;i+=st){ t+=(a.getX(i)+a.getY(i)+a.getZ(i))*k; c++; } return g.userData.rrLum=t/c; }
// the Volcano pass paints a rock texture onto the kit's shared material; kit models have no UVs, so they went black in every later stage
function cleanKit(){ const K=window.RR_NKIT; if(K) for(const n in K.parts) for(const q of K.parts[n]){ const m=q.mat; if(m&&!q.geo.attributes.uv&&(m.map||m.bumpMap)){ m.map=null; m.bumpMap=null; m.needsUpdate=true; } } }
function fixSurfaces(){ cleanKit(); const th=themeOf(); if(th==='jungle') return; const foes=new Set((World.enemies||[]).map(e=>e.mesh)); if(ARENA_BOSS()) foes.add(ARENA_BOSS());
  const walk=o=>{ if(foes.has(o)||skipGroup(o)) return; if(o.isMesh&&!o.isSkinnedMesh&&!o.userData.rrSurf){ o.userData.rrSurf=true; const one=m=>{ if(!m||!m.isMeshStandardMaterial) return m;
        if(!calmed.has(m)){ calmed.add(m); if(m.bumpMap) m.bumpScale*=.6; if(m.normalMap&&m.roughness>=.85) m.normalScale.multiplyScalar(.6); }
        if(m.vertexColors&&o.geometry.attributes.color&&!o.isInstancedMesh){ const l=darkSum(o.geometry); if(l>.001&&l<.3){ let c=lifted.get(m); if(!c){ c=m.clone(); c.onBeforeCompile=m.onBeforeCompile; const key=m.customProgramCacheKey(); c.customProgramCacheKey=sameKey(key); c.color.multiplyScalar(Math.min(4,.48/l)); lifted.set(m,c); calmed.add(c); } return c; } }
        return m; };
      o.material=Array.isArray(o.material)?o.material.map(one):one(o.material); }
    for(const c of o.children) walk(c); };
  if(World.root) walk(World.root); if(window.TrailArt) walk(TrailArt.batch); }
const ARENA_BOSS=()=>{ const A=RR.x45&&RR.x45.arena; return A&&A.boss&&A.boss.mesh; };

/* ---------- hooks ---------- */
const _build=buildLevel;
buildLevel=function RRPolish_buildLevel(idx){
  try{ freeStage(); cleanKit(); }catch(e){ console.warn('[polish] free',e); }
  CULL.ims.clear(); CULL.age=0; CULL.scan=0; CULL.t=0;
  const r=_build.apply(this,arguments);
  try{ freeArt(((LEVELS[idx]||{}).name||'').slice(0,3)); patchGrade(); heroLight(); tuneStage(); }catch(e){ console.warn('[polish] stage',e); }
  return r; };
// own clock: also covers the level fly-in, where the gameplay camera is not running
let last=performance.now(); (function tick(now){ requestAnimationFrame(tick); const dt=Math.min(.5,Math.max(0,(now-last)/1000)); last=now; if(document.hidden) return;
  try{ cullTick(dt); }catch(e){ if(!P.err){ P.err=e; P.restoreAll(); console.warn('[polish] cull',e); } } })(last);
})();
