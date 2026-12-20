import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(viewport={'width':400,'height':820}); logs=[]; hosts={}
        pg.on('pageerror', lambda e: logs.append(str(e)))
        async def route(r):
            u=r.request.url
            if u.endswith('leaflet.min.js'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.js', content_type='application/javascript')
            elif u.endswith('leaflet.min.css'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.css', content_type='text/css')
            elif 'openstreetmap.org/' in u or 'cartocdn' in u:
                h='carto+key' if 'key=' in u else ('carto' if 'cartocdn' in u else 'osm'); hosts[h]=hosts.get(h,0)+1
                await r.fulfill(path='/home/claude/tile256.png', content_type='image/png')
            elif u.startswith('file:'): await r.continue_()
            else: await r.abort()
        await pg.route('**/*', route)
        await pg.goto('file:///home/claude/potholeradar/app/index.html'); await pg.wait_for_timeout(2500)
        print('no key:', hosts, await pg.inner_text('#styleBtn')); hosts.clear()
        await pg.click('#styleBtn'); await pg.wait_for_timeout(400); print('settings open:', await pg.is_visible('#sheetSet'), '|', await pg.inner_text('#cartoNote'))
        await pg.fill('#cartoKey','TESTKEY123'); await pg.click('#cartoSave'); await pg.wait_for_timeout(2500)
        print('with key:', hosts, await pg.inner_text('#styleBtn'))
        print(logs); await b.close()
asyncio.run(main())
