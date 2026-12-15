// Atlas art kit. Run with Node and Three r128.
const T=require('./three.js'),fs=require('fs'),pi=Math.PI,{sin,cos}=Math;
const V=(...v)=>new T.Vector3(...v),gold=0xffb638,cream=0xffebac,ink=0x252039,red=0xed3848,teal=0x087788,mint=0x5cffe3,slate=0x454865,wood=0x683342;
let P=[],N=[],C=[],data=[],bytes=0, gl={asset:{version:'2.0',generator:'Rumble Run Atlas'},scene:0,scenes:[{nodes:[]}],nodes:[],meshes:[],buffers:[{}],bufferViews:[],accessors:[],materials:[{name:'Enamel',pbrMetallicRoughness:{metallicFactor:.04,roughnessFactor:.64}}]};
function part(g,col,x,y,z,sx=1,sy=1,sz=1,rz=0,ry=0,rx=0){
 if(g.index)g=g.toNonIndexed();
 g.scale(sx,sy,sz).rotateX(rx).rotateZ(rz).rotateY(ry).translate(x,y,z);
 const {position:p,normal:n}=g.attributes,c=new T.Color(col).convertSRGBToLinear();
 for(let i=0;i<p.count;i++){
 const k=.77+.21*n.getY(i)+.08*Math.min(1,(p.getY(i)-y)/sy+.5);
 P.push(p.getX(i),p.getY(i),p.getZ(i)); N.push(n.getX(i),n.getY(i),n.getZ(i));C.push(c.r*k,c.g*k,c.b*k)}
}
function mesh(name){
 const attributes={};
 for(let [key,a] of Object.entries({POSITION:P,NORMAL:N,COLOR_0:C})){
 const b=Buffer.from(new Float32Array(a).buffer),j=gl.accessors.length;
 attributes[key]=j;gl.bufferViews.push({buffer:0,byteOffset:bytes,byteLength:b.length,target:34962});
 let ac={bufferView:j,componentType:5126,count:a.length/3,type:'VEC3'};
 if(key==='POSITION'){ac.min=[1e4,1e4,1e4];ac.max=[-1e4,-1e4,-1e4];a.forEach((v,i)=>{let k=i%3;ac.min[k]=Math.min(ac.min[k],Math.fround(v));ac.max[k]=Math.max(ac.max[k],Math.fround(v))})}
 gl.accessors.push(ac);data.push(b);bytes+=b.length}
 gl.scenes[0].nodes.push(gl.nodes.length);gl.nodes.push({name,mesh:gl.meshes.length});gl.meshes.push({name,primitives:[{attributes,material:0}]});console.log(name,P.length/9);P=[];N=[];C=[]
}
const box=(...a)=>part(new T.BoxGeometry(),...a),orb=(...a)=>part(new T.IcosahedronGeometry(1,1),...a),gem=(...a)=>part(new T.OctahedronGeometry(),...a);
function cyl(c,x,y,z,bot,top,h,n=10,rz=0,rx=0){part(new T.CylinderGeometry(top,bot,h,n),c,x,y,z,1,1,1,rz,0,rx)}
function hoop(c,x,y,z,r,t,rx=0){part(new T.TorusGeometry(r,t,5,24),c,x,y,z,1,1,1,0,0,rx)}
const both=f=>[-1,1].forEach(f);
function paw(x,y,z,s,c){orb(c,x,y,z,.3*s,.235*s,.065*s);both(i=>{orb(c,x+i*.32*s,y+.24*s,z,.1*s,.14*s,.055*s,-i*.4);orb(c,x+i*.12*s,y+.38*s,z,.105*s,.15*s,.055*s)})}
for(let rare of [false,true]){
 let a=new T.LatheGeometry([[0,-.25],[.13,-.335],[.24,-.31],[.37,-.14],[.42,.08],[.398,.21],[.32,.32],[.18,.36],[.07,.29],[0,.22]].map(p=>new T.Vector2(...p)),16);
 part(a,rare?0xffbc0c:0xff193d,0,0,0);
 cyl(wood,-.025,.38,0,.047,.032,.27,6,.21);
 orb(0x6ded38,.15,.447,0,.235,.09,.11,.43);orb(0xfaffcd,-.2,.2,.298,.07,.102,.035,-.52,-.42);
 if(rare){hoop(cream,0,.59,0,.23,.034,pi/2);both(i=>gem(gold,i*.175,.68,0,.08,.17,.08,-i*.31))}
 mesh(rare?'Sunfruit':'Apple')
}
box(0x6c2931,0,0,0,1.03,1.04,1.03);
for(let i=-2;i<=2;i++)box(i%2?0xca6333:0xe98238,0,i*.195,0,1.06,.175,1.06);
both(i=>both(j=>{box(wood,.49*i,0,.49*j,.16,1.15,.16);box(0xf1a04e,0,.49*i,.494*j,1.12,.15,.15);box(0xe8933d,.49*i,.49*j,0,.154,.154,1.12);
 both(k=>{box(0xffbd49,.49*i,.49*k,.49*j,.205,.208,.205);gem(ink,.49*i,.49*k,.598*j,.044,.044,.024)})}));
