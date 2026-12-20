import asyncio
from playwright.async_api import async_playwright
JS_DRAWN=open('/home/claude/test_sw2.py').read().split('JS_DRAWN="""')[1].split('"""')[0]
async def view(pg, lat, lng, z):
    await pg.add_script_tag(content=f"_t.map.setView([{lat},{lng}],{z},{{animate:false}})"); await pg.wait_for_timeout(2500)
    return await pg.evaluate(JS_DRAWN)
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); ctx=await b.new_context(viewport={'width':400,'height':800}); logs=[]
        pg=await ctx.new_page(); pg.on('pageerror', lambda e: logs.append(str(e)))
        await pg.goto('http://localhost:8123/index.html'); await pg.wait_for_timeout(3000); await pg.reload(); await pg.wait_for_timeout(6000)
        await pg.click('#tabData'); await pg.wait_for_timeout(300)
        await pg.click('#wideBtn'); print('1st tap:', await pg.inner_text('#wideBtn'), '|', await pg.inner_text('#wideNote'))
        await pg.click('#wideBtn'); await pg.wait_for_timeout(700); print('2nd tap:', await pg.inner_text('#wideBtn'), '|', await pg.inner_text('#wideNote'))
        # test cancel on a second run later; first let it finish
        for i in range(60):
            await pg.wait_for_timeout(1000)
            t=await pg.inner_text('#wideNote')
            if 'saved on' in t or 'Stopped' in t: break
        print('done:', t, '| btn:', await pg.inner_text('#wideBtn'))
        print('pieces stored:', await pg.evaluate("caches.open('pr-tiles-v3').then(c=>c.keys()).then(k=>k.length)"))
        await pg.click('#sheetData .x')
        await ctx.set_offline(True); await pg.reload(); await pg.wait_for_timeout(3500)
        print('OFFLINE district edge (20 km north-east) z13:', await view(pg,13.15,77.75,13))
        print('OFFLINE district z14:', await view(pg,12.90,77.50,14))
        print('OFFLINE district z16 (enlarged from 14):', await view(pg,12.90,77.50,16))
        await ctx.set_offline(False)
        # cancel test
        await pg.reload(); await pg.wait_for_timeout(3000)
        await pg.evaluate("caches.delete('pr-tiles-v3')")
        await pg.click('#tabData'); await pg.wait_for_timeout(300); await pg.click('#wideBtn'); await pg.click('#wideBtn'); await pg.wait_for_timeout(400)
        await pg.click('#wideBtn'); await pg.wait_for_timeout(2500); print('after cancel:', await pg.inner_text('#wideNote'), '|', await pg.inner_text('#wideBtn'))
        print('errors:', logs[:5]); await b.close()
asyncio.run(main())
