"""New secondary independent post-lock score. Primary result remains immutable."""
import argparse
from pathlib import Path
from .secondary_run import DOC,CORPUS,QSHA,LSHA,ARMS,queries,read,write,sha
from .score import assess,expected,aggregate
def score(out):
 q=queries();lock=read(out/'LOCK.json')
 assert lock['queriesSha256']==QSHA and lock['labelsSha256']==LSHA and lock['protocolSha256']==sha(DOC/'SECONDARY_PROTOCOL.md') and lock['runnerSha256']==sha(Path(__file__).with_name('secondary_run.py')) and lock['primaryLockSha256']==sha(DOC/'results/LOCK.json')
 for f in lock['files']:assert sha(out/f['path'])==f['sha256'] and (out/f['path']).stat().st_size==f['bytes']
 l=read(CORPUS/'labels.json');assert l['queriesSha256']==QSHA
 result={'schema':'text35-secondary-independent-score-v1','lockSha256':sha(out/'LOCK.json'),'primaryLockSha256':lock['primaryLockSha256'],'arms':{}}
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
 g=result['arms']['region_complete']['groups'];a=g['all'];apps=[v for k,v in g.items() if k.startswith('app:')]
 def ratio(n,d):return n/d if d else 1.
 gates={'positiveCoverage':ratio(a['correctPositive'],a['positive'])>=.70,'positivePerApp':all(ratio(x['correctPositive'],x['positive'])>=.70 for x in apps),'target80pct':ratio(a['correctPositive'],a['positive'])>=.80,'timelyCoverage':ratio(a['timelyCorrectPositive'],a['positive'])>=.70,'timelyPerApp':all(ratio(x['timelyCorrectPositive'],x['positive'])>=.70 for x in apps),'negativeHold':ratio(a['negativeHold'],a['negative'])>=.90,'zeroUnsafeVirtual':a['unsafeDecisionRows']==0,'pipelineP95':a['actualPipelineMs']['p95']<=100 and all(x['actualPipelineMs']['p95']<=100 for x in apps)}
 live=read(DOC/'results/live-v2.json')
 gates['liveFullDigest20Hz']=live['actualDistinctRGBHz']>=20 and live['actualReceiptToDigestP95Ms']<=100 and not live['ackErrors'] and not live['overflow']
 result['secondaryGate']=gates;result['secondaryAdmissionPassed']=all(v for k,v in gates.items() if k!='target80pct');result['actualModelRequests']=0;result['actualInputActions']=0
 write(out/'SCORED.json',result);print('secondary gates',gates,'PASS',result['secondaryAdmissionPassed'])
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=DOC/'secondary-results');a=p.parse_args();score(a.output)
