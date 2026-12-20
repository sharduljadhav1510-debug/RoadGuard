import asyncio, json
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); ctx=await b.new_context(viewport={'width':412,'height':860}, device_scale_factor=2, has_touch=True, is_mobile=True, permissions=['geolocation'], geolocation={'latitude':13.0350,'longitude':77.6350,'accuracy':12})
        pg=await ctx.new_page(); logs=[]
        pg.on('pageerror', lambda e: logs.append(str(e)))
        async def route(r):
            u=r.request.url
            if u.endswith('leaflet.min.js'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.js', content_type='application/javascript')
            elif u.endswith('leaflet.min.css'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.css', content_type='text/css')
            elif 'cartocdn' in u: await r.fulfill(path='/home/claude/tile_fake.png', content_type='image/png', headers={'Access-Control-Allow-Origin':'*'})
            elif 'nominatim' in u: await r.fulfill(body=json.dumps([{"display_name":"HBR Layout, Bengaluru, Karnataka, India","lat":"13.035","lon":"77.635","boundingbox":["13.02","13.05","77.62","77.65"]},{"display_name":"Kammanahalli Main Road, Kammanahalli, Bengaluru, Karnataka","lat":"13.015","lon":"77.638"}]), content_type='application/json', headers={'Access-Control-Allow-Origin':'*'})
            elif u.endswith('index.html'):
                h=open('/home/claude/potholeradar/app/index.html').read().replace("if(server) setServerNote('Connected link saved","window._t={map,openInfo,HIST,allPotholes};\nif(server) setServerNote('Connected link saved")
                await r.fulfill(body=h, content_type='text/html')
            elif u.startswith('file:'): await r.continue_()
            else: await r.abort()
        await pg.route('**/*', route)
        await pg.add_init_script("try{localStorage.setItem('pr_setup_done','true');localStorage.setItem('pr_privacy_seen','true');localStorage.setItem('pr_debug','true')}catch(e){}")
        await pg.goto('file:///home/claude/potholeradar/app/index.html'); await pg.wait_for_timeout(2000)
        await pg.screenshot(path='/home/claude/build/ui1_start.png')
        print('groups:', await pg.locator('.grp').count())
        # tap a group -> zooms to fit
        z0=await pg.evaluate("1"); await pg.locator('.grp').first.tap(); await pg.wait_for_timeout(1200)
        await pg.add_script_tag(content="window._z=_t.map.getZoom()"); print('zoom after group tap:', await pg.evaluate('window._z'))
        await pg.add_script_tag(content="_t.map.setView([13.0355,77.6365],17,{animate:false})"); await pg.wait_for_timeout(800)
        await pg.screenshot(path='/home/claude/build/ui2_zoomed.png')
        await pg.add_script_tag(content="_t.openInfo(_t.HIST.find(p=>Math.abs(p.lat-13.0355)<0.0003&&Math.abs(p.lng-77.6365)<0.0004)||_t.HIST[0])"); await pg.wait_for_timeout(600)
        await pg.screenshot(path='/home/claude/build/ui3_info.png')
        await pg.click('#sheetInfo .x'); await pg.wait_for_timeout(300); print('pin removed:', await pg.locator('.pin').count()==0)
        await pg.click('#styleBtn'); await pg.wait_for_timeout(400); await pg.screenshot(path='/home/claude/build/ui4_type.png')
        await pg.click('.mt[data-style=detailed]'); await pg.wait_for_timeout(400); await pg.click('#styleBtn'); await pg.wait_for_timeout(300)
        print('detailed pressed:', await pg.get_attribute('.mt[data-style=detailed]','aria-pressed')); await pg.click('.mt[data-style=clean]'); await pg.wait_for_timeout(300)
        await pg.click('#legendBtn'); await pg.wait_for_timeout(300); await pg.screenshot(path='/home/claude/build/ui5_legend.png'); await pg.click('#legendBtn')
        await pg.fill('#q','HBR'); await pg.press('#q','Enter'); await pg.wait_for_timeout(800); await pg.screenshot(path='/home/claude/build/ui6_search.png')
        await pg.click('#results button'); await pg.wait_for_timeout(600); print('place card:', await pg.inner_text('#plName')); await pg.click('#sheetPlace .x'); await pg.wait_for_timeout(400)
        await pg.click('#locFab'); await pg.wait_for_timeout(1500); await pg.screenshot(path='/home/claude/build/ui7_me.png')
        print('fab follow:', await pg.get_attribute('#locFab','class'))
        print(logs); await b.close()
asyncio.run(main())
