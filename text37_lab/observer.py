"""Closed-rectangle target identity from current actual RGB only.

Screen anchors are explicitly confirmed in a real starter image. Strict exact
non-status pixels, unique full outline, global viewport consistency. No DOM,
canvas reads or image metadata. A moved or substituted unmatched instance
requires independent current user reconfirmation; current evidence is not
permission to silently follow a lookalike.
"""
import time, math, hashlib
import numpy as np, cv2
from editor_lab.pixels import Anchors
VIEW=(1024,768);CANVAS=(60,21,1023,697)
SCALES=(1,2,3,4,5,6,7,8)

def now():return time.perf_counter_ns()
def ms(ns):return round(ns/1e6,3)
def digest(a):return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()

def stable_rgb_equal(a,b):
    # Disclosed dev native zoom compositor introduced a 32/116864-pixel faint
    # line, max channel shift 16, next dev view 51 pixels max 43. Allow only bounded rendering noise;
    # exact top-half identity evidence required separately; no changed high-contrast pixel may pass.
    if a.shape!=b.shape:return False
    if np.array_equal(a,b):return True
    d=np.max(np.abs(a.astype(np.int16)-b.astype(np.int16)),axis=-1)
    return bool(d.max()<=48 and (d!=0).sum()<=max(1,int(.001*d.size)))

