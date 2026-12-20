import asyncio, json, sys
from playwright.async_api import async_playwright
HOME=json.loads(sys.argv[1]) if len(sys.argv)>1 else None
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        ctx=await b.new_context(viewport={'width':393,'height':851}, user_agent='Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36', has_touch=True, is_mobile=True)
        pg=await ctx.new_page(); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
        init="window.__said=[];window.__buzz=[];speechSynthesis.speak=u=>__said.push([Math.round(performance.now()/1000),u.text]);navigator.vibrate=p=>{__buzz.push([Math.round(performance.now()/1000),JSON.stringify(p)]);return true};localStorage.setItem('pr_setup_done','true');localStorage.setItem('pr_privacy_seen','true');localStorage.setItem('pr_debug','true');"
        if HOME: init+=f"localStorage.setItem('pr_centre2',JSON.stringify({json.dumps(HOME)}));localStorage.setItem('pr_hist','false');"
        await pg.add_init_script(init)
        async def rt(r):
            u=r.request.url
            if u.endswith('leaflet.min.js'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.js', content_type='application/javascript')
            elif u.endswith('leaflet.min.css'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.css', content_type='text/css')
            elif u.startswith('file:'): await r.continue_()
            else: await r.abort()
        await pg.route('**/*', rt)
        await pg.goto('file:///home/claude/potholeradar/app/index.html'); await pg.wait_for_timeout(2000)
        await pg.evaluate("document.getElementById('simSpeed').value=60;document.getElementById('simSpeed').dispatchEvent(new Event('input'))")
        await pg.evaluate("document.getElementById('simBtn').click()")
        titles=[]
        for i in range(70):
            await pg.wait_for_timeout(1000)
            if await pg.is_visible('#alert'):
                t=await pg.inner_text('#alertTitle')
                if not titles or titles[-1]!=t: titles.append(t)
            if 'Simulated' not in await pg.inner_text('#modePill'): break
        print('meta  :', await pg.inner_text('#rideMeta'))
        print('cards :', titles); print('voice :', await pg.evaluate('__said')); print('buzz  :', len(await pg.evaluate('__buzz')), 'errors:', errs)
        await b.close()
asyncio.run(main())