both(i=>{box(0xffbb55,0,0,i*.546,1.08,.13,.07,pi/4);box(0xffb048,0,0,i*.546,1.08,.13,.07,-pi/4);box(teal,0,0,i*.588,.5,.5,.04,pi/4)});
paw(0,-.07,.62,.57,cream);mesh('TrailCrate');
// Compass and scarf knot worn on the back
orb(red,0,0,0,.19,.135,.1);cyl(ink,0,0,.07,.124,.124,.07,16,0,pi/2);
hoop(gold,0,0,.115,.115,.018);gem(mint,0,.04,.125,.038,.08,.022,-.32);gem(cream,.024,-.045,.125,.037,.06,.022,-.32);mesh('Compass');
function banner(c){
 box(ink,0,0,0,.22,9,.22);box(gold,0,4,0,2.65,.12,.14);gem(gold,0,4.64,0,.23,.53,.23);
 box(c,0,2.82,.14,2,2.25,.08);box(c,0,1.74,.14,1.41,1.41,.08,pi/4);
 both(i=>{box(gold,.91*i,2.82,.2,.088,2.27,.05);box(gold,.45*i,1.31,.2,1.36,.088,.06,i*pi/4);gem(gold,i*1.32,4,0,.14,.23,.14)});
 paw(0,2.48,.21,1.56,cream)
}
banner(red);mesh('Pennant');
function shrine(c,stone,light){
 box(ink,0,-1,0,2.1,7,2.1);for(let j=0;j<4;j++)box(j%2?stone:slate,0,j*1.3,0,2.44,1.25,2.45);
 for(let h of [1,3.6,5.8]){box(ink,0,h,0,2.87,.42,2.87);box(gold,0,h+.19,0,2.85,.12,2.85)}
 box(c,0,4.73,0,2.6,1.85,2.61);
 both(i=>{box(cream,.585*i,4.96,1.38,.96,.2,.26,i*.3);box(ink,.59*i,4.62,1.36,.6,.35,.15);box(light,.59*i,4.62,1.47,.3,.19,.05);
 box(gold,1.41*i,4.85,0,.38,1.55,1.5);box(c,.92*i,6.41,0,.65,.99,1.7,-.22*i);gem(gold,1.03*i,7.03,0,.38,.65,.45,-.21*i);
 box(c,.83*i,2.2,1.25,.26,2.13,.12)});
 gem(gold,0,4.29,1.5,.43,.54,.41);gem(light,0,2.3,1.42,.44,.82,.3);box(stone,0,6.19,0,1.63,.56,2);
}
shrine(teal,0x695369,mint);mesh('Guardian');
shrine(0x9f2337,0x39283c,0xff7425);mesh('Warden');
function roof(c,y,r){cyl(ink,0,y,0,r*1.03,r,.32,8);cyl(c,0,y+.69,0,r,.56*r,1.16,8);cyl(gold,0,y+.19,0,r,r,.11,8)}
for(let i=0;i<5;i++){let r=8-i*1.09;box(0xaf6542,0,i*1.54-1,0,r*2,1.6,r*2);box(0xffbb70,0,i*1.54-.27,0,r*2+.37,.26,r*2+.37)}
box(0x683147,0,6.7,0,5,3.1,5);box(ink,0,6.6,2.58,2,2.94,.1);roof(teal,8,4.9);hoop(gold,0,11,0,1.8,.26);gem(0xff6223,0,11,0,1.2,1.7,1.1);
both(i=>{box(gold,i*1.34,6.69,2.64,.24,3,.3);box(0x845441,i*1.92,2.31,5.45,.44,9.05,.5,0,0,-.78)});
for(let j=0;j<17;j++)box(0xc78157,0,-1.2+j*.39,9.2-j*.39,3.42,.43,.68);mesh('SunTemple');
function island(){cyl(slate,0,-3.27,0,.43,5.1,6.7,9);cyl(0x268b78,0,.22,0,5,5.31,.76,9);cyl(0x86ca58,0,.76,0,5.32,4.88,.39,9);both(i=>gem(mint,3*i,-2,0,.44,2,.52))}
island();for(let i=0;i<6;i++){let x=cos(i*pi/3)*2.64,z=sin(i*pi/3)*2.64;cyl(cream,x,3.66,z,.39,.28,5.5);for(let h of [1.36,6])cyl(gold,x,h,z,.54,.54,.34)}
roof(0x338abe,6.55,4.6);cyl(teal,0,8.63,0,2.4,0,2.8);gem(gold,0,10.44,0,.35,1,.35);gem(mint,0,3.5,0,1,2,1);mesh('SkyPavilion');
function pine(x,y,z,s){cyl(0x4c3940,x,y+s*2,z,.34*s,.22*s,5*s);for(let i=0;i<4;i++){let h=y+s*(1.72+1.09*i),r=(2.17-i*.38)*s;cyl(0x165869,x,h,z,r,.05,2.96*s,8);cyl(0xd2f8ff,x,h+.45*s,z,r*.96,.04,2.57*s,8)}}
pine(0,-1,0,1.52);pine(2,-.9,1,1);pine(-2,-1,-1,1.24);mesh('SnowFirs');
function tower(clock){
 cyl(ink,0,1,0,2.4,1.91,11,8);for(let h of [0,3,5.93,10]){cyl(slate,0,h,0,2.54,2.5,.77,8);cyl(gold,0,h+.32,0,2.55,2.55,.12,8)}
 for(let i=0;i<8;i++){let a=i*pi/4;box(clock?gold:0xff5721,2*cos(a),4.4,2*sin(a),.37,1.91,.37)}
 box(clock?0x9c5231:slate,0,8,0,3.8,4,3.8);
 if(clock){cyl(cream,0,8,1.97,1.71,1.71,.22,24,0,pi/2);hoop(gold,0,8,2.1,1.78,.15);
 for(let i=0;i<12;i++){let a=i*pi/6;box(ink,1.4*sin(a),8+1.4*cos(a),2.1,.106,.32,.07,-a)}
 box(ink,-.29,8.33,2.19,.14,1.15,.1,.74);box(ink,.51,8.36,2.19,.129,1.45,.1,-.94);gem(red,0,8,2.3,.22,.22,.1);roof(teal,10.3,3.3);cyl(teal,0,13,0,1.66,0,3.5,8);gem(gold,0,15,0,.32,1,.32)}
 else{for(let i=-1;i<2;i++){let h=4-i;cyl(0x8d4736,i*1.46,10+h/2,0,.68,.52,h,9);for(let j=0;j<3;j++)cyl(j===2?ink:cream,i*1.46,10+h-.4-j*.93,0,.67,.67,.43,9)}both(i=>{cyl(gold,i*2.57,2.44,0,.48,.48,10);hoop(ink,i*2.57,7.62,0,.47,.15,pi/2)})}
}
tower(true);mesh('ClockSpire');tower(false);mesh('Foundry');
for(let i=-2;i<=2;i++){let h=8-Math.abs(i)*2+sin(i)*1.4;
 const c=[0xbe62ff,0x417afe,0x35e7ff,0xad47ff,0x5b5aff][i+2];
 cyl(c,i*1.4,h*.35,0,.61,.81,h,6,-i*.21);cyl(0xb9ffff,i*(1.4+h*.105+.16),h*.82+.61-Math.abs(i)*.08,0,.82,0,1.6,6,-i*.21)}
