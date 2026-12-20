import asyncio, re
from playwright.async_api import async_playwright
fetched=[]
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={'width':400,'height':820}, geolocation={'latitude':18.5210,'longitude':73.8570}, permissions=['geolocation'])
        pg = await ctx.new_page(); logs=[]
        pg.on('pageerror', lambda e: logs.append(f'PAGEERROR: {e}'))
        async def route(r):
            u=r.request.url
            if u.endswith('leaflet.min.js'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.js', content_type='application/javascript')
            elif u.endswith('leaflet.min.css'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.css', content_type='text/css')
            elif 'cartocdn' in u:
                fetched.append(u)
                z=int(re.search(r'voyager/(\d+)/',u).group(1))
                if z<=15: await r.fulfill(path='/home/claude/tile256.png', content_type='image/png', headers={'Access-Control-Allow-Origin':'*'})
                else: await r.abort()
            elif u.startswith('file:'): await r.continue_()
            else: await r.abort()
        await pg.route('**/*', route)
        await pg.goto('file:///home/claude/potholeradar/app/index.html'); await pg.wait_for_timeout(6500)
        zoom_tiles=[u for u in fetched]
        print('tiles requested after start (incl. quiet offline save):', len(zoom_tiles))
        print('zoom levels requested:', sorted(set(int(re.search(r'voyager/(\d+)/',u).group(1)) for u in zoom_tiles)))
        # zoom in to 18 where tiles are missing -> should show enlarged tiles, not blank
        await pg.evaluate("document.querySelector('#empty').style.display='none'")
        await pg.mouse.dblclick(200,380); await pg.wait_for_timeout(600)
        for _ in range(3): await pg.mouse.dblclick(200,380); await pg.wait_for_timeout(600)
        await pg.wait_for_timeout(1500)
        await pg.screenshot(path='/home/claude/potholeradar/offline_zoom.png')
        print('\n'.join(logs[:5]))
        await b.close()
asyncio.run(main())
