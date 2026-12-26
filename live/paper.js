/* Rumble Run - the paper look, taken from the 3D Paper Trails level: every surface is one flat, warm colour cut from card,
   with a little fibre and a few folded facets, one soft sun and one sky light. Lawns are open: no grass blades, plants stand in clumps.
   One short shader replaces the many long ones, so it is also much lighter on the graphics chip.  Off unless the address has ?paper. */
(function(){ 'use strict'; const K={err:null,on:!/[?&]nogarden/.test(location.search),garden:!/[?&](nogarden|paper)/.test(location.search),n:0,cut:0}; window.RRPaper=K; if(!K.on) return; const fail=e=>{ if(!K.err){ K.err=e; console.warn('[paper]',e); } };
const X=()=>window.RR44&&RR44.x45, L=h=>new THREE.Color(h).convertSRGBToLinear();
/* ---------- card: fibre (r,g slope, b tone, a mottle) and folds (r,g tilt, b tone, a crease line) ---------- */
function grid(n,s){ const v=new Float32Array(n*n); let r=s*7919+13; for(let i=0;i<v.length;i++){ r=(Math.imul(r,1103515245)+12345)&0x7fffffff; v[i]=(r>>8&65535)/65535; } return (x,y)=>{ const X=x*n,Y=y*n,i=Math.floor(X),j=Math.floor(Y); let f=X-i,g=Y-j; f=f*f*(3-2*f); g=g*g*(3-2*g); const q=(a,b)=>v[((b%n+n)%n)*n+((a%n+n)%n)]; return (q(i,j)*(1-f)+q(i+1,j)*f)*(1-g)+(q(i,j+1)*(1-f)+q(i+1,j+1)*f)*g; }; }
function tex(d,n){ const t=new THREE.DataTexture(d,n,n,THREE.RGBAFormat); t.wrapS=t.wrapT=THREE.RepeatWrapping; t.magFilter=THREE.LinearFilter; t.minFilter=THREE.LinearMipmapLinearFilter; t.generateMipmaps=true; t.anisotropy=4; t.needsUpdate=true; return t; }
function fibre(n=256){ const h=new Float32Array(n*n), m=new Float32Array(n*n), a=grid(85,3), b=grid(40,5), c=grid(9,7), d=grid(22,11); for(let y=0;y<n;y++) for(let x=0;x<n;x++){ const u=x/n,v=y/n; h[y*n+x]=a(u,v)*.5+b(u,v)*.4; m[y*n+x]=c(u,v)*.55+d(u,v)*.45; } let s=99; const R=()=>(s=(Math.imul(s,48271)>>>0)%0x7fffffff)/0x7fffffff; for(let k=0;k<700;k++){ let x=R()*n,y=R()*n,w=R()*6.283; const cu=(R()-.5)*.12, q=(R()-.35)*.5, l=6+R()*16; for(let i=0;i<l;i++){ h[((y|0)&n-1)*n+((x|0)&n-1)]+=q*.6; x+=Math.cos(w); y+=Math.sin(w); w+=cu; } } const o=new Uint8Array(n*n*4), C=v=>Math.max(0,Math.min(255,v)); for(let y=0;y<n;y++) for(let x=0;x<n;x++){ const i=y*n+x, g=(p,q)=>h[(q&n-1)*n+(p&n-1)]; o[i*4]=C(128+(g(x-1,y)-g(x+1,y))*150); o[i*4+1]=C(128+(g(x,y-1)-g(x,y+1))*150); o[i*4+2]=C(h[i]*235+14); o[i*4+3]=C(m[i]*255); } return tex(o,n); }
function folds(n=256,t=6){ let s=4242; const R=()=>(s=(Math.imul(s,48271)>>>0)%0x7fffffff)/0x7fffffff, p=Array.from({length:t*t},()=>[R(),R(),R(),R(),R()]), o=new Uint8Array(n*n*4); for(let y=0;y<n;y++) for(let x=0;x<n;x++){ const u=x/n*t,v=y/n*t,c=Math.floor(u),l=Math.floor(v); let a=9,b=9,f=p[0]; for(let e=-1;e<=1;e++) for(let g=-1;g<=1;g++){ const r=p[((l+e+t)%t)*t+(c+g+t)%t], dx=Math.abs(c+g+r[0]-u), dy=Math.abs(l+e+r[1]-v), d=dx*.75+dy*.6+Math.hypot(dx,dy)*.4; if(d<a){ b=a; a=d; f=r; } else if(d<b) b=d; } const i=(y*n+x)*4; o[i]=128+(f[2]-.5)*220; o[i+1]=128+(f[3]-.5)*220; o[i+2]=f[4]*255; o[i+3]=255*Math.max(0,1-(b-a)*20); } return tex(o,n); }
const U={fb:{value:null},fd:{value:null},leaf:{value:new THREE.Vector4(1.05,1.12,.20,.8)},way:{value:new THREE.Vector4(.7,.4,.2,.7)},amb:{value:1.32},sat:{value:.8},lawn:{value:new THREE.Vector4(.36,.44,.05,.8)},rock:{value:new THREE.Vector4(.25,.2,.29,.6)}}; K.U=U;
/* ---------- one palette per world: leaf = colour greens lean to (and how far), way = the path card (and how far) ---------- */
const PAL={ '1-1':{leaf:[1.00,1.10,.17,.86],way:[0xe2a066,.80]}, '1-2':{leaf:[1.04,1.06,.24,.88],way:[0xd99a62,.62]}, '1-3':{leaf:[1.16,1.04,.20,.86],way:[0xd98a5c,.72]}, jungle:{leaf:[1.0,1.1,.19,.84],way:[0xe0a066,.72]}, temple:{leaf:[1.02,1.1,.30,.7],way:[0xe8b878,.68]}, factory:{leaf:[1,1.1,.34,.6],way:[0xb0786a,.55]}, sky:{leaf:[.96,1.16,.34,.74],way:[0xf0d4b0,.6]}, core:{leaf:[1,1,.4,.4],way:[0x7a5070,.45]}, crystal:{leaf:[.7,1.1,.7,.35],way:[0x8a7cc0,.45]}, frost:{leaf:[.8,1.1,.7,.5],way:[0xe4e4f4,.5]}, marsh:{leaf:[.92,1.12,.28,.8],way:[0xb08a62,.62]}, clock:{leaf:[1,1.08,.34,.7],way:[0xc08470,.5]}, citadel:{leaf:[1,1,.4,.4],way:[0x8a5a68,.45]} };
const LAWN={'1-1':0x9aa642,'1-2':0xa0a24a,'1-3':0xb9ae4a,jungle:0x9ca646,temple:0xb4b452,factory:0x98a05a,sky:0xa8cc68,core:0x8a7a6a,crystal:0x6fa8a0,frost:0xb8d8d0,marsh:0x93a252,clock:0x9aa860,citadel:0x8a7a6a}, STONE={'1-1':0x9c8aa4,'1-2':0x8f93a8,'1-3':0xa88590,jungle:0x9a8aa2,temple:0xc89a70,factory:0x94707c,sky:0xb0a8d0,core:0x7a5a80,crystal:0x8070b8,frost:0xa4b4dc,marsh:0x8a86a0,clock:0x9a80a4,citadel:0x80607c};
function palette(){ const th=window.RRWorlds&&RRWorlds.theme?RRWorlds.theme():'jungle', key=((LEVELS[Game.levelIdx]||{}).name||'').split(' ')[0], p=PAL[key]||PAL[th]||PAL.jungle; U.leaf.value.set(...p.leaf); const c=L(p.way[0]); U.way.value.set(c.r,c.g,c.b,p.way[1]); K.theme=th; const l=L(LAWN[key]||LAWN[th]||LAWN.jungle), k=L(STONE[key]||STONE[th]||STONE.jungle); U.lawn.value.set(l.r,l.g,l.b,.82); U.rock.value.set(k.r,k.g,k.b,.62); U.amb.value=1.32; const o=K.over; if(o){ U.leaf.value.set(...o.leaf); const w=L(o.way[0]); U.way.value.set(w.r,w.g,w.b,o.way[1]); const a=L(o.lawn), b=L(o.rock); U.lawn.value.set(a.r,a.g,a.b,.82); U.rock.value.set(b.r,b.g,b.b,.62); if(o.amb) U.amb.value=o.amb; } }
/* ---------- the shader ---------- */
const FS=`#define PAPER
uniform vec3 diffuse; uniform vec3 emissive; uniform float opacity;
#include <common>
#include <packing>
#include <color_pars_fragment>
#include <uv_pars_fragment>
#include <map_pars_fragment>
#include <bsdfs>
#include <lights_pars_begin>
#include <fog_pars_fragment>
#include <shadowmap_pars_fragment>
varying vec3 vWp; varying vec3 vWn; varying float vH; varying vec3 vViewPosition;
#ifdef PP_EDGE
 varying float vE;
#endif
 uniform sampler2D uFb; uniform sampler2D uFd; uniform vec4 uLeaf; uniform vec4 uWay; uniform float uAmb,uSat; uniform vec4 uLawn,uRock;
void main(){ vec4 diffuseColor=vec4(diffuse,opacity);
#ifdef USE_MAP
 vec4 tx=texture2D(map,vUv,PP_BIAS); tx=mapTexelToLinear(tx); diffuseColor.rgb*=tx.rgb;
 #ifdef ALPHATEST
 diffuseColor.a*=texture2D(map,vUv).a;
 #endif
#endif
#include <color_fragment>
#include <alphatest_fragment>
 vec3 n=normalize(vWn);
#ifdef DOUBLE_SIDED
 n*=gl_FrontFacing?1.:-1.;
#endif
#if PP_FACET>0
 { vec3 g=normalize(cross(dFdx(vWp),dFdy(vWp))); g*=sign(dot(g,n)+.0001); n=normalize(mix(n,g,float(PP_FACET)*.01)); }
#endif
#ifdef PP_EDGE
 { float w=max(fwidth(vE),.001), cut=(1.-smoothstep(.022,.022+w*1.4+.012,vE))*(1.-smoothstep(17.,34.,vViewPosition.z)); diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*1.35+.085,cut*.85); }
#endif
 vec3 a=abs(n); vec2 q=a.y>.62?vWp.xz:(a.x>a.z?vWp.zy:vWp.xy); vec4 fb=texture2D(uFb,q*.33), fm=texture2D(uFb,q*.061+.37);
 vec3 c=diffuseColor.rgb; float lu=dot(c,vec3(.25,.62,.13));
#if PP_KIND!=2
 float gr=clamp((c.g-max(c.r*.96,c.b))/max(c.g,.001)*3.2,0.,1.)*uLeaf.w;
#ifndef PP_EDGE
 c=mix(c,lu*uLeaf.rgb*1.18,gr);
#endif 
#ifndef PP_EDGE
 c=mix(vec3(lu),c,uSat+.12*gr);
#endif
#endif
#if PP_KIND==4
 { vec4 g1=texture2D(uFd,q*.031), g2=texture2D(uFb,q*.017+.2); c*=1.+(g1.b-.5)*.13+(g2.a-.5)*.30; c=mix(c,c*vec3(1.22,1.16,1.02),g1.a*.34*gr); lu=dot(c,vec3(.25,.62,.13)); }
#endif
#if PP_KIND==4 || PP_KIND==3
 c=mix(c,uLawn.rgb*(.80+.55*clamp(lu*2.6,0.,1.)),gr/max(uLeaf.w,.01)*uLawn.w);
#elif PP_KIND==0 && !defined(PP_EDGE)
 c=mix(c,c*1.75+uLawn.rgb*.09,gr*.9);
#endif
#if PP_KIND==1
 { float ch=1.-min(c.r,min(c.g,c.b))/max(max(c.r,max(c.g,c.b)),.001); c=mix(c,uRock.rgb*(.55+1.5*clamp(lu*1.6,0.,1.)),uRock.w*(1.-gr)*(1.-.55*ch)); }
#endif
#if PP_KIND==3
 { float up=smoothstep(.55,.85,n.y); vec4 fd=texture2D(uFd,q*.085); vec3 w=uWay.rgb*(.84+.78*(fd.b-.5)+.28*clamp(lu*2.,0.,1.)); c=mix(c,w,uWay.w*up*(1.-gr)); c=mix(c,c*1.30+.05,fd.a*.8*up); }
#endif
#if PP_KIND==1
 { vec4 fd=texture2D(uFd,q*.11); c*=1.+(fd.b-.5)*.34; c=mix(c,c*1.25+.02,fd.a*.35); vec2 t=(fd.rg-.5)*.42; n=normalize(n+(a.y>.62?vec3(t.x,0.,t.y):a.x>a.z?vec3(0.,t.y,t.x):vec3(t.x,t.y,0.))); }
#endif
 c*=1.+(fb.b-.5)*.17+(fm.a-.5)*PP_MOT;
 n=normalize(n+vec3(fb.r-.5,0.,fb.g-.5)*.22); vec3 vn=mat3(viewMatrix)*n;
 float lit=0., gg=0.;
#if PP_KIND!=2
 gg=gr;
#endif
 vec3 li=ambientLightColor;
#if NUM_HEMI_LIGHTS>0
 li+=mix(hemisphereLights[0].groundColor,hemisphereLights[0].skyColor,.5+.5*n.y);
#endif
 li*=uAmb*mix(vec3(1.08,.98,.98),vec3(1.),clamp(n.y,0.,1.));
#if NUM_DIR_LIGHTS>0
 { float d=dot(vn,directionalLights[0].direction); 
 #if PP_KIND==2 || defined(ALPHATEST)
  d=d*.6+.4;
 #endif
  d=clamp(d,0.,1.);
 #if defined(USE_SHADOWMAP) && NUM_DIR_LIGHT_SHADOWS>0
  if(receiveShadow&&d>0.){ DirectionalLightShadow s=directionalLightShadows[0]; d*=.22+.78*getShadow(directionalShadowMap[0],s.shadowMapSize,s.shadowBias,s.shadowRadius,vDirectionalShadowCoord[0]); }
 #endif
  lit=d; vec3 sc=directionalLights[0].color; li*=mix(vec3(.90,.86,1.10),vec3(1.05,1.02,.96),d); li+=sc*d*1.06;
  float fr=1.-abs(dot(vn,normalize(vViewPosition))); fr*=fr*fr;
 #if PP_KIND==0
  li+=sc*gg*(.16+.34*clamp(-dot(vn,directionalLights[0].direction)*.7+.35,0.,1.))*vec3(1.1,1.,.5);
 #endif
 #if PP_KIND!=4 && PP_KIND!=3
  li+=(sc*.30+vec3(.10,.12,.18))*fr*(.45+.55*clamp(n.y+.5,0.,1.));
 #endif
 }
#endif
#if PP_KIND<2
 li*=mix(vec3(.60,.56,.70),vec3(1.),smoothstep(-.05,1.05,vH));
#endif
 gl_FragColor=vec4(c*li+emissive*PP_GLOW,diffuseColor.a);
#include <tonemapping_fragment>
#include <encodings_fragment>
#include <fog_fragment>
}`;
function dress(m,kind,facet,bias,edge){ const B=X()&&X().bend; if(!B) return false; m.userData.rr44=true; m.userData.rrBend=true; m.rrPaper=true; m.userData.dapple=true; m.normalMap=null; m.bumpMap=null; m.roughnessMap=m.metalnessMap=m.aoMap=m.envMap=null; m.flatShading=false; m.roughness=1; m.metalness=0; m.needsUpdate=true; const glow=m.emissiveMap?0:1; m.emissiveMap=null; const mot=kind===4?.26:.16;
  m.onBeforeCompile=sh=>{ Object.assign(sh.uniforms,{uFb:U.fb,uFd:U.fd,uLeaf:U.leaf,uWay:U.way,uAmb:U.amb,uSat:U.sat,uLawn:U.lawn,uRock:U.rock,uRRB:B.u,uRRC:B.cu,uRRT:B.tx}); let v=sh.vertexShader; v=v.replace('#include <project_vertex>',`vec4 mvPosition=vec4(transformed,1.); vec3 rn=objectNormal;
#ifdef USE_INSTANCING
 mvPosition=instanceMatrix*mvPosition; mat3 im=mat3(instanceMatrix); rn/=vec3(dot(im[0],im[0]),dot(im[1],im[1]),dot(im[2],im[2])); rn=im*rn;
#endif
 vec4 rrW=modelMatrix*mvPosition; vWp=rrW.xyz;
#ifdef USE_INSTANCING
 vH=rrW.y-(modelMatrix*vec4(instanceMatrix[3].xyz,1.)).y;
#else
 vH=9.;
#endif
 vWn=mat3(modelMatrix)*rn; rrW.xyz=rrWarp(rrW.xyz); mvPosition=viewMatrix*rrW; gl_Position=projectionMatrix*mvPosition;`); if(edge) v='attribute float aE; varying float vE;\n'+v.replace('#include <begin_vertex>','#include <begin_vertex>\n vE=aE;'); sh.vertexShader=B.glsl+'varying vec3 vWp; varying vec3 vWn; varying float vH;\n'+v; sh.fragmentShader=`#define PP_KIND ${kind}\n#define PP_FACET ${facet}\n#define PP_BIAS ${bias.toFixed(1)}\n#define PP_MOT ${mot}\n#define PP_GLOW ${glow}.\n${edge?'#define PP_EDGE\n':''}`+FS; };
  m.customProgramCacheKey=()=>'paper|'+[kind,facet,bias,mot,glow,edge?'e':''].join(); K.n++; return true; }
K.dress=dress; K.seen=m=>seen.add(m); K.fibres=()=>{ if(!U.fb.value){ U.fb.value=fibre(); U.fd.value=folds(); } };
/* kinds: 0 card  1 folded rock  2 keeps its own colours (crates, signs, fruit)  3 path  4 lawn */
const OWN=/pawcrate|chest|beacon|pennon|seagem|apple|spring|relic|flag|banner|sign|bird|wild|gem|coin|orb|fairy|bell|lamp|neon|window|glow|lava|waterfall|falls|magma/i, ROCK=/outcrop|basalt|rock|stone|cliff|ledge|brink|footing|spire|obelisk|stele|ruin|pebble|boulder|crusher/i;
const seen=new WeakSet(), T=new THREE.Color(); function kindOf(o,m){ const nm=(o.userData.nkit||'')+' '+(o.name||''); if(OWN.test(nm)) return [2,0,-.5]; if(o.userData.finishedPath||o.userData.trail||m.bumpMap&&m.vertexColors&&!m.name) return [3,0,6]; const w=m.map&&m.map.image&&m.map.image.width||512; if(/^RR44_(grass|sand|snow|moss|ash|crystal|marsh|dirt|mud)/i.test(m.name||'')||(!m.name&&m.map&&m.vertexColors&&!o.isInstancedMesh&&(o.geometry.index||{count:0}).count>40000)) return [4,0,5]; if(/^RR44_/.test(m.name||'')) return /wood|plank/i.test(m.name)?[0,0,3]:[3,0,4]; if(ROCK.test(nm+' '+(m.name||''))) return [1,55,w>900?3.4:3]; if(m.alphaTest>0) return [0,0,2]; return [0,w>900&&m.map?35:25,m.map?(w>900?2.6:2.4):0]; }
function paint(){ const f=o=>{ if(o.isMesh&&!o.isSkinnedMesh&&!(o.renderOrder<0&&!/RR44_/.test(([].concat(o.material)[0]||{}).name||''))) for(const m of [].concat(o.material)){ if(!m||!m.isMeshStandardMaterial||(seen.has(m)&&(m.rrPaper||m.userData.rrHero||!m.map))) continue; if(m.transparent||m.userData.rrHero){ seen.add(m); continue; } if(m.rrPaper) continue; if(m.map&&!(m.map.image&&(m.map.image.width||m.map.isDataTexture))) continue; const k=kindOf(o,m); if(dress(m,...k)) seen.add(m); }
    if(o===Player.group||o.name==='RR_LOD'||o.userData.rrFoe) return; for(const c of o.children) f(c); };
  const foes=new Set((World.enemies||[]).map(e=>e.mesh)); foes.forEach(m=>{ if(m) m.userData.rrFoe=true; }); f(scene); }
/* ---------- open lawns: blades go, small plants stand together in clumps ---------- */
const SMALL=/^(Grass|Clover|Flower|Fern|Plant|Mushroom|Pebble|D_Tuft|Petal)/, MID=/Bromeliad|Heliconia|^RRG [KAP]_|Aloe|Bush_Common/; const hs=(a,b)=>{ const s=Math.sin(a*127.1+b*311.7)*43758.5453; return s-Math.floor(s); };
const clump=(x,z,s)=>{ const u=x/s,v=z/s,i=Math.floor(u),j=Math.floor(v); let d=9; for(let a=-1;a<=1;a++) for(let b=-1;b<=1;b++){ const p=i+a+.2+.6*hs(i+a,j+b), q=j+b+.2+.6*hs(j+b+9,i+a+4); d=Math.min(d,Math.hypot(p-u,q-v)*(.75+.7*hs(i+a+3,j+b+8))); } return d; };
function clear(){ const G=window.GRASS||(typeof GRASS!=='undefined'?GRASS:null); if(G&&G.chunks&&G.chunks.length){ for(const c of G.chunks) c.parent&&c.parent.remove(c); G.chunks=[]; }
  const M=new THREE.Matrix4(), V=new THREE.Vector3(); const f=o=>{ if(o.isInstancedMesh&&!o.userData.rrThin&&!o.userData.rrLodOf){ const n=o.userData.nkit||o.name||'', s=SMALL.test(n)?.36:MID.test(n)?.46:(K.garden&&window.RRGarden&&RRGarden.old.test(n))?9:0; if(s&&(o.count||o.userData.poses)){ o.userData.rrThin=1; o.updateWorldMatrix(true,false); const P=o.userData.poses, keep=m=>{ V.setFromMatrixPosition(m).applyMatrix4(o.matrixWorld); if(K.garden&&window.RRGarden&&RRGarden.owns(V,n)) return false; return clump(V.x,V.z,s<.4?8.5:11)<s*(Math.abs(V.x)<8.5?1.3:.9); }; if(P){ const q=P.filter(keep); K.cut+=P.length-q.length; P.length=0; P.push(...q); if(o.userData.current&&o.userData.current.length>P.length) o.userData.current.length=0; o.count=Math.min(o.count,P.length); } else { let k=0; const C=o.instanceColor; for(let i=0;i<o.count;i++){ o.getMatrixAt(i,M); if(!keep(M)) continue; if(k!==i){ o.setMatrixAt(k,M); if(C){ C.array.copyWithin(k*3,i*3,i*3+3); } } k++; } K.cut+=o.count-k; o.count=k; o.instanceMatrix.needsUpdate=true; if(C) C.needsUpdate=true; } } } for(const c of o.children) f(c); }; if(World.root) f(World.root); const A=scene.getObjectByName('AtlasScenery'); A&&f(A);
  { const o=scene.getObjectByName('Trail light'); if(o) o.material.opacity=.25; }
  for(const n of['RRLook beams']){ const o=scene.getObjectByName(n); if(o&&/jungle|temple|marsh|sky|frost/.test(K.theme||'')) { const u=o.material.uniforms; if(!o.userData.rrDim){ o.userData.rrDim=1; for(const k in u) if(/^(k|al|op|a|str|pw)$/.test(k)&&typeof u[k].value==='number') u[k].value*=.6; } } } }
const go=()=>{ if(!X()||!X().bend||!World.root||K.garden&&!(window.RRGarden&&RRGarden.on&&RRGarden.on())) return; if(!U.fb.value){ U.fb.value=fibre(); U.fd.value=folds(); } try{ palette(); clear(); paint(); }catch(e){ fail(e); } };
K.go=go; const _bl=buildLevel; buildLevel=function(){ K.over=null; const r=_bl.apply(this,arguments); go(); [150,500,1200,2500,5000,8000].forEach(t=>setTimeout(go,t)); return r; };
let t=0; const _uc=updateCamera; updateCamera=function(){ const r=_uc.apply(this,arguments); if(!(++t%120)) go(); return r; };
})();
