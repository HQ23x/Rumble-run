/* Rumble Run - messages. Everything the game says goes into one small stack at the left edge, under the hearts, so the view of the path stays clear.
   Checkpoints speak through the paw bloom itself, so they need no words. */
(function(){ 'use strict'; if(typeof Game==='undefined') return; const st=document.createElement('style'); st.textContent=`
#rrNotes{position:fixed;z-index:30;left:calc(env(safe-area-inset-left,0px) + 12px);top:calc(env(safe-area-inset-top,0px) + 50px);width:min(30vw,230px);display:flex;flex-direction:column;align-items:flex-start;gap:5px;pointer-events:none}
#rrNotes div{max-width:100%;box-sizing:border-box;padding:5px 11px 5px 9px;border-radius:4px 12px 12px 4px;border-left:3px solid #ffd360;background:rgba(27,14,38,.74);color:#fff6e2;font:600 clamp(11px,2.9vh,13px)/1.25 var(--ff,system-ui),system-ui,sans-serif;text-align:left;opacity:0;transform:translateX(-14px);transition:opacity .22s,transform .22s}
#rrNotes div.on{opacity:1;transform:none} #rrNotes div.good{border-color:#7ff0c0} #rrNotes div.bad{border-color:#ff7a6a} #rrNotes div.tip{border-color:#8fd8ff}
#toast,#badge,#hint{display:none!important}
body.rrPlay #goalCard,body.rrPlay #levelIntro{opacity:0!important}
body.r64dim #rrNotes{visibility:hidden}
@media(orientation:portrait){#rrNotes{width:min(46vw,230px);top:calc(env(safe-area-inset-top,0px) + 92px)}}`; document.head.appendChild(st);
const box=document.createElement('div'); box.id='rrNotes'; document.body.appendChild(box); const MUTE=/^(Checkpoint!?|Checkpoint Saved|STOMP!)$/i; let last='', lt=0;
function note(msg,kind,ms){ msg=String(msg||'').trim(); if(!msg||MUTE.test(msg)) return; const now=performance.now(); if(msg===last&&now-lt<2500) return; last=msg; lt=now; while(box.children.length>1) box.firstChild.remove(); const d=document.createElement('div'); d.className=kind||''; d.textContent=msg; box.appendChild(d); requestAnimationFrame(()=>requestAnimationFrame(()=>d.classList.add('on'))); setTimeout(()=>{ d.classList.remove('on'); setTimeout(()=>d.remove(),260); },ms||1900); }
window.RRNote=note; const kind=m=>/lost|too late|too slow|fail|run!/i.test(m)?'bad':/life|found|defeated|cleared|perfect|beaten|safe|golden|down/i.test(m)?'good':'';
Game.toast=function(m){ note(m,kind(String(m))); }; Game.badge=function(m){ note(m,kind(String(m))||'good'); }; Game.hint=function(m){ note(m,'tip',Math.min(4200,1800+String(m||'').length*32)); };
/* the goals list and level name belong to the fly-in; they leave as soon as you are in control */
let was=null; setInterval(()=>{ const s=Game.state; if(s!==was){ was=s; document.body.classList.toggle('rrPlay',s==='play'); if(s==='menu'||s==='loading') box.textContent=''; } },120);
})();
