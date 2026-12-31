from .host import session,ROOT,shot,asyncio
async def main():
    out=ROOT/'proof/arena38-probe'
    async with session() as (ctx,p,b,e):
        await p.mouse.click(189,528);await asyncio.sleep(.3);await shot(p,out/'b3-prep.png')
asyncio.run(main())
