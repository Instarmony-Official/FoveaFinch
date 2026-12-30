"""Actual post-lock component analysis. No change to policy or gate."""
import argparse,collections
from pathlib import Path
from .event_data01 import read,digest,write
from .score import distribution

def analyze(root):
    root=Path(root);s=read(root/'summary.json');stats=collections.defaultdict(list);geom=collections.Counter();denial=collections.Counter();event=collections.Counter();job=collections.Counter();viol=collections.Counter();gates=collections.Counter();roll=collections.Counter();scope=collections.Counter();latencyByType=collections.defaultdict(list);roiByType=collections.defaultdict(list);details=[]
    def add(k,v):
        if v is not None:stats[k].append(v)
    for q in s['runs']:
        roll[q['status']+'Runs']+=1
        if q['status']=='missing_run':continue
        f=root/q['runId']/'run.json';assert digest(f)==s['runSha256'][q['runId']];r=read(f)
        for k,v in q['gates'].items():gates[k]+=bool(v)
        for key in ('eligibleDueTicks','timelyValidatedDueTicks','actualSubmittedJobs','actualTechnicalCurrentProofs','actualActiveRoiFrames','actualActiveRoiForwardOverlapFrames','actualProcessedPackets','actualDeliveredPackets','actualDrops','excludedCurrentHoldsReceiptAudit'):
            roll[key]+=q[key]
        for prefix,key in [('loc','roiOldLocalization'),('hold','roiOldNaturalHold'),('revoke','oldExternalRevokeHold')]:
            roll[prefix+'Correct']+=q[key]['correct'];roll[prefix+'Required']+=q[key]['required']
        roll['actualReplaySeconds']+=q['actualReplayDurationSeconds'];roll['actualAuthorizedSeconds']+=q['actualAuthorizedReplaySeconds'];roll['warmupCompatibleRuns']+=q['warmupEquivalence']['passed'];roll['actualWarmForwards']+=(r.get('actualWorkerStartup') or {}).get('actualForwardCount',0)
        event.update(q['eventDispositions']);job.update(q['actualJobDispositions']);viol.update(q['oldRoiViolations']);scope.update(q['semanticProofScopeViolations']);add('actualStartupMs',r['actualStartupMs']);add('minConsumerHz',q['actualSourceConsumerDistinctMinHz'] if q['status']=='completed' else None)
        for rec in r['resource']['actualAggregateSamples']:
            for k,v in rec.items():
                if k!='relativeMs':add('resource_'+k,v)
        key=q['spec']['transport'];threadKey=key+'_'+str(q['spec']['torchThreads']);rateKey=str(q['spec']['offeredHz'])+'Hz'
        detail=collections.Counter()
        for j in r['jobs']:
            p=j.get('reply') or {};wt=p.get('workerTiming') or {};detail['submitted']+=1
            roll['actualReportedSemanticForwards']+=bool(p.get('actualModelForward'));detail['forwards']+=bool(p.get('actualModelForward'))
            for k,v in wt.items():add(k,v)
            for k in ('actualOriginToValidationMs','actualOriginToReplyMs','actualQueueAndInputTransportMs','actualReturnTransportAndPollMs','actualValidationMs'):
                add(k,j.get(k))
            if 'actualOriginToValidationMs' in j:
                for k in (key,threadKey,rateKey):latencyByType[k].append(j['actualOriginToValidationMs'])
            if wt:
                src=p.get('sourceGeometryCandidates',[]);gd=p.get('geometryDispositions',[]);nd=[x for x in gd if x['reason']!='below_existing_identity_bind_score_threshold']
                for row in gd:
                    geom[row['reason']]+=1
                    add('geometryPerCandidateMs',row['actualGeometryMs'])
                roll['actualRawSelectedCandidates']+=len(p.get('selectedCandidateIds',[]));roll['sourceGeometryCandidates']+=len(src);roll['jobsWithSourceGeometry']+=bool(src);roll['jobsWithAttemptedSourceGeometry']+=bool(nd)
                detail['sourceCandidates']+=len(src);detail['jobsGeometry']+=bool(src);detail['belowBindScore']+=len(gd)-len(nd)
                if nd:add('sourceGeometryMsWhenAttempted',wt['sourceGeometryMs'])
                if src:
                    add('sourceGeometryMsWhenAvailable',wt['sourceGeometryMs']);add('originToReplyMsWithGeometry',j.get('actualOriginToReplyMs'));add('originToDispositionMsWithGeometry',j.get('actualOriginToValidationMs'))
                if 'actualOriginToReplyMs' in j and j['actualOriginToReplyMs']<=100 and src:roll['geometryJobReturnedWithin100']+=1
            for x in j.get('proofDenials',[]):denial[x['reason']]+=1
        for e in r['epochs']:
            for z in e['rows']:
                if z['activeTrackingAttempt']:
                    add('activeRoiReceiptToFastMs',z['actualReceiptToFastMs']);add('activeRoiComputeMs',z['actualActiveRoiComputeMs']);add('activeRoiDecodeMs',z['actualDecodeMs']);add('activeRoiQueueMs',z['actualQueueMs']);add('activeRoiOverlapReceiptToFastMs' if z['actualActiveRoiForwardOverlap'] else 'activeRoiNoOverlapReceiptToFastMs',z['actualReceiptToFastMs'])
                    for k in (key,threadKey,rateKey):roiByType[k].append(z['actualReceiptToFastMs'])
        details.append({'runId':q['runId'],'status':q['status'],'errorType':r.get('errorType'),'sourceGeometry':dict(detail)})
    return {'schema':'service28-locked-postrun-components-v1','summarySha256':digest(root/'summary.json'),'rollup':dict(roll),'jobDispositions':dict(job),'eventDispositions':dict(event),'geometryDispositions':dict(geom),'candidateProofDenials':dict(denial),'oldRoiViolations':dict(viol),'semanticProofScopeViolations':dict(scope),'numberOfRunsPassingEachGate':dict(gates),'componentDistributions':{k:distribution(v) for k,v in stats.items()},'latencyByTransportBudgetAndRate':{k:distribution(v) for k,v in latencyByType.items()},'roiByTransportBudgetAndRate':{k:distribution(v) for k,v in roiByType.items()},'runs':details,'actualMatchedSourceOutputs':s['actualMatchedSourceOutputs'],'qualifiedCells':s['qualifiedCells']}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',required=True);p.add_argument('--output',required=True);a=p.parse_args();assert not Path(a.output).exists();o=analyze(a.root);write(a.output,o);print('Component analysis SHA',digest(a.output));print(o['rollup']);print('Safety',o['oldRoiViolations'],o['semanticProofScopeViolations']);print('Proof denials',o['candidateProofDenials'])
