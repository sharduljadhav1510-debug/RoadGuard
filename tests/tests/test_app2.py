import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={'width':400,'height':820}, geolocation={'latitude':18.5210,'longitude':73.8570}, permissions=['geolocation'])
        pg = await ctx.new_page()
        logs=[]
        pg.on('pageerror', lambda e: logs.append(f'PAGEERROR: {e}'))
        pg.on('console', lambda m: logs.append(f'{m.type}: {m.text}') if 'ERR_' not in m.text else None)
        async def route(r):
            u=r.request.url
            if u.endswith('leaflet.min.js'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.js', content_type='application/javascript')
            elif u.endswith('leaflet.min.css'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.css', content_type='text/css')
            elif u.startswith('file:'): await r.continue_()
            else: await r.abort()
        await pg.route('**/*', route)
        await pg.goto('file:///home/claude/potholeradar/app/index.html')
        await pg.wait_for_timeout(1500)
        await pg.screenshot(path='/home/claude/potholeradar/app_home.png')
        # add a pothole
        await pg.click('#fab'); await pg.wait_for_timeout(800)
        await pg.click('.chips[data-group=severity] [data-v=deep]')
        await pg.screenshot(path='/home/claude/potholeradar/app_add.png')
        await pg.click('#addSave'); await pg.wait_for_timeout(500)
        print('mine:', await pg.inner_text('#mineNote'))
        # simulated ride
        await pg.click('#tabSet'); await pg.wait_for_timeout(500)
        await pg.select_option('#simSpeed','45')
        await pg.click('#simBtn')
        await pg.wait_for_timeout(9500)
        await pg.screenshot(path='/home/claude/potholeradar/app_ride.png')
        await pg.wait_for_timeout(25000)
        print('ride dist:', await pg.inner_text('#rideDist'), '| next:', await pg.inner_text('#rideNext'))
        await pg.click('#rideStop'); await pg.wait_for_timeout(300)
        print('meta:', await pg.inner_text('#rideMeta'))
        print('\n'.join(logs[:15]))
        await b.close()
asyncio.run(main())
