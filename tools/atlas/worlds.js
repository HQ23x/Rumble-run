// Atlas art kit. Run with Node and Three r128.
const T=require('./three.js'),fs=require('fs'),pi=Math.PI,{sin,cos}=Math;
const V=(...v)=>new T.Vector3(...v),gold=0xffb638,cream=0xffebac,ink=0x252039,red=0xed3848,teal=0x087788,mint=0x5cffe3,slate=0x454865,wood=0x683342;
let P=[],N=[],C=[],data=[],bytes=0, gl={asset:{version:'2.0',generator:'Rumble Run Atlas'},scene:0,scenes:[{nodes:[]}],nodes:[],meshes:[],buffers:[{}],bufferViews:[],accessors:[],materials:[{name:'Enamel',pbrMetallicRoughness:{metallicFactor:.04,roughnessFactor:.64}}]};
let U=[],I=[];
function view(b){
 let i=gl.bufferViews.push({buffer:0,byteOffset:bytes,byteLength:b.length})-1;
 data.push(b,Buffer.alloc((4-b.length%4)%4));bytes+=(b.length+3)&~3;return i
}
gl.images=[{bufferView:view(fs.readFileSync(__dirname+'/Worlds.jpg')),mimeType:'image/jpeg'}];gl.textures=[{source:0}];
gl.materials=[{name:'Worlds',doubleSided:true,pbrMetallicRoughness:{metallicFactor:.02,roughnessFactor:.82,baseColorTexture:{index:0}}}];
function acc(a,n,idx=false){
 const b=idx?new Uint32Array(a):new Float32Array(a);
 let o={bufferView:view(Buffer.from(b.buffer)),componentType:idx?5125:5126,count:b.length/n,type:['','SCALAR','VEC2','VEC3'][n]};
 if(a===P){const box=new T.Box3().setFromArray(b);o.min=box.min.toArray();o.max=box.max.toArray()}
 return gl.accessors.push(o)-1
}
function mesh(name){
 let g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(P,3));g.setIndex(I);g.computeVertexNormals();
 let attributes={POSITION:acc(P,3),NORMAL:acc(g.attributes.normal.array,3),TEXCOORD_0:acc(U,2),COLOR_0:acc(C,3)};
 let mesh=gl.meshes.push({name,primitives:[{attributes,indices:acc(I,1,true),material:0}]})-1;
 gl.scenes[0].nodes.push(gl.nodes.push({name,mesh})-1);P=[];I=[];C=[];U=[]
}
// UV patches stay inset for mipmapping. All parts share a single draw per model.
function grid(n,m,t,f){
 for(let j=0;j<=m;j++)for(let i=0;i<=n;i++){
 let u=i/n,v=j/m,[p,a=u,b=1-v,k=1]=f(u,v),l=P.length/3;
 P.push(...p.toArray());U.push(.004+(t%3)/3+.325*a,.004+Math.floor(t/3)/3+.325*b);
 C.push(...(typeof k==='number'?[k,k,k]:k));
 if(i*j)I.push(l-n-2,l-n-1,l,l-n-2,l,l-1)
 }}
const mirror=x=>1-Math.abs(1-((x%2)+2)%2);
// Cross sections can vary in both radius and centre along the axis.
function loft(t,profile,n=12,warp=(a,h,r)=>r,origin=[0,0,0],tint=[1,1,1],tilt=0){
 let last=profile.length-1;
 grid(n,last,t,(u,v)=>{
  const [h,r,x=0,z=0]=profile[Math.round(v*last)],a=2*pi*u+pi/n,q=warp(a,h,r),k=.67+.31*v+.05*sin(3*a);
  return [V(x+q*cos(a),h,z+q*sin(a)).applyAxisAngle(V(0,0,1),tilt).add(V(...origin)),mirror(u*(n>=12?4:2)),1-v,tint.map(b=>b*k)]
 })
}
function brace(t,x,h,z,rad){
 loft(t,[[0,rad],[.12,rad*1.09],[.26,rad*1.09],[.32,rad],[.33,.01]],16,undefined,[x,h,z])
}
function scroll(t,x,y,z,k,side){
 grid(10,30,t,(u,v)=>{
 const b=v*pi*1.8,a=u*2*pi,r=k*(1-.73*v),q=.14*k*(1.3-.6*v);
 return [V(x+side*(r+q*cos(a))*cos(b),y+(r+q*cos(a))*sin(b),z+q*sin(a)),u,mirror(v*3)]
 })
}
// Stepped temple spire with fluted shaft and paired stone scrolls
loft(0,[[-1.4,1.7],[0,1.7],[.7,1.6],[.86,1.32],[1.1,1.38],[1.16,1.07],[4.8,.93],[5,1.44],[5.6,1.55],[5.64,1.1],[6,1.1],[6.1,.62],[7,.04]],20,(a,h,r)=>r*(1+.08*cos(10*a)));
for(let s of [-1,1])scroll(0,s*.77,4.18,1,.7,s);
brace(7,0,1.2,0,1.16);brace(7,0,4.7,0,1.22);mesh('SolarSpire');
// Riveted boiler with two return pipes, vent and collars
loft(1,[[-1,1.51],[0,1.5],[.4,1.45],[.6,1.23],[4,1.23],[4.39,1],[4.53,.68],[6,.63],[6.15,.82],[6.4,.82],[6.4,.58],[5.9,.58]],18);
for(const h of [.68,2.94,4,5.86])brace(7,0,h,0,h>5?.76:1.32);
for(const side of [-1,1])grid(9,22,7,(u,v)=>{
 let a=u*pi*2,b=pi*v,p=.22*cos(a);
 return [V(side*(.76+(1.14+p)*sin(b)),2.45+(1.52+p)*cos(b),.54+.22*sin(a)),u,mirror(v*4)]
});
mesh('Boiler');
// Hanging island and folded wings
loft(2,[[-5.1,.05],[-3.3,.88],[-2.9,1.12],[-.48,2.23],[0,2.34],[.26,2.1],[.27,0]],16,(a,h,r)=>r*(1+.11*cos(a*4+h)));
brace(7,0,-.55,0,2.2);
for(const s of [-1,1])for(let j=0;j<5;j++){
 grid(5,9,2,(u,v)=>{
 let w=(u-.5)*.7*sin(pi*v)**.48;
 return [V(s*(.4+.51*j+v*(2.7-.41*j)+w),.28+v*(4.2-j*.67)+w*.4,.43*sin(pi*v)+.21*j-.64+Math.abs(w)),u,1-v]
 })}
