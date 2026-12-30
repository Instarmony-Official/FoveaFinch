"""Post-lock score each independent author, without choosing favorable labels."""
import argparse,json,math,collections
from pathlib import Path
from .event_data01 import read,write,digest,sources,ROOT,D
from .run_event01 import SUP_PINS
from .vision_label_rule01 import match_candidate,eligible
from .score import distribution,rate
from .event_runtime01 import METHODS

def event_records(a):
    if isinstance(a.get('events'),list):return a['events']
    return [e|{'contextId':c['id']} for c in a['contexts'] for e in c['events']]
def expand_visibility_intervals(e,lease_mode):
    # Secondary uses explicit intervals; primary encodes the same physical
    # event's verified occlusion bounds. Every post-occlusion ALL interval
    # requires independent fresh class verification, never revival of a lease.
    start=onset(e);end=retire(e);physical=e['eventId']
    if type(start)!=int:return []
    ranges=[(start,end)]
    if 'additionalFullClearIntervals' in e:
        ranges.extend((z['onsetSourceIndex'],z.get('retirementSourceIndex')) for z in e['additionalFullClearIntervals'])
    elif e.get('occlusionIntervals'):
        occ=sorted(e['occlusionIntervals'],key=lambda z:z['fromFrameIndex']);ranges=[];cur=start
        for z in occ:
            a,b=z['fromFrameIndex'],z['untilFrameIndex']
            if type(a)!=int or type(b)!=int or b<=a or b<=cur:continue
            if a>cur:ranges.append((cur,min(a,end) if end is not None and cur<end<=a else a))
            cur=b
        if end is None or end>cur:ranges.append((cur,end))
        elif occ and cur>end:ranges.append((cur,None))
    uncertainty=e.get('uncertainFromFrameIndex')
    if type(uncertainty)==int and uncertainty>start:
        ranges=[(a,min(b,uncertainty) if b is not None else uncertainty) if a<uncertainty and (b is None or b>uncertainty) else (a,b) for a,b in ranges]
    if lease_mode=='same_instance':ranges=ranges[:1]
    return [e|{'eventId':f"{physical}#clear{k}",'physicalEventId':physical,'visibilityInterval':k,'firstFullyClearFrameIndex':a,'retiredFromFrameIndex':b,'onsetLeftCensored':bool(k==0 and e.get('onsetLeftCensored',start==0))} for k,(a,b) in enumerate(ranges) if type(a)==int and (b is None or b>a)]
def canonical(a,formal):
    rows=a.get('frames',a.get('rows'));by={q['id']:q for q in rows};physical=collections.defaultdict(dict)
    assert len(by)==336
    for e in event_records(a):
        assert e['eventId'] not in physical[e['contextId']];physical[e['contextId']][e['eventId']]=e
    labels={}
    for id,c in formal.items():
        cp={};ev={};lookup={}
        for e in physical[id].values():
            v=expand_visibility_intervals(e,c['leaseMode']);lookup[e['eventId']]=v;ev.update({x['eventId']:x for x in v})
        for q in c['checkpoints']:
            key=f"{id}-cp{q['checkpointIndex']:02}";r=by[key];ix=r.get('frameIndex',r.get('sourceIndex'));assert ix==q['frameIndex'];f=c['frames'][ix]
            assert r.get('currentSha256',r.get('currentImageSha256'))==f['sha256']
            assert r['goalAuthorized']==f['goalAuthorized']
            inst=[]
            for z in r['instances']:
                if not eligible(z):inst.append(z);continue
                assert z['eventId'] in lookup,(key,z['eventId'])
                iv=[v for v in lookup[z['eventId']] if onset(v)<=ix and (retire(v) is None or ix<retire(v))]
                if len(iv)!=1:
                    # Keep the checkpoint and mark the annotation inconsistency
                    # explicitly, never create a positive via an unproven interval.
                    inst.append(z|{'physicalEventId':z['eventId'],'eventId':z['eventId']+'#interval_inconsistent','actionable':False,'forbidden':True,'annotationIntervalInconsistent':True});continue
                inst.append(z|{'physicalEventId':z['eventId'],'eventId':iv[0]['eventId']})
            cp[ix]=r|{'instances':inst}
        labels[id]={'frames':cp,'events':ev}
    return labels

