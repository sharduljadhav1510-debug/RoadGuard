import asyncio
from playwright.async_api import async_playwright
async def run(block):
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(viewport={'width':400,'height':820}); logs=[]; hosts={}
        pg.on('pageerror', lambda e: logs.append(str(e)))
        async def route(r):
            u=r.request.url
            if u.endswith('leaflet.min.js'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.js', content_type='application/javascript')
            elif u.endswith('leaflet.min.css'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.css', content_type='text/css')
            elif any(h in u for h in ('cartocdn','openstreetmap.org/','arcgisonline')):
                h='carto' if 'cartocdn' in u else 'osm' if 'openstreetmap' in u else 'esri'
                if h in block: hosts[h+'_blocked']=hosts.get(h+'_blocked',0)+1; await r.abort(); return
                hosts[h]=hosts.get(h,0)+1; await r.fulfill(path='/home/claude/tile256.png', content_type='image/png')
            elif u.startswith('file:'): await r.continue_()
            else: await r.abort()
        await pg.route('**/*', route)
        await pg.add_init_script("try{localStorage.setItem('pr_setup_done','true');localStorage.setItem('pr_privacy_seen','true');localStorage.setItem('pr_debug','true')}catch(e){}")
        await pg.goto('file:///home/claude/potholeradar/app/index.html'); await pg.wait_for_timeout(4000)
        print('blocked', block, '->', hosts, '| btn', await pg.inner_text('#styleBtn'), logs)
        await b.close()
async def main():
    await run([]); await run(['carto']); await run(['carto','osm'])
asyncio.run(main())
