import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(viewport={'width':400,'height':820}); logs=[]; n={'c':0}
        pg.on('pageerror', lambda e: logs.append(str(e)))
        async def route(r):
            u=r.request.url
            if u.endswith('leaflet.min.js'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.js', content_type='application/javascript')
            elif u.endswith('leaflet.min.css'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.css', content_type='text/css')
            elif 'cartocdn' in u: n['c']+=1; await r.fulfill(path='/home/claude/tile256.png', content_type='image/png', headers={'Access-Control-Allow-Origin':'*'})
            elif u.startswith('file:'): await r.continue_()
            else: await r.abort()
        await pg.route('**/*', route)
        await pg.add_init_script("try{localStorage.setItem('pr_setup_done','true');localStorage.setItem('pr_privacy_seen','true');localStorage.setItem('pr_debug','true')}catch(e){}")
        await pg.goto('file:///home/claude/potholeradar/app/index.html'); await pg.wait_for_timeout(8000)
        base=n['c']; await pg.click('#tabData'); await pg.wait_for_timeout(300)
        await pg.click('#wideBtn'); await pg.wait_for_timeout(300); print('note:', await pg.inner_text('#wideNote'))
        await pg.wait_for_timeout(15000); print('note after:', await pg.inner_text('#wideNote'), '| district requests:', n['c']-base, logs)
        await b.close()
asyncio.run(main())
