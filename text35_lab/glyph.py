"""Text-conditioned exact visible glyph verification.
Render only explicitly supplied public query text; do not infer hidden labels.
Uses installed caller fonts locally, never redistributes them or their traces.
"""
import hashlib,math,os,time
from pathlib import Path
from collections import OrderedDict
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
H=32
def ns():return time.perf_counter_ns()
def ms(t):return (ns()-t)/1e6
FONTS=('arial.ttf','arialbd.ttf','segoeui.ttf','segoeuib.ttf','calibri.ttf','calibrib.ttf')
SIZES=(10,11,12,13,14,15,16,18)
def normalize(ink):
 if ink is None or ink.ndim!=2:return None
 ys,xs=np.nonzero(ink>=36)
 if len(xs)<9:return None
 q=ink[max(0,int(ys.min())-1):min(ink.shape[0],int(ys.max())+2),max(0,int(xs.min())-1):min(ink.shape[1],int(xs.max())+2)]
 if min(q.shape)<3 or q.shape[1]>1000:return None
 w=int(round(H*q.shape[1]/q.shape[0]))
 if not 5<=w<=1400:return None
 a=cv2.resize(q,(w,H),interpolation=cv2.INTER_LINEAR).astype(np.float32)/255
 return np.maximum(a-0.05,0.)
def current_ink(rgb,b):
 x,y,r,d=b
 if r-x<12 or d-y<12:return None
 q=rgb[y+3:d-3,x+3:r-3];g=cv2.cvtColor(q,cv2.COLOR_RGB2GRAY)
 bg=float(np.percentile(g[::4,::4],80))
 if bg<145:return None
 z=np.uint8(np.clip((bg-g.astype(np.float32))*255/max(bg,120.),0,255))
 return normalize(z)
def render_template(text,font):
 box=font.getbbox(text)
 w=max(12,box[2]-box[0]+8);h=max(12,box[3]-box[1]+8)
 if w>1600:return None
 im=Image.new('L',(w,h),0);d=ImageDraw.Draw(im);d.text((4-box[0],4-box[1]),text,fill=255,font=font)
 return normalize(np.asarray(im))
def sim(a,b):
 if a is None or b is None:return None
 asp=abs(a.shape[1]/b.shape[1]-1)
 if asp>.15:return None
 b=cv2.resize(b,(a.shape[1],H),interpolation=cv2.INTER_LINEAR)
 aa=cv2.copyMakeBorder(a,2,2,2,2,cv2.BORDER_CONSTANT,value=0)
 c=cv2.matchTemplate(aa,b,cv2.TM_CCORR_NORMED)
 _,corr,_,pos=cv2.minMaxLoc(c);x,y=pos;aligned=aa[y:y+H,x:x+a.shape[1]]
 # Foreground cosine plus absolute residual on each sufficiently inked x-strip.
 # True small local glyph disagreement is visible despite high global similarity.
 residual=np.abs(aligned-b);total=float(residual.sum()/(b.sum()+aligned.sum()+1e-6))
 bands=[]
 for i in range(0,a.shape[1],max(8,min(22,a.shape[1]//5))):
  u=b[:,i:i+max(8,min(22,a.shape[1]//5))];v=aligned[:,i:i+u.shape[1]]
  if float(u.sum()+v.sum())>=5:bands.append(float(np.abs(u-v).sum()/(u.sum()+v.sum()+1e-6)))
 return float(corr),total,max(bands,default=1.),asp
class GlyphMatcher:
 def __init__(self):
  t=ns();root=Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts';self.fonts=[]
  for name in FONTS:
   p=root/name
   if p.is_file():
    for size in SIZES:self.fonts.append((name,size,ImageFont.truetype(str(p),size)))
  if not self.fonts:raise RuntimeError('No supported installed fonts')
  self.cache=OrderedDict();self.init_ms=ms(t)
 def templates(self,text):
  if text in self.cache:self.cache.move_to_end(text);return self.cache[text]
  if not isinstance(text,str) or not text.strip() or len(text)>100 or '\n' in text:raise ValueError('Bounded one-line explicit user text')
  a=[]
  for name,size,font in self.fonts:
   b=render_template(text,font)
   if b is not None:a.append((b,name,size))
  self.cache[text]=a
  while len(self.cache)>128:self.cache.popitem(last=False)
  return a
 def matches(self,ink,text):
  if ink is None:return None
  vals=[]
  for b,name,size in self.templates(text):
   score=sim(ink,b)
   if score is not None:
    c,e,w,asp=score
    vals.append((c-.35*e-.08*w-asp*.12,c,e,w,asp,name,size))
  if not vals:return None
  z=max(vals,key=lambda v:v[0])
  return {'similarity':z[0],'cosine':z[1],'foregroundResidual':z[2],'worstStripResidual':z[3],'aspectDifference':z[4],'fontName':z[5],'fontPx':z[6]}
