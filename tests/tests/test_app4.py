import asyncio, json
from playwright.async_api import async_playwright
SERVER='https://script.google.com/macros/s/TEST/exec'
db=[{"id":"P0001","lat":18.5230,"lng":73.8570,"severity":"deep","side":"left","status":"confirmed","confirmations":3,"last_seen_hours":2,"note":"near bus stop"},
    {"id":"P0002","lat":18.5250,"lng":73.8580,"severity":"medium","side":"right","status":"unconfirmed","confirmations":1,"last_seen_hours":0.5,"note":""}]
posts=[]
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={'width':400,'height':820}, geolocation={'latitude':18.5210,'longitude':73.8570}, permissions=['geolocation'])
        pg = await ctx.new_page(); logs=[]
        pg.on('pageerror', lambda e: logs.append(f'PAGEERROR: {e}'))
        async def route(r):
            u=r.request.url
            if u.endswith('leaflet.min.js'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.js', content_type='application/javascript')
            elif u.endswith('leaflet.min.css'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.css', content_type='text/css')
            elif u.startswith(SERVER):
                if r.request.method=='POST':
                    d=json.loads(r.request.post_data); posts.append(d)
                    db.append({"id":"P%04d"%(len(db)+1),"lat":d['lat'],"lng":d['lng'],"severity":d['severity'],"side":d['side'],"status":"unconfirmed","confirmations":1,"last_seen_hours":0,"note":d['note']})
                    await r.fulfill(body=json.dumps({"ok":True,"id":"P9"}), content_type='application/json', headers={'Access-Control-Allow-Origin':'*'})
                else:
                    await r.fulfill(body=json.dumps({"ok":True,"count":len(db),"potholes":db}), content_type='application/json', headers={'Access-Control-Allow-Origin':'*'})
            elif u.startswith('file:'): await r.continue_()
            else: await r.abort()
        await pg.route('**/*', route)
        await pg.goto('file:///home/claude/potholeradar/app/index.html'); await pg.wait_for_timeout(1500)
        await pg.screenshot(path='/home/claude/potholeradar/v4_empty.png')
        print('empty shown:', await pg.is_visible('#empty'), '| total', await pg.inner_text('#stTotal'))
        await pg.click('#tabData'); await pg.wait_for_timeout(400)
        await pg.fill('#serverUrl', SERVER); await pg.click('#serverSave'); await pg.wait_for_timeout(1500)
        print('server note:', await pg.inner_text('#serverNote'), '| total', await pg.inner_text('#stTotal'))
        pass
        await pg.click('#sheetData .x'); await pg.wait_for_timeout(300)
        await pg.click('#tabAdd'); await pg.wait_for_timeout(800)
        await pg.click('.chips[data-group=severity] [data-v=deep]'); await pg.fill('#addNote','test from app')
        pass
        await pg.click('#addSave'); await pg.wait_for_timeout(1500)
        print('posts:', len(posts), '| total after add', await pg.inner_text('#stTotal'), '| queue', await pg.inner_text('#stQueue'))
        # offline add then back online
        await ctx.set_offline(True); await pg.wait_for_timeout(300)
        await pg.click('#tabAdd'); await pg.wait_for_timeout(800); await pg.click('#addSave'); await pg.wait_for_timeout(500)
        print('offline queue:', await pg.inner_text('#stQueue'), '| pill:', await pg.inner_text('#netPill'))
        await ctx.set_offline(False); await pg.wait_for_timeout(2000)
        print('after online queue:', await pg.inner_text('#stQueue'), '| posts', len(posts))
        # reload while offline: saved potholes must still show
        await ctx.set_offline(True); await pg.reload(); await pg.wait_for_timeout(1500)
        print('offline reload total:', await pg.inner_text('#stTotal'), '| empty shown:', await pg.is_visible('#empty'))
        await pg.screenshot(path='/home/claude/potholeradar/v4_map.png')
        await ctx.set_offline(False); await pg.wait_for_timeout(800)
        await pg.click('#tabSet'); await pg.wait_for_timeout(300); await pg.select_option('#simSpeed','45'); await pg.click('#simBtn')
        await pg.wait_for_timeout(9500); await pg.screenshot(path='/home/claude/potholeradar/v4_ride.png')
        print('\n'.join(logs[:10]))
        await b.close()
asyncio.run(main())
