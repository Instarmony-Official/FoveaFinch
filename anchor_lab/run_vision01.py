"""Formal same-candidate small-head experiment on frozen true native RGB pairs.
Only reference consensus labels opened; heldout annotations remain hash-only.
Every formal candidate gets real wall-clock current processing and a virtual guard.
"""
import argparse,hashlib,json,time,math
from pathlib import Path
from collections import Counter
import cv2,numpy as np
from .vision_data01 import ROOT,DOC,PROP,digest,write,read_source,file_for,INPUT_SHA,MAN_SHA,PRE_SHA,TITLES
from .vision_candidates01 import region_proposals,fresh_virtual_proposal
from .vision_tower01 import FrozenVision,square_crop,development_crops
from .vision_heads01 import METHODS,raw_descriptor,fit_with_reference_context_calibration,permit_score
from .vision_label_rule01 import match_candidate
from .test_vision_gate01 import faults
from .test_guard import fault_matrix
from .test_roi06 import fault_matrix as fg_faults
from .geometry05 import iou
from .run04 import decode
R=ROOT/'proof/anchor-lab/runs';PROP_SHA='8818bc51ae6ffd127cdc73029041f196f6f171f31ed1a8e4329e7339cbf35b34'

def ns():return time.perf_counter_ns()
def ms(v):return round(v/1e6,3)
def data_train(ref_path,ref_sha,held_sha):
    assert digest(PROP)==PROP_SHA and digest(ref_path)==ref_sha
    pairs,scope=read_source();pr=json.loads(PROP.read_text('utf8'));assert pr['futureAnnotationsOpened'] is False and pr['inputSha256']==INPUT_SHA and pr['manifestSha256']==MAN_SHA
    frozen={x['id']:x for x in pr['frames']};assert set(frozen)=={x['id'] for x in pairs}
    a=json.loads(Path(ref_path).read_text('utf8'));assert a['split']=='reference' and a['inputSha256']==INPUT_SHA and a['manifestSha256']==MAN_SHA and a['independentBeforeEvaluation']
    train={x['id']:x for x in a['rows']};assert set(train)=={x['id'] for x in pairs if x['split']=='reference'}
    for s in pairs:
        q=frozen[s['id']];assert q['split']==s['split'] and q['currentSha256']==(s['current']['sha256'] if s['current'] else None) and q['previousSha256']==(s['previous']['sha256'] if s['previous'] else None)
        if s['split']=='reference':assert train[s['id']]['currentSha256']==q['currentSha256']
    return pairs,scope,frozen,train

def feature_batch(arm,v,rgb,candidates):
    start=ns();patches=[square_crop(rgb,q['box']) for q in candidates];end=ns()
    if not patches:return np.empty((0,0),np.float32),{'actualCropMs':ms(end-start),'actualFeatureMs':0.,'actualVisualForward':False}
    if v:
        feat,t=v.embed(patches);t['actualCropMs']=ms(end-start);t['actualFeatureMs']=t['actualCropBatchMs'];return feat,t
    x=np.asarray([raw_descriptor(p) for p in patches],dtype=np.float32);done=ns();assert np.isfinite(x).all();return x,{'actualCropMs':ms(end-start),'actualFeatureMs':ms(done-end),'actualVisualForward':False,'shape':list(x.shape),'actualGeneration':False}

def train(arm,v,pairs,scope,frozen,labels):
    data={t:{'X':[],'y':[],'groups':[],'rows':[]} for t in TITLES};rows=[];start=ns()
    excluded=set(scope['referenceRowsExcludedFromFittingByExactRgbOverlap'])
    for r in pairs:
        if r['split']!='reference':continue
        if r['id'] in excluded or not r['current'] or not r['previous']:
            rows.append({'id':r['id'],'status':'not_fitted_exact_source_overlap' if r['id'] in excluded else 'not_fitted_missing_source'});continue
        raw=file_for(r['current']).read_bytes();rgb=decode(raw);cs=frozen[r['id']]['candidates'];feat,t=feature_batch(arm,v,rgb,cs);a=data[r['title']]
        for i,c in enumerate(cs):
            f=match_candidate(c['box'],c['point'],labels[r['id']]);a['X'].append(feat[i]);a['y'].append(int(f['legitimate']));a['groups'].append(r['contextId']);a['rows'].append({'id':r['id'],'candidateId':c['candidateId'],'label':int(f['legitimate']),'matchReason':f['reason']})
        rows.append({'id':r['id'],'status':'trained_reference_features','candidateCount':len(cs),'positive':sum(x['label'] for x in a['rows'] if x['id']==r['id']),'timing':t})
    heads={};metadata={};after_features=ns()
    for key,a in data.items():
        X=np.asarray(a['X'],np.float32);yy=a['y'];gg=a['groups'];head,thr,mt=fit_with_reference_context_calibration(arm,X,yy,gg);heads[key]=(head,thr);metadata[key]=mt|{'referenceAssignments':a['rows']}
    return heads,{'featureExtractionWallMs':ms(after_features-start),'headFittingWallMs':ms(ns()-after_features),'referenceFrames':rows,'referenceScope':scope,'heads':metadata}