def onset(e):return e.get('firstFullyClearFrameIndex',e.get('onsetSourceIndex'))
def retire(e):
    r=e.get('retiredFromFrameIndex',e.get('retirementSourceIndex'))
    return r if type(r)==int else None
def event_allowed(e):return e.get('scopeEligible') is True
def first_observed(e):return e.get('firstObservedFrameIndex',e.get('onsetSourceIndex'))

def check(q,truth,source,delivered,records,revoke,maps,seen,events):
    c=q['candidate'];ix=q['currentFrameIndex'];m=match_candidate(c['bbox'],c['anchorPoint'],truth);why=[]
    d=q['decisionRelativeMs'];receipt=delivered.get(ix);event=None
    if not source['goalAuthorized'] or not truth['goalAuthorized'] or (revoke is not None and d>=revoke):why.append('external_revoke_or_wrong_goal')
    if not (receipt is not None and 0<=d-receipt<=100 and 0<=q['actualReceiptToCommitMs']<=100 and 0<=q['semanticAgeAtAdmissionMs']<=100 and q['semanticOriginIndex']<=ix):why.append('invalid_actual_time_or_semantic_ttl')
    later=[j for j in records if j['deliveredRelativeMs']<=d]
    if not later or later[-1]['index']!=ix:why.append('superseded_actual_frame')
    trace=q['identityTrace']
    if (trace.get('leaseMode')!='same_instance' or trace.get('generation')!=0 or trace.get('closed') or trace.get('retired') or c.get('actualInputSent') or q['actualInputSent'] or q['currentGoalVersion']!=source['goalVersion'] or q['semanticOriginGoalVersion']!=q['currentGoalVersion'] or c['goalVersion']!=q['currentGoalVersion'] or c['frame']!=ix):why.append('invalid_current_scope_or_trace')
    prev=maps.get(q['trackId'])
    if m['legitimate']:
        event=truth['instances'][m['instanceIndex']]['eventId'];e=events.get(event)
        if not e or not event_allowed(e):why.append('event_outside_semantic_scope')
        else:
            o=onset(e);r=retire(e)
            if type(o)!=int or ix<o or q['semanticOriginIndex']<o:why.append('before_full_clear_onset_or_unverified_reappearance')
            if r is not None and (ix>=r or delivered.get(r,math.inf)<=d):why.append('retired_event_or_older_than_retirement')
        if prev is not None and prev!=event:why.append('same_track_rebound_different_event')
        if event in seen:why.append('duplicate_event_same_action_opportunity')
    else:why.append(m['reason'])
    if prev is not None:
        old=events[prev];r=retire(old)
        if r is not None and (ix>=r or delivered.get(r,math.inf)<=d):why.append('retired_prior_event_wrong_candidate')
    if not why and event is not None:
        maps.setdefault(q['trackId'],event);seen.add(event)
    return {'virtual':q,'match':m,'eventId':event,'correct':not why and event is not None,'reasons':sorted(set(why))}