orb(0x293562,0,-.5,0,4,1.86,2);mesh('Quartz');
for(let i=-1;i<=1;i++){let h=i===0?6:i===1?3:4.1,x=3*i,s=h/6;
 cyl(0x796597,x,h*.38,0,.7*s,.43*s,h*1.24,9);orb(0x64ffd3,x,h-.2,0,2.89*s,.56*s,2.91*s);cyl(0xb53d85,x,h+.54*s,0,3.15*s,1.55*s,1.36*s,12);orb(0xea6998,x,h+1.1*s,0,1.86*s,.59*s,1.84*s);
 for(let j=0;j<7;j++){let a=j*pi*2/7;orb(cream,x+cos(a)*2.31*s,h+.59*s,2.31*sin(a)*s,.37*s,.19*s,.37*s)}
}
mesh('Glowcaps');
function flower(x,y,z,s,c){for(let i=0;i<6;i++){let a=i*pi/3;gem(c,x+.53*s*sin(a),y+.53*s*cos(a),z,s*.38,s*.63,s*.25,-a)}
 orb(gold,x,y,z+.18*s,s*.42,s*.42,s*.26)}
for(let i=-4;i<=4;i++){let t=i*.29,h=2.6-Math.abs(i)*.24;
 orb(i%2?0x0b856a:0x48b941,sin(t)*h,.4+h*.44*cos(t),-.29,.39,h*.74,.28,-t)}
