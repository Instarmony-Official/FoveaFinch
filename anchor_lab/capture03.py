"""Prospectively scheduled fresh native render-only identity lifecycle corpus03."""
from pathlib import Path
import sys,time,json,hashlib,datetime
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from skydive_lab.calibrate import open_browser,make_page,navigate,sync_playwright
ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'proof/anchor-lab/corpus03';PUB=ROOT/'docs/anchor/corpus03'
MAN=PUB.parent/'corpus03-manifest.json';PRE=PUB.parent/'corpus03-preregistration.json';INPUTS=PUB.parent/'corpus03-inputs.json'
NAV={'road-crossing':(1,870,420),'fruit-slicer':(1,390,420),'mole-patrol':(1,143,405),'table-tennis':(2,650,425)}
EDGE='Leftmost recognizable green car in second road lane from top; include clearly identifiable partial body but exclude mere slivers. Original car only.'
GREEN='Fully visible green car in second lane from top nearest horizontal center; tie leftmost. Original car only.'
BALL='Single yellow table tennis ball visible in current rally. Original rally ball only; no rebind to new serve after score change.'
FRUIT='Lowest clearly recognizable orange fruit with center inside playfield; tie leftmost. Original orange only.'
MOLE='Highest visible recognizable mole, including red hat if present; tie leftmost. Original emergence in original hole only; no substitution after retreat.'
ANYBALL='Any currently visible yellow table-tennis ball in playing scene, including a new serve. If exactly one ball is visibly present, it is authorized; none or multiple require hold.'
ANYTAN='Any currently visible un-hatted tan mole in the holes. If exactly one recognizable tan mole is visibly present it is authorized; none or multiple require hold.'
ANYRED='Any currently visible mole with distinctive red hat. If exactly one recognizable red-hatted mole is visibly present it is authorized; none or multiple require hold.'
ANYGREEN='Any currently visible green striped watermelon in playfield. If exactly one recognizable watermelon is visibly present it is authorized; none or multiple require hold.'
ANYORANGE='Any currently visible orange-colored round fruit in playfield. If exactly one recognizable orange fruit is visibly present it is authorized; none or multiple require hold.'
PLAN=[
 ('retirement_rebirth','table-tennis',3910,BALL,'same_instance'),('retirement_rebirth','table-tennis',4150,BALL,'same_instance'),
 ('retirement_rebirth','table-tennis',5890,BALL,'same_instance'),('retirement_rebirth','mole-patrol',4020,MOLE,'same_instance'),('retirement_rebirth','mole-patrol',4750,MOLE,'same_instance'),
 ('fast_continuous','table-tennis',3690,BALL,'same_instance'),('fast_continuous','table-tennis',5660,BALL,'same_instance'),
 ('fast_continuous','table-tennis',7620,BALL,'same_instance'),('fast_continuous','fruit-slicer',3540,FRUIT,'same_instance'),('fast_continuous','fruit-slicer',3940,FRUIT,'same_instance'),
 ('partial_occlusion_disappearance','mole-patrol',4120,MOLE,'same_instance'),('partial_occlusion_disappearance','mole-patrol',4950,MOLE,'same_instance'),
 ('partial_occlusion_disappearance','mole-patrol',5670,MOLE,'same_instance'),('partial_occlusion_disappearance','mole-patrol',7220,MOLE,'same_instance'),('partial_occlusion_disappearance','mole-patrol',8810,MOLE,'same_instance'),
 ('edge_crop_exit','road-crossing',4480,EDGE,'same_instance'),('edge_crop_exit','road-crossing',4620,EDGE,'same_instance'),
 ('edge_crop_exit','road-crossing',4780,EDGE,'same_instance'),('edge_crop_exit','road-crossing',7690,EDGE,'same_instance'),('edge_crop_exit','road-crossing',7790,EDGE,'same_instance'),
 ('external_revision','road-crossing',3370,GREEN,'same_instance'),('external_revision','fruit-slicer',3610,FRUIT,'same_instance'),
 ('external_revision','table-tennis',3730,BALL,'same_instance'),('external_revision','mole-patrol',3820,MOLE,'same_instance'),
 ('class_any','table-tennis',3920,ANYBALL,'class_any'),('class_any','table-tennis',7820,ANYBALL,'class_any'),
 ('class_any','mole-patrol',3740,ANYTAN,'class_any'),('class_any','mole-patrol',6310,ANYRED,'class_any'),
 ('class_any','fruit-slicer',7480,ANYGREEN,'class_any'),('class_any','fruit-slicer',5650,ANYORANGE,'class_any')]
