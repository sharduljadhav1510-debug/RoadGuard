import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(viewport={'width':400,'height':820}); logs=[]
        pg.on('pageerror', lambda e: logs.append(str(e)))
        async def rt(r):
            u=r.request.url
            if u.endswith('leaflet.min.js'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.js', content_type='application/javascript')
            elif u.endswith('leaflet.min.css'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.css', content_type='text/css')
            elif u.startswith('file:'): await r.continue_()
            else: await r.abort()
        await pg.route('**/*', rt)
        await pg.add_init_script("try{localStorage.setItem('pr_setup_done','true');localStorage.setItem('pr_privacy_seen','true');localStorage.setItem('pr_debug','true')}catch(e){}")
        await pg.goto('file:///home/claude/potholeradar/app/index.html'); await pg.wait_for_timeout(1200)
        await pg.click('#tabSet'); await pg.select_option('#simSpeed','45'); await pg.click('#simBtn')
        await pg.wait_for_timeout(40000)
        print('review open:', await pg.is_visible('#sheetDetect'), '|', await pg.inner_text('#detNote'))
        print('rows:', await pg.locator('#detList .det').count(), '| first:', (await pg.locator('#detList .det').first.inner_text()).replace('\n',' '))
        print('add button disabled (simulated only):', await pg.is_disabled('#detUpload'))
        await pg.screenshot(path='/home/claude/build/auto_sim.png'); print(logs); await b.close()
asyncio.run(main())
