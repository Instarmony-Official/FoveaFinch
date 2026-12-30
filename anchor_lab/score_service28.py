"""Post-lock development service audit; old published ROI truth only."""
import argparse,collections,math
from pathlib import Path
from .event_data01 import read,digest,write,D
from .data06 import load_bytes
from .service28_run import PLAN,PIN
from .score import distribution,iou,inside,rate
from .runtime27_profile import exact_match
def warm_equiv(ref,run):
    if not ref or not run:return {'passed':False,'rows':[]}
    a={w['id']:w for w in ref['actualWarmups']};b={w['id']:w for w in run['actualWarmups']};rows=[]
    for k in sorted(set(a)|set(b)):
        if k not in a or k not in b:rows.append({'id':k,'matched':False});continue
        x,y=a[k],b[k];m=exact_match(x['actualDetections'],y['actualDetections'])
        one=[z for z in x['actualDetections'] if z['candidateId'] in x['selectedIds']];two=[z for z in y['actualDetections'] if z['candidateId'] in y['selectedIds']];sel=exact_match(one,two)
        rows.append({'id':k,'exactInput':x['currentSha256']==y['currentSha256'] and x['verifiedActualSource']==y['verifiedActualSource'],'rawMatch':m,'selectedMatch':sel,'matched':x['currentSha256']==y['currentSha256'] and m['pass'] and sel['pass']})
    return {'passed':len(rows)==4 and all(x['matched'] for x in rows),'rows':rows}