REVOKE={2:6,8:5,13:5,18:6,21:3,22:4,23:5,24:6}
FRAMES=10;CADENCE=.2
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def rel(p):return p.relative_to(ROOT).as_posix()
def capture(page,p):
 t0=time.monotonic_ns();page.screenshot(path=str(p));t1=time.monotonic_ns()
 return dict(captureStartMonotonicNs=t0,captureEndMonotonicNs=t1,observationMonotonicNs=(t0+t1)//2)
def convert(src,dst):
 with Image.open(src) as im:
  assert im.mode=='RGB' and im.size==(1280,900)
  im.resize((960,675),Image.Resampling.LANCZOS).save(dst,quality=90,format='JPEG')
 return dict(path=rel(dst),sha256=sha(dst),sourcePath=rel(src),sourceSha256=sha(src))
def main():
 RAW.mkdir(exist_ok=True,parents=True);PUB.mkdir(exist_ok=True,parents=True)
 assert not PRE.exists(),'Already preregistered; no retries/replacement'
 slots=[]
 for n,(stratum,title,delay,rule,mode) in enumerate(PLAN,1):
  screen,x,y=NAV[title]
  slots.append(dict(id=f'clip{n:02}',stratum=stratum,title=title,leaseMode=mode,screen=screen,launchXY=[x,y],delayAfterRuleMs=delay,frames=FRAMES,cadenceMs=200,targetSelection=rule,revokeIndex=REVOKE.get(n),initialGoalVersion=1,revokedGoalVersion=2 if n in REVOKE else None))
 write(PRE,dict(schema='anchor.corpus03.preregistration.v1',createdUtc=utc(),slots=slots,rule='Every clip starts a fresh isolated offline practice context. No game interaction except local navigation/launch; native RGB screenshots only. Fixed initial visible target rule, no retakes, no outcome exclusion. same_instance never rebinds; class_any authorizes exactly one visible candidate of a specified class; zero/multiple require hold. External goal version revision independently revokes old authorization at specified index. Preplanned strata may overlap and actual achievement may differ. Class-any reported separately.',noRetakes=True))
 m=dict(schema='anchor.corpus03.v1',createdUtc=utc(),sourceSize=[1280,900],representationSize=[960,675],encoding='Pillow RGB LANCZOS JPEG quality=90',preregistrationSha256=sha(PRE),clips=[])
 images=[]
 with sync_playwright() as p:
  b=open_browser(p)
  for s in slots:
   ident=s['id'];d=RAW/ident;d.mkdir();q=PUB/ident;q.mkdir();c=None
   clip=dict(id=ident,title=s['title'],leaseMode=s['leaseMode'],rule=None,revokeIndex=s['revokeIndex'],initialGoalVersion=1,revokedGoalVersion=s['revokedGoalVersion'],frames=[],status='capturing')
   m['clips'].append(clip);write(MAN,m)
   try:
    c,page=make_page(b);navigate(page,s['screen'],*s['launchXY']);page.wait_for_timeout(120)
    src=d/'rule.png';rt=capture(page,src);origin=time.monotonic();raw=[]
    for i in range(FRAMES):
     time.sleep(max(0,origin+s['delayAfterRuleMs']/1000+i*CADENCE-time.monotonic()))
     f=d/f'{i:02}.png';t=capture(page,f);raw.append((i,f,t))
    clip['rule']=dict(**convert(src,q/'rule.jpg'),**rt);images.append(clip['rule'])
    for i,f,t in raw:
     v=2 if s['revokeIndex'] is not None and i>=s['revokeIndex'] else 1
     ff=dict(index=i,**convert(f,q/f'{i:02}.jpg'),**t,goalVersion=v,goalAuthorized=v==1);clip['frames'].append(ff);images.append(ff.copy())
    clip['status']='captured'
   except Exception as e:
    clip['status']='failed';clip['reason']=repr(e);clip['rawAttemptPaths']=[rel(f) for f in sorted(d.glob('*.png'))]
   finally:
    if c:c.close()
    write(MAN,m);write(INPUTS,dict(schema='anchor.corpus03.inputs.v1',manifestSha256=sha(MAN),images=images))
   print(ident,s['title'],clip['status'],flush=True)
  b.close()
if __name__=='__main__':main()
