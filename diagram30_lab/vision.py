"""Visible rectangular document objects from actual RGB and local CPU OCR.
No fixture/XML, DOM, hidden IDs, app graph, or expected labels are read.
"""
import hashlib,time,cv2,numpy as np
from miniwob_lab.vision import Vision
# Calibrated visible editor canvas region at the fixed isolated 1536x1000 viewport;
# the observed physical page rectangle, not diagram XML, determines coordinates.
CANVAS=(232,101,1296,968);PAGE_ASPECT=900/550

def box_iou(a,b):
 w=max(0,min(a[2],b[2])-max(a[0],b[0]));h=max(0,min(a[3],b[3])-max(a[1],b[1]));i=w*h;u=(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-i;return i/u if u else 0.
def center(b):return [(b[0]+b[2])/2,(b[1]+b[3])/2]
def page_box(rgb):
 x,y,r,b=CANVAS;im=rgb[y:b,x:r];mask=(im.min(axis=2)>=243).astype(np.uint8);mask=cv2.morphologyEx(mask,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8));n,l,st,_=cv2.connectedComponentsWithStats(mask,8);poss=[]
 for a,c,w,h,k in st[1:]:
  if w>=500 and h>=320 and .85*PAGE_ASPECT<=w/h<=1.15*PAGE_ASPECT and k>=.55*w*h:poss.append([int(a+x),int(c+y),int(a+x+w),int(c+y+h)])
 if len(poss)!=1:raise RuntimeError('visible document page not uniquely bounded')
 return poss[0]
def document_point(screen,page):
 x,y,r,b=page;return [round(900*(screen[0]-x)/(r-x),3),round(550*(screen[1]-y)/(b-y),3)]
def screen_point(doc,page):
 x,y,r,b=page;return [round(x+(r-x)*doc[0]/900,3),round(y+(b-y)*doc[1]/550,3)]
def rectangle_regions(rgb,page):
 x,y,r,b=page;im=rgb[y:b,x:r];spread=im.max(axis=2).astype(np.int16)-im.min(axis=2).astype(np.int16);m=((spread>=13)&(im.min(axis=2)>=152)&(im.max(axis=2)>=210)).astype(np.uint8);m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8));n,l,st,_=cv2.connectedComponentsWithStats(m,8);regions=[]
 for u,v,w,h,a in st[1:]:
  if 40<=w<=450 and 23<=h<=120 and a>=.62*w*h:
   bb=[int(u+x),int(v+y),int(u+x+w),int(v+y+h)];regions.append(bb)
 regions.sort(key=lambda z:(z[1],z[0]));return regions
class Observer:
 def __init__(self):
  self.ocr=Vision().ocr;cv2.setNumThreads(1);self.cache={}
 def label(self,rgb,b):
  x,y,r,d=b;crop=np.ascontiguousarray(rgb[y+3:d-3,x+3:r-3]);key=hashlib.sha256(crop.tobytes()).hexdigest()
  if key in self.cache:return self.cache[key]|{'exactFreshCropCacheHit':True}
  g=cv2.cvtColor(crop,cv2.COLOR_RGB2GRAY);m=(g<125).astype(np.uint8);ys,xs=np.nonzero(m)
  if len(xs)<12:result={'label':'','confidence':0.0}
  else:
   a=max(0,int(xs.min())-4);u=max(0,int(ys.min())-4);rr=min(crop.shape[1],int(xs.max())+5);bb=min(crop.shape[0],int(ys.max())+5);s=crop[u:bb,a:rr];up=cv2.resize(s,None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC)
   res=self.ocr(cv2.cvtColor(up,cv2.COLOR_RGB2BGR),use_det=False,use_cls=False,use_rec=True,text_score=.35);result={'label':res.txts[0].strip(),'confidence':float(res.scores[0])} if res.txts and len(res.txts)==1 else {'label':'','confidence':0.0}
  self.cache[key]=result;return result|{'exactFreshCropCacheHit':False}
 def observe(self,rgb):
  t=time.perf_counter_ns();page=page_box(rgb);boxes=rectangle_regions(rgb,page);rows=[];assert 1<=len(boxes)<=30,'Visible candidate count outside bounded range'
  for b in boxes:
   q=self.label(rgb,b);c=center(b);dc=document_point(c,page);sz=[round(900*(b[2]-b[0])/(page[2]-page[0]),2),round(550*(b[3]-b[1])/(page[3]-page[1]),2)];rows.append(q|{'box':b,'screenCenter':c,'documentCenter':dc,'documentSize':sz,'visibleFillMedian':[int(v) for v in np.median(rgb[b[1]+3:b[3]-3,b[0]+3:b[2]-3].reshape(-1,3),axis=0)],'wideHeaderGeometry':bool(sz[0]>=210)})
  labels=[q['label'].casefold() for q in rows];readable=all(q['label'] and q['confidence']>=.68 for q in rows) and len(labels)==len(set(labels));return {'pageBox':page,'pageSizeDocument':[900,550],'visibleObjects':rows,'allVisibleLabelsUniqueReadable':bool(readable),'actualRgbSha256':hashlib.sha256(rgb.tobytes()).hexdigest(),'actualObservationMs':(time.perf_counter_ns()-t)/1e6,'actualFreshPixelRecognition':True}