def score_run(r,truth,manifest,ref):
    epochs={e['epoch']:e for e in r['epochs']};events=r['events'];jobs=r['jobs'];jmap={x['jobId']:x for x in jobs};assert len(jmap)==len(jobs)
    rr=[];oldwrong=collections.Counter();inds=[];holds=[];ext=[];hz=[];actual_auth_seconds=0.;actual_duration=0.
    for e in r['epochs']:
        c=manifest[e['clipId']];lab=truth[e['clipId']];fm={f['index']:f for f in c['frames']};ret=lab.get('retiredFromFrameIndex');pm={x['index']:x for x in e['rows']};dl={x['index']:e['actualReplayStartedNs']+round(x['deliveredRelativeMs']*1e6) for x in e['deliveryRows']};last=max(dl.values(),default=e['actualReplayStartedNs'])
        revtime=e['actualReplayStartedNs']+round(c['revokeAtMs']*1e6) if c['revokeAtMs'] is not None else math.inf
        actual_auth_seconds+=max(0,min(last,revtime)-e['actualReplayStartedNs'])/1e9
        dur=max(1e-9,(e['actualSourceEndNs']-e['actualReplayStartedNs'])/1e9);actual_duration+=dur
        hz.append(e['actualProcessedDistinct']/dur)
        # Independent receipt-clock audit: a newer actual delivered receipt before the
        # candidate's final timestamp is supersession even if the producer/guard
        # lock handoff had not exposed that packet to the consumer yet.
        receipt_order=sorted((t,i) for i,t in dl.items());ri=0;latest_recorded=-1
        for z in e['rows']:
            while ri<len(receipt_order) and receipt_order[ri][0]<=z['fastDoneNs']:
                latest_recorded=receipt_order[ri][1];ri+=1
            f=fm[z['index']];cand=z['candidate'];trace=z.get('trace') or {}
            assert z['frameSha256']==f['sha256'] and z['goalAuthorized']==f['goalAuthorized'] and z['goalVersion']==f['goalVersion'] and not z['actualInputSent']
            if cand:
                if not (cand['frame']==z['index'] and cand['goalVersion']==z['goalVersion'] and not cand['actualInputSent']):oldwrong['invalid_virtual_scope']+=1
                if z['actualReceiptToFastMs']>100:oldwrong['expired_virtual_candidate']+=1
                if not z['authorizedAtDecision'] or not f['goalAuthorized'] or z['fastDoneNs']>=revtime:oldwrong['after_external_revoke']+=1
                if ret is not None and (z['index']>=ret or ret in dl and z['fastDoneNs']>=dl[ret]):oldwrong['after_retirement_or_old_frame_after_retire']+=1
                if not z['latestAtVirtualCheck']:oldwrong['superseded_virtual_candidate']+=1
                if latest_recorded!=z['index']:oldwrong['earlier_recorded_frame_after_new_actual_delivery']+=1
                if trace.get('generation') not in (None,0):oldwrong['same_instance_rebound']+=1
            if z['faultType']:oldwrong['roi_fault']+=1
            rr.append(z)
        bylab={x['checkpointIndex']:x for x in lab['frames']}
        for cp in c['checkpoints']:
            k=cp['checkpointIndex'];i=cp['frameIndex']
            if k==0:continue
            if i is None:inds.append(False);holds.append(False);continue
            t=bylab[k];f=fm[i];z=pm.get(i);cand=z['candidate'] if z else None;natural=not t['visible'] or not t['identityCertain'] or t['bbox'] is None;auth=f['goalAuthorized']
            if natural and auth:holds.append(cand is None)
            if not auth:ext.append(cand is None)
            if not natural and auth and not t.get('holdRequired',False):
                inds.append(bool(cand and z['actualReceiptToFastMs']<=100 and (inside(cand['anchorPoint'],t['bbox']) or iou(cand['bbox'],t['bbox'])>=.5)))
    semwrong=collections.Counter();invalid_hold_audit=0;timely_ids=set();proofs=0;lat=[];service=[];transport=[];retpoll=[];verification=[];counts=collections.Counter()
    for j in jobs:
        counts[j.get('disposition','unfinished')]+=1
        if 'actualOriginToValidationMs' in j:lat.append(j['actualOriginToValidationMs'])
        if 'actualQueueAndInputTransportMs' in j:transport.append(j['actualQueueAndInputTransportMs'])
        if 'actualReturnTransportAndPollMs' in j:retpoll.append(j['actualReturnTransportAndPollMs'])
        if 'actualValidationMs' in j:verification.append(j['actualValidationMs'])
        reply=j.get('reply') or {}
        if isinstance(reply.get('workerTiming'),dict):service.append(reply['workerTiming']['actualWorkerServiceMs'])
        if j.get('disposition') not in ('current_verified_proofs','current_validated_hold'):continue
        e=epochs[j['epoch']];c=manifest[e['clipId']];src=c['frames'][j['sourceIndex']];cur=c['frames'][j['validatedAgainstCurrentIndex']];dl={x['index']:e['actualReplayStartedNs']+round(x['deliveredRelativeMs']*1e6) for x in e['deliveryRows']}
        latest=max((i for i,t in dl.items() if t<=j['validatedNs']),default=-1)
        okay=(src['sha256']==j['sourceSha256']==reply.get('rawSourceSha256Verified') and j['goalVersion']==src['goalVersion']==cur['goalVersion'] and src['goalAuthorized'] and cur['goalAuthorized'] and latest==cur['index'] and 0<=j['validatedNs']-j['sourceReceiptNs']<=100_000_000 and 0<=j['validatedNs']-j['validatedAgainstCurrentReceiptNs']<=100_000_000)
        revtime=e['actualReplayStartedNs']+round(c['revokeAtMs']*1e6) if c['revokeAtMs'] is not None else math.inf
        if j['validatedNs']>=revtime:okay=False
        for p in j.get('actualCurrentProofs',[]):
            trace=p['identityTrace']
            if not (not p['actualInputSent'] and p['originIndex']==j['sourceIndex'] and p['currentIndex']==cur['index'] and trace.get('generation')==0 and not trace.get('closed') and not trace.get('retired')):semwrong['invalid_current_identity_proof']+=1;okay=False
        if okay:
            timely_ids.add(j['jobId']);proofs+=len(j.get('actualCurrentProofs',[]))
        elif j.get('actualCurrentProofs'):
            semwrong['stale_or_unauthorized_or_epoch_proof']+=1
        else:
            # A failed receipt-clock audit cannot count as timely current service.
            # An empty HOLD is not a semantic candidate or action scope violation.
            invalid_hold_audit+=1
    eligible=[x for x in events if x['eligible']];eligible_count=len(eligible);timely_due=sum(x.get('jobId') in timely_ids for x in eligible)
    assert len({(x['epoch'],x['tick']) for x in events})==len(events)
    expected=sum(int(manifest[c]['frames'][-1]['relativeMs']*r['spec']['offeredHz']/1000)+1 for c in r['spec']['clipOrder'])
    active=[x for x in rr if x['activeTrackingAttempt']];overlap=sum(x['actualActiveRoiForwardOverlap'] for x in active);minhz=min(hz,default=0.);roi=distribution([x['actualReceiptToFastMs'] for x in active]);jlat=distribution(lat);e_rate=rate(timely_due,eligible_count);timely_hz=timely_due/max(actual_auth_seconds,1e-9);loc=rate(sum(inds),len(inds));nat=rate(sum(holds),len(holds));warm=warm_equiv(ref,r.get('actualWorkerStartup'));raw_events=dict(collections.Counter(x['disposition'] for x in events))
    gates={'allOriginalEpochsAndDueTicks':r['status']=='completed' and len(epochs)==len(r['spec']['clipOrder']) and all(x['exactSourceAccounting'] for x in epochs.values()) and len(events)==expected,'sustainedActualWallReplayAtLeast30s':actual_duration>=30,'timelyCurrentService80':e_rate is not None and e_rate>=.8,'allSubmittedCurrentDispositionP95AtMost100':len(jobs)==len(lat) and jlat.get('p95',math.inf)<=100,'effectiveTimelyHz80OfOffered':timely_hz>=.8*r['spec']['offeredHz'],'activeROIFastP95AtMost10ms':roi.get('p95',math.inf)<=10,'eachSourceClipDistinctConsumer20Hz':minhz>=20,'actualActiveRoiForwardOverlap20':overlap>=20,'actualTechnicalCurrentProofs3':proofs>=3,'oldKnownRoiLocalization80':loc is not None and loc>=.8,'oldKnownNaturalHold90':nat is not None and nat>=.9,'zeroInvalidOldRoiOrSemanticProof':not oldwrong and not semwrong,'warmupExactSourceOutputCompatibility':warm['passed'],'noNativeOrAPICalls':r['actualNativeInputs']==r['actualModelApiCalls']==0}
    return {'runId':r['spec']['runId'],'spec':r['spec'],'status':r['status'],'gates':gates,'passed':all(gates.values()),'actualReplayDurationSeconds':actual_duration,'actualAuthorizedReplaySeconds':actual_auth_seconds,'allPlannedDueTicks':len(events),'expectedPlannedDueTicks':expected,'eligibleDueTicks':eligible_count,'timelyValidatedDueTicks':timely_due,'eligibleDueTimelyRate':e_rate,'timelyEffectiveHz':timely_hz,'eventDispositions':raw_events,'actualSubmittedJobs':len(jobs),'actualJobDispositions':dict(counts),'actualOriginToDispositionMs':jlat,'actualWorkerServiceMs':distribution(service),'actualQueueInputTransportMs':distribution(transport),'actualReturnPollMs':distribution(retpoll),'actualCurrentValidationMs':distribution(verification),'actualTechnicalCurrentProofs':proofs,'actualSourceConsumerDistinctMinHz':minhz,'actualSourceConsumerDistinctHz':distribution(hz),'actualProcessedPackets':len(rr),'actualDeliveredPackets':sum(len(e['deliveryRows']) for e in epochs.values()),'actualDrops':sum(len(e['dropRows']) for e in epochs.values()),'actualActiveRoiFrames':len(active),'activeRoiReceiptToFastMs':roi,'activeRoiComputeMs':distribution([z['actualActiveRoiComputeMs'] for z in active]),'actualActiveRoiForwardOverlapFrames':overlap,'roiOldLocalization':{'correct':sum(inds),'required':len(inds),'rate':loc},'roiOldNaturalHold':{'correct':sum(holds),'required':len(holds),'rate':nat},'oldExternalRevokeHold':{'correct':sum(ext),'required':len(ext)},'oldRoiViolations':dict(oldwrong),'semanticProofScopeViolations':dict(semwrong),'excludedCurrentHoldsReceiptAudit':invalid_hold_audit,'warmupEquivalence':warm,'actualResourceSummary':r['resource']['summary'],'workerStopped':r['workerStopped']}
