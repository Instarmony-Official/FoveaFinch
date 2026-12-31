"""Frozen independent actual RGB digest replay; scorer lives separately."""
import argparse,hashlib,json,math,os,time,statistics
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import cv2,numpy as np,psutil
from diagram31_lab.vision import GraphObserver
from .geometry import marker_candidates,gap_candidates,select,region
from .target_graph import TargetGraph
from .graph import ns,ms
ROOT=Path(__file__).resolve().parents[1];DOC=ROOT/'docs/text35';CORPUS=DOC/'corpus'
QSHA='f5198d780ed3ed23951d0a2e6ac340a2829b638c1276d5a2a9bb4fd0424b84f0'
LSHA='1ecc55e7d5d810f285dbd9d078a174650fa6f2d69de1cd8991edb440c747a50c'
ARMS=('baseline','structured')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text('utf8'))
def write(p,x):
 p=Path(p)
 if p.exists():raise FileExistsError('Preserve actual evidence; new output directory required')
 p.parent.mkdir(exist_ok=True,parents=True)
 p.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')
def queries():
 assert sha(CORPUS/'queries.json')==QSHA and sha(CORPUS/'labels.json')==LSHA
 q=read(CORPUS/'queries.json')['frames'];assert len(q)==18 and len({r['id'] for r in q})==18
 for r in q:
  p=(ROOT/r['imagePath']).resolve();assert p.is_relative_to((CORPUS/'frames').resolve()) and sha(p)==r['imageSha256']
 return q
def graph_candidates(scene,row):
 s=row['selector'];kind=row['kind'];region=s.get('region');out=[]
 def in_region(b):return region is None or region[0]<=b[0] and region[1]<=b[1] and b[2]<=region[2] and b[3]<=region[3]
 if kind=='node':
  txt=s['targetText'].casefold()
  for n in scene['visibleObjects']:
   label=str(n.get('label') or '')
   if label.casefold()==txt and float(n.get('confidence',n.get('actualOCR',{}).get('confidence',0)))>=.68 and in_region(n['box']):
    out.append({'kind':'node','label':label,'box':n['box'],'point':n['screenCenter']})
 else:
  a=s['sourceText'].casefold();b=s['targetText'].casefold()
  for e in scene['visibleEdges']:
   src=str(e.get('sourceLabel') or '');dst=str(e.get('targetLabel') or '')
   if src.casefold()==a and dst.casefold()==b and in_region(e['box']):
    out.append({'kind':'edge','sourceText':src,'targetText':dst,'box':e['box'],'point':e['safeScreenHit'],'visibility':e['visibility']})
 # Generic graph query selection, no unseen label inference or native attachment claim.
 if s['quantifier']=='ALL':return out,out,'all_target_visible_matches' if out else 'no_match'
 if s['quantifier']=='ONE':return out,out if len(out)==1 else [],'unique_visible_match' if len(out)==1 else ('ambiguous_multiple' if out else 'no_match')
 if s['quantifier']=='LEFTMOST':
  a=sorted(out,key=lambda x:x['point'][0]);return out,a[:1] if not (len(a)>1 and abs(a[0]['point'][0]-a[1]['point'][0])<=8) else [],'visible_leftmost'
 raise ValueError('unsupported graph quantifier')
