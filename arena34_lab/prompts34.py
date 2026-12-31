import asyncio
from .host import ROOT,browser_session,shot
from .prep34 import CARDS
async def main():
 for k,(x,y) in CARDS.items():
  async with browser_session() as (c,p,blocked,errors):
   await p.mouse.click(x,y);await asyncio.sleep(.25)
   await p.mouse.click(704,693 if k=='A1' else 705);await asyncio.sleep(.2)
   await shot(p,ROOT/'proof/arena34-admission'/(k+'-prompt.png'))
   print(k,'prompt',len(blocked),errors,flush=True)
if __name__=='__main__':asyncio.run(main())
