import asyncio, sys
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={'width':420,'height':860})
        logs=[]
        pg.on('console', lambda m: logs.append(f'{m.type}: {m.text}'))
        pg.on('pageerror', lambda e: logs.append(f'PAGEERROR: {e}'))
        async def route(r):
            u=r.request.url
            if u.endswith('leaflet.min.js'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.js', content_type='application/javascript')
            elif u.endswith('leaflet.min.css'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.css', content_type='text/css')
            elif u.startswith('file:'): await r.continue_()
            else: await r.abort()
        await pg.route('**/*', route)
        await pg.goto('file:///home/claude/potholeradar/index.html')
        await pg.wait_for_timeout(2500)
        await pg.select_option('#simSpeed','45')
        await pg.click('#simBtn')
        await pg.wait_for_timeout(9000)
        await pg.screenshot(path='/home/claude/potholeradar/shot1.png')
        await pg.wait_for_timeout(25000)
        await pg.screenshot(path='/home/claude/potholeradar/shot2.png')
        print('alerts', await pg.inner_text('#nAlerts'), 'lead', await pg.inner_text('#lead'), 'mode', await pg.inner_text('#modeLabel'))
        print('\n'.join(logs[:20]))
        await b.close()
asyncio.run(main())