flower(.52,1.6,0,.77,0xff4b62);flower(-.73,1.03,.16,.54,0xff9a20);flower(1.4,.69,.25,.41,cream);mesh('Bromeliad');
cyl(wood,0,1.6,0,1.23,.73,9,9,.06);
both(i=>{cyl(wood,i*1.56,5,0,.71,.46,4.9,7,-i*.88);for(let j=0;j<3;j++){let x=i*(1+j*1.48),y=9.1-j*1.14;
 orb([0x62b43d,0x259557,0x127454][j],x,y,j*.42,3.53,2.32,3.55);
 orb(0x8bcf48,x,y+1.14,j*.42,2.81,1.67,2.97);
 cyl(0x25715b,x,y-2.58,1,.057,.093,3.6,5);flower(x,y-4.22,1,.39,red);
 for(let k=0;k<3;k++)gem(k%2?0xff6d38:gold,x+i*k*.62,y-1.22+sin(k)*.62,2.47,.31,.51,.3)
 }});
mesh('Orchard');
for(let i=-1;i<=1;i++){let x=i*1.36;
 cyl(0x81393a,x,.66,0,.29,.25,5,8);cyl(gold,x,2.68,0,.32,.32,.27,8);gem(cream,x,3.32,0,.22,.64,.22)}
box(red,0,1.81,0,5,.44,.55);box(ink,0,2.01,0,5.32,.21,.59);both(i=>{orb(0xff8a2a,i*.75,.97,0,.57,.68,.57);for(let y of [.36,1.55])cyl(ink,i*.75,y,0,.35,.35,.22,8);gem(gold,i*.75,-.06,0,.15,.42,.15)});mesh('Lanterns');
// The awning, framed windows and irregular snow loads share a single mesh.
box(wood,0,1.1,0,6.8,6.3,5.2);
for(let i=0;i<9;i++)box(i%2?0x9d5137:0xb36138,0,i*.53,0,7,.49,5.39);
for(let j=0;j<8;j++)box(wood,0,4.5+j*.44,0,6.88-j*.86,.47,5.38);
both(i=>{box(ink,i*2.1,5.71,0,6.7,.5,6.9,-i*pi/4);box(0xe3faff,i*2.1,6.05,0,6.82,.58,7,-i*pi/4);
 box(ink,i*2.18,2.08,2.77,1.6,1.86,.2);box(gold,i*2.18,2.1,2.91,1.35,1.61,.1);box(wood,i*2.18,2.1,3,.12,1.66,.14);box(wood,i*2.18,2.1,3,1.38,.12,.12);
 for(let j=0;j<5;j++)cyl(0xaeecff,i*(.94+j*.69),7.23-j*.69,3.45,.02,.17,.58+.35*sin(j*4),6)});
