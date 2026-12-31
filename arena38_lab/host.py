"""Original official locally pinned arena, isolated native RGB, muted audio."""
import asyncio,contextlib
from playwright.async_api import async_playwright
from arena34_lab.host import ROOT,H,W,Server,Stream,rgb,shot,ns,sha,write
@contextlib.asynccontextmanager
async def session(video_dir=None):
    server=Server()
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(channel='msedge',headless=True,args=['--mute-audio','--disable-background-networking','--disable-sync','--disable-component-update','--disable-extensions','--disable-background-timer-throttling','--disable-renderer-backgrounding'])
            try:
                opts={'record_video_dir':str(video_dir),'record_video_size':{'width':W,'height':H}} if video_dir else {}
                c=await b.new_context(viewport={'width':W,'height':H},device_scale_factor=1,accept_downloads=True,service_workers='block',locale='en-US',**opts)
                blocked=[];errors=[]
                async def route(r):
                    if r.request.url.startswith((server.url+'/','data:','blob:')):await r.continue_()
                    else:blocked.append(r.request.url.split(':')[0]);await r.abort()
                await c.route('**/*',route)
                page=await c.new_page();page.on('pageerror',lambda e:errors.append(type(e).__name__))
                await page.goto(server.url+'/?lang=en',wait_until='load',timeout=20000);await asyncio.sleep(.3)
                yield c,page,blocked,errors
            finally:
                if 'c' in locals():await c.close()
                await b.close()
    finally:server.close()
async def main():
    async with session() as (ctx,page,blocked,errors):
        await shot(page,ROOT/'proof/arena38-probe/home.png')
        print('Actual isolated original home; blocked',len(blocked),'page errors',errors)
if __name__=='__main__':asyncio.run(main())
