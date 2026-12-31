"""Frozen pixel-only replay. No annotation parser or input API in this module."""
import argparse,json,math,os,re,time,unicodedata,threading
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import psutil
from PIL import Image
from .prepare import ROOT,sha
PATH=ROOT/'docs/mirage33';CORPUS=PATH/'corpus'
QUERY_SHA='18dbd47f9563c3ece170cc969592ec8f5d30fb0c8bbeb952fbe2ef01a4848ef2'
LABEL_SHA='81fdd80cb85ccb8968742b4ca0f418ce7a07e0e9a8d9b71b74c2a6271576f173'
RAW_MIN=.30;ADMIT=.50;NMS_IOU=.65;LEASE_IOU=.30;DEADLINES=(100,500);ARMS=('roi06','mirage','routed')
def ns():return time.perf_counter_ns()
def ms(x):return x/1e6
def dump(path,data):
 path=Path(path);path.parent.mkdir(exist_ok=True,parents=True);p=path.with_suffix(path.suffix+'.partial')
 if path.exists() or p.exists():raise FileExistsError('Retain existing result; use new output directory')
 p.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8');p.replace(path)
def read(path):return json.loads(Path(path).read_text('utf8'))
def query_only():
 assert sha(CORPUS/'queries.json')==QUERY_SHA and sha(CORPUS/'labels.json')==LABEL_SHA
 q=read(CORPUS/'queries.json')['frames'];assert len(q)==27 and len({r['id'] for r in q})==27
 for r in q:
  p=(ROOT/r['imagePath']).resolve();assert p.is_relative_to((CORPUS/'frames').resolve()) and p.suffix.lower()=='.png' and sha(p)==r['imageSha256']
 return q
def load(q):
 a=np.array(Image.open(ROOT/q['imagePath']).convert('RGB'));assert a.shape==(q['height'],q['width'],3)
 return a
def words(s):return re.findall(r'[^\W_]+',unicodedata.normalize('NFKC',str(s)).casefold())
def noun(s):
 # Generic noun phrase before spatial modifiers; never use a task-specific vocabulary.
 t=re.split(r'\b(?:in|on|at|near|under|above|beside|next to)\b',s,1,flags=re.I)[0]
 neutral={'a','an','the','icon','button','control','symbol','tool'}
 w=[w for w in words(t) if w not in neutral];return w or words(t)
def match_visual(concept,descriptor):
 def sing(s):return s[:-1] if len(s)>4 and s.endswith('s') else s
 return set(map(sing,noun(concept)))<=set(map(sing,words(descriptor)))
