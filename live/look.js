/* Rumble Run - the look of every world: sky, sunlight, ground colour, colour grade and drifting particles.
   Loaded last. Each stage has its own time of day. Nothing here touches layouts, colliders or timings. */
(function(){ 'use strict';
const RR=window.RR44||{}, K={err:null,on:true}; window.RRLook=K; const fail=e=>{ if(!K.err){ K.err=e; console.warn('[look]',e); } };
const C=h=>new THREE.Color(h).convertSRGBToLinear(), V3=(x,y,z)=>new THREE.Vector3(x,y,z);
/* the page itself was dimming the whole picture by 15% */
{ const r=document.documentElement.style; r.setProperty('--grade-contrast','1.05'); r.setProperty('--grade-saturate','1.10'); r.setProperty('--grade-brightness','1.02');
  const st=document.createElement('style'); st.textContent='body.rrlook:not(.r64dim) #game{filter:none}'; document.head.appendChild(st); }   // with the colour pass running, the grade is folded into it and the browser filter is skipped
/* ---------- one palette per stage ----------
   sky: top, middle, horizon | s: sun disc, height, side | cl: cloud light, cloud shade, amount | st: stars | au: aurora
   sun [colour, power] | hemi [sky, ground, power] | fog | exp | g [saturation, contrast] */
const D={
 '1-1':{sky:[0x0a5ad6,0x3cb0f6,0xfff0b8],s:[0xfff1b8,.30,.34],cl:[0xffffff,0x9cc4ea,.80],sun:[0xffe4a4,2.25],hemi:[0x8cc8ff,0x5c7a2c,.56],fog:0x74cdea,exp:.98,g:[1.30,1.20]},
 '1-2':{sky:[0x0a6fae,0x43cdd0,0xf6ffc8],s:[0xffffd0,.44,-.4],cl:[0xffffff,0x8fd4cc,.5],sun:[0xfff4b4,2.25],hemi:[0x86e0d8,0x4c7a2c,.58],fog:0x6cd8c4,exp:.98,g:[1.28,1.20]},
 '1-3':{sky:[0x3a4cb8,0xf58a7c,0xffdc8c],s:[0xffe49a,.16,.25],cl:[0xffd2b0,0xb56a92,.7],sun:[0xffbe78,2.25],hemi:[0xb098f0,0x7a5a38,.62],fog:0xf0987c,exp:1.0,g:[1.24,1.18]},
 temple1:{sky:[0x0c66bc,0x52c0e4,0xffe9ae],s:[0xfff0b0,.32,-.3],cl:[0xffffff,0x9cc0e0,.72],sun:[0xffd890,2.2],hemi:[0x8cc4ff,0x9a5a34,.60],fog:0xf8cc8c,exp:.92,g:[1.30,1.22]},
 temple2:{sky:[0x35308e,0xf0605e,0xffc45c],s:[0xffd060,.15,.2],cl:[0xffb88a,0x9a4478,.65],sun:[0xffb468,2.1],hemi:[0xb090e8,0xa05a3c,.74],fog:0xe07a5c,exp:.98,g:[1.24,1.18]},
 temple3:{sky:[0x5a4a30,0xd89a44,0xffe08c],s:[0xfff0b8,.24,-.2],cl:[0xffe0a0,0x9a6a3c,.85],sun:[0xffd890,1.95],hemi:[0xf0d8a0,0x8a5a34,.80],fog:0xdca04c,exp:.94,g:[1.24,1.18]},
 factory1:{sky:[0x123a6e,0xc8665a,0xffc468],s:[0xffd07a,.18,.3],cl:[0xffb890,0x6a4a6c,.7],sun:[0xffc890,1.9],hemi:[0x90a8e0,0x7a4a38,.85],fog:0xe08a5c,exp:1.08,g:[1.16,1.12]},
 factory2:{sky:[0x0c0c34,0x54245c,0xff7a30],s:[0xff9a4a,.10,-.2],cl:[0xff7a4a,0x3a1430,.75],st:.35,sun:[0xffa468,1.8],hemi:[0x7c88e8,0x844034,.95],fog:0x783850,exp:1.14,g:[1.18,1.12]},
 factory3:{sky:[0x0c3448,0x2c9a92,0xf2f09a],s:[0xffffc0,.22,.25],cl:[0xe0f8c0,0x2a6068,.7],sun:[0xf4f4b8,1.85],hemi:[0x8ce0d8,0x5a5030,.85],fog:0x7cc4a4,exp:1.06,g:[1.14,1.12]},
 sky1:{sky:[0x0848c0,0x4aa8fa,0xe8f8ff],s:[0xfffbe0,.36,.3],cl:[0xffffff,0x9ec0f0,.85],sun:[0xfff4d4,1.85],hemi:[0xb8dcff,0x9a98d8,.66],fog:0xc4e4ff,exp:.96,g:[1.16,1.10]},
 sky2:{sky:[0x1c1450,0x6a4cc0,0xffb8d8],s:[0xffd8f0,.16,-.3],cl:[0xf0b8f0,0x40308a,.95],st:.2,sun:[0xffd0e4,1.75],hemi:[0xb0a4ff,0x7a5aa8,.85],fog:0xb494e0,exp:1.0,g:[1.16,1.10]},
 core1:{sky:[0x0e0a38,0x6a2472,0xff8a3c],s:[0xffc060,.13,.15],cl:[0xff9058,0x34164c,.85],st:.4,sun:[0xffd0a0,2.0],hemi:[0x8c90f0,0x8a4050,1.0],fog:0x7c3458,exp:1.10,g:[1.16,1.16]},
 crystal1:{sky:[0x040a34,0x143c9c,0x3ce0e4],s:[0xd0fbff,.36,-.25],cl:[0x58a0f0,0x101c58,.4],st:1,au:[0x30ffd0,.55],sun:[0xb8dcff,1.75],hemi:[0x70a0ff,0x5a34b0,.95],fog:0x1c5aa8,exp:1.12,g:[1.16,1.12]},
 crystal2:{sky:[0x0c0630,0x5a1c9c,0xff6cc8],s:[0xffd0f4,.24,.3],cl:[0xe070d8,0x2c1058,.5],st:1,sun:[0xf4c4ff,1.75],hemi:[0xa080ff,0x9a2c8c,.95],fog:0x7c2ca0,exp:1.12,g:[1.14,1.12]},
 crystal3:{sky:[0x0a1040,0x4a38c4,0xffb0e8],s:[0xfff0ff,.30,-.2],cl:[0xc098ff,0x2a2070,.6],st:.9,au:[0xb060ff,.5],sun:[0xe0d0ff,1.8],hemi:[0x98a0ff,0x7838b8,.95],fog:0x6c58cc,exp:1.12,g:[1.14,1.12]},
 frost1:{sky:[0x0c50c0,0x58b0f6,0xffe4ec],s:[0xfff4e0,.26,.3],cl:[0xffffff,0xa8c4ec,.55],sun:[0xfff0d8,1.55],hemi:[0x9cc8ff,0x7088c8,.60],fog:0xc4e0fa,exp:.88,g:[1.20,1.14]},
 frost2:{sky:[0x040c38,0x12507c,0x5ae8cc],s:[0xe0fff8,.40,-.3],cl:[0x60b0c0,0x0c2450,.3],st:1,au:[0x3cffa8,1.0],sun:[0xc0e4ff,1.5],hemi:[0x64a8f0,0x3a50a8,.80],fog:0x2c80a0,exp:.86,g:[1.22,1.18]},
 frost3:{sky:[0x3444b0,0xf08cb4,0xffdc9c],s:[0xfff0b8,.14,.2],cl:[0xffd0c8,0x8c78c4,.65],sun:[0xffd0a8,1.6],hemi:[0xb0b0ff,0x9070b8,.66],fog:0xf4b4c0,exp:.92,g:[1.18,1.13]},
 marsh1:{sky:[0x03142c,0x0c6068,0xa4f08c],s:[0xf0ffc8,.34,-.28],cl:[0x64b8a0,0x082c38,.45],st:.9,sun:[0xd0f8c8,1.75],hemi:[0x68d8d0,0x4a7a34,1.0],fog:0x2c8c78,exp:1.14,g:[1.18,1.12]},
 marsh2:{sky:[0x1a6c74,0x74cc8c,0xfff4a4],s:[0xffffc0,.24,.3],cl:[0xf4ffd0,0x5c9c80,.6],sun:[0xfff0a0,2.0],hemi:[0x90e0cc,0x4c7a30,.66],fog:0x88cc88,exp:.96,g:[1.24,1.20]},
 marsh3:{sky:[0x1a1048,0x7a3c94,0xffa88c],s:[0xffdcb0,.14,.2],cl:[0xe890a8,0x34205c,.65],st:.5,sun:[0xffc8b0,1.85],hemi:[0xa090f0,0x5c7a40,.95],fog:0x94609c,exp:1.10,g:[1.16,1.12]},
 clock1:{sky:[0x2044ac,0xf4946c,0xffe89c],s:[0xfff0a8,.18,-.2],cl:[0xffd8b4,0xa06a98,.6],sun:[0xffd49c,1.95],hemi:[0xa8b8ff,0x96583c,.78],fog:0xf4b48c,exp:1.02,g:[1.14,1.10]},
 clock2:{sky:[0x141450,0x7c3c9c,0xffa060],s:[0xffd078,.15,.2],cl:[0xffa088,0x3c2468,.8],st:.5,sun:[0xffd0a4,2.0],hemi:[0x8c9cff,0x7c4c58,.95],fog:0x9c5484,exp:1.08,g:[1.18,1.15]},
 clock3:{sky:[0x080420,0x40168c,0xff4cb4],s:[0xffe0f8,.34,.3],cl:[0xc050d0,0x1c0c4c,.5],st:1,sun:[0xd8b8ff,1.7],hemi:[0x7c80ff,0x8c2c84,1.0],fog:0x5a2494,exp:1.16,g:[1.18,1.12]},
 citadel1:{sky:[0x0c0624,0x641848,0xff6c30],s:[0xffb050,.10,-.15],cl:[0xff6a38,0x2c0814,.85],sun:[0xffc090,1.95],hemi:[0x9084e8,0x8c3c40,1.0],fog:0x64243c,exp:1.12,g:[1.16,1.16]}
};
K.D=D; K.gu=()=>gu;
const THEME_N={jungle:3,temple:3,factory:3,sky:2,core:1,crystal:3,frost:3,marsh:3,clock:3,citadel:1};
function pick(L,theme){ const key=(L.name||'').split(' ')[0]; if(theme==='jungle') return D[key]||D[{'T-1':'1-2','T-2':'1-1','T-3':'1-2','1-B':'1-3'}[key]||'1-1']; const n=THEME_N[theme]||1; let i=L.arena?Math.min(2,n):Number(key[2])||1; if(theme==='sky') i=Math.min(i,2); return D[theme+Math.min(i,n)]; }
/* ---------- shared noise: r,g,b,a = four octaves mixes, tiles ---------- */
let noiseT=null; function noise(){ if(noiseT) return noiseT; const N=256, d=new Uint8Array(N*N*4); let s=11; const R=()=>(s=(s*16807)%2147483647)/2147483647;
  const lat=(n)=>{ const a=new Float32Array(n*n); for(let i=0;i<n*n;i++) a[i]=R(); return (x,y)=>{ const X=x*n,Y=y*n,i=Math.floor(X),j=Math.floor(Y); let f=X-i,g=Y-j; f=f*f*(3-2*f); g=g*g*(3-2*g); const q=(p,r)=>a[((r%n+n)%n)*n+((p%n+n)%n)]; return (q(i,j)*(1-f)+q(i+1,j)*f)*(1-g)+(q(i,j+1)*(1-f)+q(i+1,j+1)*f)*g; }; };
  const ch=[[4,8,16,32,64],[6,12,24,48,96],[8,16,32,64,128],[16,32,64,128]].map(o=>o.map(lat));
  for(let y=0;y<N;y++) for(let x=0;x<N;x++) for(let c=0;c<4;c++){ let v=0,a=.5,t=0; for(const f of ch[c]){ v+=f(x/N,y/N)*a; t+=a; a*=.55; } d[(y*N+x)*4+c]=Math.max(0,Math.min(255,((v/t-.5)*1.7+.5)*255)); }
  const t=noiseT=new THREE.DataTexture(d,N,N,THREE.RGBAFormat); t.wrapS=t.wrapT=THREE.RepeatWrapping; t.magFilter=THREE.LinearFilter; t.minFilter=THREE.LinearMipmapLinearFilter; t.generateMipmaps=true; t.anisotropy=4; t.needsUpdate=true; return t; }
K.noise=noise;
/* cut-out leaves and grass: their edges are blended by the same smoothing as everything else instead of being cut hard */
try{ if(typeof WebGL2RenderingContext!=='undefined') THREE.ShaderChunk.alphatest_fragment='#ifdef ALPHATEST\n { float aW=max(fwidth(diffuseColor.a),.0001); diffuseColor.a=clamp((diffuseColor.a-float(ALPHATEST))/aW+.5,0.,1.); if(diffuseColor.a<.02) discard; }\n#endif'; }catch(e){}
function soft(root){ root&&root.traverse(o=>{ if(!o.isMesh) return; [].concat(o.material).forEach(m=>{ if(m&&m.alphaTest>0&&!m.transparent&&!m.alphaToCoverage){ m.alphaToCoverage=true; if(m.map&&m.map.anisotropy<4){ m.map.anisotropy=4; m.map.needsUpdate=!!m.map.image; } } }); }); }
/* ---------- sky ---------- */
const uT={value:0}, hd={value:new THREE.Vector2(1,0)}; let dome=null;
function sky(){ if(dome) return dome; const u={top:{value:C(0)},mid:{value:C(0)},hor:{value:C(0)},sunC:{value:C(0)},dir:{value:V3(0,.3,-1)},cA:{value:C(0)},cB:{value:C(0)},amt:{value:.5},stars:{value:0},au:{value:C(0)},auK:{value:0},n:{value:noise()},t:uT,hd:hd};
  const m=new THREE.ShaderMaterial({uniforms:u,side:THREE.BackSide,depthWrite:false,depthTest:false,toneMapped:false,
   vertexShader:'varying vec3 vD; uniform vec2 hd; void main(){ vD=vec3(hd.x*position.x-hd.y*position.z,position.y,hd.y*position.x+hd.x*position.z); vec4 p=projectionMatrix*vec4(mat3(viewMatrix)*position,1.); gl_Position=p.xyww; }',
   fragmentShader:`varying vec3 vD; uniform vec3 top,mid,hor,sunC,dir,cA,cB,au; uniform float amt,stars,auK,t; uniform sampler2D n;
   float h2(vec2 p){ return fract(sin(dot(p,vec2(41.3,289.1)))*45758.5); }
   void main(){ vec3 d=normalize(vD); float y=d.y; vec3 c=mix(hor,mid,smoothstep(-.02,.24,y)); c=mix(c,top,smoothstep(.16,.72,y));
    float s=max(dot(d,dir),0.); c+=sunC*(pow(s,5.)*.16+pow(s,28.)*.30+pow(s,180.)*.5);
    if(stars>.01&&y>.02){ vec2 q=vec2(atan(d.x,-d.z)*46.,asin(y)*46.),i=floor(q),f=fract(q)-.5; float r=h2(i); vec2 o=vec2(h2(i+3.),h2(i+7.))*.7-.35; c+=vec3(.8,.9,1.)*smoothstep(.13,.0,length(f-o))*step(.80,r)*stars*(.55+.45*sin(t*2.+r*60.))*smoothstep(.02,.3,y); }
    if(auK>.01&&y>.03){ float x=atan(d.x,-d.z); float w=texture2D(n,vec2(x*.28+t*.004,.3)).r+.5*texture2D(n,vec2(x*.7-t*.006,.7)).g; float b=y-(.12+.34*(w-.5)); float band=smoothstep(0.,.05,b)*exp(-b*7.); float ray=.55+.75*texture2D(n,vec2(x*2.6+t*.01,.1)).b; c+=au*band*ray*auK*1.5; }
    float disc=smoothstep(.9972,.9980,s); c=mix(c,sunC*1.5+.25,disc);
    if(y>.02&&amt>.01){ vec2 p=d.xz/(y+.13); float a=texture2D(n,p*.050+vec2(t*.0016,0.)).r, e=texture2D(n,p*.16+vec2(t*.0030,.3)).g; float k=a*.72+e*.36; float th=.98-amt*.58; float m=smoothstep(th-.02,th+.20,k); 
      float lit=texture2D(n,p*.050+vec2(t*.0016,0.)+dir.xz*.018).r*.72+texture2D(n,p*.16+vec2(t*.0030,.3)+dir.xz*.03).g*.36; float sh=clamp((k-lit)*3.4+.62-.35*smoothstep(th+.05,th+.4,k),0.,1.); vec3 cc=mix(cB,cA,sh)+sunC*pow(s,8.)*.35*(1.-m*.6); c=mix(c,cc,m*smoothstep(.015,.16,y)*.94); }
    gl_FragColor=vec4(c,1.);\n#include <encodings_fragment>\n}`}); m.userData.rr44=true;
  dome=new THREE.Mesh(new THREE.SphereGeometry(50,40,24),m); dome.name='RRLook sky'; dome.renderOrder=-999; dome.frustumCulled=false; dome.userData.rr44=true; return dome; }
/* ---------- ground: sunlit colour patches on the flats, layered rock on the banks, glowing veins where it is hot ---------- */
const G={ // flat a,b,c | wall dark,light | glow,amount | how much of the old texture colour stays
 jungle:[0x3c9424,0x84cc2c,0xb8b838,0x5a3a24,0xb08450,0,0,.62], temple:[0xd8943c,0xf4c468,0x84a03c,0x843c20,0xe49a4c,0,0,.30], factory:[0x50586e,0x78809a,0x6a6478,0x302c48,0x7c5c64,0xff7a20,.12,.22], sky:[0x6cc060,0xb8e07c,0xf4e8c0,0x8478b0,0xe4d4ee,0,0,.40],
 core:[0x443454,0x6c4860,0x302440,0x241c34,0x6c4058,0xff6a14,2.2,.16], crystal:[0x1c2a64,0x3a3080,0x145a70,0x14143c,0x4640a0,0x38e0ff,1.5,.16], frost:[0xe4f2ff,0xffffff,0xb4d4f8,0x3a78c4,0xc0e4fc,0,0,.34], marsh:[0x2f8a48,0x7cc048,0x2a6a5c,0x40302c,0x7c7848,0x9cff8c,.18,.42],
 clock:[0x545880,0x8480a4,0x464a78,0x302c50,0x6c6088,0xffb450,.10,.22], citadel:[0x40304c,0x644050,0x2c2038,0x201828,0x643848,0xff5a14,2.0,.18]};
const gu={gq:{value:/[?&]oldlook/.test(location.search)?0:1},ga:{value:C(0)},gb:{value:C(0)},gc:{value:C(0)},wa:{value:C(0)},wb:{value:C(0)},gl:{value:C(0)},gk:{value:new THREE.Vector2()},gn:{value:null},gt:uT,gs:{value:0}};
function earth(m){ if(!m||m.userData.rrEarth||!m.isMeshStandardMaterial) return; m.userData.rrEarth=true; const prev=m.onBeforeCompile, pk=m.customProgramCacheKey?m.customProgramCacheKey():'';
  m.onBeforeCompile=function(sh,r){ if(prev) prev.call(this,sh,r); Object.assign(sh.uniforms,gu);
    sh.vertexShader='varying vec3 vEp,vEn;\n'+sh.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\n{ vec4 q=vec4(transformed,1.); vec3 w=objectNormal;\n#ifdef USE_INSTANCING\n q=instanceMatrix*q; w=mat3(instanceMatrix)*w;\n#endif\n vEp=(modelMatrix*q).xyz; vEn=mat3(modelMatrix)*w; }');
    sh.fragmentShader='varying vec3 vEp,vEn; uniform vec3 ga,gb,gc,wa,wb,gl; uniform vec2 gk; uniform sampler2D gn; uniform float gt,gs,gq;\n'+sh.fragmentShader.replace('#include <emissivemap_fragment>',`#include <emissivemap_fragment>
{ vec3 N=normalize(vEn); vec4 n1=texture2D(gn,vEp.xz*.017), n2=texture2D(gn,vEp.xz*.085+.37); vec3 c0=diffuseColor.rgb; float l=dot(c0,vec3(.3,.59,.11)); float det=clamp(l*2.6+.42,.40,1.45); if(gq>.5) det=mix(1.,det,.30);
 float fl=smoothstep(.50,.80,N.y+(n2.b-.5)*.22); vec3 f=mix(ga,gb,smoothstep(.34,.66,n1.r*.6+n2.g*.4)); f=mix(f,gc,smoothstep(.56,.70,n1.g*.7+n2.r*.3)*.8);
 vec2 wu=vec2((abs(N.x)>abs(N.z)?vEp.z:vEp.x)*.045,vEp.y*.10); vec4 n3=texture2D(gn,wu); float band=.5+.5*sin(vEp.y*2.1+n3.r*7.); vec3 w=mix(wa,wb,clamp(.18+.45*band+.75*(n3.g-.4),0.,1.)); w*=.86+.28*smoothstep(.40,.60,n3.b);
 vec3 e=mix(w,f,fl)*det; diffuseColor.rgb=mix(e,c0,gk.y);
 if(gk.x>.01&&vViewPosition.z<60.){ vec2 vu=mix(wu*2.4,vEp.xz*.05,step(.5,fl)); float v=abs(texture2D(gn,vu).r-.5)+.35*abs(texture2D(gn,vu*3.1).g-.5); float a=smoothstep(.060,.0,v)*smoothstep(.36,.56,n1.a*.5+n1.b*.5); totalEmissiveRadiance+=gl*a*gk.x*(.8+.35*sin(gt*1.3+vEp.x*.3+vEp.z*.2)); diffuseColor.rgb*=1.-.6*smoothstep(.09,.02,v)*step(.01,a+.001); }
 if(gs>.01&&vViewPosition.z<22.){ float sp=texture2D(gn,vEp.xz*1.9).a*texture2D(gn,vEp.xz*2.7+cameraPosition.xz*.02).b; totalEmissiveRadiance+=vec3(.7,.85,1.)*smoothstep(.60,.72,sp)*gs*fl; } }`); };
  m.customProgramCacheKey=()=>pk+'|earth1'; m.needsUpdate=true; }
/* ---------- air: fireflies, embers, pollen, snow - one draw call, moved on the GPU ---------- */
const A={jungle:[0xfff0a0,120,.35,.15,0],temple:[0xffe0a0,130,.9,.05,0],factory:[0xff9040,150,.4,.9,1],sky:[0xffffff,110,1.4,.0,0],core:[0xff8030,220,.5,1.3,1],crystal:[0x90f0ff,150,.25,.25,1],frost:[0xffffff,260,.6,-1.1,0],marsh:[0xd8ff70,150,.35,.12,2],clock:[0xffd890,120,.4,.3,1],citadel:[0xff7028,220,.5,1.2,1]};
let air=null; const au={col:{value:C(0)},mv:{value:new THREE.Vector4()},t:uT,cam:{value:V3(0,0,0)},px:{value:1}};
function motes(){ if(air) return air; const n=260,p=new Float32Array(n*3),r=new Float32Array(n); for(let i=0;i<n;i++){ p[i*3]=Math.random()*36; p[i*3+1]=Math.random()*15; p[i*3+2]=Math.random()*40; r[i]=Math.random(); } const g=new THREE.BufferGeometry(); g.setAttribute('position',new THREE.BufferAttribute(p,3)); g.setAttribute('r',new THREE.BufferAttribute(r,1));
  const m=new THREE.ShaderMaterial({uniforms:au,transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,vertexShader:`attribute float r; uniform vec4 mv; uniform vec3 cam; uniform float t,px; varying float a; void main(){ vec3 p=position; p.x+=t*mv.x*(.5+r)+sin(t*.7+r*40.)*.8; p.y+=t*mv.y*(.5+r)+cos(t*.9+r*70.)*.5; p.z+=sin(t*.5+r*90.)*.8; vec3 b=vec3(36.,15.,40.), o=cam-vec3(18.,5.,38.); p=o+mod(p-o,b); vec4 q=viewMatrix*vec4(p,1.); float d=-q.z; a=smoothstep(1.2,4.,d)*smoothstep(40.,22.,d)*(mv.z>1.5?smoothstep(.1,.9,sin(t*1.6+r*50.)):.75+.25*sin(t*3.+r*30.)); gl_Position=projectionMatrix*q; gl_PointSize=px*(mv.w)*(.6+r)/max(d,1.); }`,
   fragmentShader:'uniform vec3 col; varying float a; void main(){ float d=length(gl_PointCoord-.5)*2.; float k=smoothstep(1.,.0,d); gl_FragColor=vec4(col*(k*k*.8+smoothstep(.35,.1,d))*a,1.); }'}); m.userData.rr44=true;
  air=new THREE.Points(g,m); air.name='RRLook air'; air.frustumCulled=false; air.renderOrder=6; air.userData.rr44=true; return air; }
/* ---------- sunbeams for the wooded worlds: nine soft slanted sheets that wrap along with the camera ---------- */
let beams=null; const bu={col:{value:C(0xffe9a8)},k:{value:0},t:uT,cam:au.cam,n:{value:null}};
function shafts(){ if(beams) return beams; bu.n.value=noise(); const g=new THREE.InstancedBufferGeometry(), q=new THREE.PlaneGeometry(1,1); g.index=q.index; g.setAttribute('position',q.attributes.position); const o=new Float32Array(9*4); for(let i=0;i<9;i++){ o[i*4]=(i%2?1:-1)*(2.5+(i*37%50)/8); o[i*4+1]=i*6.2+((i*53)%10)*.3; o[i*4+2]=1.6+((i*71)%10)*.22; o[i*4+3]=(i*29%10)/10; } g.setAttribute('o',new THREE.InstancedBufferAttribute(o,4)); g.instanceCount=9;
  const m=new THREE.ShaderMaterial({uniforms:bu,transparent:true,depthWrite:false,side:THREE.DoubleSide,blending:THREE.AdditiveBlending,vertexShader:'attribute vec4 o; uniform vec3 cam; varying vec2 vQ; varying float vF,vS; void main(){ vQ=position.xy+.5; vS=o.w; float z0=cam.z-7.; float z=z0-mod(z0+o.y,55.8); vec3 p=vec3(o.x+position.x*o.z*(1.6-.5*vQ.y)+(vQ.y-.4)*5.5,cam.y-7.+vQ.y*17.,z); vF=smoothstep(7.,16.,cam.z-z)*smoothstep(62.,44.,cam.z-z); gl_Position=projectionMatrix*viewMatrix*vec4(p,1.); }',
   fragmentShader:'uniform vec3 col; uniform float k,t; uniform sampler2D n; varying vec2 vQ; varying float vF,vS; void main(){ float x=vQ.x; float a=smoothstep(0.,.35,x)*smoothstep(1.,.65,x); float s=texture2D(n,vec2(x*.22+vS+t*.004,vS)).g; a*=smoothstep(.28,.7,s)*smoothstep(0.,.30,vQ.y)*smoothstep(1.,.75,vQ.y); gl_FragColor=vec4(col*a*k*vF,1.); }'}); m.userData.rr44=true;
  beams=new THREE.Mesh(g,m); beams.name='RRLook beams'; beams.frustumCulled=false; beams.renderOrder=5; beams.userData.rr44=true; return beams; }
/* ---------- picture quality: phones were drawing at 1x with a blurry edge filter ----------
   Real multisampling on the scene (nearly free on phone chips), a sharper resolution range, a light sharpen, and highlights that roll off instead of clipping. */
const _sz=new THREE.Vector2();
function fit(){ if(window.RRGfx&&RRGfx.on) return; const PO=RR.POST, co=PO&&PO.composer; if(!co||!PO.active) return; const pr=renderer.getPixelRatio(), w=innerWidth, h=innerHeight, key=pr.toFixed(3)+'|'+w+'|'+h; if(K.fitKey===key) return; K.fitKey=key;   // the auto-resolution code could not reach the effects layer, so it kept drawing at the old size
  co.setPixelRatio(pr); co.setSize(w,h); const b=S.quality==='high'?1:.5; PO.bloom.setSize(w*pr*b,h*pr*b); PO.final.uniforms.res.value.set(1/(w*pr),1/(h*pr)); }
K.fit=()=>fit(); K.sharp=()=>sharp(); K.pick=(L)=>pick(L,L.theme||'jungle');
function sharp(){ const PO=RR.POST; if(!PO||!PO.composer||K.crisp) return; K.crisp=true; const co=PO.composer, cap=renderer.capabilities, gl=renderer.getContext();
  if(!(window.RRGfx&&!RRGfx.off)&&cap.isWebGL2&&THREE.WebGLMultisampleRenderTarget){ try{ const a=co.renderTarget1, o={minFilter:THREE.LinearFilter,magFilter:THREE.LinearFilter,format:THREE.RGBAFormat,type:a.texture.type,stencilBuffer:true}; const mk=()=>{ const t=new THREE.WebGLMultisampleRenderTarget(a.width,a.height,o); t.samples=4; return t; }; const t1=mk(), t2=mk();
      gl.getError(); renderer.setRenderTarget(t1); renderer.clear(); const ok=gl.checkFramebufferStatus(gl.FRAMEBUFFER)===gl.FRAMEBUFFER_COMPLETE&&gl.getError()===0; renderer.setRenderTarget(null);
      if(ok){ co.renderTarget1.dispose(); co.renderTarget2.dispose(); co.renderTarget1=t1; co.renderTarget2=t2; co.writeBuffer=t1; co.readBuffer=t2; K.msaa=true; } else { t1.dispose(); t2.dispose(); } }catch(e){ console.warn('[look] msaa',e); renderer.setRenderTarget(null); } }
  const m=PO.final.material; m.uniforms.sharpK={value:.42}; PO.final.uniforms.sharpK=m.uniforms.sharpK;
  m.fragmentShader=m.fragmentShader.replace('uniform vec2 res;','uniform vec2 res; uniform float sharpK;').replace(/(c=\(lB<mn\|\|lB>mx\)\?A:B; \} else) c=M;/,`$1 { vec3 a1=sm(uv+vec2(0.,-1.)*res),a2=sm(uv+vec2(0.,1.)*res),a3=sm(uv+vec2(-1.,0.)*res),a4=sm(uv+vec2(1.,0.)*res); vec3 lo=min(M,min(min(a1,a2),min(a3,a4))),hi=max(M,max(max(a1,a2),max(a3,a4))); c=clamp(M+(M-(a1+a2+a3+a4)*.25)*sharpK*1.6,lo,hi); c=mix(M,c,.5)+(M-(a1+a2+a3+a4)*.25)*sharpK*.35; }`)
   .replace('float v=length((uv-.5)','{ float pk=max(c.r,max(c.g,c.b)); if(pk>.70){ float q=pk-.70, np=.70+q/(1.+q*2.4); c*=np/pk; c=mix(c,vec3(np),smoothstep(.9,1.5,pk)*.35); } } float v=length((uv-.5)'); m.needsUpdate=true; }
/* smooth edges are the first thing to go on a phone that cannot hold the frame rate, before the picture gets any softer */
function plain(){ const PO=RR.POST, co=PO&&PO.composer; if(!co||!K.msaa) return; const a=co.renderTarget1, o={minFilter:THREE.LinearFilter,magFilter:THREE.LinearFilter,format:THREE.RGBAFormat,type:a.texture.type,stencilBuffer:true}, t1=new THREE.WebGLRenderTarget(a.width,a.height,o), t2=new THREE.WebGLRenderTarget(a.width,a.height,o);
  co.renderTarget1.dispose(); co.renderTarget2.dispose(); co.renderTarget1=t1; co.renderTarget2=t2; co.writeBuffer=t1; co.readBuffer=t2; K.msaa=false; const v=PO.final.uniforms; if(v.aa) v.aa.value=1; }
K.plain=plain; let pT=0,pA=0,pN=0,pSkip=60;
function pace(){ const n=performance.now(), dt=n-pT; pT=n; if(!K.msaa||typeof Game==='undefined'||Game.state!=='play'||document.hidden||dt>250){ pA=pN=0; pSkip=60; return; } if(pSkip>0){ pSkip--; return; } pA+=dt; if(++pN>=60){ if(pA/pN>1000/47) plain(); pA=pN=0; } }
if(window.DYNRES&&window.GFX&&GFX.phone){ DYNRES.min=1.2; DYNRES.max=Math.min(window.devicePixelRatio||1,2.25); DYNRES.pr=Math.min(1.6,DYNRES.max); }
/* ---------- apply ---------- */
let P=null, theme='jungle', tick=0; const col=new THREE.Color();
function lights(){ const amb=[],dir=[]; let hemi=null; for(const o of scene.children){ if(o.isAmbientLight) amb.push(o); else if(o.isHemisphereLight) hemi=o; else if(o.isDirectionalLight) dir.push(o); } return {amb,hemi,dir}; }
function apply(L){ theme=(RR.ENV&&RR.ENV.theme)||L.theme||'jungle'; if(L.theme==='core'&&L.arena) theme='core'; P=K.P=pick(L,theme); const d=sky(), u=d.material.uniforms, j=k=>C(k);
  u.top.value.copy(j(P.sky[0])); u.mid.value.copy(j(P.sky[1])); u.hor.value.copy(j(P.sky[2])); u.sunC.value.copy(j(P.s[0])); u.dir.value.set(P.s[2],P.s[1],-1).normalize(); u.cA.value.copy(j(P.cl[0])); u.cB.value.copy(j(P.cl[1])); u.amt.value=P.cl[2]; u.stars.value=P.st||0; u.auK.value=P.au?P.au[1]:0; if(P.au) u.au.value.copy(j(P.au[0])); if(d.parent!==scene) scene.add(d);
  const g=G[theme]||G.jungle; gu.gn.value=noise(); ['ga','gb','gc','wa','wb'].forEach((k,i)=>gu[k].value.copy(j(g[i]))); gu.gl.value.copy(j(g[5])); gu.gk.value.set(g[6],g[7]); gu.gs.value=theme==='frost'?.5:0;
  const a=A[theme]||A.jungle; au.col.value.copy(j(a[0])); au.mv.value.set(a[2],a[3],a[4],theme==='frost'?80:62); motes().geometry.setDrawRange(0,a[1]); if(air.parent!==scene) scene.add(air); air.visible=S.quality!=='low'; K.sweep=0;
  const bk={jungle:.30,marsh:.20}[theme]||0; bu.k.value=bk; bu.col.value.copy(j(P.sun[0])); if(bk&&S.quality!=='low'&&!L.arena){ shafts().visible=true; if(beams.parent!==scene) scene.add(beams); } else if(beams) beams.visible=false; }
function ground(){ soft(World.root); soft(scene.getObjectByName('AtlasScenery')); World.root&&World.root.traverse(o=>{ if(!o.isMesh||o.userData.trail) return; const m=o.material; if(!m||Array.isArray(m)) return; if((o.userData.rr63s||o.name==='LV_Rocks')&&m.vertexColors) earth(m); }); const E=scene.getObjectByName('RR44_ENVIRONMENT'); if(E) E.children.forEach(o=>{ if(o.isMesh&&o.renderOrder===-5&&o.material.isMeshStandardMaterial) earth(o.material); }); }
function hold(){ if(!P) return; const l=lights(); // other layers rewrite the lights whenever quality or mood changes, so the palette is re-stated every frame
  if(l.hemi){ l.hemi.color.copy(C2(P.hemi[0])); l.hemi.groundColor.copy(C2(P.hemi[1])); l.hemi.intensity=P.hemi[2]; } const s=(typeof sun!=='undefined'&&sun)||l.dir[0]; if(s){ s.color.copy(C2(P.sun[0])); s.intensity=P.sun[1]; }
  if(scene.fog) scene.fog.color.copy(C2(P.fog)); if(scene.background&&scene.background.isColor) scene.background.copy(C2(P.fog)); renderer.toneMappingExposure=P.exp;
  const f=RR.POST&&RR.POST.final, on=!!(f&&RR.POST.active); if(on!==K.folded){ K.folded=on; document.body.classList.toggle('rrlook',on); } if(f){ sharp(); pace(); fit(); const v=f.uniforms||f.material.uniforms; if(K.msaa) v.aa.value=0; v.sat.value=P.g[0]*1.02; v.con.value=P.g[1]*1.05; v.vig.value=.16; v.lift.value.set(.010,.008,.022); v.gain.value.set(.945,.93,.92); if(v.fill) v.fill.value=.06; if(v.roll) v.roll.value=0; } }
const memo=new Map(); const C2=h=>{ let c=memo.get(h); if(!c) memo.set(h,c=C(h)); return c; };
function clean(){ const E=scene.getObjectByName('RR44_ENVIRONMENT'); if(E) E.children.forEach(o=>{ if(o.isMesh&&o.renderOrder===-1000) o.visible=false; }); const Bk=scene.children.find(o=>o.name==='RR45_BACKDROP'); if(Bk) Bk.children.forEach(o=>{ if(o.isSprite||o.renderOrder===-440) o.visible=false; }); }
const _bl=buildLevel; buildLevel=function RRLook_build(i){ const r=_bl.apply(this,arguments); try{ if(K.on){ apply(LEVELS[i]||{}); ground(); clean(); } }catch(e){ fail(e); } return r; };
const _uc=updateCamera; updateCamera=function RRLook_cam(dt){ const r=_uc.apply(this,arguments); try{ const Bd=window.RR44&&RR44.x45&&RR44.x45.bend; if(Bd) hd.value.set(Math.cos(Bd.head),Math.sin(Bd.head)); if(P&&K.on){ uT.value=performance.now()/1000%3600; hold(); au.cam.value.copy(camera.position); au.px.value=renderer.getPixelRatio()*innerHeight/390; if(!(tick++%45)&&K.sweep++<40){ clean(); ground(); } } }catch(e){ fail(e); } return r; };
})();
