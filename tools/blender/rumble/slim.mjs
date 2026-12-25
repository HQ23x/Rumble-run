import fs from 'fs'; import {MeshoptSimplifier as MS} from '/tmp/mo/package/meshopt_simplifier.js'; await MS.ready;
const d=JSON.parse(fs.readFileSync('/home/claude/hero/slim_in.json')); const P=new Float32Array(d.p),A=new Float32Array(d.a),I=new Uint32Array(d.i),st=d.st;
const r=MS.simplifyWithAttributes(I,P,3,A,st,d.w,null,Math.floor(d.target/3)*3,.02,['Prune']); console.error('tris',I.length/3,'->',r[0].length/3,'err',r[1]); fs.writeFileSync('/home/claude/hero/slim_out.json',JSON.stringify([...r[0]]));
