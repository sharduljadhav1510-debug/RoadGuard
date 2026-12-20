import asyncio
from playwright.async_api import async_playwright
OFF={'v':False}; stats={'tiles_net':0}
HOOK="window._t={map};\nif(server) setServerNote('Connected link saved"
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); ctx=await b.new_context(viewport={'width':400,'height':800}, service_workers='allow')
        logs=[]
        async def route(r):
            u=r.request.url
            if OFF['v'] and not u.startswith('http://localhost'): await r.abort(); return
            if OFF['v'] and u.startswith('http://localhost'): await r.abort(); return
            if u.endswith('leaflet.min.js'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.js', content_type='application/javascript', headers={'Access-Control-Allow-Origin':'*'})
            elif u.endswith('leaflet.min.css'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.css', content_type='text/css', headers={'Access-Control-Allow-Origin':'*'})
            elif 'cartocdn' in u or 'openstreetmap.org/' in u or 'arcgisonline' in u:
                stats['tiles_net']+=1; await r.fulfill(path='/home/claude/tile_fake.png', content_type='image/png', headers={'Access-Control-Allow-Origin':'*'})
            elif u.startswith('http://localhost:8123') and (u.endswith('/index.html') or u.endswith(':8123/')):
                h=open('/home/claude/potholeradar/app/index.html').read().replace("if(server) setServerNote('Connected link saved",HOOK)
                await r.fulfill(body=h, content_type='text/html')
            elif u.startswith('http://localhost'): await r.continue_()
            else: await r.abort()
        await ctx.route('**/*', route)
        pg=await ctx.new_page(); pg.on('pageerror', lambda e: logs.append(str(e)))
        await pg.goto('http://localhost:8123/index.html'); await pg.wait_for_timeout(2500)
        await pg.reload(); await pg.wait_for_timeout(2500)
        ctrl=await pg.evaluate("!!navigator.serviceWorker.controller"); print('service worker in control:', ctrl)
        # browse an area far from the saved zone (no Save pressed there)
        await pg.add_script_tag(content="_t.map.setView([18.5204,73.8567],15,{animate:false})"); await pg.wait_for_timeout(3000)
        await pg.add_script_tag(content="_t.map.setView([18.5204,73.8567],17,{animate:false})"); await pg.wait_for_timeout(3000)
        n_before=stats['tiles_net']
        cached=await pg.evaluate("caches.open('pr-tiles-v3').then(c=>c.keys()).then(k=>k.length)"); print('map pieces saved on phone after browsing:', cached)
        print('cache names:', await pg.evaluate("caches.keys()"), 'tiles via network:', stats['tiles_net'])
        on=await pg.evaluate("""(()=>{let ok=0,all=0;document.querySelectorAll('.leaflet-tile').forEach(c=>{if(!c.getContext)return;all++;const d=c.getContext('2d').getImageData(c.width/2,c.height/2,1,1).data;if(d[3]>0)ok++;});return ok+' of '+all})()"""); print('online drawn:', on)
        print('sw state:', await pg.evaluate("navigator.serviceWorker.controller && navigator.serviceWorker.controller.scriptURL"))
        # go offline and reopen the app
        OFF['v']=True; await ctx.set_offline(True)
        await pg.reload(); await pg.wait_for_timeout(3000)
        await pg.add_script_tag(content="_t.map.setView([18.5204,73.8567],17,{animate:false})"); await pg.wait_for_timeout(3000)
        drawn=await pg.evaluate("""(()=>{let ok=0,all=0;document.querySelectorAll('.leaflet-tile').forEach(c=>{if(!c.getContext)return;const r=c.getBoundingClientRect();if(r.right<0||r.left>innerWidth||r.bottom<0||r.top>innerHeight)return;all++;const d=c.getContext('2d').getImageData(c.width/2,c.height/2,1,1).data;if(d[3]>0)ok++;});return ok+' of '+all})()""")
        print('OFFLINE, browsed area (Pune, zoom 17): tiles drawn', drawn)
        await pg.add_script_tag(content="_t.map.setView([18.5204,73.8567],16,{animate:false})"); await pg.wait_for_timeout(2500)
        drawn2=await pg.evaluate("""(()=>{let ok=0,all=0;document.querySelectorAll('.leaflet-tile').forEach(c=>{if(!c.getContext)return;const r=c.getBoundingClientRect();if(r.right<0||r.left>innerWidth||r.bottom<0||r.top>innerHeight)return;all++;const d=c.getContext('2d').getImageData(c.width/2,c.height/2,1,1).data;if(d[3]>0)ok++;});return ok+' of '+all})()""")
        print('OFFLINE, same area zoom 16 (not browsed, uses enlarged pieces):', drawn2)
        await pg.add_script_tag(content="_t.map.setView([13.02,77.615],16,{animate:false})"); await pg.wait_for_timeout(2500)
        drawn3=await pg.evaluate("""(()=>{let ok=0,all=0;document.querySelectorAll('.leaflet-tile').forEach(c=>{if(!c.getContext)return;const r=c.getBoundingClientRect();if(r.right<0||r.left>innerWidth||r.bottom<0||r.top>innerHeight)return;all++;const d=c.getContext('2d').getImageData(c.width/2,c.height/2,1,1).data;if(d[3]>0)ok++;});return ok+' of '+all})()""")
        print('OFFLINE, saved pilot zone (Bengaluru, zoom 16):', drawn3, '| potholes:', await pg.inner_text('#stTotal'))
        await pg.screenshot(path='/home/claude/build/offline_check.png')
        print('errors:', logs[:5]); await b.close()
asyncio.run(main())
