/* Rumble Run - worlds 2 to 8. Loaded after bosses.js.
   Sculpted scenery and a real 3D skyline per world (assets/models/worlds, built by tools/blender/worlds).
   Only looks change: layouts, colliders and timings stay as they are, and World 1 keeps its own art. */
(function(){ 'use strict';
const RR=window.RR44||{}, TA=window.TrailArt, W={err:null,on:true}; window.RRWorlds=W; if(!TA||!THREE.GLTFLoader) return;
const PATH='assets/models/worlds/', V='?v=1', fail=e=>{ if(!W.err){ W.err=e; console.warn('[worlds]',e); } };
let theme='jungle', tick=0, rt=0;
/* ---------- scenery ---------- */
const LOOK={Quartz:[.16,.34],EmberQuartz:[.2,.5],SeaGlass:[.16,.34],Snowdrift:[.5,.1],Glowcaps:[.5,.12],ClockSpire:[.7,0],Foundry:[.62,0],Warden:[.55,0],Airship:[.55,0],SnowFirs:[.9,0],Bromeliad:[.45,0],Heliconia:[.5,0],Orchard:[.72,0],Outcrop:[.85,0],Basalt:[.8,0],Willow:[.9,0]};   // [roughness, inner light]
const GRAIN={Outcrop:[.42,1.0,.62],Basalt:[.42,1.0,.62],Bromeliad:[.16,.1,1.2],Heliconia:[.16,.1,1.4],Quartz:[.10,.0,.5],EmberQuartz:[.10,.0,.5],SeaGlass:[.1,0,1.5],Snowdrift:[.12,.3,1.5],SnowFirs:[.14,.2,.7],Orchard:[.30,.5,.7],Willow:[.30,.5,.6],Airship:[.14,.25,.5],Guardian:[.42,1.0,.9],Warden:[.36,.8,.9],SunTemple:[.42,1.0,.45],CinderRock:[.5,1.1,.6]};   // paint, relief, scale
const CALM=/[?&]oldlook/.test(location.search)?1:.38;
const ROCKY={Outcrop:1,Basalt:1};   // these are stretched a lot when placed: their grain is measured in the world, so it never smears
function skin(name){ const [rough,inner]=LOOK[name]||[.74,0], m=new THREE.MeshStandardMaterial({vertexColors:true,roughness:rough,metalness:.03}); m.name='World '+name; m.userData.rr44=true;
  const gr=GRAIN[name]==null?[.34,.55,.55]:GRAIN[name];
  m.onBeforeCompile=sh=>{ sh.uniforms.gT={value:window.RRLook&&RRLook.noise?RRLook.noise():null}; sh.uniforms.gR={value:new THREE.Vector3(gr[0]*CALM,gr[1]*CALM*.8,gr[2])};
    sh.vertexShader='attribute float aGlow; varying float vGl; varying vec3 vOp,vOn;\n'+sh.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\n vGl=aGlow; vOp=position; vOn=normal;'+(ROCKY[name]?'\n#ifdef USE_INSTANCING\n { vec3 iS=vec3(length(instanceMatrix[0].xyz),length(instanceMatrix[1].xyz),length(instanceMatrix[2].xyz)); vOp*=iS; vOn=normalize(vOn/iS); }\n#endif':''));
    sh.fragmentShader=sh.fragmentShader.replace('#include <normal_fragment_maps>',`#include <normal_fragment_maps>
 { float hh=gH; vec3 sx=dFdx(-vViewPosition),sy=dFdy(-vViewPosition); vec3 wrA=cross(sy,normal),wrB=cross(normal,sx); float dt=dot(sx,wrA); vec3 g=sign(dt)*(dFdx(hh)*wrA+dFdy(hh)*wrB); normal=normalize(abs(dt)*normal-g*gR.y*.16*smoothstep(45.,8.,vViewPosition.z)); }`)
     .replace('#include <color_fragment>',`#include <color_fragment>
 vec3 aN=abs(vOn); vec2 gU=(aN.y>aN.x&&aN.y>aN.z?vOp.xz:aN.x>aN.z?vOp.zy:vOp.xy)*gR.z; vec4 gA=texture2D(gT,gU*.23), gB=texture2D(gT,gU*.9+.31); float gH=gA.g*.6+gB.b*.4; diffuseColor.rgb*=1.+(gH-.5)*2.*gR.x; diffuseColor.rgb*=mix(vec3(1.),mix(vec3(.90,.95,1.10),vec3(1.10,1.03,.90),gA.r),.6);`);
    sh.fragmentShader='uniform sampler2D gT; uniform vec3 gR; varying vec3 vOp,vOn;\n'+sh.fragmentShader;
    sh.fragmentShader='varying float vGl;\n'+sh.fragmentShader.replace('#include <emissivemap_fragment>','#include <emissivemap_fragment>\n totalEmissiveRadiance+=vColor*(smoothstep(.6,1.,vGl)*1.15+'+inner.toFixed(2)+'*step(.1,vGl)); diffuseColor.rgb*=1.-.7*smoothstep(.6,1.,vGl);'); };
  m.customProgramCacheKey=()=>'rrworld'+inner+(ROCKY[name]?'r':''); return m; }
const art={}, wild={};   // wild = World 1's own set
function unpack(o){ const g=o.geometry, c=g.attributes.color, n=c.count, C=new Uint16Array(n*3), G=new Float32Array(n), k=c.isInterleavedBufferAttribute?null:c.array;
    for(let i=0;i<n;i++){ for(let j=0;j<3;j++){ const v=(k?k[i*4+j]:c.data.array[i*c.data.stride+c.offset+j])/255; C[i*3+j]=Math.round(v*v*65535); } G[i]=(k?k[i*4+3]:c.data.array[i*c.data.stride+c.offset+3])/255; }
    g.setAttribute('color',new THREE.BufferAttribute(C,3,true)); g.setAttribute('aGlow',new THREE.BufferAttribute(G,1)); const m=new THREE.Mesh(g,skin(o.name)); m.name=o.name; m.userData.rr44=true; return m; }
W.unpack=unpack;
const again=()=>{ if(theme==='jungle'&&TA.batch) TA.batch.children.forEach(o=>{ const w=wild[o.name]; if(w&&o.geometry!==w.geometry){ o.geometry=w.geometry; o.material=w.material; window.RR_bendArt&&RR_bendArt(o); } }); rocks(); };   // set arrived after the level was built
new THREE.GLTFLoader().load(PATH+'jungle.glb'+V,({scene:s})=>{ try{ s.traverse(o=>{ if(o.isMesh) wild[o.name]=unpack(o); }); W.wild=true; again(); stones(); }catch(e){ fail(e); } },undefined,fail);
function stones(){ new THREE.GLTFLoader().load(PATH+'rocks.glb'+V,({scene:s})=>{ try{ s.traverse(o=>{ if(o.isMesh) wild[o.name]=unpack(o); }); W.stones=true; again(); }catch(e){ fail(e); } },undefined,fail); }
/* the smeared rocks along World 1 are placed by another layer: swap their shape, keep every position */
function rocks(){ if(!W.on||!W.wild||!World.root) return; const f=o=>{ if(!o.isInstancedMesh) return; const n=/^(Outcrop|Basalt)(:|$)/.exec(o.name||''); if(!n) return; const w=wild[n[1]]; if(o.geometry===w.geometry) return; o.geometry=w.geometry; o.material=w.material; window.RR_bendArt&&RR_bendArt(o); }; World.root.traverse(f); const B=scene.getObjectByName('AtlasScenery'); if(B&&B.parent!==World.root) B.traverse(f); }
new THREE.GLTFLoader().load(PATH+'scenery.glb'+V,({scene:s})=>{ try{ s.traverse(o=>{ if(o.isMesh) art[o.name]=unpack(o); });
  for(const name of new Set([...Object.keys(art),'Bromeliad','Heliconia','Orchard'])){ if(name==='EmberQuartz') continue; let old=TA.models[name]; Object.defineProperty(TA.models,name,{configurable:true,enumerable:true,get:()=>!W.on?old:theme==='jungle'?wild[name]||old:name==='Quartz'&&(theme==='core'||theme==='citadel')?art.EmberQuartz:art[name]||old,set:v=>{ old=v; }}); } { let k=TA.models.Kapok, lit=null; Object.defineProperty(TA.models,'Kapok',{configurable:true,enumerable:true,get:()=>{ if(!W.on||theme!=='marsh'||!k) return k; if(!lit||lit.geometry!==k.geometry){ lit=k.clone(); lit.material=k.material.clone(); delete lit.material.userData.rrBend; lit.material.color.setRGB(1.9,2.0,1.7); } return lit; },set:v=>{ k=v; }}); }   // the swamp night swallowed these trees
  W.ready=true; }catch(e){ fail(e); } },undefined,fail);
/* ---------- skyline ---------- */
const DIM={temple:1,factory:.72,sky:1,core:.8,crystal:.62,frost:.95,marsh:.62,clock:.66,citadel:.72}, skies={}; let line=null;
const MIST={temple:.72,factory:.6,sky:.55,core:.5,crystal:.62,frost:.55,marsh:.6,clock:.55,citadel:.5}, RISE={sky:1.1,frost:1.35,clock:1.35}, LIFT={sky:0,marsh:4};
function skyGeo(name){ return skies[name]||(skies[name]=fetch(PATH+'sky_'+name+'.bin'+V).then(r=>{ if(!r.ok) throw new Error('skyline '+r.status); return r.arrayBuffer(); }).then(b=>{ const h=new Uint32Array(b,0,4), nv=h[1], ni=h[2]; let o=16; const g=new THREE.BufferGeometry();
    g.setAttribute('position',new THREE.BufferAttribute(new Int16Array(b,o,nv*4),4)); o+=nv*8; g.setAttribute('paint',new THREE.BufferAttribute(new Uint8Array(b,o,nv*4),4,true)); o+=nv*4; g.setIndex(new THREE.BufferAttribute(h[3]===2?new Uint16Array(b,o,ni):new Uint32Array(b,o,ni),1)); g.boundingSphere=new THREE.Sphere(new THREE.Vector3(),1e5); return g; }).catch(e=>{ delete skies[name]; throw e; })); }
function skyMat(k){ const m=new THREE.ShaderMaterial({depthTest:false,depthWrite:false,uniforms:{haze:{value:new THREE.Color(0xffffff)},dim:{value:k},mist:{value:MIST[theme]||.6}},
  vertexShader:'attribute vec4 paint; varying vec4 vP; void main(){ vP=vec4(paint.rgb*paint.rgb,paint.a); gl_Position=projectionMatrix*modelViewMatrix*vec4(position.xyz*.1,1.); }',
  fragmentShader:'uniform vec3 haze; uniform float dim,mist; varying vec4 vP; void main(){ gl_FragColor=vec4(mix(vP.rgb*dim,haze,vP.a*mist),1.);\n#include <tonemapping_fragment>\n#include <encodings_fragment>\n}'}); m.userData.rr44=true; return m; }
const back=()=>scene.children.find(o=>o.name==='RR45_BACKDROP');
function skyline(){ line=null; const G=back(), name=theme; if(!G||!DIM[name]) return; skyGeo(name).then(g=>{ if(theme!==name||back()!==G) return; G.children.forEach(o=>{ if(o.isMesh&&o.renderOrder<=-458&&o.renderOrder>=-462) o.visible=false; }); const m=new THREE.Mesh(g,skyMat(DIM[name])); m.name='Skyline'; m.renderOrder=-438; m.scale.set(1,RISE[name]||1.35,1); m.position.y=LIFT[name]==null?5:LIFT[name]; m.frustumCulled=false; m.userData.rr44=true; G.add(m); line=m; }).catch(fail); }
/* ---------- surfaces: plain boxes get cut stone, ice, plates or basalt, drawn in world space so nothing stretches ---------- */
const KIND={temple:0,clock:0,citadel:0,marsh:0,sky:0,factory:1,frost:2,crystal:3,core:4};
const SURF=`varying vec3 vWp, vWn; float wh(vec2 p){ return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453); }
float wn(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(wh(i),wh(i+vec2(1,0)),f.x),mix(wh(i+vec2(0,1)),wh(i+1.),f.x),f.y); }
vec3 surf(vec3 c,inout vec3 em){ vec3 a=abs(vWn); vec2 u=a.y>.6?vWp.xz:a.x>a.z?vWp.zy:vWp.xy; float top=step(.6,a.y); float n=wn(u*.7)*.6+wn(u*2.3)*.3+wn(u*7.)*.1;
#if RRK==1
 vec2 s=vec2(2.2,1.6); vec2 q=u/s, i=floor(q), f=(fract(q)-.5)*s; vec2 e=s*.5-abs(f); float m=min(e.x,e.y); vec2 rv=min(abs(abs(f)-(s*.5-.2)),vec2(9.)); float rr=length(rv); c*=.72+.5*wh(i)*.5+.35*n; c*=mix(.35,1.,smoothstep(.015,.05,m)); c+=c*.5*smoothstep(.10,.05,m)*smoothstep(.03,.06,m); c=mix(c,c*1.7+.03,smoothstep(.085,.06,rr)); c=mix(c,vec3(.24,.09,.04)*(.6+n),smoothstep(.58,.8,wn(u*.9+7.))*.65);
#elif RRK==2
 vec2 s=vec2(2.6,1.5); float row=floor(u.y/s.y); vec2 q=vec2(u.x/s.x+.5*mod(row,2.),u.y/s.y), i=floor(q), f=(fract(q)-.5)*s; vec2 e=s*.5-abs(f); float m=min(e.x,e.y); c=mix(vec3(.12,.33,.62),vec3(.62,.84,.98),.30+.4*wh(i)+.45*(n-.35)+.25*(f.y/s.y+.5)); float cr=abs(wn(u*1.1+3.)-.5); c=mix(vec3(.80,.94,1.),c,smoothstep(.0,.035,cr)); c*=mix(.42,1.,smoothstep(.0,.09,m)); c+=.16*smoothstep(.22,.10,m)*smoothstep(.06,.12,m); c=mix(c,vec3(.86,.94,1.),top*.8);
#elif RRK==3
 vec2 q=u*.62,i=floor(q),f=fract(q); float d1=9.,d2=9.; vec2 id=vec2(0.); for(int y=-1;y<2;y++)for(int x=-1;x<2;x++){ vec2 g=vec2(float(x),float(y)),o=vec2(wh(i+g),wh(i+g+9.7)); float d=length(g+o-f); if(d<d1){d2=d1;d1=d;id=i+g;}else if(d<d2)d2=d; } float m=d2-d1; c=mix(vec3(.035,.045,.17),vec3(.17,.16,.46),.25+.6*wh(id)+.3*(n-.4)); c*=.7+.5*d1; em+=mix(vec3(.10,.55,.95),vec3(.55,.2,.95),wh(id+3.))*smoothstep(.07,.0,m)*.55*smoothstep(.45,.7,wn(u*.35)); c*=mix(.5,1.,smoothstep(.0,.08,m));
#elif RRK==4
 float s=1.15; float k=u.x/s, i=floor(k), f=(fract(k)-.5)*s, yy=u.y+wh(vec2(i,2.))*3., j=floor(yy/2.6), g=(fract(yy/2.6)-.5)*2.6; float m=min(s*.5-abs(f),1.3-abs(g)); c=mix(vec3(.035,.022,.028),vec3(.15,.085,.085),.2+.6*wh(vec2(i,j))+.4*(n-.4)); c*=.7+.6*(1.-abs(f)/s*2.); c*=mix(.35,1.,smoothstep(.0,.07,m)); em+=vec3(1.,.24,.03)*smoothstep(.05,.0,m)*smoothstep(.56,.78,wn(u*.4+5.))*.9;
#else
 vec2 s=vec2(1.5,.75); float row=floor(u.y/s.y); vec2 q=vec2(u.x/s.x+.5*mod(row,2.),u.y/s.y), i=floor(q), f=(fract(q)-.5)*s; vec2 e=s*.5-abs(f)+.05*(n-.5); float m=min(e.x,e.y); c*=.74+.42*wh(i)+.5*(n-.45); c*=mix(.42,1.,smoothstep(.01,.06,m)); c+=c*.35*smoothstep(.13,.07,m)*step(.0,f.y);
#endif
 return c; }
`;
function paint(m,kind){ const c=m.clone(); delete c.userData.rrBend; c.userData.rr44=true; c.userData.rrWorld=true; c.roughness=kind===2?.42:kind===1?.55:.86; if(kind===1) c.metalness=.2;
  c.onBeforeCompile=sh=>{ sh.vertexShader='varying vec3 vWp, vWn;\n'+sh.vertexShader.replace('#include <begin_vertex>',`#include <begin_vertex>
 { vec4 q=vec4(transformed,1.); vec3 w=objectNormal;
 #ifdef USE_INSTANCING
  q=instanceMatrix*q; w=mat3(instanceMatrix)*w;
 #endif
  vWp=(modelMatrix*q).xyz; vWn=normalize(mat3(modelMatrix)*w); }`);
    sh.fragmentShader='#define RRK '+kind+'\n'+SURF+sh.fragmentShader.replace('#include <emissivemap_fragment>','#include <emissivemap_fragment>\n diffuseColor.rgb=surf(diffuseColor.rgb,totalEmissiveRadiance);'); };
  c.customProgramCacheKey=()=>'rrsurf'+kind; return c; }
/* molten rock: dark crust plates drifting on a bright flow, tiles on both axes */
let lavaC=null; function lavaCanvas(){ if(lavaC) return lavaC; const N=256,c=document.createElement('canvas'); c.width=c.height=N; const x=c.getContext('2d'),I=x.createImageData(N,N), P=[]; let s=7; const R=()=>(s=(s*16807)%2147483647)/2147483647; for(let i=0;i<26;i++) P.push([R()*N,R()*N,R()]);
  const TAU=Math.PI*2, wave=(u,v)=>Math.sin(u*TAU*2+Math.sin(v*TAU*3)*1.3)*.5+Math.sin(v*TAU*4+Math.sin(u*TAU*2)*1.7)*.35;
  for(let y=0;y<N;y++) for(let X=0;X<N;X++){ const w=wave(X/N,y/N)*7, px=X+w, py=y+wave(y/N,X/N)*7; let a=1e9,b=1e9,id=0; for(const p of P){ let dx=Math.abs(px-p[0]); dx=Math.min(dx,Math.abs(N-dx)); let dy=Math.abs(py-p[1]); dy=Math.min(dy,Math.abs(N-dy)); const d=Math.hypot(dx,dy); if(d<a){ b=a; a=d; id=p[2]; } else if(d<b) b=d; }
    const e=b-a, hot=Math.max(0,1-e/13), rim=Math.max(0,1-Math.abs(e-13)/9), n=.5+.5*wave((X*3%N)/N,(y*3%N)/N), k=(y*N+X)*4; const crust=[62+34*id+16*n,18+13*id+6*n,14+8*id]; let r=crust[0]+rim*120, g=crust[1]+rim*26, bl=crust[2]; const h=Math.pow(hot,.55); r+=(255-r)*h; g+=(70+175*hot*hot-g)*h; bl+=(10+90*Math.pow(hot,4)-bl)*h; I.data[k]=r; I.data[k+1]=g; I.data[k+2]=bl; I.data[k+3]=255; }
  x.putImageData(I,0,0); return lavaC=c; }
const seenLava=new WeakSet();
W.dress=t=>{ const kind=KIND[t], M=new THREE.Matrix4(), done=new Map(); if(kind==null||!World.root) return;
  World.root.traverse(o=>{ if(!o.isMesh||Array.isArray(o.material)) return; const m=o.material;
    if(m.isMeshBasicMaterial&&m.map&&!m.transparent&&m.map.image&&m.map.image.width===128&&(t==='core'||t==='citadel')&&!seenLava.has(m.map)){ seenLava.add(m.map); m.map.image=lavaCanvas(); m.map.anisotropy=4; m.map.needsUpdate=true; return; }
    if(!o.isInstancedMesh||o.geometry.type!=='BoxGeometry'||!m.isMeshStandardMaterial||m.transparent||m.userData.rrWorld) return;
    let h=0; for(let i=0;i<o.count;i++){ o.getMatrixAt(i,M); h=Math.max(h,M.elements[5]); }
    if(h<1.5){ if(t==='crystal'&&m.emissiveIntensity>.3&&m.emissive.getHex()){ if(!done.has(m)){ const c=m.clone(); delete c.userData.rrBend; c.emissiveIntensity=.16; done.set(m,c); } o.material=done.get(m); window.RR_bendArt&&RR_bendArt(o); } return; }
    if(!done.has(m)) done.set(m,paint(m,kind)); o.material=done.get(m); window.RR_bendArt&&RR_bendArt(o); }); };
/* ---------- hooks ---------- */
const _bl=buildLevel; buildLevel=function RRWorlds_build(i){ const L=LEVELS[i]||{}; theme=L.theme||'jungle'; const r=_bl.apply(this,arguments); try{ theme=(RR.ENV&&RR.ENV.theme)||theme; if(theme==='sky'||DIM[theme]) skyline(); if(theme==='jungle'){ rocks(); setTimeout(rocks,1500); setTimeout(rocks,5000); } W.dress&&W.dress(theme); }catch(e){ fail(e); } return r; };
const _uc=updateCamera; updateCamera=function RRWorlds_cam(){ const r=_uc.apply(this,arguments); if(theme==='jungle'&&performance.now()>rt){ rt=performance.now()+700; rocks(); } if(theme==='sky'&&!(++tick%30)&&World.root) World.root.traverse(o=>{ if(o.name==='LV_Glow'&&o.isMesh) o.visible=false; }); if(line&&scene.fog) line.material.uniforms.haze.value.copy(scene.fog.color); return r; };
W.theme=()=>theme;
})();
