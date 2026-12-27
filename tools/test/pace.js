// node tools/test/pace.js : pace.js on 60/90/120/144 Hz screens, with timing jitter and with slow frames
const fs=require('fs'),path=require('path'),vm=require('vm');const src=fs.readFileSync(path.join(__dirname,'../../pace.js'),'utf8');let bad=0;
for(const hz of[60,90,120,144]) for(const load of['light','heavy']){ let cb=null,now=0,seed=7;const rnd=()=>((seed=seed*48271%2147483647)/2147483647);
  const T={Clock:function(){}};T.Clock.prototype.getDelta=()=>.016; const w={location:{search:''},requestAnimationFrame:f=>{cb=f;return 1},performance:{now:()=>now},THREE:T,setTimeout};w.window=w;vm.runInNewContext(src,w);
  const fr=[],dts=[],ck=new T.Clock();(function loop(){w.requestAnimationFrame(ts=>{fr.push(ts);dts.push(ck.getDelta()*1000);loop()})})();
  const iv=1000/hz;let t=0;for(let i=0;i<hz*20;i++){t+=iv;if(load==='heavy'&&rnd()<.04)t+=iv*(1+(rnd()*2|0));now=t+rnd()*1.2-.6;const f=cb;cb=null;f(now)}
  const a=fr.slice(200),d=a.slice(1).map((x,i)=>x-a[i]),avg=d.reduce((x,y)=>x+y)/d.length,sd=Math.sqrt(d.reduce((x,y)=>x+(y-avg)**2,0)/d.length),D=dts.slice(200),da=D.reduce((x,y)=>x+y)/D.length,ds=Math.sqrt(D.reduce((x,y)=>x+(y-da)**2,0)/D.length);
  const want={60:60,90:90,120:60,144:72}[hz],fps=1000/avg,ok=load==='light'?Math.abs(fps-want)<1.5&&ds<.2:fps>want*.85&&Math.abs(da-avg)<.6;if(!ok)bad++;console.log((ok?'PASS':'FAIL'),hz+'Hz',load.padEnd(5),'runs at',fps.toFixed(1),'fps; uneven frames ±'+sd.toFixed(2)+'ms; movement step ±'+ds.toFixed(2)+'ms, clock drift',(da-avg).toFixed(2)+'ms'); }
process.exit(bad?1:0);
