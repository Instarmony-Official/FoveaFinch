"""Current visible color/geometry digest, no app state or answer coordinates."""
import math,time,cv2,numpy as np
from arena34_lab.perception import COLORS,mask,horizontal_segments
def ns():return time.perf_counter_ns()
def ms(t):return (ns()-t)/1e6
def region(s,shape):
 r=s.get('region',[0,0,shape[1],shape[0]])
 if not isinstance(r,list) or len(r)!=4 or any(type(v) is not int for v in r) or not (0<=r[0]<r[2]<=shape[1] and 0<=r[1]<r[3]<=shape[0]):raise ValueError('invalid visible region')
 return r
def marker_candidates(rgb,s):
 r=region(s,rgb.shape);x,y,a,b=r;im=rgb[y:b,x:a];color=s['color']
 if color not in COLORS:raise ValueError('unknown color')
 h=cv2.cvtColor(im,cv2.COLOR_RGB2HSV);m=mask(h,color);n,l,st,ct=cv2.connectedComponentsWithStats(m,8)
 w0=s.get('minWidth',6);w1=s.get('maxWidth',150);h0=s.get('minHeight',6);h1=s.get('maxHeight',150)
 out=[]
 for j in range(1,n):
  u,v,w,hh,area=map(int,st[j])
  if w0<=w<=w1 and h0<=hh<=h1 and area>=max(10,.12*w*hh):
   out.append({'kind':'marker','color':color,'box':[u+x,v+y,u+x+w,v+y+hh],'point':[round(float(ct[j][0])+x,2),round(float(ct[j][1])+y,2)],'pixels':area,'fill':round(area/(w*hh),3)})
 out.sort(key=lambda q:(q['point'][0],q['point'][1]))
 return out[:30],len(out)>30

def vertical_lip(rgb,white_mask,roi,span,side):
 """Generic lip support from sustained vertical foreground contrast below a bright span.
 No hard-coded location/class: require evidence that a visible line meets a supporting face.
 """
 x0,y0,x1,y1=roi;x,y,a,b=span;guess=x if side=='left' else a
 # Candidate face must have actual under-surface support in this scoped image.
 yy0=max(y0,y+9);yy1=min(y1,y+70)
 if yy1-yy0<28:return None
 lo=max(x0+5,guess-70);hi=min(x1-5,guess+70)
 if hi<=lo:return None
 tile=rgb[yy0:yy1,lo-3:hi+3].astype(np.int16)
 dif=np.max(np.abs(tile[:,6:]-tile[:,:-6]),axis=2)
 support=(dif>19).mean(0);strength=np.minimum(dif,90).mean(0)
 ys=max(y0,y-10);ye=min(y1,y+13)
 out=[]
 for j,(u,v) in enumerate(zip(support,strength)):
  p=lo+j
  if u<.42 or v<19:continue
  inside=(p+np.arange(4,13)) if side=='left' else (p-np.arange(4,13))
  if inside.min()<x0 or inside.max()>=x1:continue
  actual_white=white_mask[ys-y0:ye-y0,inside-x0]
  frac=float(np.count_nonzero(actual_white))/actual_white.size if actual_white.size else 0
  if frac<.18:continue
  inner=rgb[yy0:yy1,inside].astype(np.float32)
  outside=(p-np.arange(4,13)) if side=='left' else (p+np.arange(4,13))
  if outside.min()<x0 or outside.max()>=x1:continue
  outer=rgb[yy0:yy1,outside].astype(np.float32)
  contrast=float(np.max(np.abs(np.mean(inner,axis=(0,1))-np.mean(outer,axis=(0,1)))))
  if contrast<22:continue
  # A supporting region must continue below the visible lip, not merely form
  # a shallow highlight; independently test a deeper vertical band when present.
  fy=max(yy0,y+45);fz=min(y1,y+145)
  if fz-fy<18:continue
  deep=rgb[fy:fz,p-4:p+5].astype(np.int16)
  if deep.shape[1]!=9:continue
  delta=np.max(np.abs(deep[:,7:9]-deep[:,:2]),axis=2).mean(axis=1)
  d_support=float((delta>13).mean())
  far_inner=rgb[fy:fz,inside].astype(np.float32);far_outer=rgb[fy:fz,outside].astype(np.float32)
  far_contrast=float(np.max(np.abs(np.mean(far_inner,axis=(0,1))-np.mean(far_outer,axis=(0,1)))))
  if d_support<.22 or far_contrast<15:continue
  rank=float(v)+35*float(u)+14*frac+8*d_support-.10*abs(p-guess)
  out.append((rank,p,float(u),float(v),frac,contrast))
 if not out:return None
 best=max(out,key=lambda q:q[0])
 # Competing strong faces far apart are not unique geometry.
 if any(t[0]>best[0]-7 and abs(t[1]-best[1])>15 for t in out):return None
 # Find actual bright cap near the interior edge. Keep original top observation y.
 p=best[1];xi=int(p+(5 if side=='left' else -5));c=white_mask[ys-y0:ye-y0,max(0,xi-x0-4):min(white_mask.shape[1],xi-x0+5)]
 row=np.where((c>0).mean(axis=1)>.32)[0]
 py=int(ys+row[0]) if len(row) else int(y)
 return {'point':[int(p),py],'actualVerticalSupport':round(best[2],3),'actualContrast':round(best[5],2),'span':span}
