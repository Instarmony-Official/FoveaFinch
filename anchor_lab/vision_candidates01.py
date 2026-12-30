"""Fixed class-agnostic current RGB region proposals for frozen vision evaluation.
No title, semantic/class label, oracle box, DOM, or game state. Current and an
actual prior RGB observation only. All arms share exactly the same proposals.
"""
from dataclasses import dataclass,asdict
import cv2,numpy as np,math,base64,hashlib
from .geometry05 import iou,Geometry
from .roi06 import ForegroundRoiTracker
from .tracker import Estimate
from .guard import Context,Proposal,VirtualGuard
from time import perf_counter_ns
ARENA=(5,119,955,631)  # common visible native practice arena; header/footer excluded
@dataclass(frozen=True)
class ProposalParams:
    max_candidates:int=8
    min_side:int=4
    max_side:int=200
    max_area:int=22000
    min_area:int=16
    max_aspect:float=6.
    canny_lo:int=24
    canny_hi:int=70
    residual_motion:int=24
    motion_component_min_pixels:int=6
    min_contour_fill:float=.13
    nms_iou:float=.52
    size_strata:tuple=(26,64)
    scale_quota:tuple=(2,3,3)
    hue_bins:int=12
    geometry_pad:int=1
PP=ProposalParams()

def integrate(mask):return cv2.integral(mask.astype(np.float32))
def count(ii,b):
 a,c,d,e=b;return float(ii[e,d]-ii[c,d]-ii[e,a]+ii[c,a])
def area(b):return max(0,(b[2]-b[0])*(b[3]-b[1]))
def center(b):return ((b[0]+b[2])/2,(b[1]+b[3])/2)

