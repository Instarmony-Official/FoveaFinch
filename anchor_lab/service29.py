"""Persistent actual detection and online speculative identity proof coordinator."""
import os,time,threading,multiprocessing,queue,math,collections
from .service28_worker import BIND_THRESHOLD
from .offline_omdet29 import OfflineSemanticWorker
from .service28_run import finish_job
from .event_data01 import packet
from .event_track01 import now,ms
from .event_discovery01 import EP
from .vision_heads01 import permit_score
from .geometry05 import iou
from .provisional29 import GeometryWorker,TTL_NS

def raw_worker(requests,results,threads,warm_samples):
    # No model download, internal API, or fresh weight dependency for this run.
    os.environ['HF_HUB_OFFLINE']='1';os.environ['TRANSFORMERS_OFFLINE']='1';start=now();w=None
    try:
        w=OfflineSemanticWorker(threads);warm=[]
        for s in warm_samples:
            f=s['current'];r=w.infer(packet(f,False),f['sha256'],s['title'],need_geometry=False);warm.append({'id':s['id'],'title':s['title'],'currentSha256':f['sha256'],'actualDetections':r['actualRawDetections'],'selectedIds':r['selectedCandidateIds'],'timing':r['workerTiming'],'verifiedActualSource':r['rawSourceSha256Verified']})
        results.put({'kind':'ready','workerStartedNs':start,'workerReadyNs':now(),'metadata':w.v.metadata(),'threads':w.t.get_num_threads(),'textCache':w.cache_setup,'actualWarmups':warm,'actualForwardCount':w.actualForwards,'offlineFlags':True,'detectorSourceGeometryDisabled':True},timeout=15)
        while True:
            cmd=requests.get()
            if cmd is None:break
            arrive=now()
            try:
                raw=cmd.pop('raw');r=w.infer(raw,cmd['sourceSha256'],cmd['title'],need_geometry=False)
                results.put({'kind':'result',**cmd,'workerReceivedNs':arrive}|r,timeout=15)
            except Exception as e:results.put({'kind':'result','jobId':cmd.get('jobId'),'workerReceivedNs':arrive,'workerReadyToReturnNs':now(),'errorType':type(e).__name__,'actualInputSent':False},timeout=15)
    except Exception as e:
        try:results.put({'kind':'error','errorType':type(e).__name__},timeout=5)
        except Exception:pass
    finally:
        if w:w.close()

class RawService:
    def __init__(self,warm,threads=2):
        self.ctx=multiprocessing.get_context('spawn');self.req=self.ctx.Queue(maxsize=1);self.res=self.ctx.Queue(maxsize=1);self.proc=self.ctx.Process(target=raw_worker,args=(self.req,self.res,threads,warm),daemon=True);self.launchNs=now();self.proc.start()
        try:
            self.ready=self.res.get(timeout=75);self.hostReadyNs=now()
            if self.ready.get('kind')!='ready':raise RuntimeError('Offline worker initialization: '+str(self.ready.get('errorType')))
            assert self.launchNs<=self.ready['workerStartedNs']<=self.ready['workerReadyNs']<=self.hostReadyNs
        except Exception:
            self.stop();raise
    def submit(self,q):self.req.put_nowait(q)
    def get(self):
        try:return self.res.get_nowait()
        except queue.Empty:return None
    def stop(self):
        if self.proc.exitcode is None:
            try:self.req.put(None,timeout=2)
            except queue.Full:pass
            self.proc.join(5)
        clean=self.proc.exitcode==0
        if self.proc.is_alive():self.proc.terminate();self.proc.join(5);clean=False
        self.req.close();self.res.close();return clean

