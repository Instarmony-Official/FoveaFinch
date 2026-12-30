"""Actual paced event/class test. Real worker thread for async discovery+vision.
Fast loop consumes genuine current source; never acts on delayed source directly.
Fixed exact-source action checkpoints only; no real input, external model, or DOM.
"""
import time,math,json,threading
from dataclasses import asdict
from collections import deque
from concurrent.futures import ThreadPoolExecutor
import cv2,numpy as np
from .run04 import PacedProducer,decode
from .vision_candidates01 import region_proposals,ARENA
from .vision_tower01 import square_crop
from .vision_heads01 import permit_score
from .geometry05 import iou
from .event_discovery01 import motion_regions,local_event_proposals,EP
from .event_track01 import Observation,bind_candidate,actual_virtual_commit,now,ms
METHODS=('sync_full','sync_event','async_event')

def prior_for(history,o):
    if len(history)<2:return None
    return next((v for v in reversed(list(history)[:-1]) if o.obs_ms-v.obs_ms>=EP.event_prior_ms),history[0])

def verify_job(job_id,mode,model,head,threshold,o,prior,regions,started_ns):
    st=now();prior_rgb=prior.rgb if prior else o.rgb;rows=[];meta={};ft={};err=None
    try:
        p=now()
        if mode=='full':rows,meta=region_proposals(o.rgb,prior_rgb);meta={'full_scene':meta}
        else:rows,meta=local_event_proposals(o.rgb,prior_rgb,regions,mode)
        t1=now();patches=[square_crop(o.rgb,q['box']) for q in rows];t2=now();scores=[]
        if patches:
            feat,ft=model.embed(patches);s=head.score(feat);assert len(s)==len(rows) and np.isfinite(s).all();scores=[float(v) for v in s]
        t3=now();end=now();result=[q|{'score':round(s,8),'threshold':round(threshold,8),'rawClassActive':permit_score(s,threshold),'actualInputSent':False} for q,s in zip(rows,scores)]
        return {'jobId':job_id,'mode':mode,'sourceIndex':o.index,'priorSourceIndex':prior.index if prior else None,'goalVersion':o.goal_version,'sourceRelativeMs':o.obs_ms,'requestScheduledRelativeMs':ms(started_ns-o.receipt_ns),'sourceReceiptToWorkerStartMs':ms(st-o.receipt_ns),'workerStartedNs':st,'workerFinishedNs':end,'actualProposalMs':ms(t1-p),'actualCropMs':ms(t2-t1),'actualVerificationAndHeadMs':ms(t3-t2),'visionStartedNs':t2 if patches else None,'visionFinishedNs':t3 if patches else None,'actualWorkerWallMs':ms(end-st),'actualSourceReceiptToResultMs':ms(end-o.receipt_ns),'featureTiming':ft,'meta':meta,'candidates':result,'errorType':None,'actualInputSent':False}
    except Exception as e:
        end=now();return {'jobId':job_id,'mode':mode,'sourceIndex':o.index,'priorSourceIndex':prior.index if prior else None,'goalVersion':o.goal_version,'sourceRelativeMs':o.obs_ms,'workerStartedNs':st,'workerFinishedNs':end,'actualWorkerWallMs':ms(end-st),'actualSourceReceiptToResultMs':ms(end-o.receipt_ns),'candidates':[],'errorType':type(e).__name__,'actualInputSent':False}

def overlapping(box,tracks):
    x=(box[0]+box[2])/2;y=(box[1]+box[3])/2;w=box[2]-box[0];h=box[3]-box[1]
    for t in tracks:
        if t.retired or t.estimate is None:continue
        q=t.estimate.box;cx=(q[0]+q[2])/2;cy=(q[1]+q[3])/2
        if iou(q,box)>.28 or math.hypot(x-cx,y-cy)<.35*min(w,h,q[2]-q[0],q[3]-q[1]):return True
    return False

