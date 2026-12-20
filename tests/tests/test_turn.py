import asyncio, json, math
from playwright.async_api import async_playwright
SERVER='https://script.google.com/macros/s/TEST/exec'
LAT0,LNG0=18.5000,73.8500
m2lat=lambda m: m/110540; m2lng=lambda m: m/(111320*math.cos(math.radians(LAT0)))
corner=(LAT0+m2lat(300),LNG0)
A=(corner[0], corner[1]+m2lng(70))      # on the new road, 70 m after the turn
B=(corner[0]+m2lat(40), corner[1])      # straight ahead on the old road, 40 m past the corner
db=[{"id":"A","lat":A[0],"lng":A[1],"severity":"deep","side":"left","status":"confirmed","confirmations":3,"last_seen_hours":2,"note":""},
    {"id":"B","lat":B[0],"lng":B[1],"severity":"deep","side":"left","status":"confirmed","confirmations":3,"last_seen_hours":2,"note":""}]
def route(step=8.3):
    pts=[(LAT0+m2lat(d),LNG0) for d in range(0,300,int(step))]
    pts+=[(corner[0],corner[1]+m2lng(d)) for d in range(0,250,int(step))]
    return pts
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); ctx=await b.new_context(viewport={'width':400,'height':820}, permissions=['geolocation'], geolocation={'latitude':LAT0,'longitude':LNG0,'accuracy':6})
        pg=await ctx.new_page(); logs=[]
        pg.on('pageerror', lambda e: logs.append(str(e)))
        async def rt(r):
            u=r.request.url
            if u.endswith('leaflet.min.js'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.js', content_type='application/javascript')
            elif u.endswith('leaflet.min.css'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.css', content_type='text/css')
            elif u.startswith(SERVER): await r.fulfill(body=json.dumps({"ok":True,"potholes":db}), content_type='application/json', headers={'Access-Control-Allow-Origin':'*'})
            elif u.startswith('file:'): await r.continue_()
            else: await r.abort()
        await pg.route('**/*', rt)
        await pg.add_init_script("try{localStorage.setItem('pr_setup_done','true');localStorage.setItem('pr_privacy_seen','true');localStorage.setItem('pr_debug','true')}catch(e){}")
        await pg.goto('file:///home/claude/potholeradar/app/index.html'); await pg.wait_for_timeout(1500)
        await pg.click('#tabData'); await pg.click('#sheetData details summary'); await pg.fill('#serverUrl', SERVER); await pg.click('#serverSave'); await pg.wait_for_timeout(1200); await pg.click('#sheetData .x')
        await pg.click('#tabRide'); await pg.wait_for_timeout(500)
        last=None; events=[]
        for i,(la,lo) in enumerate(route()):
            j=((i*37)%7-3)*0.000008
            await ctx.set_geolocation({'latitude':la+j,'longitude':lo-j,'accuracy':6+(i%4)}); await pg.wait_for_timeout(1000)
            vis=await pg.is_visible('#alert'); t=(await pg.inner_text('#alertTitle'))+' | '+(await pg.inner_text('#alertSub')) if vis else None
            phase='before turn' if i < 300//8 else 'after turn'
            if t!=last: events.append(f"{i:3d}s {phase:11s} {'SHOW '+t if t else 'alert hidden'}"); last=t
        print('\n'.join(events)); print(logs); await b.close()
asyncio.run(main())
