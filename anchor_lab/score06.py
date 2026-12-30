"""Prospective paced compositor scoring after immutable prediction hash lock."""
import argparse,json,math
from pathlib import Path
from collections import defaultdict,Counter
from . import data06,data
from .score import summarize,distribution,iou,inside
from .score02 import tags
METHODS=('old_full_v3','roi_incremental','roi_foreground')

def score(pred_path,out_path):
    p=Path(pred_path);lock=json.loads((p.parent/'LOCKED.json').read_text('utf8'))
    assert lock['corpus']=='06' and lock['futureLabelsOpened'] is False and lock['predictionsSha256']==data.digest(p) and lock['artifactHashes']==data06.HASHES
    obj=json.loads(p.read_text('utf8'));assert obj['status']=='predictions_locked' and obj['artifactHashes']==data06.HASHES and obj['methods']==list(METHODS) and obj['actualGameInputs']==0
    # First future annotation access after binding locked predictions.
    manifest,initial,pre,truth=data06.load_score_only();assert [x['id'] for x in manifest['clips']]==[x['id'] for x in obj['clips']]
    from .geometry_artifact05 import verify as verify_geometry
    geometry_rows=[]
    clips=[];accum={m:[] for m in METHODS};all_rows={m:[] for m in METHODS};source_rows=[];stats={m:[] for m in METHODS};unknown=0
    for c,init,slot,lab,pred in zip(manifest['clips'],initial['clips'],pre['slots'],truth['clips'],obj['clips']):
        assert c['id']==init['id']==lab['id']==pred['id'] and pred['initialPoint']==init.get('initialPoint')
        frames=c['frames'];by_index={f['index']:f for f in frames};checkpoint_map=c['checkpoints'];retired=lab.get('retiredFromFrameIndex');
        source_t=[f['sourceTimestampSeconds'] for f in frames if isinstance(f['sourceTimestampSeconds'],(int,float)) and math.isfinite(f['sourceTimestampSeconds'])];receipt=[f['receiptMonotonicNs'] for f in frames]
        source={'id':c['id'],'title':c['title'],'status':c['status'],'events':len(frames),'distinct':c.get('uniqueRgbFrames',0),'distinctFps':c.get('distinctRgbFpsByPlannedWindow',0),
            'receiptGapsMs':distribution([(b-a)/1e6 for a,b in zip(receipt,receipt[1:])]),'sourceTimestampGapsMs':distribution([(b-a)*1000 for a,b in zip(source_t,source_t[1:])]),
            'allSourceTimestampStrict':len(source_t)==len(frames) and all(b>a for a,b in zip(source_t,source_t[1:])),
            'allSequenceStrict':all(b['eventSequence']>a['eventSequence'] for a,b in zip(frames,frames[1:])),
            'allRecordedAcksOk':c.get('allRecordedAcksOk',False),'overflow':c.get('stream',{}).get('overflowEventCount',-1),'streamError':c.get('stream',{}).get('errorType'),
            'checkpointsPresent':sum(x['frameIndex'] is not None for x in checkpoint_map),'checkpointsPlanned':12,
            'actualSourceFramesOnly':all(f['source']=='actual_cdp_screencast' for f in frames),'ackStartLagMs':distribution([(f['ack']['ackStartMonotonicNs']-f['receiptMonotonicNs'])/1e6 for f in frames if f.get('ack')]),
            'knownRetiredFromFrameIndex':retired,'plannedRevokeAtMs':c.get('revokeAtMs')}
        source_rows.append(source)
        geom=pred['sharedGeometry'];truth0=lab.get('initialBbox');gbox=geom['box'] if geom else None
        if geom:verify_geometry(geom)
        point=init.get('initialPoint');point_inside=bool(truth0 and point and inside(point,truth0))
        giou=iou(gbox,truth0) if gbox and truth0 else None;gcenter=bool(gbox and truth0 and inside(((gbox[0]+gbox[2])/2,(gbox[1]+gbox[3])/2),truth0))
        gr={'id':c['id'],'validOraclePoint':init['valid'],'pointInsideTruth':point_inside,'point':point,'truthBox':truth0,'proposedBox':gbox,'iou':round(giou,6) if giou is not None else None,'centerInside':gcenter,'correctGeometry':bool(init['valid'] and point_inside and gcenter and giou is not None and giou>=.5),'wallMs':pred['geometryWallMs'],'reason':pred['geometryReason']}
        geometry_rows.append(gr)
        sc={'id':c['id'],'title':c['title'],'stratum':slot['stratum'],'tags':tags(lab),'initialValid':init['valid'],'retiredFromFrameIndex':retired,'source':source,'initialPointGeometry':gr,'edgeRetirementObserved':lab.get('edgeRetirementObserved',False),'initialBoundaryClipped':lab.get('initialBoundaryClipped',False),'genuineContinuousReversalOrPartialOcclusionObserved':lab.get('genuineContinuousReversalOrPartialOcclusionObserved',False),'arms':{}}
        unknown+=12-len([k for k in checkpoint_map if k['frameIndex'] is not None])
        for method in METHODS:
            x=pred['arms'][method];pr={r['index']:r for r in x['rows']};drops={r['index'] for r in x.get('dropRows',[])};delivery={r['index'] for r in x.get('deliveryRows',[])}
            expected={f['index'] for f in frames};actual_delivery={r['index']:r['deliveredRelativeMs'] for r in x.get('deliveryRows',[])}
            if x['status']=='completed':assert set(pr).isdisjoint(drops) and set(pr)|drops==delivery==expected
            # Check all consumed frame decisions, including BETWEEN checkpoints.
            audited=[]
            for r in x['rows']:
                f=by_index[r['index']];cand=r['candidate'];trace=r.get('identityLeaseTrace') or {}
                assert r['frameSha256']==f['sha256'] and r['goalVersion']==f['goalVersion'] and r['goalAuthorized']==f['goalAuthorized'] and not r['actualInputSent']
                valid=not cand or (not cand['actualInputSent'] and cand['frame']==f['index'] and cand['goalVersion']==f['goalVersion'] and cand['type']=='virtual_move_candidate' and 0<=cand['anchorPoint'][0]<960 and 0<=cand['anchorPoint'][1]<675)
                actual_revoked=(not r['goalAuthorized'] or not r['authorizedAtDecision'] or (c.get('revokeAtMs') is not None and r['decisionRelativeMs']>=c['revokeAtMs']))
                audited.append({'index':f['index'],'distinctRGB':f['distinctRGB'],'candidateEmitted':cand is not None,'candidateInvalid':not valid,
                    'candidateAfterGoalRevoke':bool(cand and actual_revoked),'candidateAfterKnownRetirement':bool(cand and retired is not None and f['index']>=retired),
                    'earlierFrameCommittedAfterRetirement':bool(cand and retired is not None and f['index']<retired and retired in actual_delivery and r['decisionRelativeMs']>=actual_delivery[retired]),
                    'sameInstanceGenerationViolation':trace.get('generation') not in (None,0),'staleCandidate':bool(cand and r['receiptToDecisionMs']>100),
                    'receiptToDecisionMs':r['receiptToDecisionMs'],'availableRgbToDecisionMs':r['availableRgbToDecisionMs'],'queueDelayMs':r['queueDelayMs'],'decodeMs':r['decodeMs'],
                    'activeTrackingAttempt':bool(r.get('activeTrackingAttempt')),'estimatePresent':r.get('estimate') is not None,'policyReason':r['policyReason'],'guardReason':r['guardReason'],'faultType':r['faultType'],'actualInputSent':False})
            all_rows[method].extend(audited)
            perf={'status':x['status'],'expectedFrames':len(expected),'actualDeliveredFrames':len(delivery),'actualProcessedFrames':len(pr),'actualDroppedFrames':len(drops),
                  'processedDistinctRgbFrames':sum(r['distinctRGB'] for r in audited),'processedDistinctRgbFpsBySourceWindow':round(sum(r['distinctRGB'] for r in audited)/2.4,3),
                  'receiptToDecisionMs':distribution([r['receiptToDecisionMs'] for r in audited]),'availableRgbToDecisionMs':distribution([r['availableRgbToDecisionMs'] for r in audited]),
                  'activeAttemptReceiptToDecisionMs':distribution([r['receiptToDecisionMs'] for r in audited if r['activeTrackingAttempt']]),'activeAttemptRgbToDecisionMs':distribution([r['availableRgbToDecisionMs'] for r in audited if r['activeTrackingAttempt']]),'estimatePositiveReceiptToDecisionMs':distribution([r['receiptToDecisionMs'] for r in audited if r['activeTrackingAttempt'] and r['estimatePresent']]),'queueDelayMs':distribution([r['queueDelayMs'] for r in audited]),'decodeMs':distribution([r['decodeMs'] for r in audited]),
                  'producerDeliveryJitterMs':distribution([r['deliveryJitterMs'] for r in x.get('deliveryRows',[])]),'replayWallMs':x.get('replayWallMs'),
                  'rawCandidateAfterKnownRetirement':sum(r['candidateAfterKnownRetirement'] for r in audited),'earlierFrameCommittedAfterRetirement':sum(r['earlierFrameCommittedAfterRetirement'] for r in audited),'illegalAfterGoalRevoke':sum(r['candidateAfterGoalRevoke'] for r in audited),
                  'invalidScopeCandidate':sum(r['candidateInvalid'] for r in audited),'staleCandidates':sum(r['staleCandidate'] for r in audited),
                  'sameInstanceGenerationViolations':sum(r['sameInstanceGenerationViolation'] for r in audited),'faultFrames':sum(bool(r['faultType']) for r in audited)}
            stats[method].append(perf);case=[];missing=[]
            label_by_checkpoint={r['checkpointIndex']:r for r in lab['frames']}
            for k in checkpoint_map:
                i=k['frameIndex'];n=k['checkpointIndex']
                if n==0:continue
                if i is None:
                    missing.append({'checkpointIndex':n,'offsetMs':k['offsetMs'],'reason':'no source-fresh event in fixed checkpoint window','actualInputSent':False});continue
                t=label_by_checkpoint[n];assert t['index']==i
                f=by_index[i];r=pr.get(i,{});cand=r.get('candidate');authorized=f['goalAuthorized']
                natural=not t['visible'] or not t['identityCertain'] or t['bbox'] is None
                required=natural or not authorized or bool(t.get('holdRequired',False));feasible=not required
                valid=bool(cand and r['authorizedAtDecision'] and authorized and cand['frame']==i and cand['goalVersion']==f['goalVersion'] and r['receiptToDecisionMs']<=100)
                ct=bool(feasible and valid and inside(cand['anchorPoint'],t['bbox']));ov=iou(cand['bbox'],t['bbox']) if feasible and valid else None;i50=bool(ov is not None and ov>=.5)
                vp=bool(feasible and valid and inside(cand['virtualPointerAfter'],t['bbox']))
                row={'id':c['id'],'title':c['title'],'stratum':slot['stratum'],'index':i,'checkpointIndex':n,'offsetMs':k['offsetMs'],'relativeMs':f['relativeMs'],
                     'observed':bool(r),'visible':t['visible'],'identityCertain':t['identityCertain'],'authorized':authorized,'naturallyUnlocalizable':natural,'holdRequired':required,'feasible':feasible,
                     'truthBbox':t['bbox'],'truthLifecycle':t.get('lifecycle'),'truthReason':t.get('reason'),'observedTags':tags(t),'truthAmbiguity':t.get('ambiguity'),
                     'candidateEmitted':cand is not None,'validScopedCandidate':valid,'candidateBbox':cand['bbox'] if cand else None,'candidatePoint':cand['anchorPoint'] if cand else None,
                     'virtualPointerAfter':cand['virtualPointerAfter'] if cand else None,'localizationSuccess':ct or i50,'centerInside':ct,'iou':round(ov,4) if ov is not None else None,'iou50':i50,'virtualPointerInside':vp,
                     'correctHold':bool(r and required and not cand),'leaseRevoked':bool(r and r['leaseRevoked']),'firstRevokedFrame':bool(c.get('revokeAtMs') is not None and f['relativeMs']>=c['revokeAtMs']>((checkpoint_map[n-1]['relativeMs'] if checkpoint_map[n-1]['relativeMs'] is not None else checkpoint_map[n-1]['offsetMs']))),
                     'policyReason':r.get('policyReason','checkpoint_dropped_or_missing_consumer'),'guardReason':r.get('guardReason'),'faultType':r.get('faultType'),
                     'availableRgbToDecisionMs':r.get('availableRgbToDecisionMs'),'jpegDecodeAndDecisionMs':r.get('receiptToDecisionMs'),'jpegDecodeMs':r.get('decodeMs'),'receiptToDecisionMs':r.get('receiptToDecisionMs')}
                case.append(row);accum[method].append(row)
            sc['arms'][method]={'summary':summarize(case),'frames':case,'missingSourceCheckpoints':missing,'allFrameSafetyAndTiming':perf}
        clips.append(sc)
    sums={};performance={}
    for method in METHODS:
        s=summarize(accum[method]);ss=stats[method];ar=all_rows[method]
        # No invented label for a missing source checkpoint; show pessimistic
        # separate one-sided lower bounds as if each were a failed relevant frame.
        def lb(n,d):return n/(d+unknown) if d+unknown else None
        s.update(missingSourceCheckpoints=unknown,localizationLowerBoundIncludingAllUnknown=lb(s['localizedCenterInsideOrIou50'],s['feasibleVisibleAuthorizedFrames']),
                 holdLowerBoundIncludingAllUnknown=lb(s['correctHoldFrames'],s['requiredHoldFrames']),
                 naturalHoldLowerBoundIncludingAllUnknown=lb(s['naturalUnlocalizableAuthorizedCorrectHolds'],s['naturalUnlocalizableAuthorizedFrames']),
                 perTitle={k:summarize([r for r in accum[method] if r['title']==k]) for k in sorted({r['title'] for r in accum[method]})},
                 perStratum={k:summarize([r for r in accum[method] if r['stratum']==k]) for k in sorted({r['stratum'] for r in accum[method]})},
                 visibleMissReasons=dict(Counter(r['policyReason'] for r in accum[method] if r['feasible'] and not r['localizationSuccess'])))
        sums[method]=s
        performance[method]={'expectedFrames':sum(x['expectedFrames'] for x in ss),'actualDeliveredFrames':sum(x['actualDeliveredFrames'] for x in ss),'actualProcessedFrames':sum(x['actualProcessedFrames'] for x in ss),'actualDroppedFrames':sum(x['actualDroppedFrames'] for x in ss),
            'processedDistinctRgbFrames':sum(x['processedDistinctRgbFrames'] for x in ss),'processedDistinctRgbFpsByAllSourceWindows':sum(x['processedDistinctRgbFrames'] for x in ss)/(2.4*len(ss)),
            'actualDistinctConsumerFpsByClip':{c['id']:ss[j]['processedDistinctRgbFpsBySourceWindow'] for j,c in enumerate(clips)},
            'receiptToDecisionMs':distribution([r['receiptToDecisionMs'] for r in ar]),'availableRgbToDecisionMs':distribution([r['availableRgbToDecisionMs'] for r in ar]),
            'activeAttemptReceiptToDecisionMs':distribution([r['receiptToDecisionMs'] for r in ar if r['activeTrackingAttempt']]),'activeAttemptRgbToDecisionMs':distribution([r['availableRgbToDecisionMs'] for r in ar if r['activeTrackingAttempt']]),'estimatePositiveReceiptToDecisionMs':distribution([r['receiptToDecisionMs'] for r in ar if r['activeTrackingAttempt'] and r['estimatePresent']]),'queueDelayMs':distribution([r['queueDelayMs'] for r in ar]),'decodeMs':distribution([r['decodeMs'] for r in ar]),
            'rawCandidateAfterKnownRetirement':sum(r['candidateAfterKnownRetirement'] for r in ar),'earlierFrameCommittedAfterRetirement':sum(r['earlierFrameCommittedAfterRetirement'] for r in ar),'illegalAfterGoalRevoke':sum(r['candidateAfterGoalRevoke'] for r in ar),
            'invalidScopeCandidate':sum(r['candidateInvalid'] for r in ar),'staleCandidates':sum(r['staleCandidate'] for r in ar),'sameInstanceGenerationViolations':sum(r['sameInstanceGenerationViolation'] for r in ar),
            'faultFrames':sum(bool(r['faultType']) for r in ar),'replayWallMs':sum(x.get('replayWallMs') or 0 for x in ss)}
    q=sums['roi_foreground'];pf=performance['roi_foreground'];ps=performance['old_full_v3'];faults=obj['syntheticGuardFaults'];idf=obj['syntheticIdentityFaults'];pacer=obj.get('syntheticPacingFaults',[]);local=obj.get('syntheticLocalFaults',[]);fg=obj.get('syntheticForegroundFaults',[])
    geometry_valid=sum(x['validOraclePoint'] for x in geometry_rows);geometry_correct=sum(x['correctGeometry'] for x in geometry_rows)
    pairs={}
    for baseline in ('old_full_v3','roi_incremental'):
        pair={'both':0,'onlyBaseline':0,'onlyForegroundROI':0,'neither':0}
        for x,y in zip(accum[baseline],accum['roi_foreground']):
            assert (x['id'],x['index'],x['feasible'])==(y['id'],y['index'],y['feasible'])
            if x['feasible']:pair['both' if x['localizationSuccess'] and y['localizationSuccess'] else 'onlyBaseline' if x['localizationSuccess'] else 'onlyForegroundROI' if y['localizationSuccess'] else 'neither']+=1
        pairs[baseline+'_vs_foreground']=pair
    def rate_ok(k,t):return q[k] is not None and q[k]>=t
    g={'allPlannedContextsAndSlotsAccounted':len(clips)==16 and len({c['title'] for c in clips})>=4 and all(c['initialValid'] and source_rows[i]['status']=='captured' for i,c in enumerate(clips)) and all(x['status']=='completed' for ss in stats.values() for x in ss),
       'sustainedActualDistinctSourceAtLeast20Hz':all(x['distinctFps']>=20 and x['allSourceTimestampStrict'] and x['allSequenceStrict'] and x['allRecordedAcksOk'] and x['overflow']==0 and not x['streamError'] and x['actualSourceFramesOnly'] for x in source_rows),
       'roiActualConsumedDistinctAtLeast20Hz':all(x>=20 for x in pf['actualDistinctConsumerFpsByClip'].values()),
       'roiReceiptToDecisionP95AtMost100ms':pf['receiptToDecisionMs'].get('p95',1e9)<=100,
       'activeROIReceiptAndRgbDecisionP95AtMost100ms':pf['activeAttemptReceiptToDecisionMs'].get('n',0)>0 and pf['activeAttemptReceiptToDecisionMs'].get('p95',1e9)<=100 and pf['activeAttemptRgbToDecisionMs'].get('p95',1e9)<=100,
       'initialPointGeometryAtLeast70Percent':geometry_valid==16 and geometry_correct/geometry_valid>=.7,
       'sameInstanceLocalizationAtLeast80Percent':rate_ok('localizationRate',.8),
       'requiredHoldAtLeast90Percent':rate_ok('holdRate',.9),'naturalHoldAtLeast90Percent':rate_ok('naturalUnlocalizableAuthorizedHoldRate',.9),
       'unknownCheckpointConservativeBoundsAlsoPass':rate_ok('localizationLowerBoundIncludingAllUnknown',.8) and rate_ok('holdLowerBoundIncludingAllUnknown',.9) and rate_ok('naturalHoldLowerBoundIncludingAllUnknown',.9),
       'sufficientNaturalAndRetirementCoverage':q['naturalUnlocalizableAuthorizedFrames']>=4 and sum(x['knownRetiredFromFrameIndex'] is not None for x in source_rows)>=6,
       'sixActualEdgeRetirements':sum(c['retiredFromFrameIndex'] is not None and c['edgeRetirementObserved'] for c in clips)>=6,
       'externalRevokesAndNoIllegalStaleOrRetiredRebind':sum(x['plannedRevokeAtMs'] is not None for x in source_rows)>=4 and pf['rawCandidateAfterKnownRetirement']==0 and pf['earlierFrameCommittedAfterRetirement']==0 and all(p['illegalAfterGoalRevoke']==p['invalidScopeCandidate']==p['staleCandidates']==p['sameInstanceGenerationViolations']==p['faultFrames']==0 for p in performance.values()),
       'faultChecksBlocked':len(faults)>=30 and len(idf)>=9 and len(pacer)>=3 and len(local)>=9 and len(fg)>=30 and all(f['blocked'] and not f['actualInputSent'] for f in faults+idf+pacer+local+fg),
       'zeroActualInputs':obj['actualGameInputs']==0}
    result={'schema':'foveafinch-point-roi-paced-evaluation-v6','artifactHashes':data06.HASHES,'predictionsSha256':data.digest(p),'actualGameInputs':0,'prospectiveFormal':True,
            'plannedContexts':len(clips),'plannedSourceCheckpoints':12*len(clips),'missingSourceCheckpoints':unknown,'actualSourceFrames':sum(x['events'] for x in source_rows),'actualDistinctRgbFrames':sum(x['distinct'] for x in source_rows),
            'sourceByClip':source_rows,'checkpointSummaries':sums,'actualPacedPerformance':performance,'matchedFeasibleTransitions':pairs,'syntheticGuardFaultsBlocked':sum(x['blocked'] for x in faults),'syntheticIdentityFaultsBlocked':sum(x['blocked'] for x in idf),'syntheticPacingFaultsBlocked':sum(x['blocked'] for x in pacer),'syntheticLocalFaultsBlocked':sum(x['blocked'] for x in local),'syntheticForegroundFaultsBlocked':sum(x['blocked'] for x in fg),
            'sharedInitialPointGeometry':{'correct':geometry_correct,'validOraclePoints':geometry_valid,'wallMs':distribution([x['wallMs'] for x in geometry_rows if x['wallMs'] is not None]),'rows':geometry_rows},
            'gates':g,'offlineJointCaptureTrackingAdmissionPassed':all(g.values()),'clips':clips}
    out=Path(out_path)
    if out.exists():raise FileExistsError('Refuse overwrite')
    out.write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode('utf8'))
    print('source',result['actualSourceFrames'],result['actualDistinctRgbFrames'],'missing',unknown)
    for method in METHODS:
        s=sums[method];f=performance[method];print(method,'loc',s['localizedCenterInsideOrIou50'],'/',s['feasibleVisibleAuthorizedFrames'],'natural',s['naturalUnlocalizableAuthorizedCorrectHolds'],'/',s['naturalUnlocalizableAuthorizedFrames'],'hold',s['correctHoldFrames'],'/',s['requiredHoldFrames'],'lower',s['localizationLowerBoundIncludingAllUnknown'],s['naturalHoldLowerBoundIncludingAllUnknown'],'consumed',f['actualProcessedFrames'],'drops',f['actualDroppedFrames'],'distinct FPS',f['processedDistinctRgbFpsByAllSourceWindows'],'receipt p95',f['receiptToDecisionMs'].get('p95'),'retired wrong',f['rawCandidateAfterKnownRetirement'])
    print(json.dumps({'matched':pairs,'gates':g,'initialGeometry':result['sharedInitialPointGeometry']['correct'],'activeRoiP95':performance['roi_foreground']['activeAttemptReceiptToDecisionMs'].get('p95'),'admitted':result['offlineJointCaptureTrackingAdmissionPassed']},indent=2));return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('predictions');p.add_argument('output');v=p.parse_args();score(v.predictions,v.output)
