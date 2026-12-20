import asyncio, json, re
from playwright.async_api import async_playwright
SERVER='https://script.google.com/macros/s/TEST/exec'
db=[{"id":"P0001","lat":18.5230,"lng":73.8570,"severity":"deep","side":"left","status":"confirmed","confirmations":3,"last_seen_hours":2,"note":"near bus stop"}]
posts=[]
seen=[]
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={'width':400,'height':820}, geolocation={'latitude':18.5210,'longitude':73.8570}, permissions=['geolocation'], has_touch=True)
        pg = await ctx.new_page(); logs=[]
        pg.on('pageerror', lambda e: logs.append(f'PAGEERROR: {e}'))
        async def route(r):
            u=r.request.url
            if u.endswith('leaflet.min.js'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.js', content_type='application/javascript')
            elif u.endswith('leaflet.min.css'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.css', content_type='text/css')
            elif 'cartocdn' in u or 'tile.openstreetmap.org' in u:
                seen.append('osm' if 'openstreetmap' in u else 'carto')
                await r.fulfill(path='/home/claude/tile256.png', content_type='image/png', headers={'Access-Control-Allow-Origin':'*'})
            elif False: await r.fulfill(path='/home/claude/tile256.png', content_type='image/png', headers={'Access-Control-Allow-Origin':'*'})
            elif 'nominatim' in u: await r.fulfill(body=json.dumps([{"lat":"18.5308","lon":"73.8475","display_name":"Shivajinagar, Pune, Maharashtra, India"}]), content_type='application/json', headers={'Access-Control-Allow-Origin':'*'})
            elif u.startswith(SERVER):
                if r.request.method=='POST': posts.append(json.loads(r.request.post_data)); await r.fulfill(body='{"ok":true}', content_type='application/json', headers={'Access-Control-Allow-Origin':'*'})
                else: await r.fulfill(body=json.dumps({"ok":True,"potholes":db}), content_type='application/json', headers={'Access-Control-Allow-Origin':'*'})
            elif u.startswith('file:'): await r.continue_()
            else: await r.abort()
        await pg.route('**/*', route)
        await pg.goto('file:///home/claude/potholeradar/app/index.html'); await pg.wait_for_timeout(1500)
        await pg.click('#tabData'); await pg.fill('#serverUrl', SERVER); await pg.click('#serverSave'); await pg.wait_for_timeout(1200); await pg.click('#sheetData .x'); await pg.wait_for_timeout(400)
        # search
        await pg.fill('#q','Shivajinagar'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(800)
        print('results:', await pg.inner_text('#results'))
        await pg.screenshot(path='/home/claude/potholeradar/m_search.png')
        await pg.click('#results button'); await pg.wait_for_timeout(800)
        # tap pothole marker -> info card
        pt = await pg.evaluate("(()=>{const m=window.__m;})()")
        await pg.click('#tabMap'); await pg.wait_for_timeout(3000)
        print('blue dot box:', await pg.evaluate("(()=>{const c=document.querySelector('.leaflet-marker-pane svg'); const r=c&&c.getBoundingClientRect(); return r?[Math.round(r.x),Math.round(r.y)]:null})()"))
        print('blue dot present:', await pg.evaluate("!!document.querySelector('.leaflet-marker-pane svg circle[fill=\"#1a73e8\"]')"))
        xy = await pg.evaluate("""(()=>{ const c=document.querySelector('#map'); return null })()""")
        # find marker pixel via leaflet internals: find canvas path by projecting
        pos = await pg.evaluate("""(()=>{ for(const k in window){ } return null })()""")
        await pg.screenshot(path='/home/claude/potholeradar/m_me.png')
        # long-press -> contextmenu
        await pg.mouse.click(200,180); await pg.wait_for_timeout(600)
        print('info open:', await pg.evaluate("document.getElementById('sheetInfo').classList.contains('open')"), '|', await pg.inner_text('#infoTitle'), '|', await pg.inner_text('#infoMeta'), '| dist', await pg.inner_text('#infoDist'))
        await pg.screenshot(path='/home/claude/potholeradar/m_info.png')
        await pg.click('#infoStill'); await pg.wait_for_timeout(800); print('confirm posts:', len(posts))
        await pg.click('#sheetInfo .x'); await pg.wait_for_timeout(400)
        await pg.mouse.click(200,560, button='right')
        await pg.wait_for_timeout(500)
        print('add sheet open:', await pg.evaluate("document.getElementById('sheetAdd').classList.contains('open')"), '|', await pg.inner_text('#addWhere'))
        await pg.screenshot(path='/home/claude/potholeradar/m_longpress.png')
        n=len(seen); await pg.click('#sheetAdd .x'); await pg.wait_for_timeout(300); await pg.click('#styleBtn'); await pg.wait_for_timeout(1500)
        print('style button now:', await pg.inner_text('#styleBtn'), '| osm tiles after switch:', seen[n:].count('osm'))
        print('\n'.join(logs[:5]))
        await b.close()
asyncio.run(main())
