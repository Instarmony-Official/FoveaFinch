"""Uncut side-by-side spatial crop of the actual original direct and supplemental raw videos.
No speed change, no omitted waiting, no synthetic reenactment, no audio.
"""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import hashlib,json,subprocess,shutil
ROOT=Path(__file__).resolve().parents[1];D=ROOT/'docs/diagram31';base=ROOT/'proof/diagram31-video-render';base.mkdir(exist_ok=True)
a=D/'results/31-access-replan/direct_coordinates';b=D/'supplement/31-access-replan/layered_contract';out=D/'supplement/actual-replan-comparison.mp4';assert not out.exists()
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
x,y=read(a/'trial.json'),read(b/'trial.json')
for q,p in ((x,a),(y,b)):assert q['actualUncutVideo']['sha256']==sha(p/'actual-browser.webm')
ffmpeg=shutil.which('ffmpeg');ffprobe=shutil.which('ffprobe');assert ffmpeg and ffprobe
def duration(f):return float(json.loads(subprocess.check_output([ffprobe,'-v','error','-show_entries','format=duration','-of','json',str(f)]))['format']['duration'])
da,db=duration(a/'actual-browser.webm'),duration(b/'actual-browser.webm');assert da>0 and db>0
im=Image.new('RGB',(1536,850),'#101827');dr=ImageDraw.Draw(im)
def ft(s,bold=False):return ImageFont.truetype('C:/Windows/Fonts/'+('segoeuib.ttf' if bold else 'segoeui.ttf'),s)
def tx(x,y,s,size=24,fill='#eaf1fa',bold=False):dr.text((x,y),s,fill=fill,font=ft(size,bold))
dr.rounded_rectangle((25,130,767,735),radius=20,fill='#1a2639',outline='#344256',width=2);dr.rounded_rectangle((775,130,1517,735),radius=20,fill='#192c39',outline='#347b72',width=2)
tx(32,18,'FOVEAFINCH  /  LAB 031  /  ACTUAL NATIVE EDITING',20,'#83e5ce',True)
tx(30,49,'Safe local action while Max replans',43,'#f6f8ff',True)
tx(32,103,'Same real draw.io task, real editable output, same full-strength Max. Separate runs, not an original paired win.',19,'#b6c5da')
tx(40,143,'DIRECT  ·  ORIGINAL FROZEN TRIAL',21,'#b4c8e4',True);tx(790,143,'LAYERED  ·  SEPARATE STARTUP RECOVERY',21,'#96f0d6',True)
dr.rounded_rectangle((40,176,764,184),radius=4,fill='#354355');dr.rounded_rectangle((790,176,1514,184),radius=4,fill='#425454')
tx(40,632,'5.693 s',39,'#eaf1fa',True);tx(201,644,'revision → first legal mutation',20,'#bccce0')
tx(790,632,'0.747 s',39,'#a2f4df',True);tx(950,644,'revision → first legal mutation',20,'#c4dfdc')
tx(40,689,'2 Max calls  ·  5,909 reported tokens  ·  strict PASS',21,'#d2deef')
tx(790,689,'2 Max calls  ·  4,471 reported tokens  ·  strict PASS',21,'#d2eee9')
tx(30,747,'537 ms of verified physical GUI work overlapped the actual pending Max request in the layered diagnostic.',24,'#9cf2da',True)
tx(30,782,'Amber = actual Max request pending; mint = verified local action overlap. Exact timestamps in recorded logs.',19,'#c6d2e2')
tx(30,810,'Uncut real page crops; no speed changes. Shorter panel holds its last frame. Log-to-video overlay start is approximate.',18,'#9dadc2')
bg=base/'comparison-overlay.png';im.save(bg)
def offsets(t):
 s=t['actualUncutVideo']['browserPageLoadStartNs'];return [((c['actualStartedNs']-s)/1e9,(c['actualCompletedNs']-s)/1e9) for c in t['modelCalls']]
T=max(da,db);pad=max(0,T-db+0.1);pad_a=max(0,T-da+0.1)
f=f"[0:v]crop=676:414:235:75,scale=724:443,setsar=1,setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration={pad_a:.3f}[left];[1:v]crop=676:414:235:75,scale=724:443,setsar=1,setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration={pad:.3f}[right];[2:v][left]overlay=40:190:shortest=1[v1];[v1][right]overlay=790:190:shortest=1[v2]"
last='v2';i=3
for t,px in ((x,40),(y,790)):
 for lo,hi in offsets(t):
  dest=f'v{i}';f+=f";[{last}]drawbox=x={px}:y=176:w=724:h=8:color=0xF5A63B:t=fill:enable='between(t,{lo:.4f},{hi:.4f})'[{dest}]";last=dest;i+=1
for c in y['concurrentWork']:
 if c['actualWallOverlapMs']>0 and c['verified']:
  start=y['actualUncutVideo']['browserPageLoadStartNs'];lo=(max(c['actualEditStartNs'],c['actualRequestStartNs'])-start)/1e9;hi=(min(c['actualEditEndNs'],c['actualRequestEndNs'])-start)/1e9
  dest=f'v{i}';f+=f";[{last}]drawbox=x=790:y=176:w=724:h=8:color=0x8AF4CE:t=fill:enable='between(t,{lo:.4f},{hi:.4f})'[{dest}]";last=dest;i+=1
subprocess.run([ffmpeg,'-v','error','-filter_complex_threads','2','-threads','2','-i',str(a/'actual-browser.webm'),'-threads','2','-i',str(b/'actual-browser.webm'),'-loop','1','-framerate','25','-i',str(bg),'-filter_complex',f,'-map',f'[{last}]','-an','-t',str(T),'-r','25','-c:v','libx264','-threads','2','-preset','veryfast','-crf','20','-pix_fmt','yuv420p','-movflags','+faststart',str(out)],check=True)
meta={'sourceDirect':str(a.relative_to(ROOT)).replace('\\','/')+'/actual-browser.webm','sourceSupplement':str(b.relative_to(ROOT)).replace('\\','/')+'/actual-browser.webm','sourceDirectSha256':sha(a/'actual-browser.webm'),'sourceSupplementSha256':sha(b/'actual-browser.webm'),'sourceDirectVideoDurationSeconds':da,'sourceSupplementVideoDurationSeconds':db,'comparisonDurationSeconds':duration(out),'comparisonSha256':sha(out),'sourceSpatialPageCrop':[235,75,676,414],'noTemporalCutsOrSpeedChange':True,'shorterPanelLastFrameHeld':True,'noAudio':True,'timingOverlayApproximateVideoStart':True,'actualSourceLogsPreserved':True}
(D/'supplement/video-comparison.json').write_text(json.dumps(meta,indent=2)+'\n','utf8');print(meta,flush=True)
