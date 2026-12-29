from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from skydive_lab.calibrate import open_browser,make_page,navigate,sync_playwright
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'proof/anchor-lab/corpus01/pilot'
TITLES=[('falling-notes',1,650,420),('road-crossing',1,870,420),('dusk-runner',1,1125,420),('sky-hopper',2,400,700),('traffic-control',3,140,470),('train-switch',3,390,470),('tower-stack',6,150,304),('claw-machine',7,650,730),('paper-plane',7,400,345)]
with sync_playwright() as p:
 b=open_browser(p)
 for name,s,x,y in TITLES:
  c,page=make_page(b)
  navigate(page,s,x,y)
  page.wait_for_timeout(120)
  page.screenshot(path=str(OUT/f'{name}-rule.png'))
  page.wait_for_timeout(3350)
  for i in range(3):
   page.screenshot(path=str(OUT/f'{name}-{i}.png'))
   page.wait_for_timeout(500)
  c.close()
  print(name,flush=True)
 b.close()
