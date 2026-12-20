import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(viewport={'width':400,'height':820}); logs=[]
        pg.on('pageerror', lambda e: logs.append(str(e)))
        async def route(r):
            u=r.request.url
            if u.endswith('leaflet.min.js'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.js', content_type='application/javascript')
            elif u.endswith('leaflet.min.css'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.css', content_type='text/css')
            elif u.startswith('file:'): await r.continue_()
            else: await r.abort()
        await pg.route('**/*', route)
        await pg.goto('file:///home/claude/preview/index.html'); await pg.wait_for_timeout(1500)
        print('total', await pg.inner_text('#stTotal')); await pg.screenshot(path='/home/claude/build/pv.png')
        await pg.click('#tabSet'); await pg.wait_for_timeout(300); await pg.click('#simBtn'); await pg.wait_for_timeout(8000)
        await pg.screenshot(path='/home/claude/build/pv_ride.png'); print(logs)
        await b.close()
asyncio.run(main())