def iou(a,b):
 x=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
 y=(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-x
 return x/y if y>0 else 0
def point(b):return [(b[0]+b[2])/2,(b[1]+b[3])/2]
def bounded_box(b,w,h,normalized=False):
 if not isinstance(b,(list,tuple)) or len(b)!=4:return None
 if any(not isinstance(x,(int,float)) or not math.isfinite(x) for x in b):return None
 x,y,z,t=map(float,b)
 if normalized:x,z=x*w/1000,z*w/1000;y,t=y*h/1000,t*h/1000
 if not (0<=x<z<=w and 0<=y<t<=h):return None
 return [x,y,z,t]
def candidate(b,s,d,q,source,normalized=False):
 b=bounded_box(b,q['width'],q['height'],normalized)
 try:s=float(s)
 except (TypeError,ValueError):return None
 if b is None or not math.isfinite(s) or not RAW_MIN<=s<=1:return None
 return {'box':b,'score':s,'descriptor':d,'source':source}
def choose(c):
 out=[]
 for x in sorted([x for x in c if x is not None],key=lambda a:-a['score']):
  if not any(iou(x['box'],y['box'])>=NMS_IOU for y in out):out.append(x)
 if len(out)!=1:return out,None,'missing_match' if not out else 'multiple_distinct_matches'
 if out[0]['score']<ADMIT:return out,None,'weak_unique_match'
 return out,out[0],'unique'
def mirage_matches(raw,q):
 out=[]
 if q['kind']=='text':
  for s in raw.get('text',[]):
   d=s.get('string','')
   if words(d)==words(q['targetText']):out.append(candidate(s.get('bbox'),s.get('score'),d,q,'native_mirage_text',True))
 else:
  for s in raw.get('objects',[]):
   d=s.get('name','')+' '+json.dumps(s.get('description',{}),ensure_ascii=False)
   if match_visual(q['targetConcept'],d):out.append(candidate(s.get('bbox'),s.get('score'),d,q,'native_mirage_object',True))
 return choose(out)

class RoutedObserver:
 """Task-type visible routing: established RapidOCR text / official native OmDet visual phrases."""
 def __init__(self):
  os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',DO_NOT_TRACK='1')
  from miniwob_lab.vision import Vision
  from anchor_lab.offline_omdet29 import OfflineOmDet
  import cv2
  self.cv=cv2;cv2.setNumThreads(2);self.ocr=Vision();self.det=OfflineOmDet('fp32')
  self.meta={'route':'query kind text=RapidOCR, visual=OmDet (both frozen known baseline components)','ocrActualInitMs':self.ocr.init_ms,'detector':self.det.metadata(),'ocrNativeScreenScale':1,'ocrEngine':'PP-OCRv6_det_small / PP-OCRv6_rec_small ONNX CPU, project installed models','ocrEngineThreads':2,'actualModelLoaded':True}
 def infer(self,rgb,q):
  if q['kind']=='text':
   t=ns();r=self.ocr.ocr(self.cv.cvtColor(rgb,self.cv.COLOR_RGB2BGR),use_cls=False,text_score=.35);raw=[]
   for b,s,c in zip(r.boxes if r.boxes is not None else [],r.txts if r.txts is not None else [],r.scores if r.scores is not None else []):
    b=np.asarray(b,dtype=float);lo=b.min(axis=0);hi=b.max(axis=0)
    raw.append({'box':[float(lo[0]),float(lo[1]),float(hi[0]),float(hi[1])],'string':s,'score':float(c)})
   return {'route':'RapidOCR','text':raw}, {'actualInferencePipelineMs':ms(ns()-t),'actualModelForward':True}
  v=self.det;t=v.torch;labels=[' '.join(noun(q['targetConcept']))]
  t.cuda.synchronize();t.cuda.reset_peak_memory_stats();start=ns()
  ins=v.processor(images=Image.fromarray(rgb),text=labels,return_tensors='pt');p=ns()
  ins={k:(x.to(v.device) if hasattr(x,'to') else x) for k,x in ins.items()};t.cuda.synchronize();x=ns()
  with t.inference_mode():
   v.actual_forwards+=1;raw=v.model(**ins)
  t.cuda.synchronize();y=ns()
  o=SimpleNamespace(decoder_coord_logits=raw.decoder_coord_logits.detach().float().cpu(),decoder_class_logits=raw.decoder_class_logits.detach().float().cpu(),classes_structure=raw.classes_structure.detach().cpu())
  assert t.isfinite(o.decoder_coord_logits).all() and t.isfinite(o.decoder_class_logits).all()
  z=ns();a=v.processor.post_process_grounded_object_detection(o,text_labels=labels,target_sizes=[tuple(rgb.shape[:2])],threshold=RAW_MIN,nms_threshold=.50,max_num_det=100)[0]
  found=[{'box':b,'score':float(s),'label':labels[int(l)]} for b,s,l in zip(a['boxes'].tolist(),a['scores'].tolist(),a['labels'].tolist())]
  return {'route':'OmDet','queryLabels':labels,'objects':found}, {'actualInferencePipelineMs':ms(ns()-start),'prepMs':ms(p-start),'transferMs':ms(x-p),'forwardMs':ms(y-x),'readbackMs':ms(z-y),'officialPostprocessMs':ms(ns()-z),'actualPeakGpuAllocatedBytes':t.cuda.max_memory_allocated(),'actualPeakGpuReservedBytes':t.cuda.max_memory_reserved(),'actualModelForward':True}
 def matches(self,r,q):
  if q['kind']=='text':
   return choose([candidate(s['box'],s['score'],s['string'],q,'native_rapidocr') for s in r['text'] if words(s['string'])==words(q['targetText'])])
  return choose([candidate(s['box'],s['score'],s['label'],q,'native_omdet') for s in r['objects']])

class RoiReplay:
 """Conditional seed tracking only, no semantic discovery; source gaps are real."""
 def __init__(self):
  import cv2;cv2.setNumThreads(2)
  from anchor_lab.roi06 import ForegroundRoiTracker
  from anchor_lab.geometry05 import propose
  self.Tracker=ForegroundRoiTracker;self.propose=propose;self.trackers={}
  self.meta={'tracker':'unmodified ROI06 point geometry + same-instance lifecycle','observationTime':'real frozen source elapsedMs, no interpolation','seed':'initial explicit author authorization point','appliesTo':'same_instance only','noModel':True}
 def track(self,q,rgb):
  if q['leaseMode']!='same_instance':return None,'not_applicable',None
  k=(q['sequenceId'],q['taskVersion']);obs=q['elapsedMs'];seed=q.get('authorizedSeedPoint')
  if seed is not None:
   if k in self.trackers:raise RuntimeError('duplicate seed for same lease')
   geom,why=self.propose(rgb,seed)
   if geom is None:self.trackers[k]=None;return None,'seed_geometry_'+why,None
   tr=self.Tracker(rgb,geom,obs);self.trackers[k]=tr;b=bounded_box(geom.box,q['width'],q['height'])
   return ({'box':b,'score':float(geom.score),'descriptor':'explicit authorized point geometry','source':'roi06_seed'} if b else None),'seed_'+why,tr.trace()
  tr=self.trackers.get(k)
  if tr is None:return None,'no_valid_seed',None
  estimate,why=tr.update(rgb,obs,deadline_ns=ns()+100_000_000)
  b=bounded_box(estimate.box,q['width'],q['height']) if estimate else None
  return ({'box':b,'score':float(estimate.confidence),'descriptor':'same-instance visual continuity','source':'roi06_update'} if b else None),why,tr.trace()

def lease_guard(q,proposal,roi):
 if proposal is None:return None,'no_admitted_semantic_match'
 if q['leaseMode']!='same_instance':return proposal,'fresh_or_class_any_current_match'
 if roi['candidate'] is None:return None,'same_instance_no_current_continuity'
 if iou(proposal['box'],roi['candidate']['box'])>=LEASE_IOU:return proposal,'same_instance_overlapping_current_geometry'
 x,y=point(proposal['box']);a,b,c,d=roi['candidate']['box']
 if a<=x<=c and b<=y<=d:return proposal,'same_instance_center_inside_current_geometry'
 return None,'same_instance_position_conflict'

class Resource:
 def __init__(self):
  self.p=psutil.Process();self.done=threading.Event();self.peak=self.p.memory_info().rss;self.t=threading.Thread(target=self.sample,daemon=True)
 def sample(self):
  while not self.done.wait(.02):self.peak=max(self.peak,self.p.memory_info().rss)
 def __enter__(self):self.t.start();return self
 def __exit__(self,*args):self.done.set();self.t.join()
def run(arm,out):
 q=query_only();p=psutil.Process();started=ns()
 if arm!='roi06':
  rr=read(out/'roi06.json');assert rr['querySha256']==QUERY_SHA and len(rr['rows'])==len(q);roi={x['id']:x for x in rr['rows']}
 with Resource() as res:
  t=ns()
  if arm=='roi06':m=RoiReplay()
  elif arm=='mirage':
   from .runtime import NativeMirage
   m=NativeMirage(8)
  else:m=RoutedObserver()
  init_ms=ms(ns()-t);rows=[]
  for i,x in enumerate(q):
   c=p.cpu_times();start=ns();rgb=load(x);decoded=ns()
   row={'id':x['id'],'imageSha256':x['imageSha256'],'sequenceId':x['sequenceId'],'taskVersion':x['taskVersion'],'kind':x['kind'],'leaseMode':x['leaseMode'],'sourceElapsedMs':x['elapsedMs'],'actualInputSent':False}
   try:
    if arm=='roi06':
     proposal,why,trace=m.track(x,rgb);raw=None;match=[proposal] if proposal else [];guarded=proposal;guardwhy=why;modeltime={};row['trace']=trace
    else:
     raw,modeltime=m.infer(rgb) if arm=='mirage' else m.infer(rgb,x)
     match,proposal,why=mirage_matches(raw,x) if arm=='mirage' else m.matches(raw,x)
     r=roi[x['id']];assert r['imageSha256']==x['imageSha256'];guarded,guardwhy=lease_guard(x,proposal,r)
    status='ok'
   except Exception as e:
    status='error:'+type(e).__name__+':'+str(e)[:350];raw=None;match=[];proposal=None;guarded=None;why=guardwhy='observer_error';modeltime={}
   end=ns();c2=p.cpu_times();total=ms(end-start);roi_ms=roi[x['id']]['observerComputeMs'] if arm!='roi06' and x['leaseMode']=='same_instance' else 0.;combined=total+roi_ms
   row.update(status=status,rawNativeOutput=raw,matchingCandidates=match,candidate=proposal,candidateReason=why,leaseGuardedCandidate=guarded,leaseGuardReason=guardwhy,actualReadDecodeMs=ms(decoded-start),observerComputeMs=ms(end-decoded),actualPipelineMs=total,roiSequentialAdditionalComputeMs=roi_ms,combinedSequentialPipelineMs=combined,processCpuMs=1000*((c2.user+c2.system)-(c.user+c.system)),rssBytesAfter=p.memory_info().rss,actualStageTimings=modeltime,deadlineCandidates={str(k):guarded if combined<=k else None for k in DEADLINES})
   rows.append(row);print(arm,i+1,'/',len(q),x['id'],round(total,2),status,why,guardwhy,flush=True)
  data={'schema':'mirage33-observer-v1','arm':arm,'querySha256':QUERY_SHA,'labelSha256OpaqueVerification':LABEL_SHA,'corpusRows':len(q),'actualInitializationWallMs':init_ms,'actualRunWallMs':ms(ns()-started),'actualPeakSampledProcessRssBytes':res.peak,'actualAnyInput':False,'modelMetadata':m.meta,'rows':rows}
 dump(out/(arm+'.json'),data)
def lock(out):
 q=query_only();files=[]
 for a in ARMS:
  p=out/(a+'.json');d=read(p);assert d['arm']==a and d['querySha256']==QUERY_SHA and len(d['rows'])==len(q)
  for r,s in zip(d['rows'],q):assert r['id']==s['id'] and r['imageSha256']==s['imageSha256'] and r['actualInputSent'] is False
  files.append({'arm':a,'name':p.name,'sha256':sha(p),'bytes':p.stat().st_size})
 dump(out/'RUNLOCK.json',{'schema':'mirage33-lock-v1','querySha256':QUERY_SHA,'labelSha256':LABEL_SHA,'protocolSha256':sha(PATH/'PROTOCOL.md'),'runnerSha256':sha(Path(__file__)),'results':files,'lockedUtc':__import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat(),'all27PerArm':True})
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('arm',choices=ARMS+('lock',));p.add_argument('--output',type=Path,default=PATH/'results');a=p.parse_args()
 a.output.mkdir(exist_ok=True,parents=True)
 if a.arm=='lock':lock(a.output)
 else:run(a.arm,a.output)
