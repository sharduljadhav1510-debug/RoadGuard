import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page()
        await pg.add_init_script("window.__buzz=[];navigator.vibrate=x=>{__buzz.push(JSON.stringify(x));return true};speechSynthesis.speak=()=>{};localStorage.setItem('pr_setup_done','true');localStorage.setItem('pr_privacy_seen','true');")
        async def rt(r):
            u=r.request.url
            if u.endswith('leaflet.min.js'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.js', content_type='application/javascript')
            elif u.endswith('leaflet.min.css'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.css', content_type='text/css')
            elif u.startswith('file:'): await r.continue_()
            else: await r.abort()
        await pg.route('**/*', rt)
        await pg.goto('file:///home/claude/potholeradar/app/index.html'); await pg.wait_for_timeout(1500)
        await pg.evaluate("document.getElementById('simSpeed').value='45';document.getElementById('simBtn').click()")
        for i in range(90):
            await pg.wait_for_timeout(1000)
            if 'Simulated' not in await pg.inner_text('#modePill'): break
        bz=await pg.evaluate('__buzz')
        print('stretch warnings:', bz.count('[1000,200,1000,200,1000]'), '| per-pothole reminder buzzes:', bz.count('[200,100,200]'), '| all buzzes:', len(bz))
        await b.close()
asyncio.run(main())
