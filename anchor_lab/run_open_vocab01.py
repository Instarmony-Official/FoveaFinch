"""Paired real detection vs prior frozen class features; no heldout labels opened."""
import argparse,json,time,hashlib,math,sys
from pathlib import Path
from collections import Counter
import cv2,numpy as np
from .open_vocab_data01 import ROOT,D,PINS,load
from .event_data01 import digest,read,packet,write
from .run04 import decode
from .vision_tower01 import FrozenVision,square_crop,development_crops
from .vision_heads01 import fit_with_reference_context_calibration,permit_score
from .vision_candidates01 import ARENA
from .geometry05 import iou
from .tracker import valid_box
from .event_discovery01 import motion_regions,local_event_proposals
from .open_vocab_detector01 import OmDet,PROMPTS,ACTIVE_CAP
from .fetch_open_vocab01 import DEPS, META
from .score import distribution
PRIOR=D/'event-vision01-results/predictions.json'
PRIOR_SHA='7af20374fba69ccc2af2fc19b2776d9124de298d35e502846232408f641c1f1b'
PROP=D/'event-vision01-reference-proposals.json'
PROP_SHA='ba26b6e6394e6f544b4a53df22efd9c365c8fcc57e5cf6f042c2b7350c405ed6'
PROFILE=D/'open-vocab01-results/development-profile.json'
PROTO=ROOT/'anchor_lab/PROTOCOL_OPEN_VOCAB01.md'
METHODS=('prior_event_head','omdet_open_vocab')
def ns():return time.perf_counter_ns()
def ms(x):return x/1e6
def prep_prior(v,new_hash):
    assert digest(PRIOR)==PRIOR_SHA and digest(PROP)==PROP_SHA
    old=read(PRIOR);props=read(PROP);ref={r['id']:r for r in props['referenceRows']};ds={};excluded=[];ref_hash=set()
    st=ns()
    for title,h in old['referenceTraining']['heads'].items():
        good=[];X=[];y=[];groups=[];assign=h['assignments'];byctx={}
        for a in assign:byctx.setdefault(a['id'],[]).append(a)
        for key,aa in byctx.items():
            r=ref[key];assert not r['excludedReason'];f=r['current'];p=r['previous']
            oldhash=[z['rgbSha256'] for z in (f,p) if z]
            if any(z in new_hash for z in oldhash):
                excluded.append({'id':key,'title':title,'exactNewFormalRgbaOverlap':sorted(set(z for z in oldhash if z in new_hash)),'excludedAssignments':len(aa)});continue
            ref_hash.update(oldhash);rgb=decode(packet(f,True));cand={c['candidateId']:c for c in r['candidates']}
            for start in range(0,len(aa),8):
                chunk=aa[start:start+8];features,t=v.embed([square_crop(rgb,cand[q['candidateId']]['box']) for q in chunk])
                for feat,q in zip(features,chunk):
                    X.append(feat);y.append(q['label']);groups.append(r['contextId']);good.append(q)
        assert len(X)>0
        hd,th,md=fit_with_reference_context_calibration('08b_linear',np.asarray(X),y,groups);ds[title]=(hd,th,md|{'assignments':good})
    return ds,{'priorPredictionSha256':PRIOR_SHA,'priorReferenceProposalsSha256':PROP_SHA,'excludedPriorRefRowsExactNewFullStreamOverlap':excluded,'newFormalPacketsNeverInFitting':not bool(ref_hash&new_hash),'trainingActualMs':ms(ns()-st),'referenceForwards':v.actual_forwards,'heads':{k:v[2] for k,v in ds.items()}}
def complete_box(q):
    b=q['box'];a,y,c,d=ARENA;return valid_box(b,(675,960,3)) and a+3<b[0]<b[2]<c-3 and y+3<b[1]<b[3]<d-3
def select(raw,authorized,is_omdet):
    pos=sorted([r for r in raw if r['rawClassActive']],key=lambda r:(-r['score'],r['box'],r['candidateId']))
    neg=[r for r in raw if not r['rawClassActive']] if is_omdet else []
    active=[];dispositions=[]
    for q in pos:
        if not authorized:reason='external_revoke_scope_hold'
        elif not complete_box(q):reason='incomplete_or_outside_visible_arena'
        elif any(iou(q['box'],z['box'])>=.25 and z['score']>=q['score'] for z in neg):reason='negative_class_overlaps_equal_or_higher_score'
        elif len(active)>=ACTIVE_CAP:reason='common_output_budget'
        else:
            reason='static_class_proposal_only_not_input_authorization';active.append(q['candidateId'])
        dispositions.append({'candidateId':q['candidateId'],'reason':reason})
    return active,dispositions
def baseline_frame(v,head,th,row):
    f=row['current'];st=ns();rgb=decode(packet(f,False));p=row['previous'];prior=decode(packet(p,False)) if p else rgb;d=ns()
    zz,_=motion_regions(rgb,prior) if p else ([],{})
    cs,meta=local_event_proposals(rgb,prior,zz,'motion' if zz else 'global');pc=ns()
    crops=[square_crop(rgb,c['box']) for c in cs];cr=ns();r=[];ft={}
    if crops:
        features,ft=v.embed(crops);sc=head.score(features);assert len(sc)==len(cs)
        for q,s in zip(cs,sc):r.append({k:v for k,v in q.items() if k not in ('maskPngBase64',)}|{'classLabel':'prior_reference_class','score':float(s),'threshold':th,'rawClassActive':permit_score(float(s),th),'actualInputSent':False})
    en=ns();active,why=select(r,f['goalAuthorized'],False);end=ns()
    return {'raw':r,'selectedCandidateIds':active,'dispositions':why,'actualDecodeMs':ms(d-st),'actualProposalMs':ms(pc-d),'actualCropMs':ms(cr-pc),'actualFeatureAndHeadMs':ms(en-cr),'actualTotalProcessingMs':ms(end-st),'featureTiming':ft,'proposalMeta':meta,'actualNativeInputs':0}
