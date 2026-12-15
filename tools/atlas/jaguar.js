// Atlas art kit. Run with Node and Three r128.
const T=require('./three.js'),fs=require('fs'),pi=Math.PI,{sin,cos}=Math;
const V=(...v)=>new T.Vector3(...v),gold=0xffb638,cream=0xffebac,ink=0x252039,red=0xed3848,teal=0x087788,mint=0x5cffe3,slate=0x454865,wood=0x683342;
let P=[],N=[],C=[],data=[],bytes=0, gl={asset:{version:'2.0',generator:'Rumble Run Atlas'},scene:0,scenes:[{nodes:[]}],nodes:[],meshes:[],buffers:[{}],bufferViews:[],accessors:[],materials:[{name:'Enamel',pbrMetallicRoughness:{metallicFactor:.04,roughnessFactor:.64}}]};
let U=[],I=[];
function view(b){
 let i=gl.bufferViews.push({buffer:0,byteOffset:bytes,byteLength:b.length})-1;
 data.push(b,Buffer.alloc((4-b.length%4)%4));bytes+=(b.length+3)&~3;return i
}
gl.images=[{bufferView:view(fs.readFileSync(__dirname+'/Jaguar.jpg')),mimeType:'image/jpeg'}];gl.textures=[{source:0}];
gl.materials=[{name:'Jungle enamel',doubleSided:true,pbrMetallicRoughness:{metallicFactor:.02,roughnessFactor:.82,baseColorTexture:{index:0}}}];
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
 return [p,u,mirror(v*len),.8+.17*sin(6*a+11*v)]
 })
}
function leaf(x,y,z,a,L,w,h,dip,col){
 grid(4,8,1,(u,v)=>{
 let e=(2*u-1),s=e*w*Math.pow(sin(v*pi),.66)*(.97+.08*sin(v*23)),q=L*v;
 return [V(x+q*cos(a)-s*sin(a),y+v*h-dip*v*v+Math.abs(s)*.45+.055*L*sin(v*5)*e,z+q*sin(a)+s*cos(a)),.44+u*.035,.44-v*.07,col.map((c,j)=>c*[3.5,3.4,6][j]*(.27+.72*v)*(u===.5?1:.73))]
 })
}
function fan(x,y,z,k,n){
 for(let i=0;i<n;i++){
 let l=1-.48*i/n;
 leaf(x,y,z,i*2.4+y,2.17*k*l,.48*k*l,k*(2+i/n),k*(2.35-1.5*i/n),i%2?[.49,1,.68]:[.23,.86,.94])
 }}
fan(0,0,0,1,13);mesh('Birdnest');
const pts=[[-11,-3,-.7],[-10,1,0],[-8.9,4,.8],[-7.6,7.7,0],[-4.3,9,1.1],[-1,9.7,.2],[3,8.9,-.9],[6.3,8.4,0],[9,5.5,1],[10.4,2,0],[11,-3,1]];
root(pts,v=>1.02+2.4*Math.pow(Math.abs(2*v-1),3)+.18*sin(19*v),5,0,28,80);
root(pts.map(([x,y,z],i)=>[x,y+.79+.3*sin(i*1.4),z+.22]),v=>.75+.17*sin(22*v),7,1,16,64);
for(let s of [-1,1]){
 for(let i=0;i<4;i++)root([[s*9,5,.7],[s*(9+.51*sin(i)),3.6,1.5],[s*(9+i*.5),1.1,2+i*.51],[s*(8.4+i),.05,4+i],[s*(9.9+i),-1,5+i]],v=>.13+.92*(1-v),2);
 fan(s*7.7,8.3,.9,1.3,11);fan(s*9.3,4.7,2,1,9);
}
for(let i=0;i<10;i++){
 const x=-7+i*1.54,y=9.1-.029*x*x,h=1.2+.77*(1+sin(4*i))+(i===0?1.3:0);
 root([[x,y,0],[x+.28,y-.6,1.53],[x-.05,y-h*.6,1.62],[x+.22,y-h,1.74]],v=>.11-.073*v,1,1,6,10);
 for(let k=0;k<6;k++)leaf(x+.14,y-h*(.27+k*.14),1.65,k%2?.55:2.59,.48,.21,.06,.41,[.6,1,.6])
}
mesh('StranglerFig');
for(let type=0;type<2;type++){
 let r=a=>.97+.08*cos(5*a+.4)+.05*sin(9*a);
 function wall(u,v){
 const a=u*pi*2,q=r(a)*(1+.06*cos(v*16+a)+.037*sin(28*v)-.09*v+.07*sin(4*a+6*v));
 return V(q*cos(a)+.09*sin(7*v),v*(1+.041*sin(a*3))-.034,q*sin(a))
 }
 grid(22,18,2,(u,v)=>[wall(u,v),mirror(u*(type?2:4)),1-v,.64+.36*v]);
 grid(22,7,1,(u,v)=>{
 let a=u*2*pi,p=wall(u,1-.16*(1+sin(4*a))*(1-v)**4);p.x*=1.06*(1-v**2);p.z*=1.06*(1-v**2);p.y+=.07*sin(v*pi);p.y=p.y*(1-v)+1.03*v;
 return [p,.5+.38*p.x,.5+.38*p.z,.59+.36*v]});
 mesh(type?'Basalt':'Outcrop')
}
// Recessed sun dial, with sculpted frame and raised central mask
grid(64,64,3,(u,v)=>{
 let x=u*2-1,y=v*2-1,r=Math.hypot(x,y),a=Math.atan2(y,x),e=Math.max(Math.abs(x),Math.abs(y));
 let z=.09+.36*Math.max(0,1-r*r*4)+.09*Math.exp(-((r-.55)**2)*850)+.14*Math.max(0,(e-.9)*10)+.12*Math.max(0,1-10*Math.abs(r-.69))*(.6+.4*cos(16*a));
 return [V(x,y,z)]
});mesh('JaguarSun');
let steps=[[-.6,1.38],[0,1.38],[.32,1.34],[.45,1.13],[.65,1.13],[.73,.96],[2.85,.89],[3.02,.96],[3.24,.95],[3.35,1.18],[3.51,1.24],[3.7,1.24],[3.86,1.46],[4,1.46]];
for(let i=1;i<steps.length;i++){
 let trim=[3,4,7,8,10,11,13].includes(i);
 grid(24,1,trim?3:2,(u,v)=>{
 let a=u*pi*2+pi/24,[h,r]=steps[i-1+v],q=r*(i===6?.96+.04*cos(12*a):1);
 return [V(q*cos(a),h,q*sin(a)),mirror(u*6),trim?.01+.035*v:1-v,trim?1:.77]
 })}
grid(24,1,1,(u,v)=>[V(1.46*(1-v)*cos(u*2*pi+pi/24),4,1.46*(1-v)*sin(u*2*pi+pi/24))]);mesh('Stele');
function word(v){let b=Buffer.alloc(4);b.writeUInt32LE(v);return b}
gl.buffers[0].byteLength=bytes;let j=JSON.stringify(gl);while(j.length%4)j+=' ';
fs.writeFileSync('assets/atlas/Jaguar.glb',Buffer.concat([Buffer.from('glTF'),word(2),word(28+j.length+bytes),word(j.length),Buffer.from('JSON'+j),word(bytes),Buffer.from('BIN\0'),...data]));
