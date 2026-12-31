"""Generic visible RGB selectors and motion/relationship/line primitives.
No task names, fixed solution coordinates, hidden state, score, or seed access.
"""
import math,time,re,threading,collections
from dataclasses import dataclass
import cv2,numpy as np
from scipy.optimize import linear_sum_assignment
from skydive_lab.vision import COLORS as ORIGINAL_COLORS
from .host import W,H,ns
COLORS=dict(ORIGINAL_COLORS)|{'cream':((10,45,0,140,185,255),),'light':((0,179,0,100,210,255),)}
cv2.setNumThreads(2)
def words(s):return re.findall(r'[a-z0-9]+',str(s).casefold())
def box_ok(b):
 return isinstance(b,list) and len(b)==4 and all(type(x) is int for x in b) and 0<=b[0]<b[2]<=W and 0<=b[1]<b[3]<=H and (b[2]-b[0])*(b[3]-b[1])>=100
def selector_ok(s):
 return isinstance(s,dict) and set(s)=={'color','min_w','max_w','min_h','max_h','min_area'} and s['color'] in COLORS and all(type(s[k]) is int for k in s if k!='color') and 3<=s['min_w']<=s['max_w']<=W and 3<=s['min_h']<=s['max_h']<=H and 9<=s['min_area']<=W*H
def mask(hsv,color):
 out=np.zeros(hsv.shape[:2],np.uint8)
 for h0,h1,s0,s1,v0,v1 in COLORS[color]:out|=cv2.inRange(hsv,(h0,s0,v0),(h1,s1,v1))
 return out
@dataclass
class Component:
 x:float;y:float;w:float;h:float;area:int;box:tuple
def components(rgb,roi,s):
 x0,y0,x1,y1=roi;hsv=cv2.cvtColor(rgb[y0:y1,x0:x1],cv2.COLOR_RGB2HSV);m=mask(hsv,s['color'])
 n,_,stats,cent=cv2.connectedComponentsWithStats(m,8);out=[]
 for i in range(1,n):
  x,y,w,h,area=map(int,stats[i])
  if s['min_w']<=w<=s['max_w'] and s['min_h']<=h<=s['max_h'] and area>=s['min_area']:
   out.append(Component(float(cent[i,0])+x0,float(cent[i,1])+y0,w,h,area,(x+x0,y+y0,x+x0+w,y+y0+h)))
 return sorted(out,key=lambda c:-c.area)[:24]
