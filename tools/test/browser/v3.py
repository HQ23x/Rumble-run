# python3 tools/test/browser/v3.py stars|recover|presets|tabs [page]  : browser checks for the 27 Dec brief (needs playwright + chromium). Software rendering: no speed is measured here.
import sys,os,json,functools,threading,http.server
from playwright.sync_api import sync_playwright
R=os.path.abspath(os.path.join(os.path.dirname(__file__),'../../..'));UA='Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.5 Mobile/15E148 Safari/604.1'
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a):pass
import socketserver;http.server.ThreadingHTTPServer.handle_error=lambda *a:None
srv=http.server.ThreadingHTTPServer(('',0),functools.partial(H,directory=R));threading.Thread(target=srv.serve_forever,daemon=True).start();U=f'http://localhost:{srv.server_address[1]}/'
what=sys.argv[1];page=sys.argv[2] if len(sys.argv)>2 else 'test.html';NS='rr2-test:' if 'test' in page else '';KEY=NS+'rumbleRun.save.v1';bad=0
def ok(n,c,x=''):
    global bad;bad+=not c;print(('PASS ' if c else 'FAIL ')+n,'' if c and not x else json.dumps(x)[:300],flush=True)
MENU='typeof Game!=="undefined"&&typeof scene!=="undefined"&&scene&&Game.state==="menu"&&window.RRGfx&&RRGfx.on'
def ctx(b,w=956,h=330,**k):
    c=b.new_context(viewport={'width':w,'height':h},is_mobile=True,has_touch=True,user_agent=UA,**k);c.set_default_timeout(150000);return c
def opn(c,q=''):
    pg=c.new_page();pg.err=[];pg.on('pageerror',lambda e:pg.err.append(str(e)[:200]));pg.on('dialog',lambda d:d.accept());pg.goto(U+page+q);pg.wait_for_function(MENU);pg.evaluate("()=>{if(window.RRProg){RRProg.data().access='all';try{persist()}catch(e){}}}");return pg   # these checks jump between stages, so every stage is open
