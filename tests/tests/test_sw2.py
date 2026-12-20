import asyncio
from playwright.async_api import async_playwright
JS_DRAWN="""(()=>{let ok=0,all=0;document.querySelectorAll('.leaflet-tile').forEach(c=>{if(!c.getContext)return;const r=c.getBoundingClientRect();if(r.right<0||r.left>innerWidth||r.bottom<0||r.top>innerHeight)return;all++;try{const d=c.getContext('2d').getImageData(c.width/2,c.height/2,1,1).data;if(d[3]>0)ok++;}catch(e){}});return ok+' of '+all})()"""
async def view(pg, lat, lng, z):
    await pg.add_script_tag(content=f"_t.map.setView([{lat},{lng}],{z},{{animate:false}})"); await pg.wait_for_timeout(2500)
    return await pg.evaluate(JS_DRAWN)
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); ctx=await b.new_context(viewport={'width':400,'height':800}); logs=[]
        pg=await ctx.new_page(); pg.on('pageerror', lambda e: logs.append(str(e)))
        await pg.add_init_script("try{localStorage.setItem('pr_setup_done','true');localStorage.setItem('pr_privacy_seen','true');localStorage.setItem('pr_debug','true')}catch(e){}")
        await pg.goto('http://localhost:8123/index.html'); await pg.wait_for_timeout(3000); await pg.reload(); await pg.wait_for_timeout(5000)
        print('service worker in control:', await pg.evaluate("!!navigator.serviceWorker.controller"))
        print('online, Pune z15:', await view(pg,18.5204,73.8567,15), '| z17:', await view(pg,18.5204,73.8567,17))
        print('map pieces stored on the phone:', await pg.evaluate("caches.open('pr-tiles-v3').then(c=>c.keys()).then(k=>k.length)"))
        await ctx.set_offline(True); await pg.reload(); await pg.wait_for_timeout(3500)
        print('OFFLINE app opened, potholes:', await pg.inner_text('#stTotal'))
        print('OFFLINE browsed area Pune z17:', await view(pg,18.5204,73.8567,17))
        print('OFFLINE browsed area Pune z18 (closer than browsed, enlarged):', await view(pg,18.5204,73.8567,18))
        print('OFFLINE saved pilot zone Bengaluru z16:', await view(pg,13.02,77.615,16))
        print('OFFLINE pilot zone z18 (enlarged from 16):', await view(pg,13.03,77.62,18))
        print('OFFLINE never-seen area Delhi z15:', await view(pg,28.61,77.21,15), '(expected blank)')
        await pg.screenshot(path='/home/claude/build/offline_check.png')
        print('errors:', logs[:5]); await b.close()
asyncio.run(main())
