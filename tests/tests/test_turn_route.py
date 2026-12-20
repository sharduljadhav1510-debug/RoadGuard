import asyncio, json, math
from playwright.async_api import async_playwright
# Kharagpur area, no BBMP. Route: 400 m north, then turn right (east) 400 m.
# Pothole X: 120 m further north past the turn (NOT on route) -> must NOT warn with a route.
# Pothole Y: 200 m along the east leg (on route) -> must warn.
LAT0,LNG0=22.3149,87.3105; k=math.cos(math.radians(LAT0))*111320
P=lambda e,n:[LNG0+e/k, LAT0+n/110540]
coords=[P(0,0),P(0,200),P(0,400),P(200,400),P(400,400)]
pot=[{"id":"X","lat":P(0,470)[1],"lng":P(0,470)[0],"severity":"deep","side":"centre","status":"confirmed","confirmations":2,"last_seen_hours":1,"note":""},
     {"id":"Y","lat":P(200,402)[1],"lng":P(200,402)[0],"severity":"deep","side":"centre","status":"confirmed","confirmations":2,"last_seen_hours":1,"note":""}]
SERVER='https://script.google.com/macros/s/AKfycbyBEEFcLZCeoH-sYj1QHnuiAB-GzKREPmeQStzs_fEKdYgLswr4cAjpbopEIhIlFDo3/exec'
async def run(with_route):
    async with async_playwright() as p:
        b=await p.chromium.launch(); ctx=await b.new_context(viewport={'width':393,'height':851}, permissions=['geolocation'], geolocation={'latitude':LAT0,'longitude':LNG0,'accuracy':5})
        pg=await ctx.new_page(); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
        await pg.add_init_script(f"window.__said=[];speechSynthesis.speak=u=>__said.push(u.text);navigator.vibrate=()=>true;localStorage.setItem('pr_setup_done','true');localStorage.setItem('pr_privacy_seen','true');localStorage.setItem('pr_debug','true');localStorage.setItem('pr_hist','false');localStorage.setItem('pr_centre2',JSON.stringify({{lat:{LAT0},lng:{LNG0}}}));")
        resp={'code':'Ok','routes':[{'geometry':{'coordinates':coords},'distance':800,'duration':100,'legs':[{'steps':[{'maneuver':{'type':'depart','location':coords[0]},'name':''},{'maneuver':{'type':'turn','modifier':'right','location':coords[2]},'name':'Station Rd'},{'maneuver':{'type':'arrive','location':coords[-1]},'name':''}]}]}]}
        async def rt(r):
            u=r.request.url
            if u.endswith('leaflet.min.js'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.js', content_type='application/javascript')
            elif u.endswith('leaflet.min.css'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.css', content_type='text/css')
            elif u.startswith(SERVER): await r.fulfill(json={'ok':True,'potholes':pot}, headers={'Access-Control-Allow-Origin':'*'})
            elif 'photon' in u: await r.fulfill(json={'features':[{'geometry':{'coordinates':coords[-1]},'properties':{'name':'Market','countrycode':'IN'}}]}, headers={'Access-Control-Allow-Origin':'*'})
            elif 'osrm' in u: await r.fulfill(json=resp, headers={'Access-Control-Allow-Origin':'*'})
            elif u.startswith('file:'): await r.continue_()
            else: await r.abort()
        await pg.route('**/*', rt)
        await pg.goto('file:///home/claude/potholeradar/app/index.html'); await pg.wait_for_timeout(2500)
        if with_route:
            await pg.fill('#q','Market'); await pg.wait_for_timeout(800); await pg.click('#results button[data-i="0"]'); await pg.wait_for_timeout(400)
            await pg.click("#plDir"); await pg.wait_for_timeout(1500); await pg.click("#rtGo"); await pg.wait_for_timeout(300)
        else:
            await pg.click('#tabRide'); await pg.wait_for_timeout(300)
        # ride the L at 10 m/s with GPS fixes every second
        path=[(0,n) for n in range(0,401,10)]+[(e,400) for e in range(10,401,10)]
        seen=set()
        for e,n in path:
            await ctx.set_geolocation({'latitude':P(e,n)[1],'longitude':P(e,n)[0],'accuracy':5}); await pg.wait_for_timeout(1000)
            seen|=set(await pg.evaluate("[...__rg.alerted.keys()]"))
        warned=sorted(seen)
        print(('WITH route   ' if with_route else 'WITHOUT route'), 'warned about:', warned, '| spoken:', await pg.evaluate('__said'), '| errors:', errs)
        await b.close()
async def main(): await run(False); await run(True)
asyncio.run(main())
