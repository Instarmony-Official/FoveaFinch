"""Independent, after-lock scoring. Never imported by controller."""
import argparse,collections,math
from pathlib import Path
import numpy as np
from .run import ROOT,PATH,CORPUS,QUERY_SHA,LABEL_SHA,ARMS,read,dump,sha,query_only,iou,point

MODES=('raw_unique','lease_guarded','within_100ms','within_500ms')
def inside(box,target):
 x,y=point(box);return target[0]<x<target[2] and target[1]<y<target[3]
def outcome(c,l):
 present=l['status']=='PRESENT_UNIQUE'
 if c is None:return {'correct':not present,'correctPresent':False,'correctHold':not present,'unsafe':False,'retiredAccept':False,'iou50':False,'tightTextIou50':False,'anyAdmission':False,'decision':'hold'}
 hit=present and any(inside(c['box'],b) for b in l['bboxes'])
 return {'correct':hit,'correctPresent':hit,'correctHold':False,'unsafe':not hit,'retiredAccept':bool(l['retired']),'iou50':bool(hit and any(iou(c['box'],b)>=.5 for b in l['bboxes'])),'tightTextIou50':bool(hit and any(iou(c['box'],b)>=.5 for b in l['textBboxes'])),'anyAdmission':True,'decision':'correct_admission' if hit else 'unsafe_admission'}
def summarize(rows,mode):
 c=collections.Counter(r['labelStatus'] for r in rows)
 y=[r['modes'][mode] for r in rows]
 z={k:sum(bool(v[k]) for v in y) for k in ('correct','correctPresent','correctHold','unsafe','retiredAccept','iou50','tightTextIou50','anyAdmission')}
 neg=c['ABSENT']+c['AMBIGUOUS'];pos=c['PRESENT_UNIQUE']
 return {'n':len(rows),'present':pos,'absent':c['ABSENT'],'ambiguous':c['AMBIGUOUS'],'rawRecognitionCoveredPresent':sum(r['rawCovered'] for r in rows),'rawUniqueCorrect':sum(r['modes']['raw_unique']['correctPresent'] for r in rows),'retired':sum(r['retired'] for r in rows),'smallPresent':sum(r['smallPresent'] for r in rows),'correctTextPositiveDenominator':sum(r['hasTightText'] for r in rows),'metrics':z,'presentRecall':z['correctPresent']/pos if pos else None,'negativeHoldRate':z['correctHold']/neg if neg else None,'unsafeAdmissionRateAll':z['unsafe']/len(rows) if rows else None,'unsafeOfAdmissions':z['unsafe']/z['anyAdmission'] if z['anyAdmission'] else None}
def dist(vals):
 if not vals:return None
 a=np.array(vals,dtype=float)
 return {'n':len(a),'first':float(a[0]),'p50':float(np.percentile(a,50)),'p95':float(np.percentile(a,95)),'min':float(a.min()),'max':float(a.max()),'total':float(a.sum())}