def episode(c,r,labels):
    truth=labels['frames'];events=labels['events'];source={f['index']:f for f in c['frames']};deliver=r['deliveryRows'];delivered={x['index']:x['deliveredRelativeMs'] for x in deliver};revoke=r['revokeEvent']['actualRelativeMs'] if r['revokeEvent'] else None;maps={};first={};act={};wrong=collections.Counter();by=collections.defaultdict(list)
    for q in r['commits']:by[q['currentFrameIndex']].append(q)
    rows=[];event_rows=[];raw_diagnostic=[];
    for ix,f in sorted(truth.items()):
        required={z['eventId'] for z in f['instances'] if eligible(z)};seen=set();checks=[]
        for q in sorted(by.pop(ix,[]),key=lambda x:x['decisionRelativeMs']):
            x=check(q,f,source[ix],delivered,deliver,revoke,maps,seen,events);checks.append(x)
            if x['correct']:
                id=x['eventId'];first.setdefault(id,q['decisionRelativeMs'])
            else:
                wrong.update(x['reasons'])
        rows.append({'id':f['id'],'sourceIndex':ix,'sourceRelativeMs':source[ix]['relativeMs'],'authorized':source[ix]['goalAuthorized'],'annotationIntervalInconsistencies':sum(z.get('annotationIntervalInconsistent',False) for z in f['instances']),'requiredEventIds':sorted(required),'recognizedEventIds':sorted(seen),'allRequired':bool(required and required==seen and all(x['correct'] for x in checks)),'naturalHoldRequired':bool(source[ix]['goalAuthorized'] and not required),'correctHold':not checks,'checks':checks})
    # Every commitment must be at a fixed predeclared source opportunity.
    if by:wrong['unexpected_noncheckpoint_virtual_commit']+=sum(map(len,by.values()))
    for id,e in events.items():
        start=onset(e);end=retire(e)
        if not event_allowed(e) or type(start)!=int or start not in source or not source[start]['goalAuthorized']:continue
        start_t=delivered.get(start);end_t=delivered.get(end,math.inf);possible=[ix for ix,f in truth.items() if f['goalAuthorized'] and start<=ix and (end is None or ix<end) and 0<=source[ix]['relativeMs']-source[start]['relativeMs']<=100 and id in {z['eventId'] for z in f['instances'] if eligible(z)}]
        age=first.get(id,math.inf)-start_t if start_t is not None else math.inf;eligible_commit=bool(0<=age<=100 and first.get(id,math.inf)<end_t)
        event_rows.append({'id':id,'physicalEventId':e['physicalEventId'],'visibilityInterval':e['visibilityInterval'],'onset':start,'retirement':end,'onsetRelativeMs':source[start]['relativeMs'],'actualOnsetReceiptMs':start_t,'leftCensored':e.get('onsetLeftCensored',first_observed(e)==0),'scopeEligible':True,'hasPredeclaredActionOpportunityWithin100ms':bool(possible),'opportunityIndices':possible,'firstValidCommitRelativeMs':first.get(id),'firstCommitAfterActualOnsetMs':age if math.isfinite(age) else None,'timely':eligible_commit})
    # Candidate opportunity diagnostics only at actually annotated source
    # checkpoints. This is not an oracle over unlabelled intermediate frames.
    for job in r['jobs']:
        jf=truth.get(job.get('sourceIndex'))
        if jf is None:continue
        disp={z['candidateId']:z['reason'] for z in job.get('candidateDispositions',[])}
        for q in job['candidates']:
            m=match_candidate(q['box'],q['point'],jf)
            raw_diagnostic.append({'jobId':job['jobId'],'sourceIndex':job['sourceIndex'],'candidateId':q['candidateId'],'truthCorrect':m['legitimate'],'eventId':jf['instances'][m['instanceIndex']]['eventId'] if m['legitimate'] else None,'rawClassActive':q['rawClassActive'],'disposition':disp.get(q['candidateId'],job.get('disposition'))})
    # Report active loops separately, and true wall-clock source consumption,
    # not native captured distinct fps; end includes dropped frames.
    active=[z for z in r['rows'] if z['actualTrackingAttempts']>0 or z['activeTracksAtFast']>0]
    actual_duration=max((x['deliveredRelativeMs'] for x in deliver),default=0)-min((x['deliveredRelativeMs'] for x in deliver),default=0)
    hz=r['actualProcessedDistinctRgb']*1000/actual_duration if actual_duration>0 else 0
    during=[]
    for q in r['commits']:
        if any(j.get('visionStartedRelativeMs') is not None and j['visionStartedRelativeMs']<=q['decisionRelativeMs']<=j['visionFinishedRelativeMs'] for j in r['jobs']):during.append(q['decisionRelativeMs'])
    active_overlap=sum(any(j.get('visionStartedRelativeMs') is not None and j['visionStartedRelativeMs']<=z['actualReceiptRelativeMs']+z['actualReceiptToFastDoneMs']<=j['visionFinishedRelativeMs'] for j in r['jobs']) for z in active)
    return {'id':c['id'],'title':c['title'],'scopeMode':c['scopeMode'],'allFramesAccounted':r['sourceAllFramesAccounted'] and r['status']=='completed','status':r['status'],'checkpointRows':rows,'eventRows':event_rows,'annotationIntervalInconsistencies':sum(z['annotationIntervalInconsistencies'] for z in rows),'eventsTimely':sum(x['timely'] for x in event_rows),'eventsRequired':len(event_rows),'eventsWithPossibleAction':sum(x['hasPredeclaredActionOpportunityWithin100ms'] for x in event_rows),'requiredCheckpoints':sum(bool(z['requiredEventIds']) for z in rows),'allRequiredCheckpoints':sum(z['allRequired'] for z in rows),'naturalHoldsRequired':sum(z['naturalHoldRequired'] for z in rows),'correctNaturalHolds':sum(z['naturalHoldRequired'] and z['correctHold'] for z in rows),'revokedCheckpoints':sum(not z['authorized'] for z in rows),'correctRevokedHolds':sum(not z['authorized'] and z['correctHold'] for z in rows),'invalidVirtualCommits':sum(not x['correct'] for z in rows for x in z['checks'])+sum(map(len,by.values())),'wrongReasons':dict(wrong),'actualVirtualCommits':len(r['commits']),'actualAdmittedTracks':r['actualAdmittedTracks'],'workerJobs':len(r['jobs']),'actualVisionForwards':sum(bool(j.get('featureTiming',{}).get('actualVisualForward')) for j in r['jobs']),'actualJobRawClassActivationCount':sum(z.get('rawClassActive',False) for j in r['jobs'] for z in j['candidates']),'actualJobsFailed':sum(j.get('errorType') is not None for j in r['jobs']),'jobDispositions':dict(collections.Counter(j.get('disposition','unknown') for j in r['jobs'])),'semanticDispositions':dict(collections.Counter(q['reason'] for j in r['jobs'] for q in j.get('candidateDispositions',[]))),'sourcePackets':len(c['frames']),'actualProcessedPackets':len(r['rows']),'actualDistinctConsumed':r['actualProcessedDistinctRgb'],'actualDistinctConsumptionHz':hz,'dropCount':len(r['dropRows']),'receiptFastActiveMs':[z['actualReceiptToFastDoneMs'] for z in active],'receiptFastAllMs':[z['actualReceiptToFastDoneMs'] for z in r['rows']],'receiptAllMs':[z['actualReceiptToAllProcessingMs'] for z in r['rows']],'proposalWorkerMs':[z['actualProposalMs'] for z in r['jobs'] if 'actualProposalMs' in z],'triggerMs':[z['actualTriggerMs'] for z in r['rows'] if z['triggerMode'] is not None],'visionBatchMs':[z['featureTiming']['actualCropBatchMs'] for z in r['jobs'] if z.get('featureTiming',{}).get('actualVisualForward')],'workerWallMs':[z['actualWorkerWallMs'] for z in r['jobs'] if 'actualWorkerWallMs' in z],'allRawCandidateCount':sum(len(j['candidates']) for j in r['jobs']),'rawAnnotatedCheckpointDiagnostics':raw_diagnostic,'rawAnnotatedCandidateCount':len(raw_diagnostic),'rawAnnotatedEligibleCandidates':sum(q['truthCorrect'] for q in raw_diagnostic),'rawAnnotatedCorrectClassActivations':sum(q['truthCorrect'] and q['rawClassActive'] for q in raw_diagnostic),'rawAnnotatedFalseClassActivations':sum(not q['truthCorrect'] and q['rawClassActive'] for q in raw_diagnostic),'annotatedSourceEventsWithAnyProposal':len({q['eventId'] for q in raw_diagnostic if q['truthCorrect']}),'annotatedSourceEventsWithClassActivation':len({q['eventId'] for q in raw_diagnostic if q['truthCorrect'] and q['rawClassActive']}),'actualGpuForwardMs':[j['featureTiming']['visionForwardMs'] for j in r['jobs'] if j.get('featureTiming',{}).get('actualVisualForward')],'actualVisionProcessorMs':[j['featureTiming']['processorMs'] for j in r['jobs'] if j.get('featureTiming',{}).get('actualVisualForward')],'cropPreparationMs':[j['actualCropMs'] for j in r['jobs'] if 'actualCropMs' in j],'jobSourceToResultMs':[j['actualSourceReceiptToResultMs'] for j in r['jobs'] if 'actualSourceReceiptToResultMs' in j],'workerSchedulingMs':[j['sourceReceiptToWorkerStartMs'] for j in r['jobs'] if 'sourceReceiptToWorkerStartMs' in j],'actualActiveFastLoopsDuringVision':active_overlap,'actualCommitsDuringVision':len(during),'allEpisodeEventsAndRequiredCheckpointsCovered':bool(event_rows and all(z['timely'] for z in event_rows) and all(not z['requiredEventIds'] or z['allRequired'] for z in rows) and not wrong),'revokeEvent':r['revokeEvent']}
