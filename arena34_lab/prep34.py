import asyncio
from .host import ROOT,browser_session,shot
CARDS={'A1':(195,270),'A2':(492,270),'C2':(788,503)}
async def main():
 out=ROOT/'proof/arena34-admission'
 for k,(x,y) in CARDS.items():
  async with browser_session() as (c,page,blocked,errors):
   await page.mouse.click(x,y);await asyncio.sleep(.45);await shot(page,out/(k+'-prep.png'));print(k,'prep',len(blocked),errors,flush=True)
if __name__=='__main__':asyncio.run(main())
