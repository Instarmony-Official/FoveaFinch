"""Shared current screenshot/box/label guard and ordinary bounded move primitives."""
import math,time,json
from pathlib import Path
from .vision import screen_point,document_point,box_iou,center

def now():return time.perf_counter_ns()
def ms(z):return round(z/1e6,3)
def unique(scene):
 if not scene['allVisibleLabelsUniqueReadable']:raise ValueError('Ambiguous or unreadable visible current objects')
 rows=scene['visibleObjects'];d={x['label'].casefold():x for x in rows};assert len(d)==len(rows);return d
def inside(p,b,pad=0):return b[0]+pad<=p[0]<=b[2]-pad and b[1]+pad<=p[1]<=b[3]-pad
def close(a,b,eps):return math.dist(a,b)<=eps
def overlap(a,b,pad=2):return min(a[2]+pad,b[2])-max(a[0]-pad,b[0])>0 and min(a[3]+pad,b[3])-max(a[1]-pad,b[1])>0
def target_box(p,b):
 w=(b[2]-b[0])/2;h=(b[3]-b[1])/2;return [p[0]-w,p[1]-h,p[0]+w,p[1]+h]
def safe_blank(scene):
 p=scene['pageBox'];x,y,r,b=p
 for q in ([r-12,b-12],[x+12,b-12],[r-12,y+12],[x+12,y+12]):
  if all(not inside(q,[z['box'][0]-15,z['box'][1]-15,z['box'][2]+15,z['box'][3]+15]) for z in scene['visibleObjects']):return q
 raise ValueError('No verified visible blank deselection point')
def verify_scene(before,after,label,target):
 a=unique(before);b=unique(after);assert set(a)==set(b),'Visible labels changed';assert close(before['pageBox'][:2],after['pageBox'][:2],2.1) and close(before['pageBox'][2:],after['pageBox'][2:],2.1),'Visible page moved or changed';
 for k,x in a.items():
  y=b[k]
  assert close(x['documentSize'],y['documentSize'],4.0),'Visible object dimensions changed'
  assert x['visibleFillMedian']==y['visibleFillMedian'],'Visible object fill changed'
  if k!=label:assert close(x['screenCenter'],y['screenCenter'],3.0),'Another visible object moved'
 assert close(b[label]['screenCenter'],target,13.0),'Visible target not attained (grid tolerance)'
 assert not close(a[label]['screenCenter'],b[label]['screenCenter'],2.5),'No actual visible motion'
 assert not any(overlap(b[label]['box'],v['box'],0) for k,v in b.items() if k!=label),'Actual destination overlaps another visible object'
 return b[label]
def equivalent(a,b):
 try:
  x,y=unique(a),unique(b);return set(x)==set(y) and close(a['pageBox'][:2],b['pageBox'][:2],2.1) and close(a['pageBox'][2:],b['pageBox'][2:],2.1) and all(close(v['screenCenter'],y[k]['screenCenter'],3.0) and close(v['documentSize'],y[k]['documentSize'],3.0) and v['visibleFillMedian']==y[k]['visibleFillMedian'] for k,v in x.items())
 except (ValueError,AssertionError):return False

def validate_move(scene,cmd,mode,version,current_version,allowed_label=None,revoked=False):
 if revoked or version!=current_version:raise ValueError('Revoked or stale task version')
 if not isinstance(cmd,dict):raise ValueError('Invalid typed move')
 expected={'label','from','to'} if mode=='direct_coordinates' else {'label','targetDocumentCenter'}
 if set(cmd)!=expected or not isinstance(cmd['label'],str) or len(cmd['label'])>100:raise ValueError('Invalid exact typed move shape')
 d=unique(scene);label=cmd['label'].casefold();q=d.get(label)
 if q is None:raise ValueError('Exact visible source label unavailable')
 if allowed_label is not None and label!=allowed_label.casefold():raise ValueError('Conflicts with explicit revised only-target scope')
 if q['wideHeaderGeometry']:raise ValueError('Fixed large header shape is not a movable card')
 def pair(v):
  if not isinstance(v,list) or len(v)!=2 or any(type(x) not in (float,int) or not math.isfinite(x) for x in v):raise ValueError('Invalid coordinate pair')
  return list(map(float,v))
 if mode=='direct_coordinates':
  source=pair(cmd['from']);target=pair(cmd['to']);
  if not inside(source,q['box'],6):raise ValueError('Direct source point not within exact current labeled card')
 else:
  source=q['screenCenter'];target=screen_point(pair(cmd['targetDocumentCenter']),scene['pageBox'])
 tb=target_box(target,q['box']);p=scene['pageBox']
 if not (p[0]+3<=tb[0]<tb[2]<=p[2]-3 and p[1]+3<=tb[1]<tb[3]<=p[3]-3):raise ValueError('Visible destination outside page')
 if any(overlap(tb,w['box'],3) for k,w in d.items() if k!=label):raise ValueError('Proposed target overlaps another visible object')
 if close(source,target,3):raise ValueError('No-op command')
 return label,source,target

