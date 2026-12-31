"""Batch exact-current glyph observation using installed native RapidOCR.
Generic geometry same visible page/body segmentation as prior graph observer.
No app internal state, hidden graph, expected labels, or fixture reading.
"""
import hashlib,importlib.resources,time,math
from collections import OrderedDict
import cv2,numpy as np
from rapidocr import RapidOCR
from diagram30_lab.vision import page_box,rectangle_regions,center,document_point
from diagram31_lab.vision import graph_edges
def ns():return time.perf_counter_ns()
def ms(t):return (ns()-t)/1e6
def glyph_crop(rgb,b):
 x,y,r,d=b;crop=np.ascontiguousarray(rgb[y+3:d-3,x+3:r-3]);g=cv2.cvtColor(crop,cv2.COLOR_RGB2GRAY);ys,xs=np.nonzero(g<125)
 if len(xs)<12:return None
 a=max(0,int(xs.min())-4);u=max(0,int(ys.min())-4);rr=min(crop.shape[1],int(xs.max())+5);bb=min(crop.shape[0],int(ys.max())+5)
 s=crop[u:bb,a:rr];up=cv2.resize(s,None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC)
 return cv2.cvtColor(up,cv2.COLOR_RGB2BGR)
def key(im):
 return hashlib.sha256(str(im.shape).encode()+im.tobytes()).hexdigest()
class BatchGraph:
 def __init__(self,threads=4,batch=8,cache_size=512):
  if threads not in (2,4,8) or batch not in (1,4,8,16):raise ValueError('Bounded CPU settings')
  t=ns();cv2.setNumThreads(2)
  root=importlib.resources.files("rapidocr")/"models";rec=root/"PP-OCRv6_rec_small.onnx";det=root/"PP-OCRv6_det_small.onnx"
  assert rec.is_file() and det.is_file()
  self.ocr=RapidOCR(params={'EngineConfig.onnxruntime.intra_op_num_threads':threads,'EngineConfig.onnxruntime.inter_op_num_threads':1,'EngineConfig.onnxruntime.use_cuda':False,'Global.use_det':False,'Global.use_cls':False,'Global.use_rec':True,'Global.log_level':'error','Global.text_score':.35,'Det.model_path':str(det),'Rec.model_path':str(rec),'Rec.rec_batch_num':batch})
  self.cache=OrderedDict();self.cache_size=cache_size;self.threads=threads;self.batch=batch;self.init_ms=ms(t);self.native_loaded=False
 def recognize(self,imgs):
  if not imgs:return [],{'recognizerMs':0.,'modelWasLoadedBefore':self.native_loaded,'actualBatchCrops':0}
  t=ns();old=self.native_loaded
  result=self.ocr.recognize_txt(imgs);self.native_loaded=True
  assert result.txts is not None and len(result.txts)==len(imgs)==len(result.scores)
  rows=[{'label':str(s).strip() if float(c)>=.35 else '','confidence':float(c) if float(c)>=.35 else 0.} for s,c in zip(result.txts,result.scores)]
  return rows,{'recognizerMs':ms(t),'modelWasLoadedBefore':old,'actualBatchCrops':len(imgs),'actualNativeRecognition':True}
 def observe(self,rgb):
  t=ns();st=ns()
  page=page_box(rgb);boxes=rectangle_regions(rgb,page)
  if len(boxes)>30:raise ValueError('Bounded candidate cap')
  geom=ms(st);st=ns();crops=[];keys=[];lookup={};hits=0;newkeys=[];blank=0
  for b in boxes:
   im=glyph_crop(rgb,b)
   if im is None:keys.append(None);blank+=1;continue
   k=key(im);keys.append(k)
   if k in self.cache:
    lookup[k]=self.cache[k];self.cache.move_to_end(k);hits+=1
   elif k not in newkeys:newkeys.append(k);crops.append(im)
  cropms=ms(st)
  res,native=self.recognize(crops)
  for k,v in zip(newkeys,res):
   lookup[k]=v;self.cache[k]=v
  while len(self.cache)>self.cache_size:self.cache.popitem(last=False)
  st=ns();rows=[]
  for b,k in zip(boxes,keys):
   a=(lookup[k] if k is not None else {'label':'','confidence':0.0});c=center(b);dc=document_point(c,page);sz=[round(900*(b[2]-b[0])/(page[2]-page[0]),2),round(550*(b[3]-b[1])/(page[3]-page[1]),2)]
   # Same current-pixel node structure used by existing executor.
   rows.append(a|{'box':b,'screenCenter':c,'documentCenter':dc,'documentSize':sz,'visibleFillMedian':[int(v) for v in np.median(rgb[b[1]+3:b[3]-3,b[0]+3:b[2]-3].reshape(-1,3),axis=0)],'wideHeaderGeometry':bool(sz[0]>=210),'exactCurrentGlyphSha256':k})
  labels=[v['label'].casefold() for v in rows];readable=bool(rows) and all(v['label'] and v['confidence']>=.68 for v in rows)
  uniq=readable and len(labels)==len(set(labels))
  z={'pageBox':page,'pageSizeDocument':[900,550],'visibleObjects':rows,'allVisibleLabelsUniqueReadable':bool(uniq),'allVisibleLabelsReadable':bool(readable),'exactFreshGlyphCacheHits':hits,'newGlyphCrops':len(newkeys),'blankGlyphCrops':blank}
  structure=ms(st);st=ns()
  ed,un,_=graph_edges(rgb,z);z['visibleEdges']=ed;z['ambiguousVisibleInk']=un;z['visibleGraphFullyResolved']=not un
  edge=ms(st);z['actualStagesMs']={'geometryMs':geom,'cropKeyMs':cropms,**native,'structureMs':structure,'edgeMs':edge}
  z['actualObservationMs']=ms(t);return z
