import asyncio, json
from playwright.async_api import async_playwright
SERVER='https://script.google.com/macros/s/TEST/exec'
db=[{"id":"P0001","lat":13.0250,"lng":77.6200,"severity":"deep","side":"left","status":"confirmed","confirmations":3,"last_seen_hours":2,"note":"team"},
    {"id":"P0002","lat":13.0260,"lng":77.6210,"severity":"medium","side":"right","status":"confirmed","confirmations":2,"last_seen_hours":24*45,"note":"old"}]
posts=[]
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={'width':400,'height':820})
        pg = await ctx.new_page(); logs=[]
        pg.on('pageerror', lambda e: logs.append(f'PAGEERROR: {e} :: {e.stack}'))
        async def route(r):
            u=r.request.url
            if u.endswith('leaflet.min.js'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.js', content_type='application/javascript')
            elif u.endswith('leaflet.min.css'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.css', content_type='text/css')
            elif u.endswith('index.html'):
                h=open('/home/claude/potholeradar/app/index.html').read().replace("if(server) setServerNote('Connected link saved","window._t={map,openInfo,HIST,zone,allPotholes};\nif(server) setServerNote('Connected link saved")
                await r.fulfill(body=h, content_type='text/html')
            elif u.startswith(SERVER):
                if r.request.method=='POST': posts.append(json.loads(r.request.post_data)); await r.fulfill(body='{"ok":true}', content_type='application/json', headers={'Access-Control-Allow-Origin':'*'})
                else: await r.fulfill(body=json.dumps({"ok":True,"potholes":db}), content_type='application/json', headers={'Access-Control-Allow-Origin':'*'})
            elif u.startswith('file:'): await r.continue_()
            else: await r.abort()
        await pg.route('**/*', route)
        await pg.add_init_script("try{localStorage.setItem('pr_setup_done','true');localStorage.setItem('pr_privacy_seen','true');localStorage.setItem('pr_debug','true')}catch(e){}")
        await pg.goto('file:///home/claude/potholeradar/app/index.html'); await pg.wait_for_timeout(1500)
        await pg.screenshot(path='/home/claude/build/v8_z15.png')
        await pg.add_script_tag(content="_t.map.fitBounds(_t.zone.getBounds())"); await pg.wait_for_timeout(700)
        print('groups at zoom-out:', await pg.locator('.grp').count())
        await pg.screenshot(path='/home/claude/build/v8_groups.png')
        await pg.click('#tabData'); await pg.wait_for_timeout(300)
        await pg.click('#sheetData details summary'); await pg.fill('#serverUrl', SERVER); await pg.click('#serverSave'); await pg.wait_for_timeout(1200); await pg.click('#sheetData .x')
        await pg.add_script_tag(content="_t.map.setView([13.0255,77.6205],17)"); await pg.wait_for_timeout(500)
        await pg.screenshot(path='/home/claude/build/v8_z17.png')
        # gone on a server pothole (P0002 is stale)
        await pg.add_script_tag(content="window._dbg=JSON.stringify(_t.allPotholes().filter(p=>!p.hist))"); print('server list:', await pg.evaluate('window._dbg'), logs, await pg.inner_text('#serverNote'))
        await pg.add_script_tag(content="_t.openInfo(_t.allPotholes().find(p=>p.id==='gP0002'))"); await pg.wait_for_timeout(400)
        print('stale meta:', await pg.inner_text('#infoMeta'))
        await pg.screenshot(path='/home/claude/build/v8_info.png')
        n0 = await pg.inner_text('#stTotal')
        await pg.click('#infoGone'); await pg.wait_for_timeout(1500)
        print('total before/after gone:', n0, await pg.inner_text('#stTotal'), '| post:', posts[-1:] )
        await pg.click('#tabSet'); await pg.wait_for_timeout(300); await pg.select_option('#simSpeed','30'); await pg.click('#simBtn')
        seen=set()
        for i in range(60):
            await pg.wait_for_timeout(1000)
            if await pg.is_visible('#alert'):
                t=(await pg.inner_text('#alertTitle'))+' | '+(await pg.inner_text('#alertSub'))
                if t not in seen: seen.add(t); print('ALERT', i,'s:', t)
                if 'frequency' in t and not any('shot' in x for x in seen): await pg.screenshot(path='/home/claude/build/v8_stretch.png'); seen.add('shot')
        print('ride meta:', await pg.inner_text('#rideMeta'))
        print('\n'.join(logs[:10]))
        await b.close()
asyncio.run(main())
