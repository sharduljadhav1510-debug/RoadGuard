import asyncio
from playwright.async_api import async_playwright
JS_DRAWN=open('/home/claude/test_sw2.py').read().split('JS_DRAWN="""')[1].split('"""')[0]
async def view(pg, lat, lng, z):
    await pg.add_script_tag(content=f"_t.map.setView([{lat},{lng}],{z},{{animate:false}})"); await pg.wait_for_timeout(2500)
    return await pg.evaluate(JS_DRAWN)
cnt="(async()=>{const o={};for(const n of await caches.keys()){o[n]=(await (await caches.open(n)).keys()).length};return JSON.stringify(o)})()"
PUNE=(18.5204,73.8567)
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); ctx=await b.new_context(viewport={'width':400,'height':820}, device_scale_factor=2, permissions=['geolocation'], geolocation={'latitude':PUNE[0],'longitude':PUNE[1],'accuracy':10}); logs=[]
        pg=await ctx.new_page(); pg.on('pageerror', lambda e: logs.append(str(e)))
        await pg.goto('http://localhost:8123/index.html'); await pg.wait_for_timeout(2500)
        print('first start: setup shown =', await pg.evaluate("document.getElementById('sheetSetup').classList.contains('open')"))
        await pg.screenshot(path='/home/claude/build/setup1.png')
        await pg.click('#homeHere'); await pg.wait_for_timeout(1500)
        print('picked:', await pg.inner_text('#homeChosen'), '|', await pg.inner_text('#homeSizeNote'))
        await pg.click('[data-group=homeSize] [data-v=district]'); await pg.wait_for_timeout(200); print('district size note:', await pg.inner_text('#homeSizeNote'))
        await pg.click('[data-group=homeSize] [data-v=town]'); await pg.wait_for_timeout(200)
        await pg.screenshot(path='/home/claude/build/setup2.png')
        await pg.click('#homeGo'); await pg.wait_for_timeout(500)
        for i in range(90):
            await pg.wait_for_timeout(1000)
            w=await pg.evaluate("localStorage.getItem('pr_offline_wide')")
            if w: break
        print('saved:', w); print('caches:', await pg.evaluate(cnt))
        await pg.click('#tabData'); await pg.wait_for_timeout(300)
        print('Data/My area:', await pg.inner_text('#homeNote')); print('offline note:', await pg.inner_text('#wideNote'))
        await ctx.set_offline(True); await pg.reload(); await pg.wait_for_timeout(3500)
        print('OFFLINE reopen: setup shown again =', await pg.evaluate("document.getElementById('sheetSetup').classList.contains('open')"))
        print('OFFLINE Pune centre z16:', await view(pg,PUNE[0],PUNE[1],16))
        print('OFFLINE Pune 8 km away z15:', await view(pg,PUNE[0]+0.07,PUNE[1]+0.02,15))
        print('OFFLINE Pune z13 whole town:', await view(pg,PUNE[0],PUNE[1],13))
        await pg.screenshot(path='/home/claude/build/setup_offline.png')
        print('errors:', logs); await b.close()
asyncio.run(main())
