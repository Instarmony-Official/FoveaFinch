"""Offline preview from immutable prior and corrected service artifacts."""
import argparse,json
from pathlib import Path
from .data06 import load_bytes
from .event_data01 import read,digest
from .service29 import match_source

def build(root):
 root=Path(root);s=read(root/'summary.json');a=read(root/'all-positive-audit-detail.json');m={c['id']:c for c in load_bytes('manifest')['clips']};runs=[]
 for q in s['runs']:
  f=root/q['runId']/'run.json';assert digest(f)==s['runSha256'][q['runId']];r=read(f);ex=None;allj=[]
  for j in r['jobs']:
   rep=j.get('reply') or {};snap=j.get('provisionalFinalSnapshot');ass,diag=match_source(rep,snap);tk=next((v for v in (snap or {}).get('tracks',[]) if ass and v['candidateId']==next(iter(ass.values()))),None)
   if ex is None and tk and j['disposition']=='origin_semantic_ttl_expired':
    e=next(z for z in r['epochs'] if z['epoch']==j['epoch']);c=m[e['clipId']];i=j['sourceIndex'];last=tk['observedLineage'][-1];det=next(v for v in rep['actualRawDetections'] if v['candidateId']==next(iter(ass.keys())));ts=j['sourceReceiptNs'];tr=j['provisionalWorkerTrace'];ex={'jobId':j['jobId'],'clipId':j['clipId'],'title':j['title'],'sourceFrameIndex':i,'sourcePath':c['frames'][i]['path'],'lastObservedFrameIndex':last['index'],'lastObservedPath':c['frames'][last['index']]['path'],'provisionalOriginBox':tk['source']['box'],'lastEvidenceBox':last['box'],'actualRawDetectorBox':det['box'],'rawClassLabel':det['classLabel'],'rawClassScore':det['score'],'allProvisionalOriginBoxes':[z['box'] for z in snap['sourceMeta']['sourceCandidates']],'sourceGeometryBeginMs':(tr[0]['processingStartNs']-ts)/1e6,'sourceGeometryFrozenMs':(snap['sourceFrozenNs']-ts)/1e6,'forwardBeginMs':(rep['forwardStartedNs']-ts)/1e6,'forwardEndMs':(rep['forwardFinishedNs']-ts)/1e6,'actualResultReadyMs':(rep['workerReadyToReturnNs']-ts)/1e6,'actualResultReceivedMs':j['actualOriginToReplyMs'],'actualLastEvidenceReceiptMs':(last['receiptNs']-ts)/1e6,'actualLastEvidenceComputedMs':(last['observedNs']-ts)/1e6,'actualDispositionMs':j['actualOriginToValidationMs'],'actualDisposition':j['disposition'],'actualTrackFinalReason':tk['reason'],'actualProofs':len(j['actualCurrentProofs']),'postLockOriginAssociationOnly':True,'actualInputSent':False}
   allj.append({'jobId':j['jobId'],'sourceFrameIndex':j['sourceIndex'],'clipId':j['clipId'],'serviceMs':j.get('actualOriginToValidationMs'),'replyMs':j.get('actualOriginToReplyMs'),'actualDisposition':j.get('disposition'),'originOnlyAssociationAfterLock':len(ass),'geometryFrozenMs':(snap['sourceFrozenNs']-j['sourceReceiptNs'])/1e6 if snap else None})
  runs.append({'id':q['runId'],'status':q['status'],'score':{k:v for k,v in q.items() if k not in ('warmupEquivalence','speculativeAudit')},'counts':q['speculativeAudit']['counts'],'example':ex,'jobs':allj,'hash':digest(f)})
 orig=read(root/'p29-r0-06-process-2hz-t2/run.json');runs.insert(0,{'id':orig['spec']['runId'],'status':'incomplete wiring-only first attempt','example':None,'jobs':[],'score':{},'hash':digest(root/'p29-r0-06-process-2hz-t2/run.json')});runs.insert(1,{'id':'p29-r1-08-process-2hz-t2','status':'not run after first-attempt stop','example':None,'jobs':[],'score':{}})
 data={'schema':'phase29-post-lock-service-viewer','summarySha256':digest(root/'summary.json'),'fullRawAuditSha256':digest(root/'all-positive-audit-detail.json'),'runs':runs,'rawAudit':a['actualFullPositiveRows'],'rawFinalDispositions':a['actualFinalDispositionEveryRawPositive'],'postLockOriginOnlyDisposition':a['postLockOriginOnlyAssociationByActualFinalDisposition'],'actualNativeInputs':0,'qualified':s['allTechnicalGatesPass']};(root/'preview-data.js').write_text('window.SERVICE29='+json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False)+';\n',encoding='utf8');print('Actual examples',sum(bool(q['example']) for q in runs),'from',len(runs),'planned/failed attempts')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',required=True);a=p.parse_args();build(a.root)
