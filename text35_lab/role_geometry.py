"""Generic current visible marker contour shape / dotted-chain endpoint role."""
import math,cv2,numpy as np
from .geometry import marker_candidates,region,COLORS,mask
def round_shape(rgb,c):
 x,y,r,b=c['box'];im=rgb[y:b,x:r]
 if im.size==0:return False,{}
 m=mask(cv2.cvtColor(im,cv2.COLOR_RGB2HSV),c['color']);cs,_=cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
 if not cs:return False,{}
 contour=max(cs,key=cv2.contourArea);a=float(cv2.contourArea(contour));p=float(cv2.arcLength(contour,True));ratio=(r-x)/max(1,b-y);circle=4*math.pi*a/max(1e-6,p*p)
 return bool(.72<=ratio<=1.39 and circle>=.57 and .25<=c['fill']<=.95),{'circularity':round(circle,3),'aspect':round(ratio,3)}
def marker_role_candidates(rgb,s):
 c,trunc=marker_candidates(rgb,s)
 shape=s.get('shape','any');role=s.get('role')
 if shape not in ('any','circle') or role not in (None,'chain_endpoints'):raise ValueError('unsupported visible shape or role')
 plausible=[]
 for p in c:
  ok,meta=round_shape(rgb,p);p['shapeEvidence']=meta
  if shape=='any' or ok:plausible.append(p)
 if not role:return plausible,trunc
 # User explicitly specifies endpoints of a visible dotted chain. Build current
 # chain from broad color evidence (including intermediate dots) before applying
 # size/shape to endpoints. No location/timing or game-specific state.
 allq=s|{'minWidth':3,'maxWidth':max(45,s.get('maxWidth',36)),'minHeight':3,'maxHeight':max(45,s.get('maxHeight',36))}
 broad,bt=marker_candidates(rgb,allq)
 # A highlighted terminal may have a neutral bright interior with the requested
 # chain-color outline still visibly present. Independently verify this current
 # ring relationship, never accept an unrelated white dot by geometry alone.
 if s['color'] not in ('white','light','cream'):
  neutral,nt=marker_candidates(rgb,s|{'color':'white'})
  for q in neutral:
   ok,ev=round_shape(rgb,q)
   if not ok:continue
   a,b,c,d=q['box'];r=max(c-a,d-b)/2.;px,py=q['point'];x0=max(0,int(px-r-7));x1=min(rgb.shape[1],int(px+r+8));y0=max(0,int(py-r-7));y1=min(rgb.shape[0],int(py+r+8))
   tile=rgb[y0:y1,x0:x1];m=mask(cv2.cvtColor(tile,cv2.COLOR_RGB2HSV),s['color']);yy,xx=np.indices(m.shape);rad=np.sqrt((xx+x0-px)**2+(yy+y0-py)**2)
   ann=(rad>=max(2,r*.70))&(rad<=r+6)
   ring=int(np.count_nonzero((m>0)&ann))
   if ring<max(15,.055*np.count_nonzero(ann)):continue
   if any(math.dist(q['point'],p['point'])<=5 for p in plausible):continue
   p=q|{'color':s['color'],'shapeEvidence':ev,'currentNeutralCenterWithColorRingPixels':ring}
   plausible.append(p);broad.append(p)
 if trunc or bt or len(broad)<4:return [],trunc or bt
 pts=np.array([p['point'] for p in broad],float);z=pts-pts.mean(axis=0);_,_,v=np.linalg.svd(z,full_matrices=False);axis=v[0]
 proj=z@axis;order=np.argsort(proj);chains=[]
 for i in order:
  p=broad[int(i)]
  if chains and math.dist(p['point'],chains[-1][-1]['point'])<=64 and proj[i]-chains[-1][-1]['_projection']<=64:
   chains[-1].append(p|{'_projection':float(proj[i])})
  else:chains.append([p|{'_projection':float(proj[i])}])
 valid=[]
 for chain in chains:
  if len(chain)<4 or math.dist(chain[0]['point'],chain[-1]['point'])<45:continue
  ends=[chain[0],chain[-1]]
  # Match actual chain endpoint region to one of user-scoped, shape-qualified components.
  selected=[]
  for e in ends:
   q=[p for p in plausible if math.dist(e['point'],p['point'])<=4]
   if len(q)==1:selected.append(q[0])
  if len(selected)!=2:continue
  med=float(np.median([p['pixels'] for p in chain[1:-1]]))
  if med<=0 or any(e['pixels']<1.25*med for e in selected):continue
  valid.append(selected)
 if len(valid)!=1:return [],False
 return sorted(valid[0],key=lambda p:p['point'][0]),False
