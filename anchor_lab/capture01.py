"""Prospective screenshot-only native practice clips. No gameplay input."""
from pathlib import Path
import sys, time, json, hashlib, datetime
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from skydive_lab.calibrate import open_browser,make_page,navigate,sync_playwright
ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'proof/anchor-lab/corpus01'
PUB=ROOT/'docs/anchor/corpus01'
MAN=PUB.parent/'corpus01-manifest.json'
PREREG=PUB.parent/'corpus01-preregistration.json'
TITLES=[
 ('falling-notes',1,650,420,[4700,6800,8900,11000,13100,15200],'Lowest filled falling note, excluding the receptor rings; track the same bar even past line and never substitute.'),
 ('road-crossing',1,870,420,[3700,5800,7900,10000,12100,14200],'Rightmost fully visible orange car in the uppermost lane, track rightward until edge exit; no replacement.'),
 ('sky-hopper',2,400,700,[3700,5800,7900],'Pink bouncing ball, excluding shadow.'),
 ('traffic-control',3,140,470,[4200,6300,8400],'Left approach horizontal car nearest crossing, if none, right approach nearest crossing. Same car only.'),
 ('train-switch',3,390,470,[4200,6500,8800],'Rightmost clearly visible locomotive, excluding switch icons and stations.'),
 ('tower-stack',6,150,304,[3700,5800,7900],'Suspended green floor body, excluding cables and stationary blue floor.'),
]
REVOKE={2:3,8:4,13:3,16:4,19:3,22:4}
FRAMES=7
CADENCE=.2
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path,obj):path.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def rel(path):return path.relative_to(ROOT).as_posix()
def capture(page,path):
 t0=time.monotonic_ns(); page.screenshot(path=str(path)); t1=time.monotonic_ns()
 return dict(captureStartMonotonicNs=t0,captureEndMonotonicNs=t1,observationMonotonicNs=(t0+t1)//2)
def convert(src,dest):
 img=Image.open(src)
 assert img.size==(1280,900),img.size
 img.convert('RGB').resize((960,675),Image.Resampling.LANCZOS).save(dest,quality=90,format='JPEG')
 return dict(path=rel(dest),sha256=sha(dest),sourcePath=rel(src),sourceSha256=sha(src))
def main():
 RAW.mkdir(exist_ok=True,parents=True); PUB.mkdir(exist_ok=True,parents=True)
 slots=[]
 for title,screen,x,y,delays,target in TITLES:
  for delay in delays:
   n=len(slots)+1; slots.append(dict(id=f'clip{n:02}',title=title,screen=screen,launchXY=[x,y],delayAfterRuleMs=delay,frames=FRAMES,cadenceMs=200,targetSelection=target,revokeIndex=REVOKE.get(n)))
 assert len(slots)==24
 assert not PREREG.exists(),'Already preregistered; no recaptures'
 write(PREREG,dict(createdUtc=utc(),slots=slots,rule="One new isolated browser context per title. Capture all scheduled slots in order without retakes. Rule screenshot captured once per title then shared by same-title clips. Each target selected visually after acquisition, without tracker outputs.",noRetakes=True))
 manifest=dict(schema='anchor.corpus01.v1',createdUtc=utc(),sourceSize=[1280,900],representationSize=[960,675],encoding='Pillow RGB LANCZOS JPEG quality=90',preregistrationSha256=sha(PREREG),clips=[])
 images=[]
 with sync_playwright() as p:
  b=open_browser(p)
  for title,screen,x,y,delays,target in TITLES:
   group=[s for s in slots if s['title']==title]
   c,page=make_page(b)
   try:
    navigate(page,screen,x,y)
    page.wait_for_timeout(120)
    raw_rule=RAW/f'{title}-rule.png'
    pub_rule=PUB/f'{title}-rule.jpg'
    timing=capture(page,raw_rule)
    start=time.monotonic()
    rule=dict(**convert(raw_rule,pub_rule),**timing)
    images.append(rule)
    for slot in group:
     ident=slot['id']
     d=RAW/ident; d.mkdir()
     q=PUB/ident;q.mkdir()
     clip=dict(id=ident,title=title,rule=rule,revokeIndex=slot['revokeIndex'],initialGoalVersion=1,revokedGoalVersion=2 if slot['revokeIndex'] is not None else None,frames=[],status='capturing')
     manifest['clips'].append(clip)
     origin=start+slot['delayAfterRuleMs']/1000
     try:
      for i in range(FRAMES):
       time.sleep(max(0,origin+i*CADENCE-time.monotonic()))
       src=d/f'{i:02}.png'
       timing=capture(page,src)
       # defer JPEG conversion until clip complete; timing brackets remain actual.
       clip['frames'].append(dict(index=i,**timing,raw=src))
      for frame in clip['frames']:
       src=frame.pop('raw')
       dest=q/f'{frame["index"]:02}.jpg'
       frame.update(convert(src,dest))
       frame['goalVersion']=2 if slot['revokeIndex'] is not None and frame['index']>=slot['revokeIndex'] else 1
       frame['goalAuthorized']=frame['goalVersion']==1
       images.append(frame.copy())
      clip['status']='captured'
     except Exception as exc:
      clip['status']='failed';clip['reason']=str(exc)
      for f in clip['frames']:
       if 'raw' in f:f['sourcePath']=rel(f.pop('raw'))
     write(MAN,manifest)
     write(PUB.parent/'corpus01-inputs.json',dict(images=images))
     print(ident,title,clip['status'],flush=True)
   finally:c.close()
  b.close()
if __name__=='__main__':main()
