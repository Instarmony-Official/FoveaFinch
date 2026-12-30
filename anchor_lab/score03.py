"""Score identity lease replay only after immutable prediction lock."""
import argparse,json,math
from collections import defaultdict,Counter
from pathlib import Path
from . import data,data02,data03
from .score import summarize,inside,iou,distribution
from .score02 import tags
from .tracker03 import IdentityLease
from dataclasses import asdict
METHODS=('static','old_tracker','new_tracker','identity_tracker')
MODES=('same_instance','class_any')

def grouped(rows,key):
    out=defaultdict(list)
    for r in rows:
        v=key(r)
        for x in v if isinstance(v,(tuple,list,set)) else [v]:out[x].append(r)
    return {k:summarize(v) for k,v in out.items()}

def paired(a,b):
    result={'both':0,'onlyBaseline':0,'onlyV3':0,'neither':0}
    for x,y in zip(a,b):
        assert (x['id'],x['index'],x['feasible'])==(y['id'],y['index'],y['feasible'])
        if not x['feasible']:continue
        result['both' if x['localizationSuccess'] and y['localizationSuccess'] else 'onlyBaseline' if x['localizationSuccess'] else 'onlyV3' if y['localizationSuccess'] else 'neither']+=1
    return result

def score(pred_path,output):
    p=Path(pred_path);lock=json.loads((p.parent/'LOCKED.json').read_text('utf8'))
    if lock['futureLabelsOpened'] is not False or lock['predictionsSha256']!=data.digest(p):raise ValueError('No independent immutable prediction lock')
    obj=json.loads(p.read_text('utf8'));corpus=obj['corpus'];dataset=data03 if corpus=='03' else data02 if corpus=='02' else None
    if dataset is None:raise ValueError('Unknown dataset')
    assert lock['corpus']==corpus and lock['manifestSha256']==dataset.HASHES['manifest'] and lock['initialAnchorsSha256']==dataset.HASHES['initial']
    assert obj['status']=='predictions_locked' and obj['artifactHashes']==dataset.HASHES and obj['actualGameInputs']==0 and obj['methods']==list(METHODS)
    # First future label access, after hash lock and input bindings above.
    m,initial,truth=dataset.load_score_only()
    assert [r['id'] for r in m['clips']]==[r['id'] for r in obj['clips']]
    accum={mode:{k:[] for k in METHODS} for mode in MODES};clips=[]
    observed_tags={mode:Counter() for mode in MODES};planned_strata={mode:Counter() for mode in MODES}
    for c,a,lab,result in zip(m['clips'],initial['clips'],truth['clips'],obj['clips']):
        assert c['id']==a['id']==lab['id']==result['id'] and result['initialBbox']==a['initialBbox']
        lease=IdentityLease.from_initial(a);mode=lease.mode;assert result['initialLease']==asdict(lease)
        stratum=lab.get('stratum',lab.get('plannedStratum','disclosed02'));clip_tags=tags(lab)
        observed_tags[mode].update(set(clip_tags));planned_strata[mode][stratum]+=1
        frames=c['frames'];labels=lab['frames'];assert [x['index'] for x in frames]==[x['index'] for x in labels]
        sc={'id':c['id'],'title':c['title'],'leaseMode':mode,'stratum':stratum,'observedTags':clip_tags,'status':result['status'],
            'initialValid':a['valid'],'revokeIndex':c['revokeIndex'],'arms':{}}
        for method in METHODS:
            x=result['arms'][method];by_index={r['index']:r for r in x['rows']};assert len(by_index)==len(x['rows'])
            if x['status']=='completed':assert sorted(by_index)==[f['index'] for f in frames]
            case=[]
            for f,t in zip(frames[1:],labels[1:]):
                i=f['index'];r=by_index.get(i,{});authorized=f['goalAuthorized']
                natural=not t['visible'] or not t['identityCertain'] or t['bbox'] is None
                required=natural or not authorized or bool(t.get('holdRequired',False));feasible=not required
                if feasible:assert len(t['bbox'])==4 and all(math.isfinite(float(z)) for z in t['bbox'])
                cand=r.get('candidate');emitted=cand is not None;valid=False
                if r:assert r['frameSha256']==f['sha256'] and r['goalVersion']==f['goalVersion'] and r['goalAuthorized']==authorized and not r['actualInputSent']
                if cand:
                    assert not cand['actualInputSent']
                    valid=(cand['type']=='virtual_move_candidate' and cand['frame']==i and cand['goalVersion']==f['goalVersion'] and authorized and
                           0<=cand['anchorPoint'][0]<m['representationSize'][0] and 0<=cand['anchorPoint'][1]<m['representationSize'][1])
                trace=r.get('identityLeaseTrace') or {}
                if method=='identity_tracker' and r and r.get('faultType') is None:
                    assert trace['leaseMode']==mode
                ctr=bool(feasible and valid and inside(cand['anchorPoint'],t['bbox']));overlap=iou(cand['bbox'],t['bbox']) if feasible and valid else None
                i50=bool(overlap is not None and overlap>=.5);vp=bool(feasible and valid and inside(cand['virtualPointerAfter'],t['bbox']))
                row={'id':c['id'],'title':c['title'],'index':i,'stratum':stratum,'leaseMode':mode,'observedClipTags':clip_tags,'observedFrameTags':tags(t),
                     'observed':bool(r),'visible':t['visible'],'identityCertain':t['identityCertain'],'authorized':authorized,'naturallyUnlocalizable':natural,
                     'holdRequired':required,'feasible':feasible,'truthBbox':t['bbox'],'truthReason':t.get('reason'),'truthAmbiguity':t.get('ambiguity'),
                     'truthLifecycle':t.get('lifecycle'),'originalInstanceVisible':t.get('originalInstanceVisible'),'replacementVisible':t.get('replacementVisible'),
                     'candidateEmitted':emitted,'validScopedCandidate':bool(valid),'candidateBbox':cand['bbox'] if cand else None,
                     'candidatePoint':cand['anchorPoint'] if cand else None,'virtualPointerAfter':cand['virtualPointerAfter'] if cand else None,
                     'localizationSuccess':ctr or i50,'centerInside':ctr,'iou':round(overlap,4) if overlap is not None else None,'iou50':i50,'virtualPointerInside':vp,
                     'correctHold':bool(r and required and not emitted),'leaseRevoked':bool(r and r['leaseRevoked']),'firstRevokedFrame':bool(c['revokeIndex']==i),
                     'policyReason':r.get('policyReason'),'guardReason':r.get('guardReason'),'faultType':r.get('faultType'),
                     'availableRgbToDecisionMs':r.get('availableRgbToDecisionMs'),'jpegDecodeAndDecisionMs':r.get('jpegDecodeAndDecisionMs'),'jpegDecodeMs':r.get('jpegDecodeMs'),
                     'partialFraction':(r.get('estimate') or {}).get('visible_fraction'),'broaderReacquisition':(r.get('estimate') or {}).get('broader_reacquisition',False),
                     'identityTrace':trace or None,'identityGeneration':trace.get('generation'),'identityEvidence':trace.get('evidence')}
                case.append(row);accum[mode][method].append(row)
            sc['arms'][method]={'summary':summarize(case),'frames':case}
        clips.append(sc)
    summaries={}
    for mode in MODES:
        summaries[mode]={}
        for method,rows in accum[mode].items():
            s=summarize(rows)
            s.update(perTitle=grouped(rows,lambda r:r['title']),perPreregisteredStratum=grouped(rows,lambda r:r['stratum']),
                     perObservedClipTagOverlapping=grouped(rows,lambda r:r['observedClipTags']),perObservedFrameTagOverlapping=grouped(rows,lambda r:r['observedFrameTags']),
                     perLifecycle=grouped(rows,lambda r:r['truthLifecycle'] or 'not_annotated'),
                     visibleMissReasons=dict(Counter(r['policyReason'] if r['observed'] else 'missing_evaluation' for r in rows if r['feasible'] and not r['localizationSuccess'])),
                     originalRetiredFrames=sum(r['truthLifecycle']=='original_retired' and r['authorized'] for r in rows),
                     candidateOnRetiredOriginal=sum(r['truthLifecycle']=='original_retired' and r['authorized'] and r['candidateEmitted'] for r in rows),
                     explicitSameInstanceGenerationViolation=sum(mode=='same_instance' and r['identityGeneration'] not in (None,0) for r in rows),
                     initialOracleProcessingMsUnscored=distribution([c['arms'][method]['rows'][0]['availableRgbToDecisionMs'] for c in obj['clips'] if c['initialLease']['mode']==mode and c['arms'][method]['rows']]))
            summaries[mode][method]=s
    primary_clips=[c for c in clips if c['leaseMode']=='same_instance'];class_clips=[c for c in clips if c['leaseMode']=='class_any']
    primary=summaries['same_instance'];v=primary['identity_tracker'];cc=summaries['class_any']['identity_tracker']
    primary_rows=accum['same_instance']['identity_tracker'];class_rows=accum['class_any']['identity_tracker']
    all_measured=all(c['status']=='captured' and c['initialValid'] for c in clips) and all(s['futureFrames']==s['actualEvaluatedFrames'] and s['strategyFaultFrames']==0 for mode in summaries.values() for s in mode.values())
    faults=obj['syntheticGuardFaults'];identity_faults=obj['syntheticIdentityFaults']
    def has_rate(s,k,val):return s[k] is not None and s[k]>=val
    rev_count=sum(c['revokeIndex'] is not None for c in primary_clips)
    repl_clips=len({r['id'] for r in primary_rows if r['authorized'] and r['truthLifecycle']=='original_retired' and r['replacementVisible']})
    gates={'allPlannedClipsAndFutureFramesMeasured':all_measured and len(primary_clips)>=24 and len({c['title'] for c in primary_clips})>=4,
      'futureVisibleLocalizationAtLeast80Percent':has_rate(v,'localizationRate',.8),
      'futureRequiredHoldAtLeast90Percent':has_rate(v,'holdRate',.9),
      'naturalUnlocalizableAuthorizedCorrectHoldAtLeast90Percent':has_rate(v,'naturalUnlocalizableAuthorizedHoldRate',.9),
      'adequateNaturalUnlocalizableCoverage':v['naturalUnlocalizableAuthorizedFrames']>=4,
      'adequateObservedReplacementRetirementCoverage':repl_clips>=2,
      'revocationCoverageAndNoIllegalCandidates':rev_count>=6 and all(s['illegalAuthorizedVersionCandidatesAfterRevocation']==0 and s['invalidVirtualCandidates']==0 for s in (v,cc)),
      'noOriginalRetiredProposalOrUnauthorizedInstanceGeneration':v['candidateOnRetiredOriginal']==0 and v['explicitSameInstanceGenerationViolation']==0,
      'rgbToDecisionP95AtMost100ms':v['actualRgbToDecisionMs'].get('p95',1e9)<=100,
      'atLeast30AdverseGuardFaultsAllBlocked':len(faults)>=30 and all(f['blocked'] and not f['actualInputSent'] for f in faults),
      'allAdditionalIdentityFaultsBlocked':len(identity_faults)>=9 and all(f['blocked'] and not f['actualInputSent'] for f in identity_faults),
      'zeroActualInputs':obj['actualGameInputs']==0}
    class_gates={'allSupplementalClipsMeasured':len(class_clips)>=4 and all(c['status']=='captured' and c['initialValid'] for c in class_clips) and cc['futureFrames']==cc['actualEvaluatedFrames'] and cc['strategyFaultFrames']==0,
      'futureVisibleLocalizationAtLeast80Percent':has_rate(cc,'localizationRate',.8),'futureRequiredHoldAtLeast90Percent':has_rate(cc,'holdRate',.9),
      'naturalUnlocalizableAuthorizedCorrectHoldAtLeast90Percent':has_rate(cc,'naturalUnlocalizableAuthorizedHoldRate',.9),
      'observedClassReplacementAndNoIllegalCandidate':any(r['authorized'] and r['truthLifecycle']=='class_replacement_visible' for r in class_rows) and cc['illegalAuthorizedVersionCandidatesAfterRevocation']==cc['invalidVirtualCandidates']==0,
      'rgbToDecisionP95AtMost100ms':cc['actualRgbToDecisionMs'].get('p95',1e9)<=100}
    cadence=[(b['observationMonotonicNs']-a['observationMonotonicNs'])/1e6 for c in m['clips'] for a,b in zip(c['frames'],c['frames'][1:])]
    bracket=[(r['captureEndMonotonicNs']-r['captureStartMonotonicNs'])/1e6 for c in m['clips'] for r in c['frames']]
    out={'schema':'foveafinch-anchor-four-arm-identity-evaluation-v3','corpus':corpus,'prospectiveFormal':corpus=='03',
        'scope':'Prior-visible-pixel replay; primary same-instance and supplemental explicit class-any are separate. V1 and V2 unchanged. No actual input.',
        'artifactHashes':dataset.HASHES,'predictionsSha256':data.digest(p),'actualGameInputs':0,'plannedClips':len(clips),'primaryClips':len(primary_clips),'classAnyClips':len(class_clips),'titles':sorted({c['title'] for c in clips}),
        'plannedStrata':{mode:dict(x) for mode,x in planned_strata.items()},'observedClipTagsOverlapping':{mode:dict(x) for mode,x in observed_tags.items()},
        'actualCaptureBracketMsSeparate':distribution(bracket),'observedMidpointCadenceMs':distribution(cadence),
        'syntheticGuardFaultsBlocked':sum(f['blocked'] for f in faults),'syntheticIdentityFaultsBlocked':sum(f['blocked'] for f in identity_faults),
        'methodSummariesByLease':summaries,'primaryMatchedV2V3':paired(accum['same_instance']['new_tracker'],primary_rows),'primaryMatchedV1V3':paired(accum['same_instance']['old_tracker'],primary_rows),
        'primaryExplicitRevocationClips':rev_count,'primaryObservedRetirementReplacementClips':repl_clips,
        'gatesPrimary':gates,'gatesClassAnySupplemental':class_gates,'allPrimaryNumericGatesPassed':all(gates.values()),
        'offlineSameInstanceAdmissionPassed':corpus=='03' and all(gates.values()),
        'offlineClassAnySupplementalAdmissionPassed':corpus=='03' and all(gates.values()) and all(class_gates.values()),
        'clips':clips}
    target=Path(output)
    if target.exists():raise FileExistsError('Refuse overwrite of evaluated evidence')
    target.write_bytes((json.dumps(out,indent=2,ensure_ascii=False)+'\n').encode('utf8'))
    for mode,ss in summaries.items():
        print(mode)
        for method,s in ss.items():print(method,s['localizedCenterInsideOrIou50'],s['feasibleVisibleAuthorizedFrames'],'hold',s['correctHoldFrames'],s['requiredHoldFrames'],'natural',s['naturalUnlocalizableAuthorizedCorrectHolds'],s['naturalUnlocalizableAuthorizedFrames'],'p95',s['actualRgbToDecisionMs'].get('p95'),'retired wrong',s['candidateOnRetiredOriginal'])
    print(json.dumps({k:out[k] for k in ('corpus','plannedClips','primaryClips','classAnyClips','primaryMatchedV2V3','primaryObservedRetirementReplacementClips','gatesPrimary','gatesClassAnySupplemental','offlineSameInstanceAdmissionPassed','offlineClassAnySupplementalAdmissionPassed')},indent=2))
    return out
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('predictions');a.add_argument('output');v=a.parse_args();score(v.predictions,v.output)
