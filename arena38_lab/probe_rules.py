from .host import session,ROOT,shot,asyncio
async def main():
    out=ROOT/'proof/arena38-probe'
    async with session() as (ctx,p,b,e):
        await p.mouse.click(189,528);await asyncio.sleep(.25)
        await p.mouse.click(575,705);await asyncio.sleep(.2);await shot(p,out/'b3-rules.png')
        await p.keyboard.press('Escape');await asyncio.sleep(.15);await shot(p,out/'after-escape.png')
asyncio.run(main())
