"""Optimized current RGB graph geometry and query-conditioned exact OCR verification."""
import hashlib,math,os,time
from collections import OrderedDict
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
from .graph import BatchGraph,glyph_crop,key,ns,ms
from .glyph import GlyphMatcher,current_ink
from diagram30_lab.vision import CANVAS,PAGE_ASPECT,document_point,center
from diagram31_lab.vision import distance_to_box
def fast_page(rgb):
 x,y,r,b=CANVAS;im=rgb[y:b,x:r];m=cv2.inRange(im,(243,243,243),(255,255,255));m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8));n,l,st,_=cv2.connectedComponentsWithStats(m,8);poss=[]
 for a,c,w,h,k in st[1:]:
  if w>=500 and h>=320 and .85*PAGE_ASPECT<=w/h<=1.15*PAGE_ASPECT and k>=.55*w*h:poss.append([int(a+x),int(c+y),int(a+x+w),int(c+y+h)])
 if len(poss)!=1:raise RuntimeError('visible document page not uniquely bounded')
 return poss[0]
def fast_boxes(rgb,page):
 x,y,r,b=page;im=rgb[y:b,x:r];r0,g0,b0=cv2.split(im);lo=cv2.min(cv2.min(r0,g0),b0);hi=cv2.max(cv2.max(r0,g0),b0)
 m=cv2.bitwise_and(cv2.inRange(cv2.subtract(hi,lo),13,255),cv2.bitwise_and(cv2.inRange(lo,152,255),cv2.inRange(hi,210,255)))
 m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8));n,l,st,_=cv2.connectedComponentsWithStats(m,8);out=[]
 for u,v,w,h,a in st[1:]:
  if 40<=w<=450 and 23<=h<=120 and a>=.62*w*h:out.append([int(u+x),int(v+y),int(u+x+w),int(v+y+h)])
 return sorted(out,key=lambda z:(z[1],z[0]))
def fill_sample(rgb,b):
 # Sparse current visible interior samples, not a claim of full pixel median.
 x,y,r,d=b;z=rgb[y+4:d-4:7,x+4:r-4:7]
 return [int(v) for v in np.median(z.reshape(-1,3),axis=0)] if z.size else [0,0,0]
def edges_fast(rgb,scene):
 # Same existing Stage31 directional ink semantics, equivalent dark threshold.
 x,y,r,b=scene['pageBox'];m=np.zeros(rgb.shape[:2],np.uint8);m[y+5:b-5,x+5:r-5]=cv2.inRange(rgb[y+5:b-5,x+5:r-5],(0,0,0),(174,174,174))
 nodes=scene['visibleObjects']
 for q in nodes:
  a,c,d,e=q['box'];m[max(0,c-2):e+3,max(0,a-2):d+3]=0
 m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((2,2),np.uint8))
 n,l,st,_=cv2.connectedComponentsWithStats(m,8);result=[];unknown=[];seen=set()
 for i,(a,c,w,h,area) in enumerate(st[1:],1):
  if area<16 or max(w,h)<15:continue
  yy,xx=np.nonzero(l[c:c+h,a:a+w]==i);xx=xx+a;yy=yy+c
  ds=[distance_to_box(xx,yy,q['box']) for q in nodes];touches=[j for j,d in enumerate(ds) if d.min()<=9] if ds else []
  box=[int(a),int(c),int(a+w),int(c+h)]
  if len(touches)!=2:unknown.append({'box':box,'touches':[nodes[j]['regionId'] for j in touches],'reason':'not_unique_pair'});continue
  scores=[int(np.count_nonzero(ds[j]<=17)) for j in touches];source,target=touches if scores[1]>scores[0] else touches[::-1];low,high=sorted(scores)
  if high<low*1.2 or high-low<5:unknown.append({'box':box,'touches':[nodes[j]['regionId'] for j in touches],'reason':'arrow_direction_not_distinct'});continue
  safe=np.minimum.reduce(ds);mx=float(safe.max())
  if mx<10:unknown.append({'box':box,'reason':'no_safe_line_hit'});continue
  ix=np.where(safe>=mx-2)[0];mid=np.array([xx.mean(),yy.mean()]);p=ix[np.argmin((xx[ix]-mid[0])**2+(yy[ix]-mid[1])**2)]
  si,ti=nodes[source]['regionId'],nodes[target]['regionId'];pair=(si,ti)
  if pair in seen:unknown.append({'box':box,'reason':'multiple_paths_same_pair','touches':[si,ti]});continue
  seen.add(pair);result.append({'sourceRegionId':si,'targetRegionId':ti,'box':box,'safeScreenHit':[int(xx[p]),int(yy[p])],'nearEndpointInk':scores,'inkPixels':int(area),'visibility':'two_visible_endpoints_directional_ink'})
 return result,unknown