mesh('WindShrine');
function cluster(t,ice){
 for(let j=0;j<8;j++){
  let a=j*2.4,k=j?1.6+.8*sin(j*7)+.63:4.9;
  loft(t,[[-1,.57],[0,.78],[k*.71,.64],[k*.83,.49],[k,.021]],6,undefined,[j?1.18*cos(a):0,0,j?1.18*sin(a):0],ice?[.65,1,1.65]:[1.36,.88,1.5],j?-.49*cos(a):.09)
 }}
cluster(4,false);mesh('Geode');cluster(5,true);mesh('IceBloom');
for(let j=0;j<5;j++){
 let a=j*2.4,h=j?3+sin(j*3.5):6.7;
 loft(3,[[-2,1.25],[0,1.41],[.46*h,1.17],[h-.45,.99],[h,.8],[h+.14,.01]],9,(a,y,r)=>r*(1+.11*sin(a*4+y)),[j?1.31*cos(a):0,0,j?1.31*sin(a):0],[1.6,.95,.86],-.18*cos(a))
}
mesh('CinderRock');
for(let i=0;i<3;i++){
 let x=i?i*1.65-2.4:0,z=i?.8:0,h=i?1.4+i*.61:4.2;
 loft(6,[[-.8,.36],[0,.44],[h*.3,.27,.19],[h,.21]],8,undefined,[x,0,z]);
 loft(4,[[0,.17],[.14,.94],[.3,1.16],[.53,.91],[.73,.55],[.79,.01]],16,(a,y,r)=>r*(1+.085*cos(5*a)),[x,h,z],[.52,1.86,1.6]);
}
mesh('Moonbells');
loft(7,[[-1.3,1.5],[0,1.56],[.54,1.36],[.8,1.2],[4.8,1.2],[5,1.7],[5.2,1.76],[5.6,1.33],[6.56,.99],[7,.35],[8.7,.02]],12);
brace(1,0,4.66,0,1.63);brace(0,0,6.9,0,.48);
for(let s of [-1,1])scroll(7,1.5*s,3.92,.45,.77,s);
mesh('BellTower');
loft(8,[[-2,1.83],[0,1.76],[1,1.3],[5.93,1.15],[6.46,1.65],[6.76,1.61],[6.85,0]],12);
for(let j=0;j<8;j++){
 const a=j*pi*.25;loft(8,[[0,.49],[.76,.41],[2.04,.02]],6,undefined,[1.18*cos(a),6.67,1.18*sin(a)],[1.44,.95,.8],-.26*cos(a))
}
brace(0,0,1,0,1.4);brace(7,0,6.13,0,1.63);mesh('RedKeep');
for(let t of [0,1,2,3,4,5,6,7,8]){
 grid(20,10,t,(u,v)=>{
 let a=u*2*pi,r=(.91+.11*cos(a*4+v*3)+.1*sin(a*7-v*3))*(v<.7?1-v*.21:.86*(1-(v-.7)/.3));
 return [V(r*cos(a),v*2.38-1+.11*r*cos(a*3),r*sin(a)),mirror(u*4),1-v,.54+.58*v]
 });mesh('Ledge'+t)
}
function word(v){let b=Buffer.alloc(4);b.writeUInt32LE(v);return b}
gl.buffers[0].byteLength=bytes;let j=JSON.stringify(gl);while(j.length%4)j+=' ';
fs.writeFileSync('assets/atlas/Worlds.glb',Buffer.concat([Buffer.from('glTF'),word(2),word(28+j.length+bytes),word(j.length),Buffer.from('JSON'+j),word(bytes),Buffer.from('BIN\0'),...data]));
