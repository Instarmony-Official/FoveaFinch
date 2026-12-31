"""Human-confirmed visible target store; no automatic relocalization/rebinding."""
import copy,hashlib,math,time
import numpy as np
from foveafinch_sdk.contracts import ContractError,require
from .contracts import identifier,label
def now():return time.perf_counter_ns()
def ms(n):return round(n/1e6,3)
def digest(a):return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()
def rect(box,shape):
    require(type(box)==list and len(box)==4 and all(type(x)==int for x in box),'Use bounded integer viewport rectangle')
    x,y,r,b=box;h,w=shape[:2];require(2<=x<r<=w-2 and 2<=y<b<=h-2 and 8<=r-x<=420 and 8<=b-y<=300,'Target rectangle outside supported visible bounds or size')
    return [x,y,r,b]
def crop(im,b):
    x,y,r,d=b;return np.ascontiguousarray(im[y:d,x:r])
def center(b):return [(b[0]+b[2])//2,(b[1]+b[3])//2]
def same(a,b):
    # Identical present visual crop; no tolerance changes to silently transfer.
    return a.shape==b.shape and bool(np.array_equal(a,b))
class Anchors:
    def __init__(self):self.rows={};self.events=[]
    def confirm(self,frame,fresh,frameId,version,id,name,box,allowed,capabilities,replace,selectionMs):
        start=now();identifier(id);name=label(name);b=rect(box,frame.shape)
        require(fresh.shape==frame.shape,'Viewport changed; select again')
        require(type(allowed)==list and allowed and len(allowed)==len(set(allowed)) and all(type(x)==str and x in capabilities for x in allowed),'Choose explicit supported target permissions')
        require(type(replace)==bool and (id in self.rows)==replace,'Reconfirmation must explicitly replace existing target; unique ID required')
        require(type(selectionMs) in (int,float) and math.isfinite(selectionMs) and 0<=selectionMs<=600000,'Selection measurement invalid')
        old=crop(frame,b);new=crop(fresh,b)
        require(same(old,new),'Selected visible pixels changed before confirmation; refresh and select current screen')
        if 'mark' in allowed:require(np.all(new==255),'Mark selection must be a pure white actual interior; choose only enclosed interior')
        q={'id':id,'label':name,'box':b,'allowed':list(allowed),'confirmedNs':now(),'frameId':frameId,'version':version,'proofSha256':digest(new),'patch':new.copy(),'proofState':'confirmed','selectionMs':round(selectionMs,3)}
        self.rows[id]=q
        ev={'kind':'target_reconfirmed' if replace else 'target_confirmed','actualNs':now(),'confirmationComputeMs':ms(now()-start),'id':id,'label':name,'box':b,'allowed':allowed,'frameId':frameId,'version':version,'selectionMs':selectionMs,'actualPatchSha256':q['proofSha256']}
        self.events.append(ev);return self.public(q)
    def public(self,q):return {k:copy.deepcopy(v) for k,v in q.items() if k!='patch'}
    def snapshot(self):return [self.public(v) for v in self.rows.values()]
    def prove(self,id,fresh):
        q=self.rows.get(id);require(q is not None,'Unknown user-confirmed target')
        # Once current visual evidence has failed, returning look-alike pixels
        # cannot renew authority. Only explicit user replacement/reconfirmation.
        require(not q['proofState'].startswith('HOLD:'),'Target requires explicit current screenshot reconfirmation; original pixels cannot silently re-arm')
        b=rect(q['box'],fresh.shape);ok=same(q['patch'],crop(fresh,b))
        q['proofState']='current_exact_pixels' if ok else 'HOLD: current pixels changed; reconfirm'
        require(ok,'Current visual target differs from approved screenshot; reselect/reconfirm, no silent rebind')
        return q
    def update_verified(self,id,fresh,label=None,box=None):
        # Only caller after actual explicit effect verification; never initial
        # autonomous detection. Keep exact confirmed permission and identity ID.
        q=self.rows[id]
        if label is not None:q['label']=label
        if box is not None:q['box']=rect(box,fresh.shape)
        q['patch']=crop(fresh,q['box']).copy();q['proofSha256']=digest(q['patch']);q['proofState']='verified_user_approved_effect'
        self.events.append({'kind':'anchor_updated_after_verified_effect','id':id,'actualNs':now(),'label':q['label'],'box':q['box'],'patchSha256':q['proofSha256']})
        return self.public(q)