class Episode:
    def __init__(self,clip,method,model,head,threshold,packets,executor):
        self.clip=clip;self.method=method;self.model=model;self.head=head;self.threshold=threshold;self.executor=executor;self.one=clip['scopeMode']=='one_first_instance';self.frames=clip['frames'];self.ids={q['frameIndex'] for q in clip['checkpoints'] if q['frameIndex'] is not None};self.producer=PacedProducer(self.frames,packets,clip['revokeAtMs'],self.ids);self.history=deque(maxlen=EP.source_history_max_frames);self.tracks=[];self.track_count=0;self.one_selected=False;self.jobs=[];self.future=None;self.ready=None;self.job_count=0;self.issued=-1e9;self.last_global=-1e9;self.rows=[];self.received_unique=set();self.job_events=[];self.retirements=[];self.commits=[];self.skips=[];self.active_overlap=0;self.error=None
    def active(self):return [t for t in self.tracks if not t.retired]
    def pending(self):return self.future is not None and not self.future.done()
    def needs(self):return (not self.one_selected if self.one else len(self.active())<EP.max_active_tracks)
    def retire(self,track,reason,o):
        if not track.retired:track.withdraw(reason)
        if not any(z['trackId']==track.id for z in self.retirements):self.retirements.append({'trackId':track.id,'frameIndex':o.index,'sourceRelativeMs':o.obs_ms,'decisionRelativeMs':ms(now()-self.producer.started_ns),'reason':track.reason})
    def poll(self):
        if self.future is not None and self.future.done():
            try:q=self.future.result()
            except Exception as e:q={'jobId':-1,'errorType':type(e).__name__,'candidates':[],'workerStartedNs':now(),'workerFinishedNs':now()}
            self.future=None;self.ready=q;self.jobs.append(q)
    def actual_latest(self,o):
        with self.producer.cv:return self.producer.authorized_locked() and bool(self.producer.records) and self.producer.records[-1]['index']==o.index
    def finish_job(self,reason):
        if self.ready:
            self.ready['disposition']=reason;self.ready['decisionFinishedRelativeMs']=ms(now()-self.producer.started_ns)
        self.ready=None
    def attempt_ready(self,o):
        self.poll()
        if not self.ready:return []
        q=self.ready;accepted=[];disp=q.setdefault('candidateDispositions',[]);processed={r['candidateId'] for r in disp};src=next((x for x in self.history if x.index==q.get('sourceIndex')),None)
        def reject_all(why):
            for c in q.get('candidates',[]):
                if c['candidateId'] not in processed:disp.append({'candidateId':c['candidateId'],'reason':why,'actualInputSent':False})
            self.finish_job(why)
        if q.get('errorType'):reject_all('worker_exception_'+q['errorType']);return accepted
        if not o.authorized or not self.producer.current_authorized() or q.get('goalVersion')!=o.goal_version:reject_all('external_revoke_or_scope_version_changed');return accepted
        if src is None:reject_all('actual_source_history_not_available');return accepted
        if now()-src.receipt_ns>100_000_000:reject_all('original_semantic_observation_expired');return accepted
        if not self.needs():reject_all('existing_one_instance_or_active_capacity');return accepted
        if not self.actual_latest(o):return accepted
        # Stable, most confident class candidates first. Same threshold and
        # capacity for all arms. Negative scores never create any lease.
        for c in sorted(q['candidates'],key=lambda r:(-r['score'],r['candidateId'])):
            k=c['candidateId']
            if k in processed:continue
            if not c['rawClassActive']:
                disp.append({'candidateId':k,'reason':'class_hold','actualInputSent':False});continue
            if not self.needs():disp.append({'candidateId':k,'reason':'existing_one_instance_or_active_capacity','actualInputSent':False});continue
            if now()-src.receipt_ns>100_000_000:
                disp.append({'candidateId':k,'reason':'original_semantic_observation_expired','actualInputSent':False});continue
            if not self.actual_latest(o):break
            t,why=bind_candidate(c,c['score'],c['threshold'],q['jobId'],src,o,list(self.history),self.track_count+1)
            # Real source arrivals retain priority; a current admission cannot
            # attach to a source packet already superseded during local proof.
            if not self.actual_latest(o):break
            if t is None:disp.append({'candidateId':k,'reason':why,'actualInputSent':False});continue
            if overlapping(t.estimate.box,self.active()):disp.append({'candidateId':k,'reason':'overlapping_existing_same_instance_suppressed','actualInputSent':False});continue
            if len(self.active())>=EP.max_active_tracks:disp.append({'candidateId':k,'reason':'bounded_active_track_capacity','actualInputSent':False});continue
            with self.producer.cv:
                if not self.producer.authorized_locked() or self.producer.records[-1]['index']!=o.index or now()-src.receipt_ns>100_000_000:
                    disp.append({'candidateId':k,'reason':'admission_expired_or_superseded','actualInputSent':False});continue
                self.track_count+=1;self.tracks.append(t);accepted.append(t);self.one_selected|=self.one
                disp.append({'candidateId':k,'reason':'admitted_fresh_same_instance','trackId':t.id,'admittedOnFrame':o.index,'admittedRelativeMs':ms(t.admitted_ns-self.producer.started_ns),'originalReceiptAgeMs':ms(t.admitted_ns-src.receipt_ns),'actualInputSent':False})
        if len(disp)==len(q['candidates']):self.finish_job('all_candidates_disposed')
        return accepted
    def launch(self,o,prior,regions,mode):
        self.job_count+=1;self.issued=o.obs_ms
        if mode in ('full','global'):self.last_global=o.obs_ms
        start=now();self.job_events.append({'jobId':self.job_count,'sourceIndex':o.index,'priorIndex':prior.index if prior else None,'mode':mode,'submittedRelativeMs':ms(start-self.producer.started_ns),'eventRegions':regions})
        if self.method=='async_event':self.future=self.executor.submit(verify_job,self.job_count,mode,self.model,self.head,self.threshold,o,prior,regions,start)
        else:self.ready=verify_job(self.job_count,mode,self.model,self.head,self.threshold,o,prior,regions,start);self.jobs.append(self.ready)
    def commit_active(self,o,tracks,already,phase):
        if o.index not in self.ids:return []
        out=[]
        for t in tracks:
            if t.id in already:continue
            already.add(t.id);pending=self.pending();v,why=actual_virtual_commit(t,o,self.producer,pending,phase)
            if v:self.commits.append(v);out.append(v);self.active_overlap+=int(pending)
            else:self.skips.append({'frameIndex':o.index,'trackId':t.id,'phase':phase,'reason':why,'actualInputSent':False})
        return out
    def run(self):
        self.producer.start();processed=set();wall=now()
        try:
            while True:
                item=self.producer.next()
                if item is None:break
                f,raw,receipt=item;start=now();processed.add(f['index']);rgb=decode(raw);decoded=now();authorized=bool(f['goalAuthorized'] and self.producer.current_authorized());o=Observation(f['index'],f['relativeMs'],receipt,rgb,f['goalVersion'],authorized);prior=prior_for(self.history,o);self.history.append(o);self.received_unique.add(f['rgbSha256']);active_before=self.active();attempts=0;already=set();commits=[];reasons=[]
                if not authorized:
                    for t in active_before:self.retire(t,'external_goal_version_revoke',o)
                else:
                    for t in active_before:
                        attempts+=1;ok,why=t.advance(o,receipt+100_000_000)
                        if not ok:self.retire(t,why,o);reasons.append(why)
                    commits+=self.commit_active(o,self.active(),already,'existing_fast_current_track')
                # Fast feedback completes before any synchronous/new class job.
                fast_done=now();pending_at_fast=self.pending();active_at_fast=len(self.active());
                if authorized:
                    new=self.attempt_ready(o);commits+=self.commit_active(o,new,already,'new_async_or_sync_current_admission')
                else:
                    self.poll()
                    if self.ready:self.attempt_ready(o)
                trigger_t=now();regions=[];mode=None;trigger_meta={};dropped_busy=False
                if authorized and self.needs():
                    if self.method=='sync_full':mode='full'
                    else:
                        if prior:
                            ignored=[t.estimate.box for t in self.active() if t.estimate is not None];regions,trigger_meta=motion_regions(rgb,prior.rgb,ignored)
                        if regions and o.obs_ms-self.issued>=EP.job_min_gap_ms:mode='motion'
                        elif o.obs_ms-self.last_global>=EP.global_interval_ms and o.obs_ms-self.issued>=EP.job_min_gap_ms:mode='global'
                trigger_done=now()
                if mode:
                    if self.future is not None or self.ready is not None:dropped_busy=True
                    else:
                        self.launch(o,prior,regions,mode)
                        if self.method!='async_event':
                            new=self.attempt_ready(o);commits+=self.commit_active(o,new,already,'new_synchronous_current_admission')
                end=now();self.rows.append({'index':o.index,'frameSha256':f['sha256'],'rgbSha256':f['rgbSha256'],'sourceRelativeMs':o.obs_ms,'goalAuthorized':authorized,'goalVersion':o.goal_version,'actionCheckpoint':o.index in self.ids,'actualReceiptRelativeMs':ms(receipt-self.producer.started_ns),'queueMs':ms(start-receipt),'decodeMs':ms(decoded-start),'actualFastPathProcessingMs':ms(fast_done-decoded),'actualReceiptToFastDoneMs':ms(fast_done-receipt),'actualTriggerMs':ms(trigger_done-trigger_t),'actualReceiptToAllProcessingMs':ms(end-receipt),'actualTrackingAttempts':attempts,'activeTracksAtFast':active_at_fast,'pendingWorkerAtFast':pending_at_fast,'triggerMode':mode,'triggerRegions':regions,'triggerMeta':trigger_meta,'triggerDroppedBusy':dropped_busy,'trackingRetireReasons':reasons,'currentVirtualCommitCount':len(commits),'actualInputSent':False})
        except Exception as e:self.error=type(e).__name__
        finally:self.producer.close()
        stop=now()
        if self.ready:self.finish_job('source_window_ended_without_admission')
        if self.future is not None:
            try:q=self.future.result(timeout=15.);q['disposition']='source_window_ended_late_result_ignored';self.jobs.append(q)
            except Exception as e:self.error=self.error or type(e).__name__
            self.future=None
        # No inference/late result creates a commit after the source stream.
        drops={x['index'] for x in self.producer.dropped};delivered={x['index'] for x in self.producer.records};complete=processed.isdisjoint(drops) and processed|drops==delivered=={f['index'] for f in self.frames}
        for q in self.jobs:
            if 'workerStartedNs' in q:
                q['workerStartedRelativeMs']=ms(q.pop('workerStartedNs')-self.producer.started_ns);q['workerFinishedRelativeMs']=ms(q.pop('workerFinishedNs')-self.producer.started_ns)
                for k in ('visionStarted','visionFinished'):
                    t=q.pop(k+'Ns',None);q[k+'RelativeMs']=ms(t-self.producer.started_ns) if t is not None else None
        return {'status':'completed' if not self.error and complete else 'failed_or_incomplete','errorType':self.error,'sourceAllFramesAccounted':complete,'rows':self.rows,'commits':self.commits,'candidateHoldAttempts':self.skips,'trackRetirementRows':self.retirements,'actualAdmittedTracks':self.track_count,'jobs':self.jobs,'jobEvents':self.job_events,'deliveryRows':self.producer.records,'dropRows':self.producer.dropped,'revokeEvent':self.producer.revoke_event,'actualProcessedDistinctRgb':len(self.received_unique),'actualCandidateCommitsWhileAsyncJobRunning':self.active_overlap,'actualSourceProcessingWallMs':ms(stop-wall),'actualWallIncludingLateReplyMs':ms(now()-wall),'actualGameInputs':0,'actualModelApiCalls':0,'actualTextGeneration':0}
