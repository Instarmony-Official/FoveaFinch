"""Actual threaded synthetic coordinator wiring; no GPU, no native input."""
from pathlib import Path
import argparse,queue,time
from .service29 import Coordinator
from .provisional29 import Frame,GeometryWorker
from .test_service28 import Producer
from .test_event01 import obs
from .event_data01 import write,digest
from .event_track01 import now
class EmptyDetector:
    def __init__(self):self.q=queue.Queue()
    def submit(self,j):
        recv=now();self.q.put({k:v for k,v in j.items() if k!='raw'}|{'kind':'result','workerReceivedNs':recv,'workerReadyToReturnNs':now(),'actualRawDetections':[],'selectedCandidateIds':[],'rawSourceSha256Verified':j['sourceSha256'],'actualInputSent':False,'actualModelForward':False})
    def get(self):
        try:return self.q.get_nowait()
        except queue.Empty:return None

def threaded_bank():
    bank=GeometryWorker();o=obs(0);f=Frame(o,'synthetic-0','synthetic-rgb0');token=(1,4);st=now()
    try:
        bank.begin(1,4,f,None);snap=None
        while now()-st<300_000_000:
            snap=bank.snapshot(token)
            if snap:break
            time.sleep(.002)
        assert snap and snap['sourceMeta']['originIndex']==0 and snap['sourceMeta']['originSha256']==f.sha256 and len(snap['tracks'])<=8 and all(not t['classAuthorized'] and not t['actualInputSent'] for t in snap['tracks']);end,trace=bank.end(token);assert end and trace and bank.snapshot(token) is None
        return {'test':'realGeometryWorkerBeginSnapshotRetire','actualCandidateCount':len(snap['tracks']),'actualSourceSnapshot':True,'passed':True,'actualInputSent':False}
    finally:assert bank.close()
def threaded_coordinator():
    c=Coordinator(EmptyDetector());o=obs(0);f=Frame(o,'synthetic-src','synthetic-rgb');p=Producer(o);j={'jobId':1,'epoch':4,'sourceIndex':0,'sourceReceiptNs':o.receipt_ns,'sourceSha256':f.sha256,'sourceRgbSha256':f.rgb_sha256,'goalVersion':1,'dueNs':o.receipt_ns}
    try:
        c.epoch_start(4,p);c.observe(4,f);assert c.submit(j,b'synthetic-fixture',f,None);until=now()+300_000_000
        while c.is_busy() and now()<until:time.sleep(.002)
        assert not c.error and not c.is_busy() and j.get('disposition')=='current_validated_hold' and not j['actualCurrentProofs'] and not j['actualInputSent'];return {'test':'realCoordinatorSubmitConfirmEmptyHold','actualDisposition':j['disposition'],'passed':True,'actualInputSent':False}
    finally:assert c.close()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();assert not Path(a.output).exists();rows=[]
    for f in (threaded_bank,threaded_coordinator):
        try:rows.append(f())
        except Exception as e:rows.append({'test':f.__name__,'passed':False,'error':type(e).__name__,'actualInputSent':False})
    o={'schema':'service29-real-thread-wiring-synthetic-only','rows':rows,'passed':sum(r['passed'] for r in rows),'total':len(rows),'actualGpuForwards':0,'actualNativeInputs':0};write(a.output,o);print(o,'SHA',digest(a.output));assert o['passed']==o['total']
