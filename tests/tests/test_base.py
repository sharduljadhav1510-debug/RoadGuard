import asyncio, json
from playwright.async_api import async_playwright
SERVER='https://script.google.com/macros/s/TEST/exec'
db=[{"id":"P0001","lat":13.0250,"lng":77.6200,"severity":"deep","side":"left","status":"confirmed","confirmations":3,"last_seen_hours":2,"note":"team report"}]
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={'width':400,'height':820}, geolocation={'latitude':13.02,'longitude':77.615}, permissions=['geolocation'])
        pg = await ctx.new_page(); logs=[]
        pg.on('pageerror', lambda e: logs.append(f'PAGEERROR: {e}'))
        async def route(r):
            u=r.request.url
            if u.endswith('leaflet.min.js'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.js', content_type='application/javascript')
            elif u.endswith('leaflet.min.css'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.css', content_type='text/css')
            elif 'cartocdn' in u or 'openstreetmap' in u: await r.fulfill(path='/home/claude/tile256.png', content_type='image/png')
            elif u.startswith(SERVER): await r.fulfill(body=json.dumps({"ok":True,"potholes":db}), content_type='application/json', headers={'Access-Control-Allow-Origin':'*'})
            elif u.endswith('index.html'):
                h=open('/home/claude/potholeradar/app/index.html').read().replace("if(server) setServerNote('Connected link saved","window._t={map,openInfo,HIST,zone};\nif(server) setServerNote('Connected link saved")
                await r.fulfill(body=h, content_type='text/html')
            elif u.startswith('file:'): await r.continue_()
            else: await r.abort()
        await pg.route('**/*', route)
        await pg.goto('file:///home/claude/potholeradar/app/index.html'); await pg.wait_for_timeout(1500)
        print('total', await pg.inner_text('#stTotal'), 'confirmed', await pg.inner_text('#stConf'), '| empty', await pg.is_visible('#empty'))
        await pg.add_script_tag(content="window._c=[_t.map.getCenter().lat.toFixed(3), _t.map.getCenter().lng.toFixed(3)]; _t.map.fitBounds(_t.zone.getBounds());"); print('centre', await pg.evaluate('window._c')); await pg.wait_for_timeout(600)
        await pg.screenshot(path='/home/claude/build/base_map.png')
        await pg.add_script_tag(content="_t.openInfo(_t.HIST[5])"); await pg.wait_for_timeout(400)
        print('info:', await pg.inner_text('#infoTitle'), '|', await pg.inner_text('#infoMeta'), '|', await pg.inner_text('#infoNote'))
        await pg.screenshot(path='/home/claude/build/base_info.png'); await pg.click('#sheetInfo .x')
        await pg.click('#tabData'); await pg.wait_for_timeout(300)
        print('dataNote:', await pg.inner_text('#dataNote'))
        await pg.fill('#serverUrl', SERVER); await pg.click('#serverSave'); await pg.wait_for_timeout(1200)
        print('after sheet:', await pg.inner_text('#serverNote'), 'total', await pg.inner_text('#stTotal'))
        await pg.click('#histBtn'); await pg.wait_for_timeout(300); print('hidden -> total', await pg.inner_text('#stTotal'), await pg.inner_text('#histBtn'))
        await pg.click('#histBtn'); await pg.wait_for_timeout(300); print('shown -> total', await pg.inner_text('#stTotal'))
        await pg.click('#sheetData .x'); await pg.wait_for_timeout(300)
        await pg.click('#tabSet'); await pg.wait_for_timeout(300); await pg.select_option('#simSpeed','30'); await pg.click('#simBtn')
        await pg.wait_for_timeout(14000); await pg.screenshot(path='/home/claude/build/base_ride.png')
        await pg.wait_for_timeout(45000)
        print('ride meta:', await pg.inner_text('#rideMeta'))
        print('\n'.join(logs[:10]))
        await b.close()
asyncio.run(main())
