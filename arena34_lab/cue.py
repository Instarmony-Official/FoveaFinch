"""Visible caption references recorded by independent author in development.
They contain only user-visible text UI, no game world, seeds, or score.
"""
import cv2,numpy as np,json,hashlib
from PIL import Image
from .host import ROOT
from .perception import TextReader
def feature(im):
 g=cv2.cvtColor(im,cv2.COLOR_RGB2GRAY).astype(np.float32);return g-cv2.GaussianBlur(g,(0,0),2.0)
class CueReader:
 def __init__(self,refs=True):
  self.refs=[];self.ocr=None;self.cache=None;self.used=0;self.fallback=0
  if refs:
   p=ROOT/'docs/arena34/cue_refs/manifest.json';raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()=='f2d8f2f0609186f4f75e39843b88ac93f77a60fdd5aea65c58487977085f8373'
   for a in json.loads(raw)['references']:
    # Exclude round-index references: generic current text cue, not schedule or seed.
    if a['kind']=='round_transition':continue
    p=(ROOT/a['path']).resolve();assert p.is_relative_to((ROOT/'docs/arena34/cue_refs').resolve()) and hashlib.sha256(p.read_bytes()).hexdigest()==a['sha256']
    im=np.array(Image.open(p).convert('RGB'));self.refs.append((a['observedText']+' '+(a['observedSubtext'] or ''),a['bbox'],feature(im)))
 def template(self,rgb,roi,now):
  if self.cache and self.cache[0]==now:return self.cache[1]
  by_label={}
  for label,b,ref in self.refs:
   if not (roi[0]<=b[0] and roi[1]<=b[1] and roi[2]>=b[2] and roi[3]>=b[3]):continue
   q=feature(rgb[b[1]:b[3],b[0]:b[2]])
   if q.shape!=ref.shape or np.std(q)<1.0:continue
   score=float(cv2.matchTemplate(q,ref,cv2.TM_CCOEFF_NORMED)[0,0])
   by_label[label]=max(by_label.get(label,-1),score)
  ranking=sorted(by_label.items(),key=lambda x:-x[1]);ans=''
  if ranking and ranking[0][1]>=.90 and (len(ranking)==1 or ranking[0][1]-ranking[1][1]>=.075):ans=ranking[0][0]
  self.cache=(now,ans,ranking)
  return ans
 def offer(self,rgb,roi,now):
  # Cues can be authorized by matching a currently visible stable label, never a prior frame alone.
  if self.template(rgb,roi,now):return
  # In this strict real-time trial, unknown cues are HOLD. The independent OCR profile
  # is over deadline; do not let stale unknown recognition authorize an action.
 def cue(self,rgb,roi,now):
  r=self.template(rgb,roi,now)
  if r:self.used+=1
  return r
 def close(self):pass
