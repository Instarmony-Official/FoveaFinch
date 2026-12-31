"""General scoped visible graph region: no fixed paper aspect or hidden graph coordinates."""
import os,math
from pathlib import Path
from collections import OrderedDict
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
from .target_graph import TargetGraph,fast_boxes,fill_sample,edges_fast
from .graph import BatchGraph,glyph_crop,key,ns,ms
from .glyph import current_ink
from .geometry import region
from diagram30_lab.vision import box_iou,center

def outlined_boxes(rgb,scope):
 x,y,r,b=scope;im=rgb[y:b,x:r]
 g=cv2.cvtColor(im,cv2.COLOR_RGB2GRAY);e=cv2.inRange(g,0,154);e=cv2.morphologyEx(e,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
 cs,_=cv2.findContours(e,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE);out=[]
 for c in cs:
  a,d,w,h=map(int,cv2.boundingRect(c))
  if not (35<=w<=450 and 20<=h<=150) or cv2.contourArea(c)<.58*w*h:continue
  if not (2<=a and 2<=d and a+w+2<im.shape[1] and d+h+2<im.shape[0]):continue
  # Verify frame-like near-horizontal/vertical border support, not text or a line.
  z=e[d:d+h,a:a+w]
  k=max(2,min(5,min(w,h)//7));top=float((z[:k,:].max(0)>0).mean());bot=float((z[-k:,:].max(0)>0).mean());left=float((z[:,:k].max(1)>0).mean());right=float((z[:,-k:].max(1)>0).mean())
  if min(top,bot,left,right)<.45:continue
  # Pale document grid and background texture cannot be a real outlined node.
  gray=g[d:d+h,a:a+w];dark=gray<155
  dark_support=(dark[:k,:].max(0).mean(),dark[-k:,:].max(0).mean(),dark[:,:k].max(1).mean(),dark[:,-k:].max(1).mean())
  if min(dark_support)<.30:continue
  tile=g[d+4:d+h-4:4,a+4:a+w-4:4]
  if not tile.size or float(np.percentile(tile,70)-np.percentile(tile,30))>45:continue
  out.append([x+a,y+d,x+a+w,y+d+h])
 return out
def region_boxes(rgb,scope,with_clipped=False):
 a=fast_boxes(rgb,scope);b=outlined_boxes(rgb,scope);out=[];clipped=[]
 # Prefer existing exact filled area, merge outline candidates around same object.
 for q in a+sorted(b,key=lambda z:-(z[2]-z[0])*(z[3]-z[1])):
  if q[0]<=scope[0]+2 or q[1]<=scope[1]+2 or q[2]>=scope[2]-2 or q[3]>=scope[3]-2:
   if not any(box_iou(q,z)>.6 for z in clipped):clipped.append(q)
   continue
  if any(box_iou(q,z)>=.60 or (math.dist(center(q),center(z))<6 and abs((q[2]-q[0])-(z[2]-z[0]))<15 and abs((q[3]-q[1])-(z[3]-z[1]))<12) for z in out):continue
  out.append(q)
 out=sorted(out,key=lambda v:(v[1],v[0]));return (out,clipped) if with_clipped else out
class RegionGraph:
 """Same visible-pixel image region and OCR engine for full versus targeted arms."""
 def __init__(self,targeted,complete_verification=False):
  self.targeted=targeted;self.complete=complete_verification;t=ns();cv2.setNumThreads(2)
  if targeted and not complete_verification:
   a=TargetGraph(warm=True);self.glyph=a.glyph;self.rec=a.rec;self.warmMeta=a.warmMeta
  else:
   self.glyph=None;self.rec=BatchGraph(threads=8,batch=8)
   im=Image.new('RGB',(180,35),'white');ImageDraw.Draw(im).text((3,3),'Warmup 123',font=ImageFont.truetype(str(Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts/arial.ttf'),16),fill='black')
   _,self.warmMeta=self.rec.recognize([np.array(im)[:,:,::-1].copy()])
  self.cache=OrderedDict();self.initMs=ms(t)
 def observe(self,rgb,scope,requested_texts):
  t=ns();st=ns();boxes,clipped=region_boxes(rgb,scope,with_clipped=True);normal_count=len(boxes);boxes=boxes+clipped
  if len(boxes)>30:raise ValueError('visible region candidates exceed bounded count')
  geom=ms(st);st=ns();texts=list(dict.fromkeys(x for x in requested_texts if isinstance(x,str) and x.strip()))
  if len(texts)>16:raise ValueError('requested words capped')
  rows=[];work={};hits=0
  for i,b in enumerate(boxes):
   scores={};plausible=[]
   # Conservative current geometry/text-band uncertainty, especially overlap or
   # unusual interior dark strokes. The shortlist is not proof against occlusion.
   bx,by,bx1,by1=b;sub=rgb[by+3:by1-3,bx+3:bx1-3];gray=cv2.cvtColor(sub,cv2.COLOR_RGB2GRAY)
   yy,xx=np.nonzero(gray<125)
   overlap=any(j!=i and box_iou(b,other)>.075 for j,other in enumerate(boxes))
   suspicious=bool(len(xx)>=12 and ((yy.max()-yy.min()+1)>.48*sub.shape[0] or (xx.max()-xx.min()+1)>.91*sub.shape[1] or yy.min()<2 or yy.max()>sub.shape[0]-3 or overlap))
   if self.targeted and not self.complete:
    ink=current_ink(rgb,b)
    for txt in texts:
     match=self.glyph.matches(ink,txt)
     if match is not None:scores[txt]=match
    plausible=[x for x,v in scores.items() if v['similarity']>=.69 and v['cosine']>=.82]
   g=None
   if plausible or suspicious or not self.targeted or self.complete:
    c=glyph_crop(rgb,b)
    if c is not None:
     g=key(c)
     if g in self.cache:hits+=1;self.cache.move_to_end(g)
     else:work[g]=c
   rows.append({'regionId':i,'label':None,'box':b,'screenCenter':center(b),'visibleFillSample':fill_sample(rgb,b),'candidateQueryTexts':plausible,'glyphVisualMatches':scores,'glyphSha256':g,'structuralTextUncertainty':suspicious,'regionOverlap':overlap,'clippedRegion':i>=normal_count})
  crop=ms(st);st=ns();vals,meta=self.rec.recognize(list(work.values()))
  for k,v in zip(work,vals):self.cache[k]=v
  while len(self.cache)>512:self.cache.popitem(last=False)
  for row in rows:
   if row['glyphSha256'] is None:continue
   z=self.cache[row['glyphSha256']];row['actualOCR']=z
   if z['confidence']<.68:continue
   if not self.targeted or self.complete:row['label']=z['label']
   else:
    eligible=texts if row['structuralTextUncertainty'] else row['candidateQueryTexts']
    m=[x for x in eligible if x.casefold()==z['label'].casefold()]
    if len(m)==1:row['label']=m[0]
  ocr=ms(st);st=ns()
  scene={'completeCurrentGlyphVerification':bool(self.complete or not self.targeted),'unreadableCurrentTextRegions':[r['regionId'] for r in rows if r['glyphSha256'] is not None and (not r.get('actualOCR') or r['actualOCR']['confidence']<.68)],'clippedVisibleRegions':[r['regionId'] for r in rows if r['clippedRegion']],'unresolvedStructuralTextRegions':[r['regionId'] for r in rows if r['structuralTextUncertainty'] and (not r.get('actualOCR') or r['actualOCR']['confidence']<.68)],'pageBox':scope,'visibleCanvasRegion':scope,'pageAspectAssumed':False,'noDocumentCoordinatesClaimed':True,'visibleObjects':rows}
  ed,un=edges_fast(rgb,scene)
  for e in ed:e['sourceLabel']=rows[e['sourceRegionId']]['label'];e['targetLabel']=rows[e['targetRegionId']]['label']
  scene|={'visibleEdges':ed,'ambiguousVisibleInk':un,'actualStageMs':{'geometry':geom,'glyphCandidates':crop,'nativeOCRBinding':ocr,**meta,'edge':ms(st)},'actualObservationMs':ms(t),'exactGlyphCacheHits':hits,'actualNewOCRInputs':len(work),'currentVerifiedQueryNamesOnly':self.targeted and not self.complete}
  return scene