def region_proposals(rgb,prior,params=PP,arena=ARENA):
 if rgb.shape!=(675,960,3) or prior.shape!=rgb.shape or rgb.dtype!=np.uint8 or prior.dtype!=np.uint8:raise ValueError('Identical valid native representation required')
 a,b,c,d=arena;im=np.ascontiguousarray(rgb[b:d,a:c]);old=np.ascontiguousarray(prior[b:d,a:c]);h,w=im.shape[:2]
 # Robust subtraction of common frame-wide color/intensity change avoids
 # promoting the whole screen during a flash. Motion is proposal evidence only.
 delta=im.astype(np.int16)-old.astype(np.int16);shift=np.median(delta[::12,::12].reshape(-1,3),axis=0).astype(np.int16)
 residual=np.max(np.abs(delta-shift),axis=2);motion=(residual>=params.residual_motion).astype(np.uint8);motion=cv2.morphologyEx(motion,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8));mi=integrate(motion)
 # Real current edges from intensity AND separate RGB channels; no fixed
 # hue names, sprites, sites or task-specific position templates.
 gray=cv2.cvtColor(im,cv2.COLOR_RGB2GRAY);blur=cv2.GaussianBlur(gray,(3,3),.5);edges=cv2.Canny(blur,params.canny_lo,params.canny_hi)
 for z in range(3):edges|=cv2.Canny(cv2.GaussianBlur(im[:,:,z],(3,3),.5),params.canny_lo,params.canny_hi)
 edges=cv2.morphologyEx(edges,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8));ei=integrate(edges>0);raw=[]
 def add(x,y,ww,hh,fill,source,local_mask_source=None):
    if not params.min_side<=ww<=params.max_side or not params.min_side<=hh<=params.max_side or not params.min_area<=ww*hh<=params.max_area or max(ww/hh,hh/ww)>params.max_aspect:return
    pad=params.geometry_pad;l=max(0,x-pad);t=max(0,y-pad);r=min(w,x+ww+pad);bt=min(h,y+hh+pad);bb=(l,t,r,bt);ar=area(bb)
    if ar<params.min_area:return
    m=count(mi,bb)/ar;e=count(ei,bb)/ar
    # Favor actual motion and current closed bounded foreground outlines, not
    # raw box size. Static/current contour candidates still remain eligible.
    # Use only visible RGB. Body candidates may intentionally be wrong; the
    # independent classifier/guard and held-out score must catch them.
    motion_evidence=min(1.,m/.24);boundary=min(1.,e/.18);closed=min(1.,max(0.,fill)) if source!='temporal_motion' else .40
    extent=min(1.,math.sqrt(ar/1200.))
    score=.40*motion_evidence+.30*closed+.10*boundary+.20*extent
    raw.append({'box':[int(l+a),int(t+b),int(r+a),int(bt+b)],'source':source,'motionFraction':round(m,5),'edgeFraction':round(e,5),'fill':round(fill,5),'proposalScore':round(score,7),'stratum':0 if max(ww,hh)<params.size_strata[0] else 1 if max(ww,hh)<params.size_strata[1] else 2,'_mask_source':local_mask_source})
 contours,_=cv2.findContours(edges,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)
 for co in contours:
    x,y,ww,hh=cv2.boundingRect(co);ar=ww*hh;fill=cv2.contourArea(co)/max(1,ar)
    if fill>=params.min_contour_fill:add(x,y,ww,hh,fill,'current_contour',co)
 # Generic color-region proposals at half resolution. Hue is uniformly binned,
 # not an authorized class label; all bins considered identically. Saturation
 # and luminance neutral bands include small non-colored visual objects.
 small=cv2.resize(im,(w//2,h//2),interpolation=cv2.INTER_AREA);hs=cv2.cvtColor(small,cv2.COLOR_RGB2HSV);sat=hs[:,:,1];val=hs[:,:,2];hue=hs[:,:,0]
 masks=[((hue//max(1,180//params.hue_bins))==k)&(sat>=55)&(val>=35) for k in range(params.hue_bins)]
 masks +=[(sat<55)&(val>=210),(sat<55)&(val>=95)&(val<210),(val<60)]
 kernel=np.ones((3,3),np.uint8)
 for mask in masks:
    q=cv2.morphologyEx(mask.astype(np.uint8),cv2.MORPH_CLOSE,kernel);count_c,labels,stats,_=cv2.connectedComponentsWithStats(q,8)
    for j in range(1,count_c):
        xx,yy,ww,hh,npx=map(int,stats[j]);
        if npx>=5:add(xx*2,yy*2,ww*2,hh*2,npx/max(1,ww*hh),'current_color_component',(labels,j,xx,yy,ww,hh))
 n,l,st,cent=cv2.connectedComponentsWithStats(motion,8)
 for i in range(1,n):
    x,y,ww,hh,npx=map(int,st[i]);
    if npx>=params.motion_component_min_pixels:add(x,y,ww,hh,npx/max(1,ww*hh),'temporal_motion')
 # Deterministic de-duplication and mixed-scale quotas (1 small,1 mid,1 large
 # if present, then most object-like across all scales). Tiny genuine targets
 # are not drowned by larger moving scenery, no title-specific quotas.
 rank=sorted(raw,key=lambda z:(-z['proposalScore'], -int(z['source']=='current_contour'), -area(z['box']),z['box']))
 # Each scale retains its own ranked current candidates; a screen with many
 # tiny details must not starve full-object candidates at larger scale.
 groups=[]
 for k in (0,1,2):
    unique=[]
    for q in (q for q in rank if q['stratum']==k):
        if any(iou(q['box'],x['box'])>=params.nms_iou for x in unique):continue
        unique.append(q)
        if len(unique)>=30:break
    groups.append(unique)
 chosen=[]
 # Larger candidates reserve their slots first; avoid overlapping duplicate
 # proposals from other scales without automatically assuming every inner
 # object belongs to a larger region.
 for k in (2,1,0):
    nsel=0
    for q in groups[k]:
        if any(iou(q['box'],x['box'])>=params.nms_iou for x in chosen):continue
        chosen.append(q);nsel+=1
        if nsel>=params.scale_quota[k] or len(chosen)>=params.max_candidates:break
 for q in rank:
    if len(chosen)>=params.max_candidates:break
    if all(q is not x and iou(q['box'],x['box'])<params.nms_iou for x in chosen):chosen.append(q)
 unique=[v for g in groups for v in g]
 chosen.sort(key=lambda q:(-q['proposalScore'],q['box']))
 for i,q in enumerate(chosen):
    q['candidateId']=i;q['point']=list(center(q['box']));src=q.pop('_mask_source');q['maskPngBase64']=None;q['maskSha256']=None
    x,y,r,bt=q['box'];mask=np.zeros((bt-y,r-x),np.uint8)
    if q['source']=='current_contour' and src is not None:
        shifted=src.copy();shifted[:,:,0]+=a-x;shifted[:,:,1]+=b-y;cv2.drawContours(mask,[shifted],-1,255,-1)
    elif q['source']=='current_color_component' and src is not None:
        ls,j,xx,yy,ww,hh=src;part=(ls[yy:yy+hh,xx:xx+ww]==j).astype(np.uint8)*255;part=cv2.resize(part,(ww*2,hh*2),interpolation=cv2.INTER_NEAREST);ox=a+xx*2-x;oy=b+yy*2-y;tx,ty=max(0,ox),max(0,oy);ux,uy=min(mask.shape[1],ox+part.shape[1]),min(mask.shape[0],oy+part.shape[0]);
        if tx<ux and ty<uy:mask[ty:uy,tx:ux]=part[ty-oy:uy-oy,tx-ox:ux-ox]
    if np.count_nonzero(mask)>=12:
        ok,buf=cv2.imencode('.png',mask);assert ok;rawbuf=buf.tobytes();q['maskPngBase64']=base64.b64encode(rawbuf).decode('ascii');q['maskSha256']=hashlib.sha256(rawbuf).hexdigest()
 return chosen,{'rawProposals':len(raw),'uniqueBeforeCap':len(unique),'selected':len(chosen),'actualGlobalResidualMotionFraction':round(float(motion.mean()),5),'globalRgbShift':shift.tolist()}

def fresh_virtual_proposal(rgb,row,receipt_ns,now_ns,version=1,frame=0,deadline_ms=100.,authorized=True,expected_version=1):
    """Fresh bounded candidate certificate using actual current pixels only.
    This is a local current-instance proposal, not renewal or any actual input.
    Mask from current closed foreground segmentation inside candidate region;
    impossible/no distinct evidence fails closed. No class widening.
    """
    if not authorized or type(authorized) is not bool or type(version) is not int or version!=expected_version or type(frame) is not int or frame<0:return None,'authorization_or_version_invalid'
    if not isinstance(rgb,np.ndarray) or rgb.shape!=(675,960,3) or rgb.dtype!=np.uint8:return None,'invalid_current_rgb'
    if type(receipt_ns) is not int or not 0<deadline_ms<=100 or not 0<=now_ns()-receipt_ns<=deadline_ms*1e6:return None,'class_or_capture_deadline'
    if not isinstance(row,dict) or not isinstance(row.get('box'),(list,tuple)) or len(row['box'])!=4 or any(type(z) is not int for z in row['box']):return None,'invalid_region_proposal'
    x,y,r,b=row['box'];a1,b1,c1,d1=ARENA
    if not (a1<=x<r<=c1 and b1<=y<b<=d1):return None,'outside_visible_practice_scope'
    # Use the same local current point-conditioned geometry05 on the candidate
    # center. Initial classification never grants a blind rebind. Geometry
    # may reject uncertain tiny/partial/multi-object candidates.
    from .geometry05 import propose
    if row.get('maskPngBase64'):
        try:
            raw=base64.b64decode(row['maskPngBase64'],validate=True)
            if hashlib.sha256(raw).hexdigest()!=row.get('maskSha256'):return None,'invalid_current_region_mask_hash'
            mask=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_GRAYSCALE)
        except (ValueError,TypeError,cv2.error):return None,'malformed_current_region_mask'
        if mask is None or mask.shape!=(b-y,r-x):return None,'invalid_current_region_mask'
        g=Geometry(tuple(map(float,row['box'])),mask,1.,row['source'],1,None,{})
    else:
        # Motion-only region may contain a vacated patch: never certify motion
        # alone. Use actual current point geometry and the same relative
        # foreground certificate, or hold.
        g,reason=propose(rgb,row['point'])
        if g is None:return None,'point_geometry_'+reason
        if iou(g.box,row['box'])<.25:return None,'geometry_proposal_inconsistent' 
    try:track=ForegroundRoiTracker(rgb,g,0.)
    except (ValueError,TypeError):return None,'new_current_identity_invalid'
    if track.closed:return None,'new_current_foreground_certificate_unavailable'
    if now_ns()-receipt_ns>deadline_ms*1e6:return None,'expired_before_guard'
    guard=VirtualGuard(version,g.box,960,675);ctx=Context(frame,version,0.,receipt_ns/1e6,960,675);e=Estimate(tuple(map(float,g.box)),1.,'new_current_visual_instance',1.,None,0);dec=guard.evaluate(Proposal(frame,version,e),ctx,now_ns()/1e6)
    if not dec.candidate:return None,'guard_'+dec.reason
    p=dec.candidate['anchorPoint'];
    if not (a1<=p[0]<c1 and b1<=p[1]<d1):return None,'guard_anchor_outside_scope'
    if now_ns()-receipt_ns>deadline_ms*1e6:return None,'expired_guard_commit'
    return {'geometry':g.box,'guard':dec.candidate,'currentInstance':track.trace(),'actualInputSent':False},'current_class_candidate_with_fresh_instance'
