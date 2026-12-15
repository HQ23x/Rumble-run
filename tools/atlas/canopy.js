// Atlas art kit. Run with Node and Three r128.
const T=require('./three.js'),fs=require('fs'),pi=Math.PI,{sin,cos}=Math;
const V=(...v)=>new T.Vector3(...v),gold=0xffb638,cream=0xffebac,ink=0x252039,red=0xed3848,teal=0x087788,mint=0x5cffe3,slate=0x454865,wood=0x683342;
let P=[],N=[],C=[],data=[],bytes=0, gl={asset:{version:'2.0',generator:'Rumble Run Atlas'},scene:0,scenes:[{nodes:[]}],nodes:[],meshes:[],buffers:[{}],bufferViews:[],accessors:[],materials:[{name:'Enamel',pbrMetallicRoughness:{metallicFactor:.04,roughnessFactor:.64}}]};
let U=[],I=[];
function view(b){
 let i=gl.bufferViews.push({buffer:0,byteOffset:bytes,byteLength:b.length})-1;
 data.push(b,Buffer.alloc((4-b.length%4)%4));bytes+=(b.length+3)&~3;return i
}
gl.images=[{bufferView:view(fs.readFileSync(__dirname+'/Canopy.jpg')),mimeType:'image/jpeg'}];gl.textures=[{source:0}];
gl.materials=[{name:'Canopy',doubleSided:true,pbrMetallicRoughness:{metallicFactor:.02,roughnessFactor:.82,baseColorTexture:{index:0}}}];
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
 P.push(...p.toArray());U.push(.006+(t%2)*.5+.488*a,.006+(t>>1)*.5+.488*b);
 C.push(...(typeof k==='number'?[k,k,k]:k));
 if(i*j)I.push(l-n-2,l-n-1,l,l-n-2,l,l-1)
 }}
const mirror=x=>1-Math.abs(1-((x%2)+2)%2);
function root(pts,r,len,t=0,n=14,m=32){
 const c=new T.CatmullRomCurve3(pts.map(p=>V(...p))),frames=c.computeFrenetFrames(m,false);
 grid(n,m,t,(u,v)=>{
 let a=u*pi*2,j=Math.round(v*m),q=r(v,a)*(1+.104*sin(6*a+11*v)+.054*sin(3*a-v*9));
 let p=c.getPointAt(v).addScaledVector(frames.normals[j],q*cos(a)).addScaledVector(frames.binormals[j],q*sin(a));
 return [p,u,mirror(v*len),[.30,.27,.26].map(c=>c*(.62+.21*sin(6*a+11*v)+.2*v))]
 })
}
// Curved palm fronds with spaced cuts along their margins.
function blade(x,y,z,a,l,h,b,width,s){
 grid(4,14,3,(u,v)=>{
 const e=u*2-1,j=Math.round(v*14),r=width*(.05+sin(pi*v)**.64)*(j%3===1?.62:1);
 const q=v*l+Math.abs(e)*r*.28,t=e*r;
 const k=(1-.21*Math.abs(e))*(.49+.42*v)*s;
 return [V(x+cos(a)*q-sin(a)*t,y+h*v-b*v*v-.48*Math.abs(t)+.1*sin(7*v+a),z+sin(a)*q+cos(a)*t),u,1-v,[.43*k,k,.79*k]]
 })
}
root([[0,-1,0],[.4,2,.05],[1.55,5,.02],[1.66,7.6,0]],v=>.21+.45*(1-v)**3+.06*cos(43*v),3,0,9,23);
for(let i=0;i<12;i++){
 let k=i/12;
 blade(1.65,7.36,0,2.4*i,4.2-k*1.77,3.35+3*k,5.44-k*1.8,.79-k*.23,.7+.6*k)
}
mesh('RiverPalm');
function crown(x,y,z,w,h,seed,sides,rows,scale){
 grid(sides,rows,1,(u,v)=>{
 const a=u*2*pi,r=w*(.88+.14*sin(3*a+seed)+.11*cos(5*a-3*v)+.05*sin(7*a+6*v))*sin(v*pi)**.67;
 const q=h*(v*2-1)+.14*r*sin(6*a+seed+v);
 const k=(.22+.76*v)*scale;
 return [V(x+r*cos(a),y+q,z+r*sin(a)),mirror(u*4),1-v,[k*.84,k,Math.min(1,k*1.21)]]
 })
}
for(let far=0;far<2;far++){
 root([[0,-1,0],[-.32,2,.17],[.22,4.4,.13],[.8,7,0]],v=>.27+.57*(1-v)**5+.28*(1-v),2,0,far?6:11,far?6:15);
 for(let i=0;i<5;i++){
  let a=i*2.4,x=cos(a),z=sin(a),y=5.6+i*.44;
  if(!far)root([[x*2.33,-.7,z*2.33],[x*1.33,.45,z*1.33],[x*.45-.22,2.38,z*.45]],v=>.16+.14*sin(v*pi),1,0,6,5);
  if(!far)root([[0,3.4,0],[1.73*x,4.5+.27*i,1.73*z],[3*x,y,3*z]],v=>.41-.26*v,1,0,6,6);
  if(!far||i<3)crown(2.72*x,y,2.72*z,3.1,1.53,i,far?9:16,far?4:7,.85);
  if(!far)for(let j=0;j<4;j++)blade(3.4*x,y+.56,3.4*z,a-.83+j*.51,2.3,1.3,2.4,.47,.88)
 }
 crown(.6,8.2,0,4.1,2.28,1,far?11:20,far?5:9,1.12);
 mesh(far?'EmeraldRidge':'Kapok')
}
function word(v){let b=Buffer.alloc(4);b.writeUInt32LE(v);return b}
gl.buffers[0].byteLength=bytes;let j=JSON.stringify(gl);while(j.length%4)j+=' ';
fs.writeFileSync('assets/atlas/Canopy.glb',Buffer.concat([Buffer.from('glTF'),word(2),word(28+j.length+bytes),word(j.length),Buffer.from('JSON'+j),word(bytes),Buffer.from('BIN\0'),...data]));