def inside(p,b):return b[0]<=p[0]<=b[2] and b[1]<=p[1]<=b[3]
def ctr(b):return ((b[0]+b[2])/2,(b[1]+b[3])/2)
def match_source(reply,snap):
    """After-the-fact class association ONLY. Current geometry was independently
    constructed before real model result readiness; uncertain/negative conflicts
    are never considered positive proof. Every selected/omitted detector row
    is accounted, not an ALL success claim."""
    r=reply['actualRawDetections'];by={v['candidateId']:v for v in r};selected=set(reply['selectedCandidateIds']);neg=[v for v in r if not v['rawClassActive']];rows=[];assign={}
    if snap and snap.get('sourceMeta') and snap.get('sourceFrozenNs',0)<=reply['workerReadyToReturnNs']:
        source_tracks=snap['sourceMeta']['initialTracks']
    else:source_tracks=[]
    for v in r:
        if not v['rawClassActive']:continue
        k=v['candidateId'];reason=None;poss=[]
        if k not in selected:reason='not_selected_original_class_policy'
        elif not permit_score(v['score'],BIND_THRESHOLD):reason='below_original_identity_bind_threshold'
        elif any(iou(v['box'],z['box'])>=.25 for z in neg):reason='overlapping_visible_forbidden_class_evidence'
        elif not snap:reason='no_presemantic_geometry_snapshot'
        elif snap.get('sourceFrozenNs',0)>reply['workerReadyToReturnNs']:reason='source_geometry_not_frozen_before_detector_result'
        else:
            # Use all initial shortlisted masks (including retired tracks for
            # ambiguity); never match on current location or create a new track.
            for t in source_tracks:
                q=t['source'];b=q['box'];agreement=iou(b,v['box'])
                if agreement>=.25 and (inside(ctr(b),v['box']) or inside(v['point'],b)):
                    poss.append({'candidateId':t['candidateId'],'sourceIou':agreement,'initializedDistinct':not t['retired']})
            poss.sort(key=lambda q:(-q['sourceIou'],q['candidateId']))
            if not poss:reason='no_source_shortlist_agreement'
            elif len(poss)!=1:reason='ambiguous_source_candidate_assignment'
            elif not poss[0]['initializedDistinct']:reason='source_foreground_certificate_failed'
            else:
                z=poss[0];t=next(t for t in source_tracks if t['candidateId']==z['candidateId'])
                if any(iou(t['source']['box'],n['box'])>=.25 for n in neg):reason='provisional_region_overlaps_visible_forbidden_evidence'
                else:assign[k]=z['candidateId'];reason='unique_source_lineage_association'
        rows.append({'detectorId':k,'classLabel':v['classLabel'],'score':v['score'],'sourceBox':v['box'],'disposition':reason,'sourceMatches':poss,'actualInputSent':False})
    duplicates={t for t,n in collections.Counter(assign.values()).items() if n>1}
    for z in rows:
        k=z['detectorId']
        if k in assign and assign[k] in duplicates:z['disposition']='ambiguous_multiple_detector_rows_same_lineage';assign.pop(k)
    return assign,rows

def lineage_ok(row,source,current,job,reply):
    h=row.get('observedLineage',[]);tr=row.get('identityTrace') or {};cert=tr.get('visualCertificate') or {};o=current.observation
    return bool(not row['retired'] and row['box'] and not row['classAuthorized'] and not row['actualInputSent'] and row['currentIndex']==o.index and row['currentSha256']==current.sha256 and row['currentReceiptNs']==o.receipt_ns and h and h[0]['index']==job['sourceIndex'] and h[0]['sha256']==job['sourceSha256'] and h[0]['receiptNs']==job['sourceReceiptNs'] and h[-1]['index']==o.index and h[-1]['sha256']==current.sha256 and all(b['index']>a['index'] and 0<b['obsMs']-a['obsMs']<=EP.max_replay_observation_gap_ms for a,b in zip(h,h[1:])) and tr.get('generation')==0 and not tr.get('closed') and not tr.get('retired') and cert.get('passed') and cert.get('visibleVoteFraction',0)>=EP.min_current_foreground_vote and cert.get('totalVoteFraction',0)>=EP.min_current_foreground_vote and source['sourceFrameVersion']==o.goal_version==job['goalVersion'] and source['originSha256']==reply['rawSourceSha256Verified']==job['sourceSha256'])

