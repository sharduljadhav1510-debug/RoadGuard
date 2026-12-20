import asyncio, json
from playwright.async_api import async_playwright
SERVER='https://script.google.com/macros/s/AKfycbyBEEFcLZCeoH-sYj1QHnuiAB-GzKREPmeQStzs_fEKdYgLswr4cAjpbopEIhIlFDo3/exec'
LAT0,LNG0=22.3000,87.3000
m2lat=lambda m: m/110540
# three potholes 90 m apart (too far apart to be one "pair" sentence), rider at 12 m/s (43 km/h)
db=[{"id":f"X{i}","lat":LAT0+m2lat(250+90*i),"lng":LNG0,"severity":["deep","medium","deep"][i],"side":"centre","status":"confirmed","confirmations":2,"last_seen_hours":1,"note":""} for i in range(3)]
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); ctx=await b.new_context(viewport={'width':400,'height':820}, permissions=['geolocation'], geolocation={'latitude':LAT0,'longitude':LNG0,'accuracy':5})
        pg=await ctx.new_page(); logs=[]; pg.on('pageerror', lambda e: logs.append(str(e)))
        await pg.add_init_script("window.__said=[];window.__buzz=[];speechSynthesis.speak=u=>__said.push([Math.round(performance.now()/1000), u.text]);navigator.vibrate=p=>{__buzz.push([Math.round(performance.now()/1000),JSON.stringify(p)]);return true};localStorage.setItem('pr_setup_done','true');localStorage.setItem('pr_privacy_seen','true');localStorage.setItem('pr_debug','true');localStorage.setItem('pr_hist','false')")
        async def rt(r):
            u=r.request.url
            if u.endswith('leaflet.min.js'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.js', content_type='application/javascript')
            elif u.endswith('leaflet.min.css'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.css', content_type='text/css')
            elif u.startswith(SERVER): await r.fulfill(body=json.dumps({"ok":True,"potholes":db}), content_type='application/json', headers={'Access-Control-Allow-Origin':'*'})
            elif u.startswith('file:'): await r.continue_()
            else: await r.abort()
        await pg.route('**/*', rt)
        await pg.goto('file:///home/claude/potholeradar/app/index.html'); await pg.wait_for_timeout(2500)
        await pg.click('#tabRide'); await pg.wait_for_timeout(300)
        d=0; cards=[]
        for sec in range(45):
            await ctx.set_geolocation({'latitude':LAT0+m2lat(d),'longitude':LNG0,'accuracy':5}); await pg.wait_for_timeout(1000)
            if await pg.is_visible('#alert'):
                t=await pg.inner_text('#alertTitle')
                if not cards or cards[-1][1]!=t: cards.append((sec,t))
            d+=12 if sec>=2 else 0
        said=await pg.evaluate('__said'); buzz=[x for x in await pg.evaluate('__buzz') if x[1]!='80']
        print('cards :', cards); print('voice :', said); print('buzzes:', buzz); print('errors:', logs)
        await b.close()
asyncio.run(main())
