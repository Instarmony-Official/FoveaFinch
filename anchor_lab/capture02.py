"""Prospectively scheduled fresh-context render-only anchor corpus02."""
from pathlib import Path
import sys, time, json, hashlib, datetime
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from skydive_lab.calibrate import open_browser,make_page,navigate,sync_playwright
ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'proof/anchor-lab/corpus02'; PUB=ROOT/'docs/anchor/corpus02'
MAN=PUB.parent/'corpus02-manifest.json'; PREREG=PUB.parent/'corpus02-preregistration.json'
INPUTS=PUB.parent/'corpus02-inputs.json'
FRAMES=8; CADENCE=.2
NAV={'road-crossing':(1,870,420),'fruit-slicer':(1,390,420),'mole-patrol':(1,143,405),'table-tennis':(2,650,425)}
EDGE='Leftmost recognizable green car in the second lane from the top; include clearly identifiable clipped car body but exclude mere slivers. Never replace after exit.'
BALL='Single yellow table tennis ball, excluding paddles, score text, or hit effects. Follow same rendered ball in current rally only; a new center serve is not a substitute.'
FRUIT='Lowest clearly recognizable colorful fruit with its center inside the playfield; exclude black objects and miss effects. Break ties leftmost. Keep exactly that fruit.'
SIMROAD='Fully visible green car in second lane from the top whose center is nearest horizontal viewport midpoint; break ties leftmost. Follow same car, never switch.'
SIMFRUIT='Leftmost clearly recognizable green watermelon if any, otherwise leftmost recognizable orange fruit; exclude black objects and miss effects. Follow same fruit only.'
MOLE='Highest visible recognizable mole (including red hat if present), break ties leftmost. Track same emergence in same hole only; do not replace after retreat.'
# Prospective delays based on independent pilot, not formal outcome. All clips independently launched.
PLAN=[
 ('edge_partial','road-crossing',3830,EDGE),('edge_partial','road-crossing',4150,EDGE),('edge_partial','road-crossing',4510,EDGE),
 ('edge_partial','road-crossing',5690,EDGE),('edge_partial','road-crossing',6150,EDGE),('edge_partial','road-crossing',7840,EDGE),
 ('motion_fast','table-tennis',3530,BALL),('motion_fast','table-tennis',3970,BALL),('motion_fast','table-tennis',5530,BALL),
 ('motion_fast','table-tennis',7730,BALL),('motion_fast','fruit-slicer',3490,FRUIT),('motion_fast','fruit-slicer',3890,FRUIT),
 ('similar_distractor','road-crossing',3290,SIMROAD),('similar_distractor','road-crossing',4910,SIMROAD),
 ('similar_distractor','road-crossing',6650,SIMROAD),('similar_distractor','road-crossing',8210,SIMROAD),
 ('similar_distractor','fruit-slicer',6510,SIMFRUIT),('similar_distractor','fruit-slicer',8290,SIMFRUIT),
 ('disappearance_occlusion_ambiguity','mole-patrol',3710,MOLE),('disappearance_occlusion_ambiguity','mole-patrol',4130,MOLE),
 ('disappearance_occlusion_ambiguity','mole-patrol',4870,MOLE),('disappearance_occlusion_ambiguity','mole-patrol',5630,MOLE),
 ('disappearance_occlusion_ambiguity','mole-patrol',7190,MOLE),('disappearance_occlusion_ambiguity','mole-patrol',8770,MOLE)]
REVOKE={2:4,5:3,8:4,13:3,18:4,22:3}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,obj):p.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def rel(p):return p.relative_to(ROOT).as_posix()
def capture(page,path):
 t0=time.monotonic_ns();page.screenshot(path=str(path));t1=time.monotonic_ns()
 return dict(captureStartMonotonicNs=t0,captureEndMonotonicNs=t1,observationMonotonicNs=(t0+t1)//2)
def convert(src,dest):
 img=Image.open(src);assert img.size==(1280,900),img.size
 img.convert('RGB').resize((960,675),Image.Resampling.LANCZOS).save(dest,quality=90,format='JPEG')
 return dict(path=rel(dest),sha256=sha(dest),sourcePath=rel(src),sourceSha256=sha(src))
def main():
 RAW.mkdir(exist_ok=True,parents=True);PUB.mkdir(exist_ok=True,parents=True)
 assert not PREREG.exists(),'Already preregistered; no recaptures'
 slots=[]
 for n,(stratum,title,delay,target) in enumerate(PLAN,1):
  screen,x,y=NAV[title]
  slots.append(dict(id=f'clip{n:02}',stratum=stratum,title=title,screen=screen,launchXY=[x,y],delayAfterRuleMs=delay,frames=FRAMES,cadenceMs=200,targetSelection=target,revokeIndex=REVOKE.get(n),initialGoalVersion=1,revokedGoalVersion=2 if n in REVOKE else None))
 write(PREREG,dict(schema='anchor.corpus02.preregistration.v1',createdUtc=utc(),slots=slots,rule='One newly launched isolated browser context per scheduled clip; capture once in order, no retakes or outcome-based replacement. Initial referent from frame0 only by fixed rule. Simulated external goal revocation at exact scheduled index is not native game state. Independent UI-only pilot excluded. Achieved outcomes may differ from assigned strata.',noRetakes=True,pilotExcluded=True))
 manifest=dict(schema='anchor.corpus02.v1',createdUtc=utc(),sourceSize=[1280,900],representationSize=[960,675],encoding='Pillow RGB LANCZOS JPEG quality=90',preregistrationSha256=sha(PREREG),clips=[])
 images=[]
 with sync_playwright() as p:
  b=open_browser(p)
  for slot in slots:
   ident=slot['id'];title=slot['title'];d=RAW/ident;d.mkdir();q=PUB/ident;q.mkdir()
   clip=dict(id=ident,title=title,rule=None,revokeIndex=slot['revokeIndex'],initialGoalVersion=1,revokedGoalVersion=slot['revokedGoalVersion'],frames=[],status='capturing')
   manifest['clips'].append(clip);write(MAN,manifest)
   c=None
   try:
    c,page=make_page(b);navigate(page,slot['screen'],*slot['launchXY']);page.wait_for_timeout(120)
    src=d/'rule.png';timing=capture(page,src);origin=time.monotonic()
    # Keep conversions after all screenshot timings.
    raw_frames=[]
    for i in range(FRAMES):
     time.sleep(max(0,origin+slot['delayAfterRuleMs']/1000+i*CADENCE-time.monotonic()))
     raw=d/f'{i:02}.png';timing_i=capture(page,raw)
     raw_frames.append((i,raw,timing_i))
    clip['rule']=dict(**convert(src,q/'rule.jpg'),**timing);images.append(clip['rule'])
    for i,raw,ti in raw_frames:
     version=2 if slot['revokeIndex'] is not None and i>=slot['revokeIndex'] else 1
     frame=dict(index=i,**convert(raw,q/f'{i:02}.jpg'),**ti,goalVersion=version,goalAuthorized=version==1)
     clip['frames'].append(frame); images.append(frame.copy())
    clip['status']='captured'
   except Exception as e:
    clip['status']='failed';clip['reason']=repr(e);clip['rawAttemptPaths']=[rel(f) for f in sorted(d.glob('*.png'))]
   finally:
    if c:c.close()
    write(MAN,manifest);write(INPUTS,dict(schema='anchor.corpus02.inputs.v1',manifestSha256=sha(MAN),images=images))
   print(ident,title,clip['status'],flush=True)
  b.close()
if __name__=='__main__':main()