def omdet_frame(v,row):
    f=row['current'];st=ns();rgb=decode(packet(f,False));d=ns();a,y,c,b=ARENA
    raw,t=v.detect(rgb[y:b,a:c],row['title'])
    for q in raw:
        x1,y1,x2,y2=q['box'];q['box']=[x1+a,y1+y,x2+a,y2+y];q['point']=[(x1+x2)/2+a,(y1+y2)/2+y]
    active,why=select(raw,f['goalAuthorized'],True);end=ns()
    return {'raw':raw,'selectedCandidateIds':active,'dispositions':why,'actualDecodeMs':ms(d-st),'actualTotalProcessingMs':ms(end-st),'detectorTiming':t,'actualNativeInputs':0}
def run(heldout,out):
    out=Path(out);assert not out.exists() and len(heldout)==2;ls=[digest(p) for p in heldout] # hash only
    # Native Transformers caches optional-backend availability at its first
    # import; the previous attempt initialized FrozenVision before the local
    # timm path was visible. Declare the verified project path BEFORE either
    # native model is initialized. No model/threshold/input changes.
    sys.path.insert(0,str(DEPS));import timm
    from transformers.utils import is_timm_available
    assert is_timm_available() and timm.__version__==META['dependency']['version']
    cv2.setNumThreads(1);contexts,rows,new_hash,src=load(True);prof=read(PROFILE);assert prof['formalLabelsOpened'] is False and prof['protocolSha256']==digest(PROTO)
    selected=prof['chosenMode'];rr={r['id']:{'id':r['id'],'contextId':r['contextId'],'title':r['title'],'leaseMode':r['leaseMode'],'status':r['status'],'currentSha256':r['current']['sha256'] if r['current'] else None,'previousSha256':r['previous']['sha256'] if r['previous'] else None,'goalAuthorized':r['current']['goalAuthorized'] if r['current'] else None,'methods':{}} for r in rows}
    dev={};metadata={};fwd={};warmups=[]
    v=FrozenVision('08b')
    try:
        metadata['prior_event_head']=v.meta_row();crops,_=development_crops()
        for b in (1,4,8):
            _,t=v.embed(crops[:b]);warmups.append(t)
        hd,train=prep_prior(v,new_hash);start_forwards=v.actual_forwards
        print('Baseline reference-only calibration',json.dumps({k:{x:md[x] for x in ('positiveCandidates','negativeCandidates','threshold','referenceOOFPositiveAccepted','referenceOOFPositiveCount','insufficientContextFolds')} for k,(_,_,md) in hd.items()}),'excluded rows',len(train['excludedPriorRefRowsExactNewFullStreamOverlap']),flush=True)
        for n,row in enumerate(rows):
            if not row['current']:
                rr[row['id']]['methods']['prior_event_head']={'status':'missing_current','raw':[],'selectedCandidateIds':[],'actualNativeInputs':0};continue
            h,th,_=hd[row['title']];x=baseline_frame(v,h,th,row);rr[row['id']]['methods']['prior_event_head']=x|{'status':'completed'}
            if n%24==23:print('Prior actual processed',n+1,'/192',flush=True)
        fwd['prior_event_head']=v.actual_forwards-start_forwards
    finally:v.close()
    v=OmDet(selected)
    try:
        metadata['omdet_open_vocab']=v.metadata();from .open_vocab_detector01 import dev_sources
        a,y,c,b=ARENA
        for title,path,rgb in dev_sources():
            raw,t=v.detect(rgb[y:b,a:c],title)
            dev[title]={'source':path,'timing':t,'detections':len(raw)}
        start_forwards=v.actual_forwards
        for n,row in enumerate(rows):
            if not row['current']:
                rr[row['id']]['methods']['omdet_open_vocab']={'status':'missing_current','raw':[],'selectedCandidateIds':[],'actualNativeInputs':0};continue
            x=omdet_frame(v,row);rr[row['id']]['methods']['omdet_open_vocab']=x|{'status':'completed'}
            if n%24==23:print('OmDet actual processed',n+1,'/192',flush=True)
        fwd['omdet_open_vocab']=v.actual_forwards-start_forwards
    finally:v.close()
    o={'schema':'foveafinch-open-vocab01-actual-current-paired-predictions-v1','sourceHashes':PINS,'sourceInfo':src,'protocolSha256':digest(PROTO),'profileSha256':digest(PROFILE),'heldoutLabelSha256HashOnly':ls,'formalLabelsOpened':False,'precision':selected,'metadata':metadata,'baselineTraining':train,'actualOldVisionWarmup':warmups,'actualOmDetContractWarmups':dev,'actualFormalForwards':fwd,'rows':list(rr.values()),'actualNativeInputs':0,'actualModelApiCalls':0,'actualTextGeneration':0}
    write(out,o);print('LOCKED ACTUAL PREDICTIONS',digest(out),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--heldout',nargs=2,required=True);p.add_argument('--output',required=True);a=p.parse_args();run(a.heldout,a.output)