class TargetGraph:
 """Exact target words only from goal/query; candidate visual render, actual OCR verification."""
 def __init__(self,warm=True):
  t=ns();cv2.setNumThreads(2)
  self.glyph=GlyphMatcher()
  # Narrow to the actual old disclosed draw.io font support. No unseen label rendered.
  self.glyph.fonts=[(n,s,f) for n,s,f in self.glyph.fonts if n in ('arial.ttf','arialbd.ttf') and s in (14,16,18)]
  self.rec=BatchGraph(threads=8,batch=8);self.cache=OrderedDict();self.warm=warm;self.warmMeta={}
  if warm:
   # Generic synthetic warmup not any task label, include measured real startup cost.
   im=Image.new('RGB',(180,35),'white');ImageDraw.Draw(im).text((3,3),'Warmup 123',font=ImageFont.truetype(str(Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts/arial.ttf'),16),fill='black')
   _,self.warmMeta=self.rec.recognize([np.array(im)[:,:,::-1].copy()])
  self.initMs=ms(t)
 def observe(self,rgb,requested_texts):
  t=ns();st=ns();page=fast_page(rgb);boxes=fast_boxes(rgb,page)
  if len(boxes)>30:raise ValueError('Candidate cap exceeded')
  geomMs=ms(st);st=ns();texts=list(dict.fromkeys(x for x in requested_texts if isinstance(x,str) and x.strip()))
  if len(texts)>16:raise ValueError('Requested labels capped at 16')
  # Query glyph rendering done only on explicit current supplied strings. Candidate prune
  # loose enough for disclosed fonts; text template by itself never authorizes.
  rows=[];work={};cache_hits=0
  for i,b in enumerate(boxes):
   ink=current_ink(rgb,b);scores={}
   for text in texts:
    match=self.glyph.matches(ink,text)
    if match is not None:scores[text]=match
   plausible=[s for s,v in scores.items() if v['similarity']>=.69 and v['cosine']>=.82]
   labels=[];glyph=None
   if plausible:
    c=glyph_crop(rgb,b)
    if c is not None:
     glyph=key(c)
     if glyph in self.cache:cache_hits+=1;self.cache.move_to_end(glyph)
     else:work[glyph]=c
   rows.append({'regionId':i,'label':None,'box':b,'screenCenter':center(b),'documentCenter':document_point(center(b),page),'visibleFillSample':fill_sample(rgb,b),'candidateQueryTexts':plausible,'glyphVisualMatches':scores,'glyphSha256':glyph})
  glyphMs=ms(st);st=ns()
  vals,recmeta=self.rec.recognize(list(work.values()))
  for k,v in zip(work,vals):self.cache[k]=v
  while len(self.cache)>512:self.cache.popitem(last=False)
  lookup_ms=ms(st);st=ns()
  for r in rows:
   k=r['glyphSha256']
   if k is not None:
    z=self.cache[k];r['actualOCR']=z
    if z['confidence']>=.68:
     match=[s for s in r['candidateQueryTexts'] if s.casefold()==z['label'].casefold()]
     if len(match)==1:r['label']=match[0]
  scene={'pageBox':page,'visibleObjects':rows}
  ed,un=edges_fast(rgb,scene)
  for e in ed:
   e['sourceLabel']=rows[e['sourceRegionId']]['label'];e['targetLabel']=rows[e['targetRegionId']]['label']
  edge=ms(st)
  scene|={'visibleEdges':ed,'ambiguousVisibleInk':un,'actualStageMs':{'geometry':geomMs,'glyphCandidates':glyphMs,'ocrBatchAndLookup':lookup_ms,**recmeta,'edgeAndBinding':edge},'exactGlyphCacheHits':cache_hits,'actualNewOCRInputs':len(work),'actualObservationMs':ms(t),'currentVerifiedQueryNamesOnly':True}
  return scene
