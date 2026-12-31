"""New separately frozen secondary region/role feasibility. Never replays primary labels."""
import argparse,hashlib,json,math
from pathlib import Path
from PIL import Image
import numpy as np,psutil
from .run import ROOT,DOC,Observer,graph_candidates,read,write,sha
from .graph import ns,ms
from .region_graph import RegionGraph
from .role_geometry import marker_role_candidates
from .geometry import select,region
CORPUS=DOC/'secondary'
QSHA='7952c2f9767bed9739f1b89484b8fed539d01eeecf8db84ccfd4b60390d33a9b'
LSHA='ea3881515da34a60920d73bedfeff37277f09ff64b024df4ea066a7e973c363d'
ARMS=('legacy','region_complete')
def queries():
 assert sha(CORPUS/'queries.json')==QSHA and sha(CORPUS/'labels.json')==LSHA
 q=read(CORPUS/'queries.json')['frames'];assert len(q)==16 and len({r['id'] for r in q})==16
 old=read(DOC/'corpus/queries.json')['frames'];assert not ({r['imageSha256'] for r in old}&{r['imageSha256'] for r in q})
 for r in q:
  p=(ROOT/r['imagePath']).resolve();assert p.is_relative_to((CORPUS/'frames').resolve()) and sha(p)==r['imageSha256']
 return q
def strict_graph(scene,q):
 raw,accepted,why=graph_candidates(scene,q)
 names={str(q['selector']['targetText']).casefold()}
 if q['kind']=='edge':names.add(q['selector']['sourceText'].casefold())
 blocked=bool(scene['unreadableCurrentTextRegions'] or scene['unresolvedStructuralTextRegions'])
 # Current clipped region is never actionable. Exact other-label clipping does
 # not block unrelated task, but unknown or matching clipped text is uncertain.
 relevant_clipped=[r for r in scene['visibleObjects'] if r['clippedRegion'] and (not r['label'] or r['label'].casefold() in names)]
 if relevant_clipped:blocked=True
 if blocked and accepted:return raw,[],'uncertain_current_glyph_or_clipped_region'
 return raw,accepted,why
class SecondaryObserver:
 def __init__(self,arm):
  self.arm=arm;t=ns()
  if arm=='legacy':self.o=Observer('structured');self.meta=self.o.meta
  else:
   self.o=RegionGraph(targeted=True,complete_verification=True);self.meta={'noFixedPageAspect':True,'completeCurrentGlyphVerification':True,'realColdInitMs':self.o.initMs,'nativeSyntheticWarmup':self.o.warmMeta,'noProviderOrNetwork':True}
  self.meta=self.meta|{'actualTotalInitializationMs':ms(t)}
 def infer(self,rgb,row):
  if self.arm=='legacy':return self.o.infer(rgb,row)
  t=ns();s=row['selector']
  if row['kind']=='marker':
   raw,trunc=marker_role_candidates(rgb,s);accepted,why=select(raw,s['quantifier'],trunc);digest={'currentRoleQualifiedMarkerCandidates':raw}
  else:
   names=[s['targetText']] if row['kind']=='node' else [s['sourceText'],s['targetText']]
   digest=self.o.observe(rgb,region(s,rgb.shape),names);raw,accepted,why=strict_graph(digest,row)
  return {'rawMatchingCandidates':raw,'accepted':accepted,'decision':'PROPOSE' if accepted else 'HOLD','reason':why,'actualDecodedRgbSha256':hashlib.sha256(rgb.tobytes()).hexdigest(),'structuredDigest':digest,'computeMs':ms(t),'actualInputSent':False}
def run(arm,out):
 q=queries();p=psutil.Process();m=SecondaryObserver(arm);rows=[];started=ns()
 for r in q:
  c=p.cpu_times();t=ns();rgb=np.array(Image.open(ROOT/r['imagePath']).convert('RGB'));assert rgb.shape==(r['height'],r['width'],3);decode=ms(t)
  try:res=m.infer(rgb,r);status='ok'
  except Exception as e:
   res={'rawMatchingCandidates':[],'accepted':[],'decision':'HOLD','reason':'observer_error','structuredDigest':None,'computeMs':ms(t)-decode,'actualInputSent':False};status='error_'+type(e).__name__
  wall=ms(t);c2=p.cpu_times();rows.append({'id':r['id'],'imageSha256':r['imageSha256'],'app':r['app'],'kind':r['kind'],'status':status,'actualReadDecodeMs':decode,'actualPipelineMs':wall,'actualProcessCpuMs':1000*((c2.user+c2.system)-(c.user+c.system)),'actualRssBytesAfter':p.memory_info().rss,**res})
  print(arm,r['id'],status,res['decision'],len(res['accepted']),round(wall,3),res['reason'],flush=True)
 write(out/(arm+'.json'),{'schema':'text35-secondary-digest-v1','arm':arm,'queriesSha256':QSHA,'labelsOpaqueSha256':LSHA,'actualObserverInitialization':m.meta,'actualRunWallMs':ms(started),'allFramesAttempted':len(rows),'rows':rows,'actualModelRequests':0,'actualInputActions':0})
def lock(out):
 q=queries();files=[]
 for a in ARMS:
  p=out/(a+'.json');data=read(p)
  assert data['arm']==a and data['queriesSha256']==QSHA and len(data['rows'])==len(q) and not data['actualInputActions']
  assert all(r['id']==s['id'] and r['imageSha256']==s['imageSha256'] and not r['actualInputSent'] for r,s in zip(data['rows'],q))
  files.append({'arm':a,'path':p.name,'sha256':sha(p),'bytes':p.stat().st_size})
 write(out/'LOCK.json',{'schema':'text35-secondary-lock-v1','protocolSha256':sha(DOC/'SECONDARY_PROTOCOL.md'),'queriesSha256':QSHA,'labelsSha256':LSHA,'runnerSha256':sha(Path(__file__)),'primaryLockSha256':sha(DOC/'results/LOCK.json'),'files':files,'lockedUtc':__import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat(),'all16PerArm':True})
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=ARMS+('lock',));p.add_argument('--output',type=Path,default=DOC/'secondary-results');a=p.parse_args();a.output.mkdir(exist_ok=True,parents=True)
 if a.mode=='lock':lock(a.output)
 else:run(a.mode,a.output)
