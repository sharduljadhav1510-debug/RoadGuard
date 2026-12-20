import asyncio, json, math
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        ctx=await b.new_context(viewport={'width':393,'height':851}, device_scale_factor=2, is_mobile=True, has_touch=True,
            permissions=['geolocation'], geolocation={'latitude':13.0205,'longitude':77.6155,'accuracy':5})
        pg=await ctx.new_page(); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
        await pg.add_init_script("window.__said=[];window.__buzz=[];speechSynthesis.speak=u=>{__said.push(u.text);setTimeout(()=>u.onend&&u.onend(),50)};navigator.vibrate=p=>{__buzz.push(JSON.stringify(p));return true};localStorage.setItem('pr_setup_done','true');localStorage.setItem('pr_privacy_seen','true');localStorage.setItem('pr_debug','true');")
        state={}
        async def rt(r):
            u=r.request.url
            if u.endswith('leaflet.min.js'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.js', content_type='application/javascript')
            elif u.endswith('leaflet.min.css'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.css', content_type='text/css')
            elif 'photon.komoot.io' in u:
                d=state['dest']; await r.fulfill(json={'features':[{'geometry':{'coordinates':[d['lng'],d['lat']]},'properties':{'name':'HBR Layout 5th Block','city':'Bengaluru','state':'Karnataka','countrycode':'IN'}}]}, headers={'Access-Control-Allow-Origin':'*'})
            elif 'router.project-osrm.org' in u:
                state['osrm']=state.get('osrm',0)+1; await r.fulfill(json=state['resp'], headers={'Access-Control-Allow-Origin':'*'})
            elif u.startswith('file:'): await r.continue_()
            else: await r.abort()
        await pg.route('**/*', rt)
        await pg.goto('file:///home/claude/potholeradar/app/index.html'); await pg.wait_for_timeout(2000)
        # build two routes from the real BBMP stretch: A = the stretch itself, B = same start/end but swung 250 m east (no potholes)
        hr=await pg.evaluate("__rg.histRoute.map(p=>[p.lng,p.lat])")
        A=hr; mid=len(A)//2
        k=math.cos(math.radians(A[0][1]))*111320
        Bm=[A[0],[A[0][0]+250/k,A[0][1]],[A[-1][0]+250/k,A[-1][1]],A[-1]]
        def dist(a,b): return math.hypot((a[0]-b[0])*k,(a[1]-b[1])*110540)
        dA=sum(dist(A[i],A[i+1]) for i in range(len(A)-1)); dB=sum(dist(Bm[i],Bm[i+1]) for i in range(len(Bm)-1))
        steps=lambda co:[{'maneuver':{'type':'depart','location':co[0],'modifier':''},'name':'Start Rd'},{'maneuver':{'type':'turn','modifier':'right','location':co[len(co)//2]},'name':'80 Feet Road'},{'maneuver':{'type':'arrive','location':co[-1]},'name':''}]
        state['resp']={'code':'Ok','routes':[{'geometry':{'coordinates':A},'distance':dA,'duration':dA/6,'legs':[{'steps':steps(A)}]},{'geometry':{'coordinates':Bm},'distance':dB,'duration':dB/5,'legs':[{'steps':steps(Bm)}]}]}
        state['dest']={'lng':A[-1][0],'lat':A[-1][1]}
        await pg.fill('#q','HBR'); await pg.wait_for_timeout(900)
        await pg.click('#results button[data-i="0"]'); await pg.wait_for_timeout(600)
        print('place sheet:', await pg.inner_text('#plName'), '|', await pg.inner_text('#plAddr'))
        await pg.click('#plDir'); await pg.wait_for_timeout(2500)
        print('routes:', (await pg.inner_text('#rtList')).replace('\n',' / '))
        await pg.screenshot(path='/home/claude/brand/route_sheet.png')
        # pick the pothole route (A) and simulate it
        await pg.click('.rt[data-i="0"]'); await pg.wait_for_timeout(400)
        onA=await pg.evaluate("__rg.nav.atOf.size"); print('potholes on route A:', onA)
        await pg.evaluate("document.getElementById('rideScreen').checked=false")
        await pg.click('#rtSim'); await pg.wait_for_timeout(5000)
        print('nav banner:', (await pg.inner_text('#navBar')).replace('\n',' / '))
        await pg.screenshot(path='/home/claude/brand/route_ride.png')
        for i in range(60):
            await pg.wait_for_timeout(1000)
            if 'Simulated' not in await pg.inner_text('#modePill'): break
        alerted=await pg.evaluate("[...__rg.alerted.keys()]"); off=await pg.evaluate("[...__rg.alerted.keys()].filter(id=>!__rg.nav.atOf.has(id)).length")
        said=await pg.evaluate('__said')
        print('spoken:', said[:4], '... total', len(said)); print('buzzes:', len(await pg.evaluate('__buzz')), '| alerted', len(alerted), 'of which off-route:', off)
        print('errors:', errs, '| osrm calls', state.get('osrm'))
        await b.close()
asyncio.run(main())
