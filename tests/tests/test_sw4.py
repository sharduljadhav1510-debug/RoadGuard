import asyncio
from playwright.async_api import async_playwright
JS_DRAWN=open('/home/claude/test_sw2.py').read().split('JS_DRAWN="""')[1].split('"""')[0]
async def view(pg, lat, lng, z):
    await pg.add_script_tag(content=f"_t.map.setView([{lat},{lng}],{z},{{animate:false}})"); await pg.wait_for_timeout(2500)
    return await pg.evaluate(JS_DRAWN)
cnt="(async()=>{const o={};for(const n of await caches.keys()){o[n]=(await (await caches.open(n)).keys()).length};return JSON.stringify(o)})()"
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); ctx=await b.new_context(viewport={'width':400,'height':800}); logs=[]
        pg=await ctx.new_page(); pg.on('pageerror', lambda e: logs.append(str(e)))
        await pg.add_init_script("try{localStorage.setItem('pr_setup_done','true');localStorage.setItem('pr_privacy_seen','true');localStorage.setItem('pr_debug','true')}catch(e){}")
        await pg.goto('http://localhost:8123/index.html'); await pg.wait_for_timeout(3000); await pg.reload(); await pg.wait_for_timeout(7000)
        print('after start (auto-saves pilot zone):', await pg.evaluate(cnt))
        await pg.click('#tabData'); await pg.wait_for_timeout(500)
        print('buttons:', await pg.inner_text('#offlineBtn'), '|', await pg.inner_text('#wideBtn'))
        print('offline note:', await pg.inner_text('#offlineNote')); print('storage:', await pg.inner_text('#storageNote'))
        await pg.click('#wideBtn'); await pg.wait_for_timeout(500); print('tap:', await pg.inner_text('#wideBtn'), '|', await pg.inner_text('#wideNote'))
        for i in range(60):
            await pg.wait_for_timeout(1000); t=await pg.inner_text('#wideNote')
            if 'saved on' in t: break
        print('done:', t); print('caches:', await pg.evaluate(cnt))
        # browsing elsewhere goes into the browsing store only
        await pg.click('#sheetData .x'); print('browse Pune:', await view(pg,18.52,73.85,15)); print('caches:', await pg.evaluate(cnt))
        # simulate the browsing store filling past its limit: saved maps must survive
        await pg.evaluate("""(async()=>{const c=await caches.open('pr-tiles-v3');for(let i=0;i<1600;i++)await c.put('https://x.basemaps.cartocdn.com/fake/'+i+'.png',new Response('x'));})()""")
        await pg.add_script_tag(content="_t.map.setView([18.6,73.9],16,{animate:false})"); await pg.wait_for_timeout(3000)
        print('after browsing store overflow:', await pg.evaluate(cnt))
        await ctx.set_offline(True); await pg.reload(); await pg.wait_for_timeout(3500)
        print('OFFLINE district z13:', await view(pg,13.15,77.75,13), '| pilot z16:', await view(pg,13.02,77.615,16), '| z18:', await view(pg,13.03,77.62,18))
        await ctx.set_offline(False); await pg.reload(); await pg.wait_for_timeout(3000)
        # re-saving is free (no download for pieces already saved)
        await pg.click('#tabData'); await pg.wait_for_timeout(300); await pg.click('#wideBtn')
        for i in range(30):
            await pg.wait_for_timeout(1000); t=await pg.inner_text('#wideNote')
            if 'saved on' in t: break
        print('re-save:', t)
        print('errors:', logs[:5]); await b.close()
asyncio.run(main())
