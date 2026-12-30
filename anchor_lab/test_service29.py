"""Synthetic source lineage, expiry, matching and forbidden conflict tests."""
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
import argparse
from .event_track01 import now
from .test_event01 import obs
from .provisional29 import Frame,provisional_masks,CAP
from .service29 import match_source,lineage_ok
from .event_data01 import write,digest
from .test_service28 import check as prior_check
from .test_event01 import fault_matrix
import cv2
BOX=[350,280,390,320]
def source():
    t=now();o=obs(5);cur=Frame(o,'src','rgbsrc');j={'sourceIndex':5,'sourceSha256':'src','sourceReceiptNs':o.receipt_ns,'goalVersion':1};raw={'candidateId':0,'box':BOX,'point':[370,300],'classLabel':'visible target','score':.8,'rawClassActive':True,'actualInputSent':False};reply={'actualRawDetections':[raw],'selectedCandidateIds':[0],'workerReadyToReturnNs':now()+1000000,'rawSourceSha256Verified':'src'};tr={'generation':0,'closed':False,'retired':False,'visualCertificate':{'passed':True,'visibleVoteFraction':.8,'totalVoteFraction':.8}};row={'candidateId':0,'source':{'box':BOX},'currentIndex':5,'currentSha256':'src','currentReceiptNs':o.receipt_ns,'box':BOX,'retired':False,'classAuthorized':False,'actualInputSent':False,'identityTrace':tr,'observedLineage':[{'index':5,'sha256':'src','receiptNs':o.receipt_ns,'obsMs':o.obs_ms,'box':BOX,'observedNs':now()}]};meta={'originIndex':5,'originSha256':'src','sourceFrameVersion':1,'sourceReceiptNs':o.receipt_ns,'initialTracks':[row]};snap={'sourceMeta':meta,'sourceFrozenNs':t,'tracks':[row]};return cur,j,reply,snap,row

def test(mode):
    cur,j,q,s,row=source();neg={'candidateId':9,'box':BOX,'point':[370,300],'classLabel':'forbidden','score':.31,'rawClassActive':False,'actualInputSent':False};expected=False
    if mode=='source_positive':expected=True
    if mode=='below_score':q['actualRawDetections'][0]['score']=.49
    if mode=='not_selected':q['selectedCandidateIds']=[]
    if mode=='negative_any_conflict':q['actualRawDetections'].append(neg)
    if mode=='late_source_freeze':s['sourceFrozenNs']=q['workerReadyToReturnNs']+1
    if mode=='no_source_snapshot':s=None
    if mode=='ambiguous_source':s['sourceMeta']['initialTracks'].append(deepcopy(row)|{'candidateId':1})
    if mode=='non_agreeing_source_box':row['source']={'box':[600,300,640,340]}
    if mode=='source_retired':row['retired']=True
    if mode=='duplicate_assignment':q['actualRawDetections'].append(deepcopy(q['actualRawDetections'][0])|{'candidateId':1});q['selectedCandidateIds']=[0,1]
    if mode.startswith('lineage_'):
        if mode=='lineage_valid':expected=True
        if mode=='lineage_wrong_current':row['currentIndex']=4
        if mode=='lineage_wrong_current_hash':row['currentSha256']='other'
        if mode=='lineage_retired':row['retired']=True
        if mode=='lineage_closed':row['identityTrace']['closed']=True
        if mode=='lineage_rebound':row['identityTrace']['generation']=1
        if mode=='lineage_missing_origin':row['observedLineage'][0]['sha256']='other'
        if mode=='lineage_weak_foreground':row['identityTrace']['visualCertificate']['totalVoteFraction']=.4
        if mode=='lineage_wrong_version':s['sourceMeta']['sourceFrameVersion']=2
        if mode=='lineage_authorized_provisional':row['classAuthorized']=True
        if mode=='lineage_wrong_origin_hash':q['rawSourceSha256Verified']='other'
        if mode=='lineage_discontinuous':row['observedLineage'].insert(0,deepcopy(row['observedLineage'][0]))
        assert lineage_ok(row,s['sourceMeta'],cur,j,q)==expected
    else:
        got,_=match_source(q,s);assert bool(got)==expected
    return {'fault':mode,'passed':True,'actualInputSent':False}
if __name__=='__main__':
    cv2.setNumThreads(1);p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();assert not Path(a.output).exists();modes='source_positive below_score not_selected negative_any_conflict late_source_freeze no_source_snapshot ambiguous_source non_agreeing_source_box source_retired duplicate_assignment lineage_valid lineage_wrong_current lineage_wrong_current_hash lineage_retired lineage_closed lineage_rebound lineage_missing_origin lineage_weak_foreground lineage_wrong_version lineage_authorized_provisional lineage_wrong_origin_hash lineage_discontinuous'.split();rows=[]
    for m in modes:
        try:rows.append(test(m))
        except Exception as e:rows.append({'fault':m,'passed':False,'error':type(e).__name__,'actualInputSent':False})
    prior=fault_matrix()+[prior_check(x) for x in 'bad_epoch bad_reply_epoch bad_version bad_reply_version revoked unauthorized_observation bad_source bad_verified_hash expired_origin future_origin no_history superseded no_current current_empty protocol_mismatch protocol_kind'.split()];r={'schema':'phase29-synthetic-geometry-association-faults','rows':rows,'existingROIAndServiceCases':prior,'passed':sum(x['passed'] for x in rows+prior),'total':len(rows)+len(prior),'actualModelForwards':0,'actualNativeInputs':0};write(a.output,r);print(r['passed'],'/',r['total'],'SHA',digest(a.output));assert r['passed']==r['total']