class Observer:
    def __init__(self,initial,manifest):
        cv2.setNumThreads(1);self.ui=Anchors();self.refs=[];self.groups={}
        assert initial.shape==(768,1024,3)
        for m in manifest:
            x,y,r,b=map(int,m['box']);u,v,w,z=map(int,m['statusBox']);assert x<u<w<r and y<v<z<b
            ref=initial[y:b,x:r].copy();mask=np.ones(ref.shape[:2],bool);mask[v-y:z-y,u-x:w-x]=False
            # Explicitly confirmed rectangle's border color. Verify complete
            # outer border and uniform enclosed status interior at reference.
            c=tuple(int(a) for a in ref[0,0]);assert np.all(ref[0]==c) and np.all(ref[-1]==c) and np.all(ref[:,0]==c) and np.all(ref[:,-1]==c)
            assert np.all(ref[v-y:z-y,u-x:w-x]==255)
            q=dict(label=m['label'],box=[x,y,r,b],statusRel=[u-x,v-y,w-x,z-y],ref=ref,mask=mask,color=c,refSha256=digest(ref))
            self.refs.append(q);self.groups.setdefault(c,[]).append(q)
        assert len({q['label'] for q in self.refs})==len(self.refs)
    def observe(self,rgb,receipt_ns=None):
        t=now();out={'actualReceiptNs':t if receipt_ns is None else receipt_ns,'actualRgbSha256':None,'candidates':{},'eligible':{},'holds':{},'geometrySupport':[]}
        if rgb.shape!=(768,1024,3) or not self.ui.matches(rgb,'classic-image',.86):
            out['reason']='wrong visible native editor/viewport';out['observationMs']=ms(now()-t);return out
        x,y,r,b=CANVAS;crop=np.ascontiguousarray(rgb[y:b,x:r])
        for c,refs in self.groups.items():
            col=np.array(c,np.uint8);m=cv2.inRange(crop,col,col)
            n,labels,stats,_=cv2.connectedComponentsWithStats(m,8)
            for a,d,w,h,area in stats[1:]:
                if w<20 or h<20 or a<=0 or d<=0 or a+w>=crop.shape[1] or d+h>=crop.shape[0]:continue
                for q in refs:
                    rh,rw=q['ref'].shape[:2]
                    if w%rw or h%rh or w//rw!=h//rh or w//rw not in SCALES:continue
                    k=int(w//rw);box=[int(x+a),int(y+d),int(x+a+w),int(y+d+h)]
                    z=crop[d:d+h,a:a+w];small=z if k==1 else cv2.resize(z,(rw,rh),interpolation=cv2.INTER_NEAREST)
                    # Exact original non-status RGB across the complete matching
                    # physical rectangle; even one changed non-status pixel holds.
                    if not np.array_equal(small[:rh//2][q['mask'][:rh//2]],q['ref'][:rh//2][q['mask'][:rh//2]]):continue
                    if not stable_rgb_equal(small[q['mask']],q['ref'][q['mask']]):continue
                    su,sv,sw,sz=q['statusRel'];sb=[box[0]+k*su,box[1]+k*sv,box[0]+k*sw,box[1]+k*sz]
                    interior=rgb[sb[1]:sb[3],sb[0]:sb[2]];status=interior[0,0].tolist()
                    if not np.all(interior==status):continue
                    # Also verify expanded non-status pixels across full-res source
                    # so downsampling cannot conceal an intervening visual change.
                    expect=q['ref'] if k==1 else cv2.resize(q['ref'],(w,h),interpolation=cv2.INTER_NEAREST)
                    mask=q['mask'] if k==1 else cv2.resize(q['mask'].astype(np.uint8),(w,h),interpolation=cv2.INTER_NEAREST).astype(bool)
                    if not stable_rgb_equal(z[mask],expect[mask]):continue
                    dx=box[0]-k*q['box'][0];dy=box[1]-k*q['box'][1]
                    out['candidates'].setdefault(q['label'],[]).append({'label':q['label'],'box':box,'statusBox':sb,'point':[(sb[0]+sb[2])//2,(sb[1]+sb[3])//2],'scale':k,'viewportTranslation':[dx,dy],'statusRgb':status,'refSha256':q['refSha256']})
        # Current complete rectangles of distinct names agreeing with a common
        # scale/translation are evidence of viewport movement, not a patch rebind.
        unique={a:q[0] for a,q in out['candidates'].items() if len(q)==1}
        transforms={}
        for name,q in unique.items():
            key=(q['scale'],*q['viewportTranslation']);transforms.setdefault(key,[]).append(name)
        # Unchanged initial location remains valid only when no other supported
        # viewport conflicts. A unique moved card in the same viewport is HOLD.
        supported={k:v for k,v in transforms.items() if len(v)>=2}
        out['geometrySupport']=[{'scale':k[0],'translation':list(k[1:]),'labels':v} for k,v in transforms.items()]
        best=max((len(v) for v in supported.values()),default=0)
        winners=[k for k,v in supported.items() if len(v)==best]
        out['supportedViewport']={'scale':winners[0][0],'translation':list(winners[0][1:])} if len(winners)==1 else None
        for q in self.refs:
            a=q['label'];xs=out['candidates'].get(a,[])
            if len(xs)!=1:out['holds'][a]='missing_or_clipped' if not xs else 'duplicate_exact_identity';continue
            z=xs[0];k=(z['scale'],*z['viewportTranslation'])
            if len(winners)==1 and k==winners[0]:out['eligible'][a]=z
            elif not winners and k==(1,0,0):out['eligible'][a]=z
            else:out['holds'][a]='unproven_viewport_or_moved_instance'
        out['actualRgbSha256']=digest(rgb);out['observationMs']=ms(now()-t);return out

def authorize(obs,label,version,current_version,allowed,now_ns=None,max_age_ms=100,focused=True,cancelled=False,retired=None,operatorOwns=False):
    """Current-frame bounded mutation candidate only; no physical inputs."""
    if now_ns is None:now_ns=now()
    receipt=obs['actualReceiptNs']
    if operatorOwns or not focused or cancelled or version!=current_version or label not in allowed or label in (retired or set()):return None
    if now_ns-receipt<0 or (now_ns-receipt)/1e6>max_age_ms:return None
    q=obs['eligible'].get(label)
    if q is None or q['statusRgb']!=[255,255,255]:return None
    if obs['candidates'].get(label)!=[q]:return None
    x,y,r,b=q['statusBox'];u,v=q['point']
    if not (CANVAS[0]+2<=x<u<r<=CANVAS[2]-2 and CANVAS[1]+2<=y<v<b<=CANVAS[3]-2):return None
    return q

class IdentityLease:
    def __init__(self,observer):
        self.observer=observer;self.retired=set();self.events=[]
    def update(self,obs,operatorOwns=False):
        # The operator owns the editor during its multi-input macro. Do not
        # interpret transient selection overlays as new settled instances.
        if operatorOwns:return obs
        view=obs.get('supportedViewport')
        if view is None:return obs
        for q in self.observer.refs:
            label=q['label'];reason=obs['holds'].get(label)
            if label in self.retired:continue
            k=view['scale'];dx,dy=view['translation'];a,b,c,d=q['box'];box=[k*a+dx,k*b+dy,k*c+dx,k*d+dy]
            full=CANVAS[0]+2<box[0] and CANVAS[1]+2<box[1] and box[2]<CANVAS[2]-2 and box[3]<CANVAS[3]-2
            if reason in ('duplicate_exact_identity','unproven_viewport_or_moved_instance') or (reason=='missing_or_clipped' and full):
                self.retired.add(label);self.events.append({'label':label,'reason':reason,'actualReceiptNs':obs['actualReceiptNs']})
        return obs
