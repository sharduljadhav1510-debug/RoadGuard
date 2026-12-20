import asyncio, math
from playwright.async_api import async_playwright
LAT0,LNG0=18.5000,73.8500
m2lat=lambda m: m/110540
MOTION="""
window._mot={rot:false,noise:1.0,spike:null};
let _t0=performance.now();
setInterval(()=>{const m=window._mot, t=(performance.now()-_t0)/1000;
  let gx=0,gy=9.81,gz=0;
  if(m.rot){const a=Math.sin(t*1.3)*1.1; gy=9.81*Math.cos(a); gz=9.81*Math.sin(a);}   // phone turning in a pocket
  const n=()=> (Math.random()*2-1)*m.noise;
  let lx=n(),ly=n(),lz=n();
  if(m.spike && performance.now()<m.spike.until){ lz+=m.spike.v; }
  window.dispatchEvent(new DeviceMotionEvent('devicemotion',{acceleration:{x:lx,y:ly,z:lz},accelerationIncludingGravity:{x:gx+lx,y:gy+ly,z:gz+lz},rotationRate:{alpha:0,beta:0,gamma:0},interval:20}));
},20);
"""
async def scenario(b, name, speed_ms, rot, spikes, slow_before=None, noise=1.0, auto=True):
    ctx=await b.new_context(viewport={'width':400,'height':820}, permissions=['geolocation'], geolocation={'latitude':LAT0,'longitude':LNG0,'accuracy':6})
    pg=await ctx.new_page(); logs=[]; pg.on('pageerror', lambda e: logs.append(str(e)))
    async def rt(r):
        u=r.request.url
        if u.endswith('leaflet.min.js'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.js', content_type='application/javascript')
        elif u.endswith('leaflet.min.css'): await r.fulfill(path='/home/claude/vendor/package/dist/leaflet.css', content_type='text/css')
        elif u.startswith('file:'): await r.continue_()
        else: await r.abort()
    await pg.route('**/*', rt)
    await pg.add_init_script(MOTION)
    await pg.add_init_script("try{localStorage.setItem('pr_setup_done','true');localStorage.setItem('pr_privacy_seen','true');localStorage.setItem('pr_debug','true')}catch(e){}")
    await pg.goto('file:///home/claude/potholeradar/app/index.html'); await pg.wait_for_timeout(1200)
    await pg.evaluate(f"window._mot.rot={str(rot).lower()};window._mot.noise={noise}")
    if not auto: await pg.evaluate("document.getElementById('autoSend').checked=false; document.getElementById('autoSend').dispatchEvent(new Event('change'))")
    await pg.click('#tabRide'); await pg.wait_for_timeout(300)
    d=0
    for sec in range(24):
        v=speed_ms
        if slow_before and slow_before[0]<=sec<slow_before[1]: v=speed_ms*0.45
        d+=v
        await pg.context.set_geolocation({'latitude':LAT0+m2lat(d),'longitude':LNG0,'accuracy':6})
        if sec in spikes: await pg.evaluate(f"window._mot.spike={{v:{spikes[sec]*9.81},until:performance.now()+60}}")
        await pg.wait_for_timeout(1000)
    state=await pg.inner_text('#autoState')
    await pg.click('#rideStop'); await pg.wait_for_timeout(900)
    q=await pg.evaluate("JSON.parse(localStorage.getItem('pr_queue')||'[]')")
    jol=[x for x in q if x.get('action')=='jolt']
    sheet=await pg.is_visible('#detList .det')
    print(f"   [{name[:2]}] autoSend={await pg.is_checked('#autoSend')} queued jolts={len(jol)} rides={len(set(x['ride'] for x in jol))} review-sheet-open={sheet} msg={(await pg.inner_text('#autoState'))[:140]!r}")
    for x in jol: print('      ', {k:x[k] for k in ('severity','g','kmh','bump') if k in x})
    rows=await pg.locator('#detList .det').all_inner_texts()
    print(f"\n== {name}\n   ride screen: {state}\n   found {len(rows)}: " + ' || '.join(r.replace('\n',' ') for r in rows) + (f"\n   errors {logs}" if logs else ''))
    if False:
        await pg.screenshot(path='/home/claude/build/auto_review.png')
        await pg.click('#detUpload'); await pg.wait_for_timeout(500)
        print('   after "Add to map": queue', await pg.evaluate("JSON.parse(localStorage.getItem('pr_queue')||'[]').length"), '| detected left', await pg.evaluate("JSON.parse(localStorage.getItem('pr_detected')||'[]').length"))
    await ctx.close()
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        await scenario(b,'A. mounted phone, 30 km/h, 3 potholes (1.2 g, 2.0 g, 0.8 g)', 8.3, False, {6:1.2, 12:2.0, 18:0.8})
        await scenario(b,'B. phone in pocket (keeps turning), same 3 jolts', 8.3, True, {6:1.2, 12:2.0, 18:0.8})
        await scenario(b,'C. walking 4 km/h, mounted, same 3 jolts', 1.1, False, {6:1.2, 12:2.0, 18:0.8})
        await scenario(b,'D. rough road only (strong shake, no potholes)', 8.3, False, {}, noise=3.0)
        await scenario(b,'F. same as A but "Share jolts automatically" OFF', 8.3, False, {6:1.2, 12:2.0, 18:0.8}, auto=False)
        await scenario(b,'E. rider brakes hard just before a 1.3 g jolt (speed breaker?)', 8.3, False, {12:1.3}, slow_before=(9,12))
        await b.close()
asyncio.run(main())
