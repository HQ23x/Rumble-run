/* Rumble Run - what the player has done, and what that opens. One owner for rescues, feats, Hearts, apples, scarves and stage access.
   It lives inside the normal save (save.prog), next to the old records, so one write stores both. Loaded before the engine; it draws nothing and knows nothing about the screen.
   Everything the village shows is worked out from these facts; nothing about its looks is stored.  Tests: node tools/test/progress.js */
(function(root){ 'use strict';
const V=1, MAIN=/^[1-8]-[1-3]$/, ID=/^(?:[1-8]-[123B]|9-1)$/;
/* ---------- content ---------- */
const FRIENDS={
 pip:{name:'Pip',kind:'rabbit',stage:'1-1',hint:'Small tracks leave the wide clearing just before the river splits.'},
 hazel:{name:'Hazel',kind:'squirrel',stage:'1-2',hint:'Someone is chattering from the tall stumps before the last vines.'},
 ollie:{name:'Ollie',kind:'otter',stage:'1-3',hint:'Wet tracks turn left where the two river paths meet.'}};
/* the first feat is always the finish. Labels are what the player reads; the ids are what is saved, so words can change and records cannot */
const FEATS={
 '1-1':[['finish','Reach the gate'],['apples','Gather 80% of the apples on your path'],['falls','Find the path behind the waterfall']],
 '1-2':[['finish','Reach the gate'],['bounce','Bounce across the 3 marked springs in a row'],['lookout','Climb to the treetop lookout']],
 '1-3':[['finish','Reach the gate'],['water','Turn all 3 water wheels'],['bridge','Step on all 5 paw marks in one crossing']],
 '1-B':[['finish','Beat Thornback'],['nodamage','Win without taking damage'],['swift','Win before his 9th charge']]};
const HEARTS=[
 {id:'1-B',who:'Thornback',gift:'The first branch flowers and the grass turns green.'},{id:'2-B',who:'Clay Colossus',gift:'The stream runs again and turns the water wheel.'},
 {id:'3-B',who:'Foreman Boltjaw',gift:'The workshop opens.'},{id:'4-B',who:'Baron Rustbite',gift:'A bridge unfolds to the overlook.'},
 {id:'5-B',who:'Prism Golem',gift:'Glowing mushrooms light the woodland path.'},{id:'6-B',who:'Frost Yeti',gift:'The mountain animals come back to the hill.'},
 {id:'7-B',who:'Croaker King',gift:'Fireflies and lanterns light the evening.'},{id:'8-B',who:'Clockwork Tyrant',gift:'The whole tree is in flower.'}];
/* price in apples; gold is found, not bought */
const SCARVES={ red:{name:'Trail red',price:0,col:0xa81616}, sky:{name:'River blue',price:120,col:0x1668c8}, leaf:{name:'Meadow green',price:220,col:0x2f9a3a}, plum:{name:'Dusk violet',price:350,col:0x7a35c0}, gold:{name:'Golden apple',golden:2,col:0xe8a010} };
/* ---------- facts ---------- */
const ob=v=>v&&typeof v==='object'&&!Array.isArray(v), int=(v,m)=>Number.isFinite(+v)&&+v>0?Math.min(Math.floor(+v),m||1e9):0;
const blank=access=>({v:V,access,cleared:{},feats:{},friends:{},golden:{},apples:0,earned:0,owned:['red'],wear:'red',seen:{},runs:[]});
/* every part is checked by itself: a damaged part falls back, the rest stays */
function clean(p,access){ const o=blank(access); if(!ob(p)) return o; if(+p.v>V) o.v=+p.v; o.access=p.access==='path'?'path':p.access==='all'?'all':access;
  for(const k of['cleared','golden']) if(ob(p[k])) for(const id in p[k]) if(ID.test(id)&&p[k][id]) o[k][id]=1;
  if(ob(p.friends)) for(const id in p.friends) if(FRIENDS[id]&&p.friends[id]) o.friends[id]=1;
  if(ob(p.feats)) for(const id in p.feats) if(ID.test(id)&&Array.isArray(p.feats[id])){ const f=[...new Set(p.feats[id].filter(x=>typeof x==='string'&&(!FEATS[id]||FEATS[id].some(q=>q[0]===x))))]; if(f.length) o.feats[id]=f; }
  o.apples=int(p.apples); o.earned=Math.max(o.apples,int(p.earned)); if(Array.isArray(p.owned)) o.owned=[...new Set(['red',...p.owned.filter(x=>SCARVES[x])])]; o.wear=o.owned.includes(p.wear)?p.wear:'red';
  if(ob(p.seen)) for(const k in p.seen) if(/^[a-z0-9-]{1,24}$/i.test(k)&&p.seen[k]) o.seen[k]=1; if(Array.isArray(p.runs)) o.runs=p.runs.filter(x=>typeof x==='string').slice(-12); return o; }
function create(names){   /* names: stage names in the engine's order, e.g. '1-1 Lumen Trail' */
  const idOf=i=>{ const n=names[i]||''; if(/^Baron/.test(n)) return '4-B'; const k=n.slice(0,3); return ID.test(k)?k:null; }, ids=names.map((n,i)=>idOf(i)), at={}; ids.forEach((id,i)=>{ if(id) at[id]=i; });
  const rank=id=>+id[0]*10+(id[2]==='B'?5:+id[2]), route=Object.keys(at).sort((a,b)=>rank(a)-rank(b));
  const P={V,FRIENDS,FEATS,HEARTS,SCARVES,route,at,dev:false,save:null,idOf}; let S=null; const D=()=>S.prog, best=id=>(S.best||{})['L'+at[id]]||null;
  /* old records are facts too: a stage with a record was finished. Nothing else is guessed: stars earned under the old rules stay as a number */
  function learn(){ const d=D(); for(const id of route){ const b=best(id); if(!b) continue; d.cleared[id]=1; if(b.relic) d.golden[id]=1; if(FEATS[id]){ const f=d.feats[id]=d.feats[id]||[]; if(!f.includes('finish')) f.unshift('finish'); if(id==='1-B'&&b.noDamage&&!f.includes('nodamage')) f.push('nodamage'); } } }
  /* had: was there any save before this visit? Someone who played before could open every stage, and keeps that */
  P.attach=(save,had)=>{ S=P.save=save; const old=ob(save.prog); P.migrated=had&&!old; save.prog=clean(save.prog,had?(old&&save.prog.access==='path'?'path':'all'):'path'); learn(); return P; };
  P.reset=()=>{ const a=D().access; S.prog=blank(a); return S.prog; };
  P.data=D; P.cleared=id=>!!D().cleared[id]; P.has=(id,f)=>(D().feats[id]||[]).includes(f); P.friend=f=>!!D().friends[f]; P.heart=n=>!!D().cleared[(HEARTS[n]||{}).id]; P.hearts=()=>HEARTS.filter(h=>D().cleared[h.id]).length;
  P.isNew=()=>D().access==='path'&&!route.some(P.cleared); P.see=k=>{ const n=!D().seen[k]; D().seen[k]=1; return n; }; P.seen=k=>!!D().seen[k];
  P.stars=id=>{ const b=best(id); return Math.min(3,Math.max(int(b&&b.stars),(D().feats[id]||[]).length)); };
  /* the one rule for what may be played. Map, list, Continue, Next and direct starts all ask here */
  P.can=id=>{ if(!id) return P.dev||D().access==='all'; if(P.dev||D().access==='all'||P.cleared(id)) return true; const i=route.indexOf(id); return i===0||i>0&&P.cleared(route[i-1]); };
  P.canPlay=i=>P.can(ids[i]); P.why=id=>{ const i=route.indexOf(id); if(i<1||P.can(id)) return ''; const f=route.slice(0,i).find(x=>!P.cleared(x)); return (f[2]==='B'?'Beat the guardian of ':'Finish ')+f+' first'; };
  P.next=()=>route.find(id=>!P.cleared(id)&&P.can(id))||null;
  P.golden=()=>Object.keys(D().golden).length; P.mainCleared=()=>route.filter(id=>MAIN.test(id)&&P.cleared(id)).length;
  /* ---------- one finished run, stored once. The same run handed in again changes nothing and returns null ---------- */
  P.commit=run=>{ const d=D(), id=run&&run.stage; if(!id||at[id]===undefined||typeof run.id!=='string'||d.runs.includes(run.id)) return null; d.runs.push(run.id); if(d.runs.length>12) d.runs.shift();
    const r={stage:id,first:!d.cleared[id],feats:[],friends:[],heart:-1,golden:false,apples:int(run.apples,5000)}; d.cleared[id]=1; const f=d.feats[id]=d.feats[id]||[]; if(FEATS[id]) for(const [k] of FEATS[id]) if((k==='finish'||(run.feats||[]).includes(k))&&!f.includes(k)){ f.push(k); r.feats.push(k); } if(!f.length) delete d.feats[id];
    for(const k of run.friends||[]) if(FRIENDS[k]&&FRIENDS[k].stage===id&&!d.friends[k]){ d.friends[k]=1; r.friends.push(k); } const h=HEARTS.findIndex(q=>q.id===id); if(h>=0&&r.first) r.heart=h; if(run.golden&&!d.golden[id]){ d.golden[id]=1; r.golden=true; }
    d.apples+=r.apples; d.earned+=r.apples; r.bank=d.apples; const i=route.indexOf(id); r.opened=r.first&&d.access==='path'?route[i+1]||null:null; return r; };
  /* ---------- wardrobe ---------- */
  P.shop=k=>{ const s=SCARVES[k], d=D(); if(!s) return null; const own=d.owned.includes(k), found=s.golden?P.golden()>=s.golden:true; return {k,name:s.name,col:s.col,price:s.price||0,golden:s.golden||0,own,wear:d.wear===k,ok:!own&&(s.golden?found:d.apples>=s.price)}; };
  P.buy=k=>{ const q=P.shop(k), d=D(); if(!q||q.own||!q.ok) return false; d.apples-=q.price; d.owned.push(k); return true; }; P.wear=k=>{ if(!D().owned.includes(k)) return false; D().wear=k; return true; }; P.scarf=()=>SCARVES[D().wear]||SCARVES.red;
  /* the nearest thing worth doing, for the book and the title */
  P.goal=()=>{ const n=P.next(); for(const f in FRIENDS){ const q=FRIENDS[f]; if(P.cleared(q.stage)&&!P.friend(f)) return {stage:q.stage,text:q.hint}; } for(const k in SCARVES){ const q=P.shop(k); if(q.ok) return {shop:k,text:'You have enough apples for the '+q.name+' scarf.'}; } if(n) return {stage:n,text:'Next on the trail: '+(names[at[n]]||n)}; for(const id in FEATS){ const m=FEATS[id].find(q=>!P.has(id,q[0])); if(m) return {stage:id,text:id+': '+m[1]}; } return null; };
  return P; }
const API={create,clean,blank,FRIENDS,FEATS,HEARTS,SCARVES}; if(typeof module!=='undefined'&&module.exports) module.exports=API; else root.RRProgress=API;
})(typeof window!=='undefined'?window:this);