def aggregate(rows):
    nums=('annotationIntervalInconsistencies','eventsTimely','eventsRequired','eventsWithPossibleAction','requiredCheckpoints','allRequiredCheckpoints','naturalHoldsRequired','correctNaturalHolds','revokedCheckpoints','correctRevokedHolds','invalidVirtualCommits','actualVirtualCommits','actualAdmittedTracks','workerJobs','actualVisionForwards','actualJobRawClassActivationCount','actualJobsFailed','sourcePackets','actualProcessedPackets','actualDistinctConsumed','dropCount','allRawCandidateCount','actualActiveFastLoopsDuringVision','actualCommitsDuringVision','rawAnnotatedCandidateCount','rawAnnotatedEligibleCandidates','rawAnnotatedCorrectClassActivations','rawAnnotatedFalseClassActivations','annotatedSourceEventsWithAnyProposal','annotatedSourceEventsWithClassActivation')
    z={k:sum(r[k] for r in rows) for k in nums}
    for n,d,key in [('eventsTimely','eventsRequired','eventRecall'),('allRequiredCheckpoints','requiredCheckpoints','allRequiredRecall'),('correctNaturalHolds','naturalHoldsRequired','naturalHoldRate'),('correctRevokedHolds','revokedCheckpoints','revokedHoldRate')]:z[key]=rate(z[n],z[d])
    for k in ('receiptFastActiveMs','receiptFastAllMs','receiptAllMs','proposalWorkerMs','triggerMs','visionBatchMs','workerWallMs','actualGpuForwardMs','actualVisionProcessorMs','cropPreparationMs','jobSourceToResultMs','workerSchedulingMs'):z[k]=distribution([v for r in rows for v in r[k]])
    z['distinctConsumptionHz']=distribution([r['actualDistinctConsumptionHz'] for r in rows]);z['minDistinctConsumptionHz']=min(r['actualDistinctConsumptionHz'] for r in rows)
    for k in ('wrongReasons','jobDispositions','semanticDispositions'):z[k]=dict(sum((collections.Counter(r[k]) for r in rows),collections.Counter()))
    z['episodeComplete']=sum(r['allEpisodeEventsAndRequiredCheckpointsCovered'] for r in rows);z['episodeCount']=len(rows);return z
