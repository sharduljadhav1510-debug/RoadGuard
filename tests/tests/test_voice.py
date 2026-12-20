import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(viewport={'width':900,'height':900}); logs=[]
        pg.on('pageerror', lambda e: logs.append(str(e)))
        await pg.add_init_script("window.__said=[];window.speechSynthesis&&(speechSynthesis.speak=u=>__said.push(u.text))")
        await pg.goto('file:///home/claude/voicedemo/index.html')
        for btn in ['#playNow','#playNew']:
            await pg.click(btn); await pg.wait_for_timeout(7500)
            print(btn, '\n ', '\n  '.join(await pg.locator('#log li').all_inner_texts()))
        await pg.select_option('#style','hi-friend'); await pg.click('#playNew'); await pg.wait_for_timeout(1000)
        print('hindi:', (await pg.evaluate('__said'))[-1])
        await pg.screenshot(path='/home/claude/build/voicedemo.png'); print(logs); await b.close()
asyncio.run(main())
