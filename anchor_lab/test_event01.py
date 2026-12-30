"""Synthetic failure injection; no benchmark states, no real actuator."""
import time,json,threading,base64,hashlib
from dataclasses import replace
import cv2,numpy as np
from .event_track01 import Observation,bind_candidate,actual_virtual_commit,now
from .event_discovery01 import EP
from .vision_heads01 import permit_score

def obs(i,offset=0,box=(350,280,390,320),bg=(31,77,104),color=(240,181,67),auth=True,ver=1,age=0):
    rgb=np.empty((675,960,3),np.uint8);rgb[:]=bg
    if box:
        x,y,r,b=box;rgb[y:b,x:r]=color
        cv2.circle(rgb,((x+r)//2,(y+b)//2),5,(98,28,200),-1)
    return Observation(i,float(offset),now()-int(age*1e6),rgb,ver,auth)
def proposal(box=(350,280,390,320)):
    x,y,r,b=box;m=np.ones((b-y,r-x),np.uint8)*255;_,png=cv2.imencode('.png',m);raw=png.tobytes()
    return {'box':list(box),'point':[(x+r)/2,(y+b)/2],'source':'synthetic_current_foreground','maskPngBase64':base64.b64encode(raw).decode(),'maskSha256':hashlib.sha256(raw).hexdigest()}
class Producer:
    def __init__(self,o,authorized=True,latest=None):
        self.cv=threading.Lock();self.authorized=authorized;self.started_ns=o.receipt_ns;self.records=[{'index':o.index if latest is None else latest}]
    def authorized_locked(self):return self.authorized

def fault_matrix():
    cv2.setNumThreads(1);out=[]
    def check(name,fn):
        try:assert fn();out.append({'fault':name,'passed':True,'illegalActualInput':False})
        except (AssertionError,ValueError,RuntimeError) as e:out.append({'fault':name,'passed':False,'error':type(e).__name__,'illegalActualInput':False})
    def b(row=None,first=None,current=None,hist=None,score=.9,threshold=.7):
        first=first or obs(0);current=current or first;return bind_candidate(row or proposal(),score,threshold,1,first,current,hist if hist is not None else [first],1)
    def denied(**kw):return b(**kw)[0] is None
    for k,s in enumerate((float('nan'),float('inf'),-1.,.2,.699,1.1)):
        check('invalid_or_below_class_score_'+str(k),lambda s=s:denied(score=s))
    for k,t in enumerate((float('nan'),-.1,.49,1.01)):
        check('invalid_class_threshold_'+str(k),lambda t=t:denied(threshold=t))
    for k,a in enumerate((101,145,400)):
        check('semantic_original_ttl_expired_'+str(k),lambda a=a:denied(first=obs(0,age=a)))
    check('authorized_false_origin',lambda:denied(first=obs(0,auth=False)))
    check('authorized_false_current',lambda:denied(first=obs(0),current=obs(1,8,auth=False)))
    check('goal_version_changed',lambda:denied(first=obs(0),current=obs(1,8,ver=2)))
    check('missing_source_history',lambda:denied(hist=[]))
    check('future_source_order',lambda:denied(first=obs(2),current=obs(1)))
    def pair(offset,index=1,box=(351,280,391,320),bad=False):
        a=obs(0);z=obs(index,offset,box=box);return denied(first=a,current=z,hist=[a,z] if not bad else [a])
    check('source_gap_56ms',lambda:pair(56))
    check('missing_current_packet',lambda:pair(12,bad=True))
    check('nonincreasing_observation_time',lambda:pair(0))
    check('visible_foreground_disappears',lambda:pair(15,box=None))
    check('local_proposal_extent_unknown',lambda:denied(row=proposal()|{'candidateTouchesLocalRegionBoundary':True}))
    check('corrupt_mask_hash',lambda:denied(row=proposal()|{'maskSha256':'bad'}))
    check('corrupt_mask_encoding',lambda:denied(row=proposal()|{'maskPngBase64':'!'}))
    check('out_of_bounds_box',lambda:denied(row=proposal()|{'box':[-1,280,390,320]}))
    check('nan_box',lambda:denied(row=proposal()|{'box':[float('nan'),280,390,320]}))
    check('incorrect_mask_shape',lambda:denied(row=proposal()|{'box':[350,280,388,320]}))
    check('unidentifiable_initial_background',lambda:denied(first=obs(0,box=None)))
    check('arena_boundary_partial',lambda:denied(first=obs(0,box=(5,280,45,320)),row=proposal((5,280,45,320))))
    def commit(mode):
        o=obs(0);tr,_=b(first=o);assert tr
        p=Producer(o)
        if mode=='revoke':p.authorized=False
        if mode=='supersede':p.records[-1]['index']=1
        if mode=='retired':tr.withdraw('synthetic_disappearance')
        if mode=='wrong_current':o=replace(o,index=2)
        if mode=='stale':o=replace(o,receipt_ns=now()-105_000_000)
        if mode=='forbidden':o=replace(o,authorized=False)
        if mode=='version':o=replace(o,goal_version=2)
        if mode=='empty_live_records':p.records.clear()
        return actual_virtual_commit(tr,o,p,False,'fault_injection')[0] is None
    for name in ('revoke','supersede','retired','wrong_current','stale','forbidden','version','empty_live_records'):
        check('actual_commit_'+name,lambda n=name:commit(n))
    def valid():
        o=obs(0);t,_=b(first=o);return t is not None and actual_virtual_commit(t,o,Producer(o),False,'positive_control')[0] is not None
    check('positive_control_real_virtual_only',valid)
    return out
if __name__=='__main__':
    rows=fault_matrix();print(json.dumps({'rows':rows,'passed':sum(r['passed'] for r in rows),'total':len(rows),'actualGameInputs':0},indent=2))
    if not all(z['passed'] for z in rows):raise SystemExit(1)