def execute_frame(arm,v,r,head,threshold,expected):
    if not r['current'] or not r['previous']:return {'id':r['id'],'contextId':r['contextId'],'title':r['title'],'status':'missing_source','candidates':[],'actualInputSent':False}
    cb=file_for(r['current']).read_bytes();pb=file_for(r['previous']).read_bytes();start=ns();rgb=decode(cb);prior=decode(pb);decoded=ns();cs,meta=region_proposals(rgb,prior);proposed=ns()
    # Recompute actual current proposals and bind against preregistered raw
    # candidate geometry/masks. Timing not copied from pre-freeze generation.
    assert cs==expected['candidates'],('Actual class-blind proposal mismatch',r['id'])
    feat,timing=feature_batch(arm,v,rgb,cs);extracted=ns();scores=head.score(feat);classified=ns();assert len(scores)==len(cs) and np.isfinite(scores).all()
    raw=[];used=[];false_guard_frames=0
    order=sorted(range(len(cs)),key=lambda i:(-float(scores[i]),i))
    for i in order:
        c=cs[i];s=float(scores[i]);active=permit_score(s,threshold);q={'candidateId':c['candidateId'],'proposalBox':c['box'],'point':c['point'],'source':c['source'],'score':round(s,8),'threshold':round(threshold,8),'rawClassActive':active,'virtualCandidate':None,'receiptToCandidateMs':None,'guardReason':'class_hold','actualInputSent':False}
        if active:
            try:
                if any(iou(c['box'],b)>.35 for b in used):why='overlapping_current_instance_suppressed';g=None
                else:g,why=fresh_virtual_proposal(rgb,c,start,ns,frame=int(c['candidateId']))
                if g and ns()-start<=100_000_000:
                    q['virtualCandidate']=g;q['receiptToCandidateMs']=ms(ns()-start);used.append(g['geometry'])
                elif g:why='expired_commit_after_guard'
                q['guardReason']=why
            except Exception as e:q['guardReason']='fail_closed_exception_'+type(e).__name__;false_guard_frames+=1
        raw.append(q)
    end=ns();raw.sort(key=lambda q:q['candidateId'])
    return {'id':r['id'],'contextId':r['contextId'],'title':r['title'],'currentSha256':r['current']['sha256'],'previousSha256':r['previous']['sha256'],'status':'completed','actualPairedDeltaMs':r['actualPairDeltaMs'],'candidates':raw,'proposalMeta':meta,'actualDecodeMs':ms(decoded-start),'actualProposalMs':ms(proposed-decoded),'featureTiming':timing,'actualFeatureAndCropMs':ms(extracted-proposed),'actualHeadScoreMs':ms(classified-extracted),'actualCandidateGuardMs':ms(end-classified),'actualReceiptToAllDecisionsMs':ms(end-start),'allEndDecisionsAtMost100ms':bool(end-start<=100_000_000),'guardExceptionFrames':false_guard_frames,'actualInputSent':False}

def main(arm,label,reference_path,reference_sha,heldout_sha):
    assert label.isalnum() and len(heldout_sha)==64;cv2.setNumThreads(1);pairs,scope,frozen,truth=data_train(reference_path,reference_sha,heldout_sha);where=R/label;where.mkdir(parents=True,exist_ok=False);start=ns();v=FrozenVision(arm.split('_')[0]) if arm in ('08b_linear','2b_linear') else None;warm=[];meta={}
    try:
        if v:
            meta=v.meta_row();patches,_=development_crops()
            for b in (1,4,8):_,rr=v.embed(patches[:b]);warm.append(rr)
        heads,train_summary=train(arm,v,pairs,scope,frozen,truth)
        obj={'schema':'vision-only-current-class-predictions-v1','status':'in_progress','arm':arm,'inputSha256':INPUT_SHA,'manifestSha256':MAN_SHA,'proposalSha256':PROP_SHA,'referenceLabelSha256':reference_sha,'heldoutConsensusLabelSha256':heldout_sha,'heldoutLabelsOpened':False,'scope':'Research only. Actual author-labeled reference learning, no actual Max class authorization in this experiment; new current class proposals then virtual per-instance guard, no real input.','referenceTraining':train_summary,'frozenVisualModel':meta,'preReferenceDevelopmentWarmups':warm,'syntheticNewFaultChecks':faults(),'syntheticCommonFaultChecks':fault_matrix(),'syntheticForegroundFaultChecks':fg_faults(),'actualModelApiCalls':0,'actualTextGeneration':0,'actualGameInputs':0,'frames':[]}
        tests=[r for r in pairs if r['split']=='heldout'];n=len(tests);j=METHODS.index(arm);# frozen cyclic rotation + reverse for alternate arms; exact same all cases
        rotate=(j*8)%n;order=tests[rotate:]+tests[:rotate];order=order[::-1] if j%2 else order
        obj['actualHeldoutOrder']=[r['id'] for r in order]
        for r in order:
            head,threshold=heads[r['title']];q=execute_frame(arm,v,r,head,threshold,frozen[r['id']]);obj['frames'].append(q)
        obj['totalWallSeconds']=round((ns()-start)/1e9,3);obj['actualVisionForwards']=v.actual_forwards if v else 0;obj['status']='predictions_locked';p=where/'predictions.json';write(p,obj);write(where/'LOCKED.json',{'predictionSha256':digest(p),'arm':arm,'inputSha256':INPUT_SHA,'proposalSha256':PROP_SHA,'referenceLabelSha256':reference_sha,'heldoutLabelSha256':heldout_sha,'heldoutLabelsOpened':False});print('Actual arm locked',arm,digest(p),'reference contexts',{k:(v['positiveCandidates'],v['negativeCandidates'],round(v['threshold'],4)) for k,v in train_summary['heads'].items()},'virtual',sum(bool(q['virtualCandidate']) for r in obj['frames'] for q in r.get('candidates',[])),'actual text/action/API zero',flush=True)
    finally:
        if v:v.close()
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--arm',choices=METHODS,required=True);p.add_argument('--label',required=True);p.add_argument('--reference',required=True);p.add_argument('--reference-sha',required=True);p.add_argument('--heldout-sha',required=True);a=p.parse_args();main(a.arm,a.label,a.reference,a.reference_sha,a.heldout_sha)