def horizontal_segments(rgb,roi,color,min_span):
 x0,y0,x1,y1=roi;hsv=cv2.cvtColor(rgb[y0:y1,x0:x1],cv2.COLOR_RGB2HSV);m=mask(hsv,color)
 # Geometric line opening, followed by component merge, independent of UI semantics.
 m=cv2.morphologyEx(m,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_RECT,(max(8,min_span//2),1)))
 n,lab,stats,_=cv2.connectedComponentsWithStats(m,8);r=[]
 for k,(a,b,w,h,area) in enumerate(stats[1:],1):
  if w<min_span or h>75 or area<w*2 or w<2.2*h:continue
  # Prefer strong horizontal run support over a diagonal attached extent.
  runs=[]
  for yy in range(b,b+h):
   row=np.flatnonzero(lab[yy,a:a+w]==k)
   if len(row)<min_span:continue
   cuts=np.split(row,np.flatnonzero(np.diff(row)>1)+1)
   seg=max(cuts,key=len)
   if len(seg)>=min_span:runs.append((len(seg),int(seg[0])+a,int(seg[-1])+a+1,yy))
  if not runs:continue
  peak=max(k[0] for k in runs);strong=[v for v in runs if v[0]>=.82*peak]
  lo=int(np.median([v[1] for v in strong]))+x0;hi=int(np.median([v[2] for v in strong]))+x0;y=int(np.median([v[3] for v in strong]))+y0
  r.append([lo,y,hi,y+max(2,min(h,12))])
 # Generic nested horizontal-region suppression.
 out=[]
 for a in sorted(r,key=lambda z:-(z[2]-z[0])):
  if any(a[0]>=b[0]-5 and a[2]<=b[2]+5 and abs(a[1]-b[1])<100 for b in out):continue
  out.append(a)
 return sorted(out,key=lambda a:a[0])[:20]
class Track:
 """One-to-one velocity association for simultaneously visible components.
 Any missing/conflicting bound identity is permanently retired until explicit cue reset.
 """
 def __init__(self):self.ts={};self.nextid=1;self.t=None
 def clear(self):self.ts={};self.t=None
 def update(self,obs,now):
  obs=obs[:24];old=list(self.ts.items());dt=(now-self.t)/1e9 if self.t else 0
  if dt<0 or dt>.125:old=[]
  if not old:
   new={}
   for o in obs:
    new[self.nextid]=(o,0.,0.);self.nextid+=1
   self.ts=new;self.t=now;return set()
  weights=np.full((len(old),len(obs)),1e6,float)
  for i,(k,(p,vx,vy)) in enumerate(old):
   for j,o in enumerate(obs):
    pred=(p.x+vx*dt,p.y+vy*dt);dist=math.hypot(o.x-pred[0],o.y-pred[1]);shape=abs(math.log(max(1,o.area)/max(1,p.area)))*15
    if dist<=max(12,min(95,35+math.hypot(vx,vy)*dt*2)) and max(o.w/p.w,p.w/o.w,o.h/p.h,p.h/o.h)<1.8:weights[i,j]=dist+shape
  new={};used=set();continuous=set()
  if len(obs):
   ixs,jxs=linear_sum_assignment(weights)
   for i,j in zip(ixs,jxs):
    w=weights[i,j]
    if w>=1e5:continue
    alternatives=[weights[i,k] for k in range(len(obs)) if k!=j]+[weights[k,j] for k in range(len(old)) if k!=i]
    # Refuse a crossing/merger where assignment is not distinctly supported.
    if alternatives and min(alternatives)-w<max(4,.15*w):continue
    k,(p,vx,vy)=old[i];o=obs[j];den=max(.008,dt)
    new[k]=(o,.6*(o.x-p.x)/den+.4*vx,.6*(o.y-p.y)/den+.4*vy);used.add(j);continuous.add(k)
  for j,o in enumerate(obs):
   if j not in used:new[self.nextid]=(o,0.,0.);self.nextid+=1
  self.ts=new;self.t=now;return continuous

class TextReader:
 """One low-frequency actual OCR worker; accepted only with current identical visible cue pixels."""
 def __init__(self):
  from miniwob_lab.vision import Vision
  self.ocr=Vision();self.lock=threading.Lock();self.pending=None;self.latest=None;self.closed=False;self.calls=0;self.timings=[]
  self.wake=threading.Event();self.worker=threading.Thread(target=self.loop,daemon=True);self.worker.start()
 def offer(self,rgb,roi,now):
  with self.lock:
   if self.closed or self.pending is not None:return
   if self.latest and now-self.latest['timeNs']<130_000_000:return
   self.pending=(rgb[roi[1]:roi[3],roi[0]:roi[2]].copy(),roi,now);self.wake.set()
 def loop(self):
  while not self.closed:
   self.wake.wait(.1);self.wake.clear()
   with self.lock:job=self.pending
   if job is None:continue
   im,roi,t=job;st=ns();text=[]
   try:
    r=self.ocr.ocr(cv2.cvtColor(im,cv2.COLOR_RGB2BGR),use_cls=False,text_score=.35)
    text=list(r.txts) if r.txts is not None else []
   except Exception:pass
   with self.lock:self.latest={'text':' '.join(text),'pixels':im,'roi':roi,'timeNs':t,'doneNs':ns()};self.pending=None;self.calls+=1;self.timings.append((ns()-st)/1e6)
 def cue(self,rgb,roi,now):
  with self.lock:r=self.latest
  if r is None or r['roi']!=roi or now-r['timeNs']>1_000_000_000:return ''
  im=rgb[roi[1]:roi[3],roi[0]:roi[2]]
  if im.shape!=r['pixels'].shape:return ''
  d=cv2.absdiff(im,r['pixels'])
  # A changed header (new phase/authorization) withdraws the old recognized words.
  if float(d.mean())>2.5 or float((d.max(axis=2)>22).mean())>.035:return ''
  return r['text']
 def close(self):
  self.closed=True;self.wake.set();self.worker.join(timeout=4)

class Rule:
 def __init__(self,o,reader=None):
  self.o=o;self.reader=reader;self.track=Track();self.bound=set();self.retired=False;self.clicked=set();self.lastcue='';self.last_action_ns=0;self.done_gaps=[];self.pending_gap=None;self.acquired=[];self.trace_done=False;self.gap_track=Track();self.done_ids=set()
 def reset(self):
  self.bound=set();self.retired=False;self.clicked=set();self.track.clear()
 def propose(self,rgb,frame):
  o=self.o;now=frame['receiptNs'];kind=o['kind']
  if kind=='hold':return []
  if kind=='track_relation':
   roi=o['region'];croi=o['cue_region'];self.reader.offer(rgb,croi,now);cue=self.reader.cue(rgb,croi,now).casefold()
   # Reset only on explicitly authorized visible reset cue, never a silent rebind.
   if o['reset_contains'].casefold() in cue and o['reset_contains'].casefold() not in self.lastcue:self.reset()
   if cue:self.lastcue=cue
   subjects=components(rgb,roi,o['subject']);continuous=self.track.update(subjects,now)
   if any(k not in self.track.ts for k in self.bound-self.clicked):
    self.retired=True
   if not self.retired and not self.clicked and o['acquire_contains'].casefold() in cue:
    marks=components(rgb,roi,o['marker']);pairs=[]
    for k,(s,_,_) in self.track.ts.items():
     for m in marks:
      # Generic below/above/inside spatial relationship, width-normalized.
      rel=o['relation'];ok=abs(m.x-s.x)<=max(12,s.w*.60)
      if rel=='below':ok=ok and s.box[3]-4<=m.y<=s.box[3]+o['max_distance']
      if rel=='above':ok=ok and s.box[1]-o['max_distance']<=m.y<=s.box[1]+4
      if rel=='inside':ok=s.box[0]<m.x<s.box[2] and s.box[1]<m.y<s.box[3]
      if ok:pairs.append((k,s,m))
    ids={k for k,s,m in pairs}
    if 1<=len(ids)<=o['max_targets'] and len(pairs)==len(ids) and len(self.bound|ids)<=o['max_targets']:
     for k in ids-self.bound:self.acquired.append({'seq':frame['seq'],'sourceReceiptNs':now,'trackId':k,'sourceRelation':o['relation']})
     self.bound|=ids
   if not self.bound or self.retired or o['act_contains'].casefold() not in cue or now-self.last_action_ns<150_000_000:return []
   out=[]
   for k in sorted(self.bound-self.clicked):
    if k not in continuous:return []
    s=self.track.ts[k][0];out.append({'action':'click','args':[s.x,s.y],'proof':{'rule':'same_instance_relation','currentCue':cue,'trackId':k,'box':s.box}})
   return out
  if kind=='trace_markers':
   if self.trace_done or now-self.last_action_ns<150_000_000:return []
   dots=sorted(components(rgb,o['region'],o['selector']),key=lambda c:c.x);chains=[]
   for p in dots:
    if chains and 0<p.x-chains[-1][-1].x<=o['max_gap'] and math.dist((p.x,p.y),(chains[-1][-1].x,chains[-1][-1].y))<=o['max_gap']*1.45:chains[-1].append(p)
    else:chains.append([p])
   valid=[c for c in chains if o['min_count']<=len(c)<=24 and c[-1].x-c[0].x>=o['min_span']]
   if len(valid)!=1:return []
   return [{'action':'stroke','args':[[p.x,p.y] for p in valid[0]],'proof':{'rule':'trace_current_visible_markers','count':len(valid[0])}}]
  if kind=='join_segments':
   s=horizontal_segments(rgb,o['region'],o['surface_color'],o['min_span']);cand=[];pairs=[]
   for a,b in zip(s,s[1:]):
    gap=b[0]-a[2];dy=abs(b[1]-a[1])
    if not o['min_gap']<=gap<=o['max_gap'] or dy>o['max_step']:continue
    start=(float(a[2]-o['inset']),float(a[1]+o['vertical_offset']));end=(float(b[0]+o['inset']),float(b[1]+o['vertical_offset']))
    pairs.append((a,b,gap,start,end))
   if not pairs:
    self.gap_track.update([],now);return []
   gobs=[Component((p[3][0]+p[4][0])/2,(p[3][1]+p[4][1])/2,max(4,p[2]),max(4,abs(p[3][1]-p[4][1])+12),max(30,int(p[2]*12)),(p[3][0],min(p[3][1],p[4][1]),p[4][0],max(p[3][1],p[4][1])+12)) for p in pairs]
   cont=self.gap_track.update(gobs,now)
   for p,g in zip(pairs,gobs):
    a,b,gap,start,end=p
    ids=[k for k,(c,_,_) in self.gap_track.ts.items() if c is g]
    if not ids or ids[0] not in cont or ids[0] in self.done_ids or now-self.last_action_ns<150_000_000:continue
    gid=ids[0]
    if any(math.dist(start,d[0])<38 and math.dist(end,d[1])<38 for d in self.done_gaps):continue
    # Existing visible line along the intended path prevents repeated redispatch.
    height=float(o['arch_height'])
    mark=components(rgb,o['region'],o['marker']) if o.get('marker') else []
    for m in mark:
     if start[0]<m.x<end[0] and min(start[1],end[1])-220<m.y<max(start[1],end[1]):
      height=max(height,max(0,min(o['max_arch'],(start[1]+end[1])/2-m.y-o['marker_offset'])))
    path=[]
    for t in np.linspace(0,1,13):
     path.append([round(start[0]+t*(end[0]-start[0]),1),round(start[1]+t*(end[1]-start[1])-4*height*t*(1-t),1)])
    cand.append({'action':'stroke','args':path,'proof':{'rule':'current_line_endpoints','segments':[a,b],'gap':gap,'arch':height,'endpoints':[start,end],'gapTrackId':gid}})
   # bounded same primitive budget for every scheduler.
   return cand[:3]
  return []
 def note(self,proposal,now):
  self.last_action_ns=now
  if proposal['action']=='click':self.clicked.add(proposal['proof']['trackId'])
  elif proposal['action']=='stroke':
   if proposal['proof']['rule']=='trace_current_visible_markers':self.trace_done=True
   else:
    self.done_ids.add(proposal['proof']['gapTrackId']);self.done_gaps.append(proposal['proof']['endpoints']);self.done_gaps=self.done_gaps[-24:]
