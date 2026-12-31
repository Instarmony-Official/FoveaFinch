from .host import session,ROOT,shot,asyncio
async def main():
    out=ROOT/'proof/arena38-probe'
    async with session() as (ctx,p,b,e):
        await p.mouse.click(189,528);await asyncio.sleep(.25)
        await p.mouse.click(579,664);await asyncio.sleep(.2);await shot(p,out/'b3-levels.png')
asyncio.run(main())
