"""Sparse point-conditioned instance geometry using only local current RGB.

This is a deterministic visual proposal, not a semantic detector. Point is an
explicit input; no title, task-specific colors, hidden state, or future labels.
Fail closed on absent, unbounded, or genuinely competing geometry evidence.
"""
from dataclasses import dataclass
import math,cv2,numpy as np

@dataclass(frozen=True)
class GeometryParams:
    radius_fraction:float=.23
    radius_max_px:int=170
    radius_min_px:int=48
    min_side_px:int=4
    max_roi_box_fraction:float=.58
    color_thresholds:tuple=(9.,16.,26.,40.)
    edge_thresholds:tuple=((18,45),(35,85),(55,130))
    min_score:float=.34
    ambiguous_margin:float=.036
    ambiguous_iou:float=.20
    nested_score_window:float=.065
    nested_max_area_ratio:float=4.2
    nested_extent_bonus:float=.08

GP=GeometryParams()
@dataclass
class Geometry:
    box:tuple
    mask:np.ndarray
    score:float
    source:str
    candidate_count:int
    runner_up:float|None
    evidence:dict

def iou(a,b):
    v=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]));d=(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-v
    return v/d if d>0 else 0.

def box_area(b):return (b[2]-b[0])*(b[3]-b[1])
def center(b):return ((b[0]+b[2])/2,(b[1]+b[3])/2)
def finite_point(point,shape):
    if not isinstance(point,(tuple,list)) or len(point)!=2:return False
    if any(type(v) not in (int,float) or not math.isfinite(v) for v in point):return False
    return 0<=point[0]<shape[1] and 0<=point[1]<shape[0]

def component(mask,x,y):
    _,labels,stats,_=cv2.connectedComponentsWithStats(mask.astype(np.uint8),8)
    k=labels[y,x]
    if k==0:return None
    return (labels==k).astype(np.uint8)*255

def fill_holes(mask):
    # Outer contour keeps coherent outlines and multicolor enclosed details.
    cs,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
    if not cs:return mask
    q=np.zeros_like(mask);cv2.drawContours(q,cs,-1,255,-1);return q

def propose(rgb,point,params=GP):
    if not isinstance(rgb,np.ndarray) or rgb.dtype!=np.uint8 or rgb.ndim!=3 or rgb.shape[2]!=3:return None,'invalid_rgb'
    if not finite_point(point,rgb.shape):return None,'point_missing_or_outside'
    H,W=rgb.shape[:2];px,py=map(lambda v:int(round(v)),point);px=min(W-1,px);py=min(H-1,py)
    r=max(params.radius_min_px,min(params.radius_max_px,int(min(H,W)*params.radius_fraction)))
    x0,y0=max(0,px-r),max(0,py-r);x1,y1=min(W,px+r+1),min(H,py+r+1);roi=rgb[y0:y1,x0:x1];x,y=px-x0,py-y0;rh,rw=roi.shape[:2]
    lab=cv2.cvtColor(roi,cv2.COLOR_RGB2LAB).astype(np.float32)
    gray=cv2.cvtColor(roi,cv2.COLOR_RGB2GRAY);smooth=cv2.GaussianBlur(gray,(3,3),0)
    # Color gradients include isoluminant outlines; no hue categories.
    channels=cv2.split(cv2.GaussianBlur(cv2.cvtColor(roi,cv2.COLOR_RGB2LAB),(3,3),0))
    grads=[]
    for ch in channels:
        gx=cv2.Sobel(ch,cv2.CV_32F,1,0,ksize=3);gy=cv2.Sobel(ch,cv2.CV_32F,0,1,ksize=3);grads.append(cv2.magnitude(gx,gy))
    grad=np.maximum.reduce(grads)
    edge_union=np.zeros((rh,rw),np.uint8);cand=[];seen=set()
    kern3=np.ones((3,3),np.uint8);kern5=np.ones((5,5),np.uint8)
    def accept(mask,source):
        if mask is None or not mask[y,x]:return
        xx,yy,w,h=cv2.boundingRect(mask);b=(xx,yy,xx+w,yy+h)
        if min(w,h)<params.min_side_px or w*h>params.max_roi_box_fraction*rw*rh:return
        # ROI-fragment reaching an artificial search boundary cannot establish
        # whole-object geometry. True screen clipping is allowed.
        if (xx<=1 and x0>0) or (yy<=1 and y0>0) or (xx+w>=rw-1 and x1<W) or (yy+h>=rh-1 and y1<H):return
        key=b
        if key in seen:return
        area=int(cv2.countNonZero(mask));fill=area/max(1,w*h)
        if area<14 or fill<.15:return
        seen.add(key);cand.append((mask.copy(),source,b,fill))
    # Local closed contours from multiple generic edge channels. A seed inside
    # an outline need not share the boundary color (text/button/hollow object).
    for low,high in params.edge_thresholds:
        e=cv2.Canny(smooth,low,high)
        for ch in channels[1:]:e=cv2.bitwise_or(e,cv2.Canny(ch,low,high))
        edge_union=cv2.bitwise_or(edge_union,e)
        for edges in (e,cv2.morphologyEx(e,cv2.MORPH_CLOSE,kern3)):
            contours,_=cv2.findContours(edges,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)
            for co in contours:
                if len(co)<4 or cv2.contourArea(co)<12:continue
                if cv2.pointPolygonTest(co,(float(x),float(y)),False)<0:continue
                q=np.zeros((rh,rw),np.uint8);cv2.drawContours(q,[co],0,255,-1);accept(q,'closed_local_edge')
            free=np.where(edges==0,255,0).astype(np.uint8);q=component(free,x,y)
            if q is not None:accept(fill_holes(q),'closed_edge_seed_flood')
    # Connected color neighborhoods from a local point patch. Thresholds span
    # small JPEG variation to wider foreground; no visual type or hue rules.
    patch=lab[max(0,y-2):min(rh,y+3),max(0,x-2):min(rw,x+3)]
    seeds=[lab[y,x],np.median(patch.reshape(-1,3),axis=0)]
    for seed in seeds:
        distance=np.sqrt(np.sum((lab-seed)**2,axis=2))
        for delta in params.color_thresholds:
            raw=(distance<=delta).astype(np.uint8)*255
            for mask in (raw,cv2.morphologyEx(raw,cv2.MORPH_CLOSE,kern3)):
                q=component(mask,x,y)
                if q is not None:accept(fill_holes(q),'local_point_color_component')
    if not cand:return None,'no_bounded_seed_region'
    # Boundary evidence, contrast, compact visible shape and a weak scale/center
    # prior. No training or label-specific tuning inside the method.
    ewide=cv2.dilate(edge_union,kern3)>0;scored=[]
    for mask,source,b,fill in cand:
        xx,yy,xe,ye=b;w,h=xe-xx,ye-yy
        binmask=mask>0;inside=cv2.erode(mask,kern3)>0;outer=cv2.dilate(mask,kern5)>0
        band=binmask&~inside;ring=outer&~binmask
        if not band.any() or not ring.any():continue
        edge=float(ewide[band].mean());g=float(np.percentile(grad[band],60));strength=min(1.,g/145.)
        # Compare adjacent inside/outside mean Lab. Thin edges can be real even
        # if interior hue equals background; the contour evidence remains.
        cin=np.mean(lab[band],axis=0);cout=np.mean(lab[ring],axis=0);contrast=min(1.,float(np.linalg.norm(cin-cout))/40.)
        cx,cy=center(b);off=math.hypot((x-cx)/max(w,1),(y-cy)/max(h,1));central=max(0.,1.-off*1.35)
        scale=min(1.,math.log1p(w*h)/math.log1p(rw*rh*.25));compact=min(1.,fill/.65)
        score=.36*edge+.23*strength+.12*contrast+.11*central+.08*compact+.10*scale
        # Large enclosing regions containing a much more local point region
        # should not win solely due to a remote enclosing UI boundary.
        if max(w/rw,h/rh)>.83:score-=.08
        if max(w/h,h/w)>14:score-=.08
        scored.append((score,mask,source,b,{'edgeFraction':round(edge,5),'edgeStrength':round(strength,5),'boundaryColorContrast':round(contrast,5),'centrality':round(central,5),'fill':round(fill,5)}))
    if not scored:return None,'no_boundary_evidence'
    scored.sort(key=lambda z:(z[0],box_area(z[3])),reverse=True);best=scored[0]
    # A strongly enclosing outline can recover the whole object when the point
    # lands on an internal stripe/patch. Restrict extent promotion to nested
    # regions with nearly as strong independent boundary evidence.
    seed_best=best;sa=box_area(seed_best[3]);options=[(seed_best[0],seed_best)]
    for q in scored[1:]:
        qa=box_area(q[3]);u,v=seed_best[3],q[3]
        inter=max(0,min(u[2],v[2])-max(u[0],v[0]))*max(0,min(u[3],v[3])-max(u[1],v[1]))
        if 1.12<=qa/sa<=params.nested_max_area_ratio and inter/sa>=.88 and seed_best[0]-q[0]<=params.nested_score_window:
            options.append((q[0]+params.nested_extent_bonus*math.log2(qa/sa),q))
    best=max(options,key=lambda z:z[0])[1]
    if best[0]<params.min_score:return None,'weak_point_geometry'
    # Nested outlines often represent the same object extent, so only strong
    # geometrically disparate competing regions cause rejection. Point alone
    # cannot decide between unrelated visual regions.
    other=next((q for q in scored[1:] if iou(q[3],best[3])<params.ambiguous_iou and min(box_area(q[3]),box_area(best[3]))/max(box_area(q[3]),box_area(best[3]))>.12),None)
    if other is not None and best[0]-other[0]<params.ambiguous_margin:return None,'ambiguous_point_geometry'
    _,mask,source,b,ev=best;xx,yy,xe,ye=b;globalb=(xx+x0,yy+y0,xe+x0,ye+y0)
    ev['candidateBoxes']=[{'box':[q[3][0]+x0,q[3][1]+y0,q[3][2]+x0,q[3][3]+y0],'score':round(q[0],6),'source':q[2]} for q in scored[:8]]
    return Geometry(tuple(float(v) for v in globalb),np.ascontiguousarray(mask[yy:ye,xx:xe]),round(float(best[0]),6),source,len(scored),round(float(other[0]),6) if other else None,ev),'bounded_current_point_geometry'
