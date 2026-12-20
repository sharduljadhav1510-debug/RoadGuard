import asyncio, math
from playwright.async_api import async_playwright
R=[(13.03440,77.63380),(13.03505,77.63495),(13.03555,77.63650),(13.03562,77.63770)]
def pts(step=4.2):  # ~15 km/h, 1 fix per second
    out=[]
    for (a,b),(c,d) in zip(R,R[1:]):
        L=math.hypot((d-b)*111320*math.cos(math.radians(a)),(c-a)*110540); n=int(L/step)
        out+= [(a+(c-a)*k/n, b+(d-b)*k/n) for k in range(n)]
    return out
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); ctx=await b.new_context(viewport={'width':400,'height':820}, permissions=['geolocation'], geolocation={'latitude':R[0][0],'longitude':R[0][1],'accuracy':8})
        pg=await ctx.new_page(); logs=[]; tiles={}
        pg.on('pageerror', lambda e: logs.append(str(e)))
        await pg.add_init_script("window.__spoken=[];const _s=speechSynthesis.speak.bind(speechSynthesis);speechSynthesis.speak=u=>{__spoken.push(u.text)};")
        async def route(r):
            u=r.request.url
            if u.endswith('leaflet.min.js'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.js', content_type='application/javascript')
            elif u.endswith('leaflet.min.css'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.css', content_type='text/css')
            elif 'cartocdn' in u or 'openstreetmap.org/' in u:
                k='carto key='+u.split('key=')[1] if 'key=' in u else u.split('/')[2]; tiles[k]=tiles.get(k,0)+1
                await r.fulfill(path='/home/claude/tile256.png', content_type='image/png')
            elif u.startswith('file:'): await r.continue_()
            else: await r.abort()
        await pg.route('**/*', route)
        await pg.add_init_script("try{localStorage.setItem('pr_setup_done','true');localStorage.setItem('pr_privacy_seen','true');localStorage.setItem('pr_debug','true')}catch(e){}")
        await pg.goto('file:///home/claude/potholeradar/app/index.html'); await pg.wait_for_timeout(2000)
        print('tiles:', tiles, '| style btn:', await pg.inner_text('#styleBtn'))
        await pg.click('#tabRide'); await pg.wait_for_timeout(800)
        P=pts(); alerts=set()
        for i,(la,lo) in enumerate(P):
            acc = 60 if i in (20,21) else 8 + (i%5)   # two weak fixes in the middle
            await ctx.set_geolocation({'latitude':la+((i*7)%5-2)*0.00002,'longitude':lo,'accuracy':acc}); await pg.wait_for_timeout(1000)
            if i in (20,): print('weak fix pill:', await pg.inner_text('#modePill'))
            if await pg.is_visible('#alert'): alerts.add(await pg.inner_text('#alertTitle')+' | '+await pg.inner_text('#alertSub'))
        print('\n'.join(sorted(alerts)))
        print('spoken:', await pg.evaluate('window.__spoken'))
        await pg.click('#rideStop'); await pg.wait_for_timeout(500)
        print('meta:', await pg.inner_text('#rideMeta')); print(logs); await b.close()
asyncio.run(main())