class Coordinator:
    def __init__(self,service):
        self.service=service;self.bank=GeometryWorker();self.cv=threading.Condition();self.active=None;self.epoch=-1;self.producer=None;self.latest=None;self.stop_requested=False;self.error=None;self.thread=threading.Thread(target=self.run,daemon=True);self.thread.start()
    def epoch_start(self,epoch,producer):
        with self.cv:self.epoch=epoch;self.producer=producer;self.latest=None;self.cv.notify()
    def epoch_end(self,epoch):
        with self.cv:
            if self.epoch==epoch:self.epoch=-1;self.producer=None;self.latest=None;self.cv.notify()
    def observe(self,epoch,frame):
        with self.cv:
            if self.epoch!=epoch:return
            self.latest=frame;j=self.active
            if j and j['epoch']==epoch:self.bank.offer((j['jobId'],epoch),frame)
            self.cv.notify()
    def is_busy(self):
        with self.cv:return self.active is not None
    def submit(self,j,raw,frame,prior):
        with self.cv:
            if self.active:return False
            self.active=j;j['provisionalSubmittedNs']=now();self.bank.begin((j['jobId'],j['epoch']),frame,prior)
            j['submittedNs']=now()
            try:self.service.submit(j|{'raw':raw})
            except queue.Full:self.bank.end((j['jobId'],j['epoch']));self.active=None;return False
            j['submitReturnedNs']=now();self.cv.notify();return True
    def finalize(self,j,reason,proofs=None,cur=None,association=None,done=None):
        token=(j['jobId'],j['epoch']);snap,trace=self.bank.end(token);j['provisionalFinalSnapshot']=snap;j['provisionalWorkerTrace']=trace
        if cur:
            j['validatedAgainstCurrentIndex']=cur.observation.index;j['validatedAgainstCurrentReceiptNs']=cur.observation.receipt_ns;j['validatedAgainstCurrentSha256']=cur.sha256
        if association is not None:j['associationDispositions']=association
        j['proofsNeverActionAuthorization']=True;j['actualInputSent']=False
        finish_job(j,reason,proofs,end_ns=done)
        with self.cv:
            if self.active is j:self.active=None;self.cv.notify()
    def probe(self,j,epoch,producer,cur):
        q=j.get('reply');st=now()
        if not q:return
        if q.get('kind')!='result' or q.get('jobId')!=j['jobId']:self.finalize(j,'worker_protocol_mismatch');return
        if q.get('errorType'):self.finalize(j,'worker_error_'+q['errorType']);return
        if q['epoch']!=j['epoch'] or epoch!=j['epoch']:self.finalize(j,'prior_epoch_result_discarded');return
        if q['sourceSha256']!=j['sourceSha256'] or q['rawSourceSha256Verified']!=j['sourceSha256']:self.finalize(j,'wrong_source_hash');return
        if q['goalVersion']!=j['goalVersion']:self.finalize(j,'wrong_goal_version');return
        if not 0<=st-j['sourceReceiptNs']<=TTL_NS:self.finalize(j,'origin_semantic_ttl_expired');return
        if not cur or producer is None:return
        o=cur.observation
        if not o.authorized or o.goal_version!=j['goalVersion'] or not producer.current_authorized():self.finalize(j,'external_revoke_or_wrong_version');return
        snap=self.bank.snapshot((j['jobId'],j['epoch']));potential=[v for v in q['actualRawDetections'] if v['candidateId'] in q['selectedCandidateIds'] and permit_score(v['score'],BIND_THRESHOLD)]
        # No candidate cannot create authority. Otherwise await actual source
        # geometry and the same current observation: no after-result history replay.
        if potential and snap is None:return
        source=snap['sourceMeta'] if snap else None
        assign,rows=match_source(q,snap);proofs=[]
        # Never treat unmatched/retired/ambiguous as a complete detected set.
        if assign:
            if not source or source.get('originIndex')!=j['sourceIndex'] or source.get('originSha256')!=j['sourceSha256']:return
            if snap['currentIndex']!=o.index or snap['currentSha256']!=cur.sha256:return
            tracker={v['candidateId']:v for v in snap['tracks']};by={v['candidateId']:v for v in q['actualRawDetections']}
            for r in rows:
                k=r['detectorId'];tid=assign.get(k)
                if tid is None:continue
                tr=tracker.get(tid)
                if not tr or not lineage_ok(tr,source,cur,j,q):r['disposition']='continuity_or_current_foreground_denied';continue
                r['disposition']='technical_current_identity_proof_no_action_authority';proofs.append({'candidateId':k,'lineageId':tid,'originIndex':j['sourceIndex'],'currentIndex':o.index,'originSha256':j['sourceSha256'],'currentSha256':cur.sha256,'box':tr['box'],'sourceGeometryBox':tr['source']['box'],'sourceDetectorBox':by[k]['box'],'classLabel':by[k]['classLabel'],'classScore':by[k]['score'],'identityTrace':tr['identityTrace'],'observedLineage':tr['observedLineage'],'proofAtNs':now(),'actualInputSent':False,'classAuthorized':False})
        # Separate diagnostic identity proof count from ALL completeness. ANY raw
        # positive not proven, including below threshold/incomplete/capped, holds
        # complete-set disposition. No semantic virtual or native action either way.
        j['allDetectedPositiveRows']=len(rows);j['allDetectedPositiveRowsProven']=bool(rows) and len(proofs)==len(rows)
        j['allScopeFullyVerifiedWithoutIndependentLabels']=False
        j['actualValidationMs']=ms(now()-st)
        token=(j['jobId'],j['epoch'])
        with self.cv:
            if self.epoch!=j['epoch'] or self.producer is not producer:return
            if self.latest is not cur:return
            with producer.cv:
                done=now()
                if not producer.authorized_locked() or not o.authorized:reason='revoke_during_current_proof';proofs=[]
                elif not producer.records or producer.records[-1]['index']!=o.index:return
                elif not 0<=done-j['sourceReceiptNs']<=TTL_NS or not 0<=done-o.receipt_ns<=TTL_NS:reason='ttl_during_current_proof';proofs=[]
                else:reason='current_verified_proofs' if proofs else 'current_validated_hold'
                # Hold locks only for final scope stamp. All proofs remain
                # diagnostics, never authority.
                if proofs:j['provisionalSnapshotAtProof']=snap
        self.finalize(j,reason,proofs,cur,rows,done)
    def run(self):
        try:
            while True:
                with self.cv:
                    if self.stop_requested:return
                    j=self.active;epoch=self.epoch;p=self.producer;cur=self.latest
                    self.cv.wait(timeout=.0015 if j else .006)
                if j is None:continue
                if not j.get('reply'):
                    q=self.service.get()
                    if q is None:continue
                    j['replyReceivedNs']=now();j['reply']=q
                    if q.get('workerReceivedNs') is not None and q.get('workerReadyToReturnNs') is not None:
                        j['actualQueueAndInputTransportMs']=ms(q['workerReceivedNs']-j['submittedNs']);j['actualReturnTransportAndPollMs']=ms(j['replyReceivedNs']-q['workerReadyToReturnNs']);j['actualOriginToReplyMs']=ms(j['replyReceivedNs']-j['sourceReceiptNs'])
                # Snapshot actual most recent observation independently of main ROI.
                with self.cv:epoch=self.epoch;p=self.producer;cur=self.latest
                self.probe(j,epoch,p,cur)
        except Exception as e:self.error=type(e).__name__
    def close(self):
        end=now()+2_000_000_000
        while self.is_busy() and not self.error and now()<end:time.sleep(.01)
        with self.cv:self.stop_requested=True;self.cv.notify_all()
        self.thread.join(5)
        if self.active:self.finalize(self.active,'run_source_ended_before_worker_reply')
        bank_stopped=self.bank.close();return not self.thread.is_alive() and not self.error and bank_stopped