def gap_candidates(rgb,s,refine=True):
 roi=region(s,rgb.shape);x,y,r,b=roi;color=s.get('surfaceColor','white')
 if color not in COLORS:raise ValueError('unknown surface')
 spans=horizontal_segments(rgb,roi,color,68)
 if refine:
  # A narrower line occluded in x by a substantially lower supported horizontal
  # surface is not the requested ground-like bank. Generic layering, not a title rule.
  spans=[a for a in spans if not any(b[1]>=a[1]+25 and b[2]-b[0]>=a[2]-a[0] and max(0,min(a[2],b[2])-max(a[0],b[0]))>=.75*(a[2]-a[0]) for b in spans)]
 im=rgb[y:b,x:r];white=mask(cv2.cvtColor(im,cv2.COLOR_RGB2HSV),color)
 out=[]
 lips={}
 for i,a in enumerate(spans):
  for j in range(i+1,min(len(spans),i+3)):
   c=spans[j]
   # Generic adjacent horizontal segment pairing, not a path or actual input.
   if c[0]-a[2]<-70 or c[0]-a[2]>520 or abs(c[1]-a[1])>150:continue
   if not refine:
    if j!=i+1 or c[0]-a[2]<25:continue
    l={'point':[a[2]-1,a[1]],'span':a};rr={'point':[c[0]+1,c[1]],'span':c}
   else:
    if (i,'right') not in lips:lips[(i,'right')]=vertical_lip(rgb,white,roi,a,'right')
    if (j,'left') not in lips:lips[(j,'left')]=vertical_lip(rgb,white,roi,c,'left')
    l=lips[(i,'right')];rr=lips[(j,'left')]
    if not l or not rr:continue
   lxy=l['point'];rxy=rr['point']
   if not 25<=rxy[0]-lxy[0]<=520 or abs(rxy[1]-lxy[1])>150:continue
   if any(math.dist(z['left'],lxy)<14 and math.dist(z['right'],rxy)<14 for z in out):continue
   out.append({'kind':'gap','left':lxy,'right':rxy,'leftEvidence':l,'rightEvidence':rr})
 out.sort(key=lambda z:(z['left'][0],z['right'][0]))
 return out[:30],len(out)>30,spans

def select(c,quantifier,truncated=False):
 if truncated:return [],'truncated_scope'
 if not c:return [],'no_visible_candidate'
 if quantifier=='ALL':return c,'all_visible_matches'
 if quantifier=='ONE':return (c,'unique_visible') if len(c)==1 else ([],'ambiguous_multiple')
 if quantifier=='LEFTMOST':
  x=lambda a:a['left'][0] if a['kind']=='gap' else a['point'][0]
  s=sorted(c,key=x)
  if len(s)>1 and abs(x(s[1])-x(s[0]))<=8:return [],'uncertain_leftmost'
  return [s[0]],'leftmost_visible'
 raise ValueError('unknown quantifier')
