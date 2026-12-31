"""Equivalent vectorized foreground-lip candidate support; no changed game geometry parameters."""
import math,cv2,numpy as np
from .geometry import region,mask,COLORS,horizontal_segments
def means(ps,a,b):
 return (ps[b]-ps[a])/(b-a)[:,None]
def vector_lip(rgb,white,roi,span,side):
 x0,y0,x1,y1=roi;x,y,a,b=span;guess=x if side=='left' else a
 yy0=max(y0,y+9);yy1=min(y1,y+70);fy=max(yy0,y+45);fz=min(y1,y+145)
 if yy1-yy0<28 or fz-fy<18:return None
 lo=max(x0+5,guess-70);hi=min(x1-5,guess+70)
 if hi<=lo:return None
 tile=rgb[yy0:yy1,lo-3:hi+3].astype(np.int16);dif=np.max(np.abs(tile[:,6:]-tile[:,:-6]),axis=2)
 sup=(dif>19).mean(0);strength=np.minimum(dif,90).mean(0);p=np.arange(lo,hi)
 li=p+4 if side=='left' else p-12;ri=p+13 if side=='left' else p-3
 ol=p-12 if side=='left' else p+4;orr=p-3 if side=='left' else p+13
 good=(li>=x0)&(ri<=x1)&(ol>=x0)&(orr<=x1)&(sup>=.42)&(strength>=19)
 if not good.any():return None
 ys=max(y0,y-10);ye=min(y1,y+13);whiteCols=(white[ys-y0:ye-y0]>0).sum(0);wp=np.r_[0,np.cumsum(whiteCols)]
 p0=np.flatnonzero(good);a0=li[p0];b0=ri[p0];o0=ol[p0];r0=orr[p0]
 frac=(wp[b0-x0]-wp[a0-x0])/((b0-a0)*(ye-ys))
 near=np.vstack([np.zeros((1,3)),np.cumsum(rgb[yy0:yy1].astype(np.float32).mean(0),axis=0,dtype=np.float64)])
 far=np.vstack([np.zeros((1,3)),np.cumsum(rgb[fy:fz].astype(np.float32).mean(0),axis=0,dtype=np.float64)])
 con=np.max(np.abs(means(near,a0,b0)-means(near,o0,r0)),axis=1);fc=np.max(np.abs(means(far,a0,b0)-means(far,o0,r0)),axis=1)
 d=rgb[fy:fz,lo-4:hi+4].astype(np.int16);nn=hi-lo
 d1=np.max(np.abs(d[:,7:7+nn]-d[:,:nn]),axis=2);d2=np.max(np.abs(d[:,8:8+nn]-d[:,1:1+nn]),axis=2)
 ds=(((d1+d2)*.5)>13).mean(0)[p0]
 ok=(frac>=.18)&(con>=22)&(ds>=.22)&(fc>=15)
 if not ok.any():return None
 ranks=strength[p0]+35*sup[p0]+14*frac+8*ds-.10*np.abs(p[p0]-guess)
 indices=np.flatnonzero(ok);j=indices[np.argmax(ranks[indices])];bestp=int(p[p0[j]])
 if np.any((ranks[indices]>ranks[j]-7)&(np.abs(p[p0[indices]]-bestp)>15)):return None
 xi=int(bestp+(5 if side=='left' else -5));c=white[ys-y0:ye-y0,max(0,xi-x0-4):min(white.shape[1],xi-x0+5)];rows=np.where((c>0).mean(axis=1)>.32)[0]
 py=int(ys+rows[0]) if len(rows) else int(y)
 return {'point':[bestp,py],'actualVerticalSupport':round(float(sup[p0[j]]),3),'actualContrast':round(float(con[j]),2),'span':span}
def fast_gap_candidates(rgb,s):
 roi=region(s,rgb.shape);x,y,r,b=roi;color=s.get('surfaceColor','white')
 if color not in COLORS:raise ValueError('unknown surface')
 spans=horizontal_segments(rgb,roi,color,68)
 spans=[a for a in spans if not any(b[1]>=a[1]+25 and b[2]-b[0]>=a[2]-a[0] and max(0,min(a[2],b[2])-max(a[0],b[0]))>=.75*(a[2]-a[0]) for b in spans)]
 white=mask(cv2.cvtColor(rgb[y:b,x:r],cv2.COLOR_RGB2HSV),color);out=[];lips={}
 for i,a in enumerate(spans):
  for j in range(i+1,min(len(spans),i+3)):
   c=spans[j]
   if c[0]-a[2]<-70 or c[0]-a[2]>520 or abs(c[1]-a[1])>150:continue
   if (i,'right') not in lips:lips[(i,'right')]=vector_lip(rgb,white,roi,a,'right')
   if (j,'left') not in lips:lips[(j,'left')]=vector_lip(rgb,white,roi,c,'left')
   l,rr=lips[(i,'right')],lips[(j,'left')]
   if not l or not rr:continue
   lp,rp=l['point'],rr['point']
   if not 25<=rp[0]-lp[0]<=520 or abs(rp[1]-lp[1])>150:continue
   if any(math.dist(z['left'],lp)<14 and math.dist(z['right'],rp)<14 for z in out):continue
   out.append({'kind':'gap','left':lp,'right':rp,'leftEvidence':l,'rightEvidence':rr})
 out.sort(key=lambda z:(z['left'][0],z['right'][0]))
 return out[:30],len(out)>30,spans