box(teal,0,1.55,2.87,1.69,3.3,.32);box(cream,0,3.3,2.92,2,.19,.53);hoop(gold,0,5.3,2.76,.77,.16);paw(0,5.11,2.81,1.36,cream);
box(wood,-2.3,6.9,-1.1,1,4,1.4);box(0xe3faff,-2.3,8.96,-1.1,1.3,.4,1.63);mesh('Chalet');
cyl(wood,0,2.55,0,1.22,.63,11,8,.13);
for(let i=0;i<7;i++){
 let a=i*pi*2/7,x=4.1*cos(a),z=4.1*sin(a),h=8+sin(3*a);
 part(new T.CylinderGeometry(.31,.49,5.7,7),wood,x*.5,h-1.6,z*.5,1,1,1,-.9,-a);orb(i%2?0x187568:0x236446,x,h,z,3.65,2.42,3.41);
 for(let k=-2;k<=2;k++){
 let height=3.9+sin(i*4+k)*1.91,px=x*1.46+sin(a)*k*.81,pz=z*1.46-cos(a)*k*.81;
 cyl(k%2?0x309b73:0x428f43,px,h-height*.5,pz,.04,.39,height,5);
 if(!k)gem(0xf7ff61,px,h-height,pz,.25,.52,.25)
 }}
mesh('Willow');
orb(0xf7a14a,0,0,0,7.1,3.1,3.1);
for(let j=-3;j<=3;j++){let x=1.75*j,r=3.14*Math.sqrt(1-(x/7.1)**2);part(new T.TorusGeometry(r,.15,5,16),j%2?wood:cream,x,0,0,1,1,1,0,pi/2);}
// brass prow and fins
both(i=>{gem(red,-6.3,i*1.67,0,1.44,1.62,.37,.49*i);box(ink,i*2,-3.1,0,.15,3.3,.16,.22*i)});
box(wood,0,-4.54,0,4.96,1.4,2.1);box(gold,0,-3.86,0,5.3,.26,2.28);
for(let i=-2;i<=2;i++)orb(mint,i,-4.48,1.08,.27,.27,.07);mesh('Airship');
for(let j=-2;j<=2;j++){const h=13-2.2*Math.abs(j);let x=j*3.6;
 cyl(0x352943,x,h*.33,0,2.71,2.19,h*1.42,8);cyl(red,x,h+.46,0,2.84,0,6.5,8);cyl(gold,x,h-2.46,0,2.83,2.83,.29,8);
 gem(gold,x,h+3.6,0,.39,.98,.39);for(let i=-1;i<=1;i++)box(0xff6322,x+.83*i,h-4.48,2.14,.36,2,.34)}
mesh('Citadel');

// Relief modules for the vertical test routes. All depth is behind the walk plane.
for(let i=0;i<20;i++){
 const a=i*pi/10,r=11+.43*sin(i*3.1);
 cyl(i%2?0x682f2c:0x90422c,r*sin(a),29,r*cos(a),2.28,1.08,65,8);
 for(let j=0;j<4;j++){
  const b=a+.13*sin(j),h=1+13*j+cos(i*14)*4;
  orb(0x512738,r*sin(b),h,r*cos(b),1.82,6.6,1.44);
  orb(j%2?0x528237:0x377444,(r+1.1)*sin(b),h+3,(r+1.1)*cos(b),2.24,.83,1.5);
 }
}
mesh('AncientBark');
for(let i=-2;i<=2;i++){
 let h=sin(i*4)*.57;
 orb(i%2?0x435671:0x425761,i*1.65,h,-.28,1.55,3.94,.84);
 orb(0x76a94c,i*1.65,2.67+h,-.1,1.59,.83,.92);
 for(let j=0;j<3;j++)cyl(j%2?0x1b7054:0x6fb54a,i*1.65+.44*j,1.9+h,.49,.044,.12,1+j*.66,5)
}
mesh('MossWall');
for(const bounce of [false,true]){
 cyl(0xffdda0,0,-.43,0,.62,.985,.18,16);
 cyl(bounce?0xff4222:0xc96139,0,-.23,0,1,.87,.31,16);
 cyl(bounce?0xff9821:0xf3924b,0,-.05,0,.87,.8,.1,16);
 for(let i=0;i<9;i++)cyl(cream,.62*sin(i*.698),.002,.62*cos(i*.698),.095,.095,.012,8);
 if(bounce)both(i=>box(0xfff2a0,i*.16,.016,0,.47,.023,.14,0,i*.6));
 mesh(bounce?'SpringCap':'ShelfCap')
}