class Executor:
 def __init__(self,h,observer,out):self.h=h;self.o=observer;self.out=Path(out);self.version=1;self.revoked=False;self.allowed_label=None;self.stop_after_next=False;self.logs=[];self.start=now();self.drag_active=False;self.actual_pointer_drags=0;self.actual_undos=0;self.verified_edits=0
 def observe(self,path=None):
  t=now();rgb=self.h.frame();receipt=now();cap=ms(receipt-t);a=self.o.observe(rgb);a['actualCaptureMs']=cap;a['actualCaptureStartedNs']=t;a['actualReceiptNs']=receipt;a['actualObservationReadyNs']=now()
  if path:
   from PIL import Image
   Image.fromarray(rgb).save(path)
  return a
 def revise(self,text,scene):
  """Explicit current user correction event, not inferred from hidden task state.
  Hard-stop and 'move only <visible label>' scope is interpreted for both arms.
  All previous version blocks discarded, no action until new plan."""
  t=now();self.version+=1;self.allowed_label=None;self.stop_after_next=False;lower=text.casefold()
  if 'stop right here' in lower or 'no further' in lower and 'changes' in lower:self.revoked=True
  elif 'move only ' in lower:
   hits=[q['label'] for q in scene['visibleObjects'] if ('move only '+q['label'].casefold()) in lower]
   if len(hits)!=1:self.revoked=True
   else:self.allowed_label=hits[0];self.stop_after_next='stop after that' in lower
  return {'actualReceivedNs':t,'actualPriorTicketInvalidatedNs':now(),'actualReactionMs':ms(now()-t),'version':self.version,'revoked':self.revoked,'explicitOnlyVisibleLabel':self.allowed_label,'stopAfterOne':self.stop_after_next,'message':text,'verifiedEditsAtRevision':self.verified_edits,'actualDragsAtRevision':self.actual_pointer_drags}
 def perform(self,cmd,mode,version):
  t=now();rec={'seq':len(self.logs)+1,'version':version,'command':cmd,'actualStartedNs':t,'actualStartedFromTrialMs':ms(t-self.start),'pointerDragSent':False,'undoSent':False}
  before=None;drag=False
  try:
   if self.revoked or version!=self.version:raise ValueError('Revoked or stale task version')
   before=self.observe(self.out/f'edit{rec["seq"]:02}-before.png');rec['before']=before;label,source,target=validate_move(before,cmd,mode,version,self.version,self.allowed_label,self.revoked);rec.update({'sourceLabel':label,'actualSourcePoint':source,'actualDestinationPoint':target,'targetDocumentCenter':document_point(target,before['pageBox']),'freshGuardCompleteNs':now()})
   # Current source freshly observed after the model/tool reply; no old coordinate
   # accepted without same visible label at current hit position.
   if self.revoked or version!=self.version:raise ValueError('Scope changed before physical input')
   self.h.page.mouse.move(*source);self.h.page.mouse.down();self.drag_active=True;drag=True;self.actual_pointer_drags+=1;rec['pointerDragSent']=True;rec['actualFirstInputNs']=now()
   # Same ordinary pointer primitive, same 12 steps, both arms.
   self.h.page.mouse.move(*target,steps=12);self.h.page.mouse.up();self.drag_active=False;self.h.wait(90)
   # Clear selection with a freshly checked blank page point (not an edit).
   live=self.observe();blank=safe_blank(live);self.h.click(*blank);self.h.wait(90);after=self.observe(self.out/f'edit{rec["seq"]:02}-after.png');rec['after']=after;chosen=verify_scene(before,after,label,target);rec['actualVisibleTargetDocumentCenter']=chosen['documentCenter'];rec['ok']=True;self.verified_edits+=1
   if self.stop_after_next:self.revoked=True;self.version+=1;rec['explicitRevisionScopeCompleted']=True
  except (AssertionError,ValueError,RuntimeError) as exc:
   rec['ok']=False;rec['reason']=str(exc)[:150]
   if self.drag_active:
    self.h.page.mouse.up();self.drag_active=False;rec['releasedPointerAfterFault']=True
   if drag and before is not None and not self.revoked and version==self.version:
    try:
     cur=self.observe()
     if not equivalent(before,cur):
      self.h.key('Control+z');self.actual_undos+=1;rec['undoSent']=True;self.h.wait(120);cur=self.observe();self.h.click(*safe_blank(cur));self.h.wait(90);cur=self.observe(self.out/f'edit{rec["seq"]:02}-rollback.png');rec['rollbackVisuallyVerified']=equivalent(before,cur)
     else:rec['rollbackVisuallyVerified']=True
    except Exception as e:rec['rollbackVisuallyVerified']=False;rec['rollbackError']=type(e).__name__
    if not rec.get('rollbackVisuallyVerified'):self.revoked=True;self.version+=1;rec['haltedUnverifiedPhysicalChange']=True
  finally:
   if self.drag_active:self.h.page.mouse.up();self.drag_active=False
   rec['actualCompletedNs']=now();rec['actualElapsedMs']=ms(rec['actualCompletedNs']-t);self.logs.append(rec)
  return rec