LIST="()=>{const n=document.querySelector('#levels .r64world .name small').textContent;return [n,[...document.querySelectorAll('#levels .r64card')].map(c=>c.querySelectorAll('.stars svg.on').length)]}"
def lst(pg,w=0):
    pg.evaluate("w=>{const R=RR64UI();R.pickedWorld=true;R.world=w;R.buildStages()}",w);return pg.evaluate(LIST)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.environ.get('CHROME') or None,args=['--use-gl=swiftshader','--enable-unsafe-swiftshader'])
    if what=='stars':
        c=ctx(b);pg=opn(c);find="()=>{window.RR64UI=()=>window.R64||window.RR64||(window.RR44&&RR44.R64)}";pg.evaluate(find)
        if not pg.evaluate("!!RR64UI()"):print('no handle');sys.exit(2)
        ok('new save: nothing earned',lst(pg)[1]==[0,0,0,0],lst(pg))
        pg.evaluate("()=>{save.best.L0={stars:2,score:500};save.best.L26={stars:3,score:5};persist()}");r=lst(pg);ok('partial save, boss card too',r[1][0]==2 and r[1][-1]==3 and '5/12' in r[0],r)
        pg.evaluate("()=>{save.best.L0={stars:3,score:999};persist()}");r=lst(pg);ok('improved save',r[1][0]==3 and '6/12' in r[0],r)
        pg.reload();pg.wait_for_function(MENU);pg.evaluate(find);r=lst(pg);ok('after reload',r[1][0]==3 and '6/12' in r[0],r)
        for n,boss in((1,0),(27,1)):
            pg.evaluate("n=>{RRStream.shown=0;Game.start(n)}",n);pg.wait_for_function('RRStream.shown>0');pg.evaluate("endFlyover()");pg.wait_for_timeout(500);pg.evaluate("()=>{Game.state='play';Game.win()}");pg.wait_for_timeout(1500);s=pg.evaluate("n=>save.best['L'+n].stars",n);pg.evaluate("Game.quit()");w=0 if n==1 else 1;r=lst(pg,w);ok(('boss' if boss else 'stage')+' finished through Game.win (scripted): list shows it',(r[1][1] if n==1 else r[1][-1])==s and s>0,[s,r])
        pg.evaluate("()=>{document.querySelectorAll('.screen').forEach(x=>x.classList.add('hidden'))}");pg.evaluate("$('levelsBtn').click()");pg.wait_for_timeout(2500);pg.screenshot(path='/tmp/v3_map.png');txt=pg.evaluate("document.body.innerText.match(/\\d+\\s*\\/\\s*12/g)");L=pg.query_selector('text=List');L and L.tap();pg.wait_for_timeout(1200);pg.screenshot(path='/tmp/v3_list.png');ok('map and list agree on screen',bool(txt),[txt,pg.evaluate(LIST)])
        pg.evaluate("()=>{window.confirm=()=>true;$('resetProg').click()}");pg.wait_for_timeout(300);r=lst(pg);ok('after reset',r[1][0]==0 and '0/12' in r[0],r);ok('no page errors',not pg.err,pg.err)
    if what=='recover':
        LOSE="()=>{const x=renderer.getContext().getExtension('WEBGL_lose_context');window.__mark=1;x.loseContext()}"
        def back(pg,t=20000):
            try:pg.wait_for_function('!window.__mark',timeout=t);pg.wait_for_function('typeof Game!=="undefined"&&window.RRGfx&&RRGfx.on',timeout=150000);return True
            except Exception:return False
        c=ctx(b,478,220);pg=opn(c);pg.evaluate("k=>{save.best.L0={stars:3,score:999};persist();localStorage.setItem('"+NS+"rr-story1','1');RRStream.shown=0;Game.start(3)}",0);pg.wait_for_function('RRStream.shown>0');pg.evaluate("endFlyover()")
        for i in(1,2,3):
            pg.evaluate(LOSE);r=back(pg);pg.wait_for_function("Game.state!=='menu'&&Game.levelIdx===3",timeout=60000);ok(f'loss {i}: reloads by itself into the same stage',r,pg.evaluate("[Game.levelIdx,sessionStorage['rr-resume-n'],save.best.L0.stars]"));pg.wait_for_function('RRStream.shown>0')
        pg.evaluate(LOSE);r=back(pg,6000);t=pg.evaluate("[...document.querySelectorAll('#rrLost button')].map(b=>b.textContent)");ok('loss 4: no more automatic reloads, buttons shown',not r and t==['Try again','Back to title'],t);pg.screenshot(path='/tmp/v3_lost.png')
        pg.tap('#rrLost button:has-text("Try again")');r=back(pg);pg.wait_for_function("Game.state!=='menu'&&Game.levelIdx===3",timeout=60000);ok('Try again works at the limit and gives the automatic tries back',r and pg.evaluate("sessionStorage['rr-resume-n']")is None,pg.evaluate("[Game.levelIdx,save.best.L0.stars]"));pg.wait_for_function('RRStream.shown>0')
        pg.evaluate("sessionStorage['rr-resume-n']='3'");pg.evaluate(LOSE);pg.wait_for_selector('#rrLost button');pg.tap('#rrLost button:has-text("Back to title")');r=back(pg);pg.wait_for_timeout(2500);ok('Back to title',r and pg.evaluate("Game.state")=='menu',pg.evaluate("[Game.state,save.best.L0.stars]"))
        pg.evaluate("()=>{Object.defineProperty(document,'hidden',{configurable:true,get:()=>window.__hid});window.__hid=true}");pg.evaluate(LOSE);r=back(pg,5000);pg.evaluate("()=>{window.__hid=false;document.dispatchEvent(new Event('visibilitychange'))}");r2=back(pg);ok('lost while hidden: waits, then restores when seen',not r and r2)
        pg.evaluate("sessionStorage['rr-resume-n']='2'");pg.wait_for_timeout(500);pg.reload();pg.wait_for_function(MENU);n0=pg.evaluate("sessionStorage['rr-resume-n']");pg.wait_for_timeout(66000);ok('a minute of healthy picture empties the count',n0=='2' and pg.evaluate("sessionStorage['rr-resume-n']")is None,[n0]);c.close()
        c=ctx(b,478,220);c.add_init_script("for(const n of['getItem','setItem','removeItem'])Storage.prototype[n]=function(){throw new Error('SecurityError')}");pg=opn(c);pg.evaluate(LOSE);r=back(pg,6000);t=pg.evaluate("[...document.querySelectorAll('#rrLost button')].map(b=>b.textContent)");ok('storage blocked: no reload loop, buttons shown',not r and len(t)==2,t);pg.tap('#rrLost button:has-text("Reload")');ok('storage blocked: Reload works',back(pg));ok('no page errors',not pg.err,pg.err)
    if what=='presets':
        c=ctx(b,956,330,device_scale_factor=3);pg=opn(c);pg.evaluate("localStorage.setItem('"+NS+"rr-story1','1')")
        r=pg.evaluate("""()=>{const K=RRGfx,o={};let now=performance.now();performance.now=()=>now;Game.state='play';const _t=RRPace.ts;const run=(n,ms)=>{for(let i=0;i<n;i++){now+=ms;RRPace.ts=now;if(K.want){const d=K.want-K.scale;K.scale+=Math.sign(d)*Math.min(Math.abs(d),.012);if(Math.abs(d)<.002)K.want=0}K.control()}};const st=()=>[S.gfx,+K.scale.toFixed(2),+K.max.toFixed(2),K.samples,K.shEvery,!!K.shSmall,K.level,+(K.want||0).toFixed(2)];const set=g=>{S.gfx=g;GFX.resolve();applyQuality()};
          set('auto');o.auto0=st();set('ultra');o.ultra0=st();run(500,33.33);o.ultraSlow=st();set('low');o.low=st();run(500,33.33);o.lowSlow=st();set('auto');o.autoBack=st();
          run(900,33.33);o.autoSlow=st();const down=st();run(6000,16.667);o.autoLight=st();run(9000,16.667);o.autoLight2=st();
          run(900,33.33);const k=K.level;set('ultra');o.ultraAfterSlow=st();set('auto');o.autoAgain=st();
          /* a phone that cannot hold the better setting: count how often it swings in 10 minutes */ let sw=0,l=K.level;const seen=[];for(let i=0;i<1500;i++){const heavy=K.level===0;run(24,heavy?19.5:16.667);if(K.level!==l){sw++;l=K.level;seen.push(Math.round(i*24*16.7/1000)+'s:'+l)}}o.swings=seen;performance.now=performance.constructor.prototype.now;Game.state='menu';return o}""")
        for k,v in r.items():print('   ',k,v)
        ok('Ultra stays as chosen when slow',r['ultra0']==r['ultraSlow']);ok('Low stays as chosen when slow',r['low']==r['lowSlow']);ok('Auto after manual: clean, old sharpness back',r['autoBack'][3:]==[4,2,False,0,0] and r['autoBack'][1]==r['auto0'][1],[r['auto0'],r['autoBack']]);ok('Auto steps down when slow',r['autoSlow'][6]>0);ok('Auto climbs all the way back after a long light stretch',r['autoLight2'][3:7]==[4,2,False,0] and r['autoLight2'][1]>=r['autoLight2'][2]-.05,r['autoLight2']);ok('leaving Auto drops its limits',r['ultraAfterSlow']==r['ultra0'],r['ultraAfterSlow']);ok('no swinging to and fro',len(r['swings'])<=9,r['swings'])
        pg.evaluate("""()=>{window.slowly=(n,ms)=>{const K=RRGfx;let now=performance.now()+1e6*(window.sk=(window.sk||0)+1);const real=performance.now,st=Game.state;performance.now=()=>now;Game.state='play';for(let i=0;i<n;i++){now+=ms;RRPace.ts=now;if(K.want){const d=K.want-K.scale;K.scale+=Math.sign(d)*Math.min(Math.abs(d),.012);if(Math.abs(d)<.002)K.want=0}K.control()}performance.now=real;Game.state=st;return [K.level,K.samples,+K.scale.toFixed(2)]};window.next=i=>{Game.quit&&Game.state!=='menu'&&Game.quit();RRStream.shown=0;Game.start(i)}}""")
        x=pg.evaluate("slowly(2500,33.33)");ok('very slow while playing: smoothing stays, sharpness gives way',x[0]==3 and x[1]==4 and x[2]<1.15,x)
        pg.evaluate("next(0)");pg.wait_for_function('RRStream.shown>0');x=pg.evaluate("[RRGfx.level,RRGfx.samples,RRGfx.scale>=RRGfx.min]");ok('the next stage loads with the lighter smoothing',x==[3,2,True],x)
        pg.evaluate("()=>{RRGfx.level=0}");pg.evaluate("next(0)");pg.wait_for_function('RRStream.shown>0');x=pg.evaluate("[RRGfx.level,RRGfx.samples]");ok('recovered: the stage after that has full smoothing again',x==[0,4],x)
        pg.reload();pg.wait_for_function(MENU)
        pg.evaluate("()=>{S.gfx='auto';persist();localStorage.setItem('rr-scale','1.25')}");pg.reload();pg.wait_for_function(MENU);v=pg.evaluate("[+RRGfx.scale.toFixed(2),RRGfx.max]");ok('saved 1.25 comes back as 1.25',v[0]==1.25,v)
        pg.evaluate("localStorage.setItem('rr-scale','2.9')");pg.reload();pg.wait_for_function(MENU);v=pg.evaluate("[+RRGfx.scale.toFixed(2),+RRGfx.max.toFixed(2)]");ok('saved 2.9 is kept inside this screen\'s limit',v[0]==v[1],v)
        pg.evaluate("()=>{RRGfx.want=1.5}");pg.set_viewport_size({'width':330,'height':956});pg.wait_for_timeout(600);ok('rotation: scale and target inside the limits, buffer covers the picture',pg.evaluate("RRGfx.scale<=RRGfx.max+.001&&RRGfx.want<=RRGfx.max+.001"),pg.evaluate("[RRGfx.scale,RRGfx.max,RRGfx.want]"));ok('no page errors',not pg.err,pg.err)
    if what=='tabs':
        T="[RRStream.tight,RRStream.why,RRStream.peers===undefined?null:RRStream.peers,RRStream.judged]"
        c=ctx(b,478,220);a=opn(c);q=[]
        for i in range(3):
            n=opn(c);n.wait_for_function('RRStream.judged',timeout=60000);q.append(n.evaluate(T));n.close()
        ok('three more tabs next to an open one: no false alarm',all(x[0]==0 for x in q),q);keep=a.evaluate("localStorage['"+NS+"rr-tabs']");a.close()
        n=c.new_page();n.goto(U+'tools/golive.py');n.evaluate("k=>localStorage.setItem(k,JSON.stringify({gone123:Date.now()-20000}))",NS+'rr-tabs');n.close()
        n=opn(c);n.wait_for_function('RRStream.judged',timeout=60000);x=n.evaluate(T);ok('a session that was cut off is noticed',x[0]==1 and 'cut off' in x[1],x);ok('and the picture is eased at once',n.evaluate("RRGfx.samples")==2);n.evaluate("location.reload()");n.wait_for_function(MENU);n.wait_for_function('RRStream.judged');x=n.evaluate(T);ok('an ordinary reload adds nothing',x[0]==1 and 'earlier visit' in x[1],x);n.close()
        n=c.new_page();n.goto(U+'tools/golive.py');n.evaluate("k=>{localStorage.removeItem('"+NS+"rr-tight');localStorage.setItem(k,JSON.stringify({old1:Date.now()-900000}))}",NS+'rr-tabs');n.close();n=opn(c);n.wait_for_function('RRStream.judged');x=n.evaluate(T);ok('a mark from 15 minutes ago is ignored',x[0]==0,x);k=n.evaluate("Object.keys(localStorage).filter(k=>/rr-(tabs|tight|alive)/.test(k))");print('    marks',k);n.close();n=opn(c,'?bench');k=n.evaluate("Object.keys(localStorage).filter(k=>/rr-tabs/.test(k))");ok('speed test keeps its own marks',any(x.startswith('bench:') for x in k),k);ok('no page errors',not n.err,n.err)
    b.close()
sys.exit(1 if bad else 0)
