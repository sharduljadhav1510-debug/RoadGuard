import asyncio, json, math
from playwright.async_api import async_playwright
SERVER='https://script.google.com/macros/s/AKfycbyBEEFcLZCeoH-sYj1QHnuiAB-GzKREPmeQStzs_fEKdYgLswr4cAjpbopEIhIlFDo3/exec'
LAT0,LNG0=22.3000,87.3000
m2lat=lambda m: m/110540
# the user's scenario: 20 m/s, deep at 80 m, medium at 120 m (plus a lone small one far ahead)
db=[{"id":"D","lat":LAT0+m2lat(80+40),"lng":LNG0,"severity":"deep","side":"centre","status":"confirmed","confirmations":2,"last_seen_hours":1,"note":""},
    {"id":"M","lat":LAT0+m2lat(120+40),"lng":LNG0,"severity":"medium","side":"left","status":"confirmed","confirmations":2,"last_seen_hours":1,"note":""},
    {"id":"S","lat":LAT0+m2lat(600),"lng":LNG0,"severity":"deep","side":"right","status":"confirmed","confirmations":2,"last_seen_hours":1,"note":""}]
async def run(style):
    async with async_playwright() as p:
        b=await p.chromium.launch(); ctx=await b.new_context(viewport={'width':400,'height':820}, permissions=['geolocation'], geolocation={'latitude':LAT0,'longitude':LNG0,'accuracy':5})
        pg=await ctx.new_page(); logs=[]; pg.on('pageerror', lambda e: logs.append(str(e)))
        await pg.add_init_script("window.__said=[];speechSynthesis.speak=u=>__said.push([Math.round(performance.now()), u.text, u.pitch, u.rate]);speechSynthesis.cancel=()=>__said.push(['CANCEL']);localStorage.setItem('pr_setup_done','true');localStorage.setItem('pr_privacy_seen','true');localStorage.setItem('pr_debug','true');localStorage.setItem('pr_hist','false')")
        async def rt(r):
            u=r.request.url
            if u.endswith('leaflet.min.js'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.js', content_type='application/javascript')
            elif u.endswith('leaflet.min.css'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.css', content_type='text/css')
            elif u.startswith(SERVER): await r.fulfill(body=json.dumps({"ok":True,"potholes":db}), content_type='application/json', headers={'Access-Control-Allow-Origin':'*'})
            elif u.startswith('file:'): await r.continue_()
            else: await r.abort()
        await pg.route('**/*', rt)
        await pg.goto('file:///home/claude/potholeradar/app/index.html'); await pg.wait_for_timeout(2500)
        await pg.click('#tabSet'); await pg.select_option('#vStyle', style); await pg.wait_for_timeout(200); await pg.keyboard.press('Escape')
        await pg.click('#tabRide'); await pg.wait_for_timeout(300)
        d=0; seen=[]
        for sec in range(30):
            await ctx.set_geolocation({'latitude':LAT0+m2lat(d),'longitude':LNG0,'accuracy':5}); await pg.wait_for_timeout(1000)
            if await pg.is_visible('#alert'):
                t=(await pg.inner_text('#alertTitle'))+' | '+(await pg.inner_text('#alertSub'))
                if not seen or seen[-1][1]!=t: seen.append((sec,t))
            d+=20 if sec>=2 else 0
        print(f'== style {style}')
        for s_,t in seen: print(f'  card @{s_}s: {t}')
        for x in await pg.evaluate('__said'): print('  voice:', x)
        print('  errors:', logs); await b.close()
async def main():
    for st in ['en-firm','hi-friend']: await run(st)
asyncio.run(main())
