// Atlas art kit. Run with Node and Three r128.
const T=require('./three.js'),fs=require('fs'),pi=Math.PI,{sin,cos}=Math;
const V=(...v)=>new T.Vector3(...v),gold=0xffb638,cream=0xffebac,ink=0x252039,red=0xed3848,teal=0x087788,mint=0x5cffe3,slate=0x454865,wood=0x683342;
let P=[],N=[],C=[],data=[],bytes=0, gl={asset:{version:'2.0',generator:'Rumble Run Atlas'},scene:0,scenes:[{nodes:[]}],nodes:[],meshes:[],buffers:[{}],bufferViews:[],accessors:[],materials:[{name:'Enamel',pbrMetallicRoughness:{metallicFactor:.04,roughnessFactor:.64}}]};
let U=[],I=[];
function view(b){
 let i=gl.bufferViews.push({buffer:0,byteOffset:bytes,byteLength:b.length})-1;
 data.push(b,Buffer.alloc((4-b.length%4)%4));bytes+=(b.length+3)&~3;return i
}
gl.images=[{bufferView:view(fs.readFileSync(__dirname+'/Pawprint.jpg')),mimeType:'image/jpeg'}];gl.textures=[{source:0}];
gl.materials=[{name:'Pawprint',doubleSided:true,pbrMetallicRoughness:{metallicFactor:.02,roughnessFactor:.82,baseColorTexture:{index:0}}}];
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
// Rounded joinery. Map the principal faces and the end grain separately.
const Y=V(0,1,0),X=V(1,0,0),Z=V(0,0,1),tan=Math.tan;
function beam(x,y,z,w,h,d,t,shade=1,roll=0,turn=0){
 const a=[w/2,h/2,d/2],r=Math.min(.043,...a.map(v=>v*.51));
 for(let face=0;face<6;face++){
  let k=face%3,j=(k+1)%3,l=(k+2)%3,S=face<3?1:-1;
  grid(3,3,t,(u,v)=>{
   const b=V(),step=(f,s)=>[-s,-s+r,s-r,s][Math.round(3*f)];
   b.setComponent(k,S*a[k]);b.setComponent(j,step(u,a[j]));b.setComponent(l,step(v,a[l]));
   const base=b.clone().clamp(V(...a.map(h=>r-h)),V(...a.map(h=>h-r)));
   const p=base.add(b.sub(base).normalize().multiplyScalar(r)).applyAxisAngle(Z,roll).applyAxisAngle(Y,turn).add(V(x,y,z));
   return [p,a[j]>=a[l]?u:v,a[j]>=a[l]?v:u,shade*(k===1&&S===1?1:.87)]
  })
 }
}
function lathe(t,rs,n=16,x=0,y=0,z=0,c=1){
 grid(n,rs.length-1,t,(u,v)=>{
  const [h,r]=rs[Math.round(v*(rs.length-1))],a=2*pi*u;
  return [V(x+r*cos(a),h+y,z+r*sin(a)),mirror(u*2),1-v,c]
 })
}
function bolt(x,y,z,r,ang=0){
 grid(7,3,4,(u,v)=>{
  const a=u*pi*2,q=r*[1,.95,.74,0][Math.round(v*3)];
  return [V(x+q*cos(a),y+q*sin(a),z+v*r*.56).applyAxisAngle(Y,ang),u,1-v]
 })
}
for(let t of [0,1]){
 const wood=t?8:2,trim=t?4:7;
 for(let k=0;k<4;k++){
  const a=k*pi/2;
  grid(12,12,t,(u,v)=>{
   const x=1.32*u-.66,y=1.32*v-.66;
   const q=t?.02:.055*Math.min(1,Math.max(0,(.46-Math.abs(x)-Math.abs(y))*42));
   return [V(x,y,.722+q).applyAxisAngle(Y,a)]
  });
  beam(.68*sin(a),.694,.68*cos(a),1.48,.18,.2,wood,1,0,a);
  beam(.68*sin(a),-.694,.68*cos(a),1.48,.18,.2,wood,.81,0,a);
  const pt=V(.68,0,.68).applyAxisAngle(Y,a);
  beam(pt.x,0,pt.z,.192,1.46,.192,wood);
  for(const s of [-1,1]){
   beam(pt.x,.66*s,pt.z,.29,.295,.29,trim,t?1:.59);
   for(const sign of [-1,1])bolt(.666*sign,.663*s,.811,.058,a)
  }
 }
 for(const s of [-1,1])for(const f of [-1,0,1])beam(0,s*.695,.4*f,1.23,.124,.386,wood,.93+.07*f);
 mesh(t?'MysteryChest':'PawCrate')
}
for(const rare of [false,true]){
 grid(16,12,rare?4:7,(u,v)=>{
  const a=2*pi*u,b=pi*v,r=.46*sin(b)*(.97-.16*cos(b))*(1+.047*sin(5*a));
  const h=-.436*cos(b)+.119*Math.pow(Math.max(0,cos(b)),9)-.18*Math.pow(Math.max(0,-cos(b)),10)+.025*sin(5*a)*sin(2*b);
  return [V(r*cos(a),h,r*sin(a)),mirror(u*2),1-v,.66+.41*v]
 });
 grid(7,5,2,(u,v)=>[V(.12*v*v+.034*cos(2*pi*u),.255+.317*v,.034*sin(2*pi*u)),u,v,.17]);
 grid(4,8,8,(u,v)=>{
  const w=(2*u-1)*.153*sin(pi*v);
  return [V(.084-.52*v,.46+.14*sin(v*pi)+.15*v-.46*Math.abs(w),w+.06*v),u,v,[.87,2.3,.135]]
 });
 mesh(rare?'SunApple':'OrchardApple')
}
grid(10,4,8,(u,v)=>{
 const a=pi*2*u,k=Math.round(v*4),r=[.001,.26,.31,.166,0][k];
 return [V(cos(a)*r,[-.29,.02,.066,.204,.204][k],sin(a)*r),u,v,[.8,2.6,3]]
});mesh('SeaGem');
beam(0,.062,0,1.56,.124,1.56,8);
for(let x of [-.62,.62])for(let z of [-.62,.62])lathe(4,[[.12,.088],[.161,.087],[.18,0]],7,x,0,z);
lathe(4,[[.12,.43],[.16,.43],[.17,0]]);mesh('SpringFoot');
grid(8,46,4,(u,v)=>{
 let a=v*5*pi,b=u*pi*2,r=.369+.073*cos(b);
 return [V(r*cos(a),.14+.402*v+.067*sin(b),r*sin(a)),u,mirror(5*v)]
});mesh('SpringCoil');
lathe(4,[[.47,0],[.47,.61],[.506,.745],[.56,.745]],24);
lathe(7,[[.55,.7],[.574,.79],[.65,.832],[.773,.824],[.84,.734]],24);
grid(32,6,5,(u,v)=>{
 let a=u*2*pi,r=v*.735;
 return [V(r*cos(a),.86-.02*v*v,r*sin(a)),.5+.49*v*cos(a),.5+.49*v*sin(a)]
});
for(let i=0;i<10;i++){let a=i*pi*.2;beam(.802*sin(a),.66,.802*cos(a),.044,.194,.066,4,1,0,a)}
mesh('SpringCushion');
beam(0,.134,0,1.55,.268,1.55,6);
beam(0,.347,0,1.26,.19,1.2,2);
lathe(2,[[.4,.29],[.69,.23],[.78,.15],[2.54,.13],[2.67,.188]],12,-.433,0,0);
for(const h of [.46,.72,2.22,2.5])lathe(4,[[h,.265],[h+.1,.264],[h+.14,.19]],12,-.433,0,0);
beam(.22,2.26,0,1.63,.101,.11,4);mesh('Beacon');
grid(12,7,3,(u,v)=>[V(-.291+u*1.24,.8+v*1.44+.243*(1-v)*(1-Math.abs(2*u-1)),-.142*sin(u*6+v*.8)*u+.05),u,1-v]);
mesh('Pennon');
// Fresh fracture meshes for static and warning states.
for(let k=0;k<2;k++){
 grid(10,10,6,(u,v)=>{
  const a=u-.5,b=v-.5;
  return [V(a,-.042*(Math.abs(a)**12+Math.abs(b)**12)*4096,b),u,v,k?1:.82]
 });
 for(let i=0;i<4;i++)grid(12,4,6,(u,v)=>{
  const b=1-.038*(v===0||v===1?1:0)-.01*cos(17*u+i);
  return [V((u-.5)*b,v-.999,.5*b).applyAxisAngle(Y,i*pi/2),u,1-v,.31+.45*v]
 });
 mesh(k?'SplitStone':'BrinkStone')
}
grid(6,5,2,(u,v)=>{
 const a=u*2*pi,r=.46*(1-v*.78);return [V(r*cos(a),2.8*(v-.5)+.16*sin(a),r*sin(a)),v,u]
});mesh('Splinter');
function word(v){let b=Buffer.alloc(4);b.writeUInt32LE(v);return b}
gl.buffers[0].byteLength=bytes;let j=JSON.stringify(gl);while(j.length%4)j+=' ';
fs.writeFileSync('assets/atlas/Pawprint.glb',Buffer.concat([Buffer.from('glTF'),word(2),word(28+j.length+bytes),word(j.length),Buffer.from('JSON'+j),word(bytes),Buffer.from('BIN\0'),...data]));
