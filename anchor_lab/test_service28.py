"""Post-measurement synthetic service protocol fault injection; no model or input."""
from .test_event01 import Producer as BaseProducer,obs,fault_matrix
from .service28_run import verify_ready,poll_result,now
from .event_data01 import write,digest
from dataclasses import replace
import argparse
from pathlib import Path
class Producer(BaseProducer):
    def current_authorized(self):return self.authorized
class Result:
    def __init__(self,q):self.q=q
    def get(self):return self.q

def check(mode):
    o=obs(5);h=[o];p=Producer(o);j={'jobId':1,'epoch':4,'sourceIndex':o.index,'sourceReceiptNs':o.receipt_ns,'sourceSha256':'test-source','goalVersion':o.goal_version,'dueNs':o.receipt_ns,'reply':{'epoch':4,'goalVersion':o.goal_version,'sourceSha256':'test-source','rawSourceSha256Verified':'test-source','sourceGeometryCandidates':[]}}
    epoch=4;expected={'bad_epoch':'wrong_epoch','bad_reply_epoch':'wrong_epoch','bad_version':'external_revoke_or_wrong_version','bad_reply_version':'external_revoke_or_wrong_version','revoked':'external_revoke_or_wrong_version','unauthorized_observation':'external_revoke_or_wrong_version','bad_source':'wrong_source_hash','bad_verified_hash':'wrong_source_hash','expired_origin':'origin_semantic_ttl_expired','future_origin':'origin_semantic_ttl_expired','no_history':'origin_history_missing','superseded':None,'no_current':None,'current_empty':'current_validated_hold','protocol_mismatch':'worker_protocol_mismatch','protocol_kind':'worker_protocol_mismatch'}[mode]
    if mode=='bad_epoch':epoch=3
    if mode=='bad_reply_epoch':j['reply']['epoch']=9
    if mode=='bad_version':j['goalVersion']=3
    if mode=='bad_reply_version':j['reply']['goalVersion']=3
    if mode=='revoked':p.authorized=False
    if mode=='unauthorized_observation':o=replace(o,authorized=False)
    if mode=='bad_source':j['reply']['sourceSha256']='other'
    if mode=='bad_verified_hash':j['reply']['rawSourceSha256Verified']='other'
    if mode=='expired_origin':j['sourceReceiptNs']-=110_000_000
    if mode=='future_origin':j['sourceReceiptNs']+=1_000_000_000
    if mode=='no_history':h=[]
    if mode=='superseded':p.records=[{'index':6}]
    if mode=='no_current':p.records=[]
    if mode in ('protocol_mismatch','protocol_kind'):
        j['reply']=None;poll_result(Result({'kind':'result' if mode=='protocol_mismatch' else 'unknown','jobId':12 if mode=='protocol_mismatch' else 1}),j,epoch)
    else:verify_ready(j,o,epoch,h,p)
    assert j.get('disposition')==expected and not j.get('actualCurrentProofs') and not j.get('actualInputSent')
    return {'fault':mode,'passed':True,'actualDisposition':j.get('disposition'),'actualProofs':0,'actualInputSent':False}
def main(output):
    cases='bad_epoch bad_reply_epoch bad_version bad_reply_version revoked unauthorized_observation bad_source bad_verified_hash expired_origin future_origin no_history superseded no_current current_empty protocol_mismatch protocol_kind'.split();rows=[]
    for c in cases:
        try:rows.append(check(c))
        except (AssertionError,RuntimeError,ValueError) as e:rows.append({'fault':c,'passed':False,'error':type(e).__name__,'actualInputSent':False})
    prior=fault_matrix();o={'schema':'service28-post-measurement-synthetic-safety','serviceChecks':rows,'inheritedBindGuardChecks':prior,'passed':sum(x['passed'] for x in rows+prior),'total':len(rows)+len(prior),'allActualNativeInputs':0,'actualModelForwards':0};write(output,o);print(o['passed'],'/',o['total'],'synthetic checks; SHA',digest(output));assert o['passed']==o['total']
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();assert not Path(a.output).exists();main(a.output)