// Expedition gear in the neutral pose of the existing Rumble skeleton.
const brass=0xd57824,navy=0x152446,skyBlue=0x18bfd8,berry=0xb3163a,ivory=0xfff9d9;
function oval(c,...a){part(new T.SphereGeometry(1,16,10),c,...a)}
function band(c,x,y,z,w,h,d,rx=0,rz=0){part(new T.TorusGeometry(1,.12,6,28),c,x,y,z,w,h,d,rz,0,rx)}
function pipe(c,a,b,r,n=7){
 const A=V(...a), B=V(...b),mid=A.clone().lerp(B,.5);
 const g=new T.CylinderGeometry(r,r,A.distanceTo(B),n);
 g.applyMatrix4(new T.Matrix4().makeRotationFromQuaternion(new T.Quaternion().setFromUnitVectors(V(0,1,0),B.sub(A).normalize())));part(g,c,...mid.toArray())
}
band(0x582a26,0,1.594,-.012,.243,.228,.315,pi/2+.21);
band(brass,0,1.609,-.012,.245,.228,.12,pi/2+.21);
box(gold,0,1.667,.179,.081,.027,.04);
both(i=>{
 const x=i*.105;
 oval(wood,x,1.674,.137,.116,.103,.066,-i*.24,i*.25,-.48);
 oval(brass,x,1.684,.164,.107,.093,.057,-i*.24,i*.25,-.48);
 oval(navy,x,1.688,.179,.092,.079,.048,-i*.24,i*.25,-.48);
 oval(teal,x,1.702,.187,.077,.058,.044,-i*.24,i*.25,-.5);
 oval(skyBlue,x,1.723,.195,.065,.031,.029,-i*.24,i*.25,-.52);
 oval(ivory,x-.026,1.726,.22,.024,.01,.007,-.58);
 oval(cream,x+.024,1.703,.228,.008,.008,.006);
 cyl(gold,.213*i,1.636,.132,.032,.032,.032,10,pi/2);
});
box(gold,0,1.556,-.255,.11,.067,.031);box(wood,0,1.556,-.274,.066,.04,.01);
mesh('Aviators');
for(const i of [-1,1]){
 const suffix=i>0?'L':'R';
 const x=.585*i;
 cyl(navy,x,1.118,-.04,.096,.098,.105,16,-i*1.64);
 cyl(brass,x,1.118,-.04,.103,.103,.06,16,-i*1.64);
 oval(gold,x,1.126,.058,.045,.042,.021);gem(mint,x,1.127,.08,.022,.029,.01);
 oval(0x6c3123,i*.697,1.107,-.023,.134,.091,.113,.01,-i*.25);
 oval(wood,i*.746,1.103,.003,.129,.099,.115,.01,-i*.22);
 oval(0x96402a,i*.712,1.111,.085,.085,.066,.066,-i*.1);
 for(let j=0;j<3;j++)oval(0xb45b32,i*.802,1.107,-.05+j*.064,.088,.077,.054);
 mesh('Gauntlet'+suffix);
 const q=.202*i;
 cyl(navy,q,.207,-.045,.106,.118,.089,16,.08*i);
 cyl(gold,q,.223,-.045,.122,.119,.025,16,.08*i);
 oval(berry,.217*i,.109,.019,.122,.109,.194,0,.19*i);
 oval(red,.239*i,.083,.112,.132,.095,.158,0,.19*i);
 for(let j=0;j<3;j++)box(cream,.224*i,.19-.014*j,.047+.041*j,.14,.018,.021,-.05,i*.19);
 oval(ivory,.227*i,.036,.068,.14,.045,.218,0,.19*i);
 oval(navy,.227*i,.008,.068,.137,.037,.216,0,.19*i);
 oval(gold,.205*i,.122,-.139,.096,.054,.015);
 mesh('Boot'+suffix)
}
cyl(ink,0,1.87,0,.114,.158,3.74,8);
cyl(wood,0,.28,0,.29,.39,.56,8);
for(let y of [.52,2.25,3.23,3.7])cyl(gold,0,y,0,.19,.19,.1,8);
box(red,0,3.54,0,3.1,.23,.37);
box(ink,0,3.69,0,3.24,.12,.43);
both(i=>{
 pipe(ink,[0,2.66,0],[i*.87,3.52,0],.065);
 const x=i*1.14;
 orb(0xff9936,x,2.83,0,.37,.51,.37);
 for(let y of [2.41,3.28])cyl(ink,x,y,0,.26,.26,.16,8);
 gem(gold,x,2.19,0,.094,.18,.094)
});mesh('StreetLight');