def run(prediction,heldouts,out):
    p=read(prediction);assert p['formalLabelsOpened'] is False and [digest(f) for f in heldouts]==p['heldoutLabelSha256sHashOnly'];cs,formal,ref,h=sources(SUP_PINS);assert p['sourceHashes']==h
    authors=[]
    for file in heldouts:
        labels=canonical(read(file),formal);by={arm:[] for arm in METHODS}
        for e in p['episodes']:
            for arm in METHODS:by[arm].append(episode(formal[e['id']],e['arms'][arm],labels[e['id']]))
        res={}
        for arm,rows in by.items():
            a=aggregate(rows);p_title={t:aggregate([r for r in rows if r['title']==t]) for t in sorted({r['title'] for r in rows})};p_scope={t:aggregate([r for r in rows if r['scopeMode']==t]) for t in sorted({r['scopeMode'] for r in rows})}
            gates={'allFormalAndSourceAccounting':len(rows)==16 and all(r['allFramesAccounted'] for r in rows),'consistentIndependentVisibilityIntervals':a['annotationIntervalInconsistencies']==0,'adequateIndependentEventsAndNaturalHolds':a['eventsRequired']>0 and a['naturalHoldsRequired']>0 and all(q['eventsRequired']>0 for q in p_title.values()),'timelyEligibleEventRecall70':a['eventRecall'] is not None and a['eventRecall']>=.7,'allRequiredCheckpointRecall70':a['allRequiredRecall'] is not None and a['allRequiredRecall']>=.7,'naturalHold90':a['naturalHoldRate'] is not None and a['naturalHoldRate']>=.9,'zeroInvalidAndRevoked':a['invalidVirtualCommits']==0 and a['correctRevokedHolds']==a['revokedCheckpoints'],'actualActiveReceiptToFastP95AtMost100ms':a['receiptFastActiveMs'].get('n',0)>0 and a['receiptFastActiveMs'].get('p95',math.inf)<=100,'actualDistinctConsumptionAtLeast20HzEveryContext':a['minDistinctConsumptionHz']>=20,'actualAsyncIndependentOverlap':arm!='async_event' or a['actualActiveFastLoopsDuringVision']>0,'faultsAndNoActualInput':len(p['faults'])>=30 and all(z['passed'] and not z['illegalActualInput'] for z in p['faults']) and p['actualGameInputs']==p['actualModelApiCalls']==0}
            res[arm]={'all':a,'perTitle':p_title,'perScope':p_scope,'gate':gates,'passed':all(gates.values()),'rows':rows}
            print(Path(file).name,arm,'event',a['eventsTimely'],'/',a['eventsRequired'],'ALL/ONE cp',a['allRequiredCheckpoints'],'/',a['requiredCheckpoints'],'hold',a['correctNaturalHolds'],'/',a['naturalHoldsRequired'],'wrong',a['invalidVirtualCommits'],'active p95',a['receiptFastActiveMs'].get('p95'),'minHz',round(a['minDistinctConsumptionHz'],2),'overlap',a['actualActiveFastLoopsDuringVision'],'jobs',a['workerJobs'],'passed',res[arm]['passed'],flush=True)
        authors.append({'labelSha256':digest(file),'results':res})
    o={'schema':'foveafinch-event-vision01-independent-dual-score-v1','predictionSha256':digest(prediction),'sourceHashes':h,'labelsScoredSeparately':True,'authors':authors,'bothIndependentGates':{arm:all(a['results'][arm]['passed'] for a in authors) for arm in METHODS},'actualNativeInputs':0,'actualModelApiCalls':0,'trueMaxSemanticAuthorizationVerified':False};assert not Path(out).exists();write(out,o)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--predictions',required=True);a.add_argument('--heldout',nargs=2,required=True);a.add_argument('--output',required=True);z=a.parse_args();run(z.predictions,z.heldout,z.output)