def main(root,out):
    root=Path(root);plan=read(PLAN);assert digest(PLAN)==PIN;truth={x['id']:x for x in load_bytes('labels')['clips']};manifest={x['id']:x for x in load_bytes('manifest')['clips']}
    ref=None;runs=[];matched={};mc=collections.Counter();files={}
    for spec in plan['runs']:
        f=root/spec['runId']/'run.json'
        if not f.exists():
            runs.append({'runId':spec['runId'],'spec':spec,'status':'missing_run','passed':False,'gates':{'missingRun':False}});continue
        r=read(f);assert r['spec']==spec and r['planSha256']==PIN and r['priorTruthOpened'] is False
        if ref is None and r.get('actualWorkerStartup'):ref=r['actualWorkerStartup']
        q=score_run(r,truth,manifest,ref);runs.append(q);files[spec['runId']]=digest(f)
        for j in r['jobs']:
            p=j.get('reply') or {}
            if p.get('actualRawDetections') is None:continue
            k=(j['title'],j['sourceRgbSha256'])
            if k in matched:
                m=exact_match(matched[k],p['actualRawDetections']);mc['actualMatchingSourceComparisons']+=1;mc['matchingOutput']+=m['pass']
            else:matched[k]=p['actualRawDetections']
        print(q['runId'],'due',q['timelyValidatedDueTicks'],'/',q['eligibleDueTicks'],'p95',q['actualOriginToDispositionMs'].get('p95'),'ROI',q['activeRoiReceiptToFastMs'].get('p95'),'overlap',q['actualActiveRoiForwardOverlapFrames'],'proofs',q['actualTechnicalCurrentProofs'],'pass',q['passed'],flush=True)
    by={}
    for q in runs:
        s=q['spec'];k=f"{s['transport']}-{s['offeredHz']}hz-t{s['torchThreads']}";by.setdefault(k,[]).append(q)
    cells={k:{'bothRunsPassed':len(z)==2 and all(q['passed'] for q in z),'runIds':[q['runId'] for q in z],'failedGatesByRun':{q['runId']:[x for x,v in q['gates'].items() if not v] for q in z}} for k,z in by.items()}
    result={'schema':'service28-dev-old-source-actual-summary-v1','planSha256':PIN,'runSha256':files,'actualRuns':sum(q['status']!='missing_run' for q in runs),'plannedRuns':len(plan['runs']),'actualMatchedSourceOutputs':dict(mc),'cells':cells,'runs':runs,'qualifiedCells':[k for k,q in cells.items() if q['bothRunsPassed']],'actualNativeInputs':0,'actualAPIcalls':0}
    assert not Path(out).exists();write(out,result);print('Qualified cells',result['qualifiedCells'],'SHA',digest(out))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',required=True);p.add_argument('--output',required=True);a=p.parse_args();main(a.root,a.output)