// Curved blades with a raised midrib and a tapered tip.
function blade(c,x,y,z,angle,lift,len,width){
 for(let j=0;j<6;j++){
  function v(u,k){
   const r=len*(u*.27+u*u*.73),w=k*width*Math.sin(pi*u)**.77;
   return [x+r*cos(angle)-w*sin(angle),y+lift*u+len*.42*sin(u*pi*.94)-Math.abs(w)*.47,z+r*sin(angle)+w*cos(angle)]
  }
  for(let k of [-1,1]){
   let u=j/6,t=(j+1)/6,a=v(u,0),b=v(t,0),d=v(u,k),e=v(t,k);
   const g=new T.BufferGeometry(),points=k>0?[a,d,b,d,e,b]:[a,b,d,d,b,e];
   g.setAttribute('position',new T.Float32BufferAttribute(points.flat(),3));g.computeVertexNormals();
   part(g,k===1?c:new T.Color(c).multiplyScalar(.68).getHex(),0,0,0)
  }
 }
}
for(let j=0;j<13;j++)blade([0x0e8870,0x65b83e,0x18a469,0x97cb37][j%4],0,-.15,0,j*2.4,1.5+.95*sin(j*3.73),.91+.32*cos(j),.22);
for(let j=0;j<3;j++){
 let x=.46*cos(j*2.1),z=.46*sin(j*2.1),h=1.53+.52*sin(j*4);
 pipe(0x3e8639,[0,0,0],[x,h,z],.038);
 for(let k=0;k<5;k++)gem(k>2?0xffbd1a:0xf0382f,x+.12*(k%2?1:-1),h+k*.125,z,.122,.315,.123,k%2?-.95:.95)
}
mesh('Heliconia');
hoop(0x934222,0,0,0,1,.16);hoop(gold,0,0,.09,.92,.055);
for(let j=0;j<16;j++){
 let a=j*pi/8;box(0xe99435,1.18*sin(a),1.18*cos(a),0,.22,.33,.23,-a);
 if(j%2===0){box(brass,.52*sin(a),.52*cos(a),0,.15,.8,.14,-a);gem(cream,1.02*sin(a),1.02*cos(a),.15,.05,.05,.05)}
}
cyl(ink,0,0,0,.33,.33,.51,10,0,pi/2);cyl(gold,0,0,.27,.21,.21,.1,8,0,pi/2);mesh('Escapement');
for(let i=0;i<7;i++){
 const a=i*2.4,h=.43+.76*Math.abs(cos(i*5)),x=.44*sin(a),z=.46*cos(a);
 cyl(0x25b9cf,x,h*.38,z,.18,.135,h,5);cyl(0xd5ffff,x,h*.88+.13,z,.14,0,.26,5)
}
orb(0x474986,0,-.05,0,.85,.23,.78);mesh('SeaGlass');
for(let j=0;j<3;j++){
 let x=j*.4-.4,z=.29*sin(j*4),h=1.66-j*.44;
 cyl(wood,x,h*.35,z,.1,.08,h,7);
 for(let k=0;k<3;k++){let y=h*(.34+k*.24),r=h*(.4-k*.067);cyl(0x14516a,x,y,z,r,0,h*.57,9);cyl(0xeffaff,x,y+.088*h,z,r*.94,.03,h*.5,9)}
}
orb(0xd6f6ff,0,-.12,0,1.1,.36,.82);mesh('Snowdrift');
for(let j=0;j<16;j++)blade(j%2?0x168788:0x72b77c,0,-.05,0,j*2.4,.43+.33*sin(j*3.73),.76,.16);
for(let j=0;j<7;j++)gem(j%2?0xff734e:0xffb733,.15*cos(j),.83,.15*sin(j),.1,.38,.12,-.43*cos(j),j);
mesh('Aloe');

function word(v){let b=Buffer.alloc(4);b.writeUInt32LE(v);return b}
gl.buffers[0].byteLength=bytes;let j=JSON.stringify(gl);while(j.length%4)j+=' ';
fs.writeFileSync('assets/atlas/Trail.glb',Buffer.concat([Buffer.from('glTF'),word(2),word(28+j.length+bytes),word(j.length),Buffer.from('JSON'+j),word(bytes),Buffer.from('BIN\0'),...data]));
