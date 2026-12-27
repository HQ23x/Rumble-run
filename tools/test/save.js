// node tools/test/save.js : the save code from test.html against damaged, partial, blocked and full storage
const fs=require('fs'),path=require('path'),vm=require('vm');const t=fs.readFileSync(path.join(__dirname,'../../test.html'),'utf8');
const code=t.slice(t.indexOf("const SAVE_KEY="),t.indexOf('const S=save.settings;'))+';({save,persist,lsGet,lsSet})';
const K='rr2-test:rumbleRun.save.v1';
function run(init,mode){ const D=Object.assign({},init); const ls={getItem(k){ if(mode==='blocked') throw new Error('SecurityError'); return k in D?D[k]:null; },setItem(k,v){ if(mode) throw new Error(mode==='full'?'QuotaExceededError':'SecurityError'); D[k]=String(v); }};
  const c={localStorage:ls,console:{warn(){}},clamp:(v,a,b)=>v<a?a:v>b?b:v}; const r=vm.runInNewContext(code,c); return {r,D}; }
let bad=0; const ok=(n,c,x)=>{ if(!c) bad++; console.log((c?'PASS ':'FAIL ')+n+(c?'':' '+JSON.stringify(x))); };
const good={unlocked:26,best:{L0:{score:900,stars:3,time:71.2,goals:7,relic:true}},settings:{volume:.4,music:false,sfx:true,shake:false,touch:true,quality:'high',gfx:'ultra'}};
let q=run({[K]:JSON.stringify(good)}); ok('good save kept',q.r.save.best.L0.stars===3&&q.r.save.settings.volume===.4&&q.r.save.settings.gfx==='ultra'&&q.r.save.settings.music===false,q.r.save);
q=run({}); ok('no save: defaults, all stages open',q.r.save.unlocked===26&&Object.keys(q.r.save.best).length===0,q.r.save);
q=run({'rumbleRun.save.v1':JSON.stringify(good)}); ok('older save picked up',q.r.save.best.L0.score===900,q.r.save);
q=run({[K]:'{"unlocked":26,"best":{"L0"'}); ok('cut-off JSON: starts fresh, damaged copy kept',q.r.save.unlocked===26&&q.D[K+'.damaged'],q.D);
for(const v of['null','[]','"x"','5','{}','true']){ q=run({[K]:v}); ok('save is '+v,q.r.save.unlocked===26&&q.r.save.settings.volume===.7&&typeof q.r.save.best==='object',q.r.save); }
q=run({[K]:JSON.stringify({best:good.best})}); ok('settings missing: records kept',q.r.save.best.L0.stars===3&&q.r.save.settings.volume===.7,q.r.save);
q=run({[K]:JSON.stringify({unlocked:'x',best:{L0:null,L1:{stars:'3',score:5},L2:{stars:99,time:null},junk:{stars:1}},settings:{volume:'loud',music:'yes',quality:'mega',gfx:'extreme'}})}); const s=q.r.save; ok('wrong types: only bad parts dropped',s.unlocked===26&&!s.best.L0&&!s.best.junk&&s.best.L1.score===5&&s.best.L1.stars===undefined&&s.best.L2.stars===3&&s.settings.volume===.7&&s.settings.music===true&&s.settings.quality==='med'&&!s.settings.gfx,s);
q=run({[K]:JSON.stringify(good)},'full'); q.r.save.best.L1={stars:2}; const w=q.r.persist(); ok('storage full: progress held for this visit',w===false&&JSON.parse(q.r.lsGet('rumbleRun.save.v1')).best.L1.stars===2,w);
q=run({},'blocked'); q.r.save.best.L1={stars:1}; q.r.persist(); ok('private mode: plays, progress held for this visit',JSON.parse(q.r.lsGet('rumbleRun.save.v1')).best.L1.stars===1,q.r.save);
process.exit(bad?1:0);