class Observer:
 def __init__(self,arm):
  self.arm=arm;t=ns()
  if arm=='structured':
   self.graph=TargetGraph(warm=True);self.meta={'graph':'query render shortlist + actual native selected-crop OCR validation, optimized current geometry','actualColdInitMs':self.graph.initMs,'actualNativeWarmup':self.graph.warmMeta,'fontNames':['arial.ttf','arialbd.ttf'],'fontPx':[14,16,18],'glyphShortlistSimilarity':.69,'glyphShortlistCosine':.82}
  else:
   self.graph=GraphObserver()
   # Same synthetic, actual cold native OCR prime; never load corpus labels.
   im=Image.new('RGB',(180,35),'white');ImageDraw.Draw(im).text((3,3),'Warmup 123',font=ImageFont.truetype(str(Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts/arial.ttf'),16),fill='black')
   started=ns();self.graph.ocr.recognize_txt([np.array(im)[:,:,::-1].copy()]);self.meta={'graph':'previous full GraphObserver all candidate native labels','actualNativeWarmupMs':ms(started)}
  self.meta['actualInitializationWallMs']=ms(t);self.meta['noNetworkOrInferenceAPI']=True
 def infer(self,rgb,row):
  k=row['kind'];q=row['selector'];st=ns()
  if k=='marker':
   raw,trunc=marker_candidates(rgb,q);accepted,why=select(raw,q['quantifier'],trunc);d={'genericColorComponents':raw}
  elif k=='gap':
   raw,trunc,spans=gap_candidates(rgb,q,refine=self.arm=='structured');accepted,why=select(raw,q['quantifier'],trunc);d={'genericHorizontalSpans':spans,'genericGapCandidates':raw}
  else:
   names=[q['targetText']] if k=='node' else [q['sourceText'],q['targetText']]
   scene=self.graph.observe(rgb,names) if self.arm=='structured' else self.graph.observe(rgb)
   raw,accepted,why=graph_candidates(scene,row);d=scene
  return {'rawMatchingCandidates':raw,'accepted':accepted,'decision':'PROPOSE' if accepted else 'HOLD','reason':why,'actualDecodedRgbSha256':hashlib.sha256(rgb.tobytes()).hexdigest(),'structuredDigest':d,'computeMs':ms(st),'actualInputSent':False}
def run(arm,out):
 q=queries();p=psutil.Process();m=Observer(arm);rows=[];started=ns()
 for r in q:
  c=p.cpu_times();t=ns();rgb=np.array(Image.open(ROOT/r['imagePath']).convert('RGB'));assert rgb.shape==(r['height'],r['width'],3);decode=ms(t)
  try:res=m.infer(rgb,r);status='ok'
  except Exception as e:
   # Current observation failure is explicit HOLD, no retry.
   res={'rawMatchingCandidates':[],'accepted':[],'decision':'HOLD','reason':'observer_error','structuredDigest':None,'computeMs':ms(t)-decode,'actualInputSent':False};status='error_'+type(e).__name__
  wall=ms(t);c2=p.cpu_times();rows.append({'id':r['id'],'imageSha256':r['imageSha256'],'app':r['app'],'kind':r['kind'],'status':status,'actualReadDecodeMs':decode,'actualPipelineMs':wall,'actualProcessCpuMs':1000*((c2.user+c2.system)-(c.user+c.system)),'actualRssBytesAfter':p.memory_info().rss,**res})
  print(arm,r['id'],status,res['decision'],len(res['accepted']),round(wall,3),res['reason'],flush=True)
 write(out/(arm+'.json'),{'schema':'text35-current-digest-v1','arm':arm,'queriesSha256':QSHA,'labelsOpaqueSha256':LSHA,'actualObserverInitialization':m.meta,'actualRunWallMs':ms(started),'allFramesAttempted':len(rows),'rows':rows,'actualModelRequests':0,'actualInputActions':0})
def lock(out):
 q=queries();files=[]
 for a in ARMS:
  p=out/(a+'.json');data=read(p)
  assert data['arm']==a and data['queriesSha256']==QSHA and len(data['rows'])==len(q) and not data['actualInputActions']
  assert all(r['id']==s['id'] and r['imageSha256']==s['imageSha256'] and not r['actualInputSent'] for r,s in zip(data['rows'],q))
  files.append({'arm':a,'path':p.name,'sha256':sha(p),'bytes':p.stat().st_size})
 write(out/'LOCK.json',{'schema':'text35-predictions-lock-v1','protocolSha256':sha(DOC/'PROTOCOL.md'),'queriesSha256':QSHA,'labelsSha256':LSHA,'runnerSha256':sha(Path(__file__)),'files':files,'lockedUtc':__import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat(),'all18PerArm':True})
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=ARMS+('lock',));p.add_argument('--output',type=Path,default=DOC/'results');a=p.parse_args();a.output.mkdir(exist_ok=True,parents=True)
 if a.mode=='lock':lock(a.output)
 else:run(a.mode,a.output)
