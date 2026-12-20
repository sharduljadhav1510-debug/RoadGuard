import asyncio
from playwright.async_api import async_playwright
CASES={'Android, all fine':"navigator.vibrate=()=>true;speechSynthesis.speak=u=>{setTimeout(()=>{u.onstart&&u.onstart();u.onend&&u.onend()},100)};",
       'iPhone (no vibration API)':"Object.defineProperty(navigator,'vibrate',{value:undefined});Object.defineProperty(navigator,'userAgent',{value:'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X)'});speechSynthesis.speak=u=>{setTimeout(()=>{u.onstart&&u.onstart();u.onend&&u.onend()},100)};",
       'Android, voice engine silent':"navigator.vibrate=()=>true;speechSynthesis.speak=u=>{};"}
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        for name,js in CASES.items():
            pg=await b.new_page(); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
            await pg.add_init_script("delete Navigator.prototype.vibrate;"+js+"localStorage.setItem('pr_setup_done','true');localStorage.setItem('pr_privacy_seen','true');localStorage.setItem('pr_debug','true');")
            async def rt(r):
                u=r.request.url
                if u.endswith('leaflet.min.js'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.js', content_type='application/javascript')
                elif u.endswith('leaflet.min.css'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.css', content_type='text/css')
                elif u.startswith('file:'): await r.continue_()
                else: await r.abort()
            await pg.route('**/*', rt)
            await pg.goto('file:///home/claude/potholeradar/app/index.html'); await pg.wait_for_timeout(1500)
            await pg.click('#tabSet'); await pg.wait_for_timeout(400); await pg.click('#alertTest'); await pg.wait_for_timeout(4600)
            print('==', name, '\n ', (await pg.inner_text('#alertDiag')).replace('\n\n','\n  '), '| errors', errs)
            await pg.close()
        await b.close()
asyncio.run(main())