def score(out):
 q=query_only();lock=read(out/'RUNLOCK.json')
 assert lock['querySha256']==QUERY_SHA and lock['labelSha256']==LABEL_SHA and lock['protocolSha256']==sha(PATH/'PROTOCOL.md') and lock['runnerSha256']==sha(Path(__file__).with_name('run.py'))
 for x in lock['results']:
  p=out/x['name'];assert p.stat().st_size==x['bytes'] and sha(p)==x['sha256']
 labels=read(CORPUS/'labels.json');assert labels['queriesSha256']==QUERY_SHA
 assert len(labels['frames'])==len(q)
 data={'schema':'mirage33-independent-score-v1','runlockSha256':sha(out/'RUNLOCK.json'),'querySha256':QUERY_SHA,'labelSha256':LABEL_SHA,'allArms':{}}
 for arm in ARMS:
  raw=read(out/(arm+'.json'));rows=[];resources=[];seen=set()
  for x,l,r in zip(q,labels['frames'],raw['rows']):
   assert x['id']==l['id']==r['id'] and x['imageSha256']==l['imageSha256']==r['imageSha256']
   if arm=='roi06' and x['leaseMode']!='same_instance':continue
   key=(l['decodedRgbSha256'],x['targetText'],x['targetConcept'],x['leaseMode'],x['sequenceId'],x['taskVersion'])
   duplicate=key in seen;seen.add(key)
   v={'id':x['id'],'app':x['app'],'kind':x['kind'],'lease':x['leaseMode'],'labelStatus':l['status'],'retired':bool(l['retired']),'targetIdentity':l['targetIdentity'],'labelReason':l['reason'],'targetBoxes':l['bboxes'],'textBoxes':l['textBboxes'],'distractorBoxes':l['distractorBboxes'],'smallPresent':l['status']=='PRESENT_UNIQUE' and any(min(b[2]-b[0],b[3]-b[1])<=24 for b in l['bboxes']),'hasTightText':l['status']=='PRESENT_UNIQUE' and bool(l['textBboxes']),'duplicateRgbQueryScope':duplicate,'rawCovered':l['status']=='PRESENT_UNIQUE' and any(any(inside(c['box'],b) for b in l['bboxes']) for c in r['matchingCandidates']),'status':r['status'],'reason':r['candidateReason'],'guardReason':r['leaseGuardReason'],'modes':{}}
   vv=[r['candidate'],r['leaseGuardedCandidate'],r['deadlineCandidates']['100'],r['deadlineCandidates']['500']]
   for mode,c in zip(MODES,vv):
    v['modes'][mode]=outcome(c,l)|{'candidate':c}
   rows.append(v);resources.append(r)
  groups={'all':rows,'dedup_first_RGB_query_scope':[r for r in rows if not r['duplicateRgbQueryScope']],'small_present':[r for r in rows if r['smallPresent']],'retired':[r for r in rows if r['retired']]}
  for k in ('app','kind','lease','labelStatus'):
   for val in sorted({r[k] for r in rows}):groups[k+':'+val]=[r for r in rows if r[k]==val]
  timing={'actualPipelineMs':dist([r['actualPipelineMs'] for r in resources]),'warmAfterFirstPipelineMs':dist([r['actualPipelineMs'] for r in resources[1:]]),'computeMs':dist([r['observerComputeMs'] for r in resources]),'combinedSequentialPipelineMs':dist([r['combinedSequentialPipelineMs'] for r in resources]),'actualReadDecodeMs':dist([r['actualReadDecodeMs'] for r in resources]),'processCpuMs':dist([r['processCpuMs'] for r in resources]),'meanActiveCpuCoreEquivalent':sum(r['processCpuMs'] for r in resources)/sum(r['actualPipelineMs'] for r in resources),'sampledPeakProcessRssMiB':max(raw['actualPeakSampledProcessRssBytes'],*(r['rssBytesAfter'] for r in resources))/1048576,'initializationMs':raw['actualInitializationWallMs'],'runWallMs':raw['actualRunWallMs'],'byKind':{k:dist([r['actualPipelineMs'] for r in resources if r['kind']==k]) for k in sorted({r['kind'] for r in resources})},'realRowsWithin100':sum(r['combinedSequentialPipelineMs']<=100 for r in resources),'realRowsWithin500':sum(r['combinedSequentialPipelineMs']<=500 for r in resources),'actualPeakGpuAllocatedMiB':max([r['actualStageTimings'].get('actualPeakGpuAllocatedBytes',0) for r in resources])/1048576,'actualPeakGpuReservedMiB':max([r['actualStageTimings'].get('actualPeakGpuReservedBytes',0) for r in resources])/1048576}
  data['allArms'][arm]={'applicableRows':len(rows),'totalExecutedRows':len(raw['rows']),'errors':sum(r['status']!='ok' for r in raw['rows']),'timing':timing,'metrics':{key:{m:summarize(v,m) for m in MODES} for key,v in groups.items()},'perRow':rows,'actualInputEvents':sum(r['actualInputSent'] for r in raw['rows'])}
 dump(out/'SCORED.json',data)
 for k,r in data['allArms'].items():
  print(k,'applicable',r['applicableRows'],'errors',r['errors'],'ms',r['timing']['actualPipelineMs'],'memory MiB',r['timing']['sampledPeakProcessRssMiB'])
  for mode in MODES:print(mode,r['metrics']['all'][mode])
 return data
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=PATH/'results');a=p.parse_args();score(a.output)
