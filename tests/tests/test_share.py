import asyncio, json, math, time
from playwright.async_api import async_playwright
SERVER='https://script.google.com/macros/s/AKfycbyBEEFcLZCeoH-sYj1QHnuiAB-GzKREPmeQStzs_fEKdYgLswr4cAjpbopEIhIlFDo3/exec'
DB=[]  # mock of the Google Sheet with the same rules as the real script
def dist(a1,o1,a2,o2):
    x=(o2-o1)*math.radians(1)*math.cos(math.radians((a1+a2)/2)); y=(a2-a1)*math.radians(1); return math.hypot(x,y)*6371000
def handle(body):
    d=json.loads(body)
    if d.get('action')=='gone':
        for r in DB:
            if r['id']==d['id'] and r['status']!='repaired':
                r['gone']=r.get('gone',0)+1; need=1 if r['confirmations']<=1 else 2
                if r['gone']>=need: r['status']='repaired'
                return {'ok':True}
        return {'ok':True}
    for r in DB:
        if r['status']!='repaired' and dist(d['lat'],d['lng'],r['lat'],r['lng'])<=15:
            r['confirmations']+=1; r['status']='confirmed'; r['gone']=0; r['t']=time.time(); return {'ok':True,'id':r['id']}
    r={'id':'P%04d'%(len(DB)+1),'lat':d['lat'],'lng':d['lng'],'severity':d.get('severity','medium'),'side':d.get('side','centre'),'status':'unconfirmed','confirmations':1,'t':time.time(),'note':d.get('note','')}
    DB.append(r); return {'ok':True,'id':r['id']}
def listing():
    return {'ok':True,'potholes':[{**{k:r[k] for k in ('id','lat','lng','severity','side','status','confirmations','note')},'last_seen_hours':(time.time()-r['t'])/3600} for r in DB if r['status']!='repaired']}
async def phone(b, name, lat, lng):
    ctx=await b.new_context(viewport={'width':400,'height':820}, permissions=['geolocation'], geolocation={'latitude':lat,'longitude':lng,'accuracy':8})
    pg=await ctx.new_page(); logs=[]; pg.on('pageerror', lambda e: logs.append(str(e)))
    async def rt(r):
        u=r.request.url
        if u.endswith('leaflet.min.js'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.js', content_type='application/javascript')
        elif u.endswith('leaflet.min.css'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.css', content_type='text/css')
        elif u.startswith(SERVER):
            body=json.dumps(handle(r.request.post_data) if r.request.method=='POST' else listing())
            await r.fulfill(body=body, content_type='application/json', headers={'Access-Control-Allow-Origin':'*'})
        elif u.endswith('index.html'):
            h=open('/home/claude/potholeradar/app/index.html').read().replace("if(server) setServerNote('Connected link saved","window._t={map,allPotholes,openInfo};\nif(server) setServerNote('Connected link saved")
            await r.fulfill(body=h, content_type='text/html')
        elif u.startswith('file:'): await r.continue_()
        else: await r.abort()
    await pg.route('**/*', rt)
    await pg.add_init_script("try{localStorage.setItem('pr_setup_done','true');localStorage.setItem('pr_privacy_seen','true');localStorage.setItem('pr_debug','true')}catch(e){}")
    await pg.goto('file:///home/claude/potholeradar/app/index.html'); await pg.wait_for_timeout(1500)
    pg._logs=logs; return pg
async def shared(pg):
    await pg.add_script_tag(content="window._n=_t.allPotholes().filter(p=>String(p.id).startsWith('g')).map(p=>p.id+':'+p.status+':'+p.conf).join(' ')")
    return await pg.evaluate('window._n')
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        A=await phone(b,'A',22.3200,87.3100); B=await phone(b,'B',22.3210,87.3110)
        await A.click('#tabData'); await A.wait_for_timeout(300); print('A database note:', await A.inner_text('#serverNote')); await A.click('#sheetData .x')
        # phone A adds a pothole with + at its location
        await A.click('#tabMap'); await A.wait_for_timeout(1200)
        await A.click('#tabAdd'); await A.wait_for_timeout(400); await A.click('[data-group=severity] [data-v=deep]'); await A.click('#addSave'); await A.wait_for_timeout(1500)
        print('sheet after A adds:', [(r['id'],r['status'],r['confirmations']) for r in DB])
        print('B before its next sync:', await shared(B) or '(none)')
        t0=time.time()
        for i in range(70):
            await B.wait_for_timeout(1000)
            if await shared(B): break
        print(f'B sees it after {time.time()-t0:.0f} s (auto sync):', await shared(B))
        # phone B opens the card and taps "Still here"
        await B.add_script_tag(content="_t.openInfo(_t.allPotholes().find(p=>String(p.id).startsWith('g')))"); await B.wait_for_timeout(600)
        print('B card:', (await B.inner_text('#infoTitle')).strip(), '|', await B.inner_text('#infoMeta'))
        await B.click('#infoStill'); await B.wait_for_timeout(1500)
        print('sheet after B confirms:', [(r['id'],r['status'],r['confirmations']) for r in DB])
        await A.add_script_tag(content="document.dispatchEvent(new Event('visibilitychange'))"); await A.wait_for_timeout(1500)
        print('A now shows:', await shared(A))
        # offline report on A uploads when back online
        await A.context.set_offline(True); await A.add_script_tag(content="dispatchEvent(new Event('offline'))")
        await A.context.set_geolocation({'latitude':22.3300,'longitude':87.3200,'accuracy':8}); await A.click('#tabMap'); await A.wait_for_timeout(1000)
        await A.click('#tabAdd'); await A.wait_for_timeout(400); await A.click('#addSave'); await A.wait_for_timeout(800)
        print('A offline, queue:', await A.evaluate("JSON.parse(localStorage.getItem('pr_queue')).length"), '| sheet rows:', len(DB))
        await A.context.set_offline(False); await A.add_script_tag(content="dispatchEvent(new Event('online'))"); await A.wait_for_timeout(2500)
        print('A back online, queue:', await A.evaluate("JSON.parse(localStorage.getItem('pr_queue')).length"), '| sheet rows:', len(DB))
        print('errors:', A._logs, B._logs); await b.close()
asyncio.run(main())
