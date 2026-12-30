"""Actual all-raw positive denominator audit, after immutable run and first score lock."""
import argparse,collections
from pathlib import Path
from .event_data01 import read,digest,write
from .service29 import match_source
from .service28_worker import BIND_THRESHOLD
from .vision_heads01 import permit_score
from .score import distribution

def analyze(root):
 root=Path(root);summary=read(root/'summary.json');allrows=[];counts=collections.Counter();why=collections.Counter();post=collections.Counter();post_disposition=collections.Counter();timing=collections.defaultdict(list)
 for q in summary['runs']:
  f=root/q['runId']/'run.json'
  if not f.exists():continue
  r=read(f);assert digest(f)==summary['runSha256'][q['runId']];rr=collections.Counter();rw=collections.Counter();rp=collections.Counter()
  for j in r['jobs']:
   rep=j.get('reply') or {};raw=rep.get('actualRawDetections',[]);pos=[x for x in raw if x['rawClassActive']];sel=set(rep.get('selectedCandidateIds',[]));final={x['detectorId']:x['disposition'] for x in j.get('associationDispositions',[])};snap=j.get('provisionalFinalSnapshot');counts['reportedRawDetections']+=len(raw);rr['rawDetectorPositiveRows']+=len(pos);rr['rawSelectedPositiveRows']+=sum(x['candidateId'] in sel for x in pos);rr['rawSelectedPositiveAtBindThreshold']+=sum(x['candidateId'] in sel and permit_score(x['score'],BIND_THRESHOLD) for x in pos);rr['actualCurrentProofs']+=len(j.get('actualCurrentProofs',[]))
   for x in pos:rw[final.get(x['candidateId'],'no_final_current_association_'+j.get('disposition','unfinished'))]+=1
   if rep.get('actualRawDetections') is not None and rep.get('workerReadyToReturnNs') is not None:
    assign,diag=match_source(rep,snap);rp.update(x['disposition'] for x in diag);rr['postLockOriginOnlyUniqueAssociations']+=len(assign);rr['jobsWithPostLockOriginOnlyUniqueAssociation']+=bool(assign);post_disposition[j.get('disposition','unfinished')]+=len(assign)
   for k,v in (rep.get('workerTiming') or {}).items():timing[k].append(v)
   for k in ('actualOriginToReplyMs','actualOriginToValidationMs','actualQueueAndInputTransportMs','actualReturnTransportAndPollMs','actualValidationMs'):
    if k in j:timing[k].append(j[k])
   if snap:
    m=snap['sourceMeta'];timing['provisionalInitializationMs'].append(m['actualInitializationMs']);timing['sourceFrozenBeforeResultGapMs'].append((rep['workerReadyToReturnNs']-snap['sourceFrozenNs'])/1e6)
   for row in j.get('provisionalWorkerTrace',[]):timing['provisionalSnapshotProcessingMs'].append(row['actualProcessingMs'])
   rr['actualForwardCalls']+=bool(rep.get('actualModelForward'))
  assert sum(rw.values())==rr['rawDetectorPositiveRows']==sum(rp.values());counts.update(rr);why.update(rw);post.update(rp);allrows.append({'runId':q['runId'],'counts':dict(rr),'actualFinalDispositionEveryRawPositive':dict(rw),'postLockOriginOnlyNotCurrentProof':dict(rp)})
 return {'schema':'service29-all-raw-positive-post-lock-audit-v1','firstSummarySha256':digest(root/'summary.json'),'actualFullPositiveRows':dict(counts),'actualFinalDispositionEveryRawPositive':dict(why),'postLockOriginOnlyNotCurrentProof':dict(post),'postLockOriginOnlyAssociationByActualFinalDisposition':dict(post_disposition),'componentTimings':{k:distribution(v) for k,v in timing.items()},'rows':allrows,'actualNativeInputs':0,'noIndependentSemanticAccuracyClaim':True,'actualTechnicalProofsRequireIndependentVisualReview':True,'actualProofsEmitted':counts['actualCurrentProofs'],'formalCorpusOpened':False}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',required=True);p.add_argument('--output',required=True);a=p.parse_args();assert not Path(a.output).exists();r=analyze(a.root);write(a.output,r);print('Actual all raw positive audit',digest(a.output));print(r['actualFullPositiveRows']);print(r['actualFinalDispositionEveryRawPositive']);print('Post-lock origin-only diagnostic',r['postLockOriginOnlyNotCurrentProof'])
