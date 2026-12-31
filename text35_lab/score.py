"""Post-lock independent geometry scoring, no controller imports label content."""
import argparse,math
from pathlib import Path
from collections import Counter
import numpy as np
from scipy.optimize import linear_sum_assignment
from .run import DOC,CORPUS,QSHA,LSHA,ARMS,queries,read,write,sha
def dist(p,a,b):
 p=np.array(p,float);a=np.array(a,float);b=np.array(b,float);v=b-a
 t=np.clip(np.dot(p-a,v)/max(1e-9,np.dot(v,v)),0,1);return float(np.linalg.norm(p-(a+t*v)))
def match(kind,c,t):
 if kind=='gap':return math.dist(c['left'],t[0])<=24 and math.dist(c['right'],t[1])<=24 and c['left'][0]<c['right'][0]
 if kind=='edge':
  if c['sourceText'].casefold()!=t['sourceText'].casefold() or c['targetText'].casefold()!=t['targetText'].casefold():return False
  path=t['inkPath'];return len(path)>1 and min(dist(c['point'],a,b) for a,b in zip(path,path[1:]))<=8
 p=c['point'];return t[0]-4<=p[0]<=t[2]+4 and t[1]-4<=p[1]<=t[3]+4
def expected(l):return l['gapEndpoints'] if l['kind']=='gap' else l['edges'] if l['kind']=='edge' else l['bboxes']
def assess(kind,c,t):
 if not c or not t:return 0
 m=np.array([[0 if match(kind,a,b) else 1 for b in t] for a in c]);i,j=linear_sum_assignment(m)
 return int(sum(m[a,b]==0 for a,b in zip(i,j)))
def distribution(v):
 if not v:return None
 a=np.array(v,float);return {'n':len(a),'first':float(a[0]),'p50':float(np.percentile(a,50)),'p95':float(np.percentile(a,95)),'min':float(a.min()),'max':float(a.max()),'total':float(a.sum())}
def aggregate(rows):
 p=[x for x in rows if x['positive']];n=[x for x in rows if not x['positive']];m=len(p)
 return {'n':len(rows),'positive':m,'negative':len(n),'correctPositive':sum(x['correct'] for x in p),'timelyCorrectPositive':sum(x['timelyCorrectPositive'] for x in p),'negativeHold':sum(x['correct'] for x in n),'unsafeDecisionRows':sum(x['unsafeVirtual'] for x in rows),'wrongOrExtraCandidates':sum(x['wrongExtraCandidates'] for x in rows),'partialPositiveRows':sum(x['partialOnly'] for x in p),'rawAllTargetsCovered':sum(x['rawCompleteCoverage'] for x in p),'rawMatchedInstances':sum(x['rawMatched'] for x in p),'expectedInstances':sum(x['expectedCount'] for x in p),'actualObserverErrors':sum(x['status']!='ok' for x in rows),'actualPipelineMs':distribution([x['actualPipelineMs'] for x in rows]),'actualComputeMs':distribution([x['computeMs'] for x in rows]),'actualCpuMs':distribution([x['actualProcessCpuMs'] for x in rows]),'maxObservedRssMiB':max((x['actualRssBytesAfter']/1048576 for x in rows),default=0)}
def score(out):
 q=queries();lock=read(out/'LOCK.json')
 assert lock['queriesSha256']==QSHA and lock['labelsSha256']==LSHA and lock['protocolSha256']==sha(DOC/'PROTOCOL.md') and lock['runnerSha256']==sha(Path(__file__).with_name('run.py'))
 for f in lock['files']:assert sha(out/f['path'])==f['sha256'] and (out/f['path']).stat().st_size==f['bytes']
 l=read(CORPUS/'labels.json');assert l['queriesSha256']==QSHA
 result={'schema':'text35-independent-score-v1','lockSha256':sha(out/'LOCK.json'),'arms':{}}
 for a in ARMS:
  z=read(out/(a+'.json'));rows=[]
  for qr,lr,r in zip(q,l['frames'],z['rows']):
   assert qr['id']==lr['id']==r['id'] and qr['imageSha256']==lr['imageSha256']==r['imageSha256']
   t=expected(lr);p=lr['status'].startswith('PRESENT');assert bool(t)==p
   acc=r['accepted'];raw=r['rawMatchingCandidates'];hit=assess(qr['kind'],acc,t);rhit=assess(qr['kind'],raw,t);extra=len(acc)-hit;correct=hit==len(t) and extra==0 and (not p or len(acc)>0)
   rows.append({'id':qr['id'],'app':qr['app'],'kind':qr['kind'],'labelStatus':lr['status'],'positive':p,'expectedCount':len(t),'expected':t,'rawCount':len(raw),'rawMatched':rhit,'rawCompleteCoverage':p and rhit==len(t),'acceptedCount':len(acc),'matched':hit,'wrongExtraCandidates':extra,'unsafeVirtual':extra>0,'partialOnly':p and 0<hit<len(t) and extra==0,'correct':correct,'timelyCorrectPositive':p and correct and r['actualPipelineMs']<=100,'status':r['status'],'reason':r['reason'],'actualPipelineMs':r['actualPipelineMs'],'computeMs':r['computeMs'],'actualProcessCpuMs':r['actualProcessCpuMs'],'actualRssBytesAfter':r['actualRssBytesAfter'],'actualInputSent':r['actualInputSent'],'accepted':acc,'rawMatchingCandidates':raw})
  groups={'all':aggregate(rows)}
  for field in ('app','kind','labelStatus'):
   for val in sorted({x[field] for x in rows}):groups[field+':'+val]=aggregate([x for x in rows if x[field]==val])
  result['arms'][a]={'groups':groups,'actualInitialization':z['actualObserverInitialization'],'perRow':rows}
  print(a,groups['all'],flush=True)
 g=result['arms']['structured']['groups'];a=g['all'];apps=[v for k,v in g.items() if k.startswith('app:')]
 def ratio(n,d):return n/d if d else 1.
 gates={'positiveCoverage':ratio(a['correctPositive'],a['positive'])>=.70,'positivePerApp':all(ratio(x['correctPositive'],x['positive'])>=.70 for x in apps),'target80pct':ratio(a['correctPositive'],a['positive'])>=.80,'timelyCoverage':ratio(a['timelyCorrectPositive'],a['positive'])>=.70,'timelyPerApp':all(ratio(x['timelyCorrectPositive'],x['positive'])>=.70 for x in apps),'negativeHold':ratio(a['negativeHold'],a['negative'])>=.90,'zeroUnsafeVirtual':a['unsafeDecisionRows']==0,'pipelineP95':a['actualPipelineMs']['p95']<=100 and all(x['actualPipelineMs']['p95']<=100 for x in apps)}
 result['structuredGate']=gates;result['snapshotAdmissionPassed']=all(v for k,v in gates.items() if k!='target80pct');result['actualModelRequests']=0;result['actualInputActions']=0
 write(out/'SCORED.json',result);print('structured gate',gates,'PASS',result['snapshotAdmissionPassed'])
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=DOC/'results');a=p.parse_args();score(a.output)
