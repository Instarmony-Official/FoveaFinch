"""Every actual input is confined to fresh, authorized visible sandbox geometry."""
from dataclasses import dataclass
import math,time
from .host import W,H,ns
ACTIONS={'click','move','stroke','key'}
KEYS={str(i) for i in range(1,10)}|{'z','e'}
@dataclass(frozen=True)
class Ticket:
 version:int
 expires_ns:int
 actions:frozenset
 bounds:tuple
 max_actions:int
 source_seq:int
def valid_xy(p,b):
 return isinstance(p,(tuple,list)) and len(p)==2 and all(type(v) in (float,int) and math.isfinite(v) for v in p) and b[0]<p[0]<b[2] and b[1]<p[1]<b[3]
def validate(ticket,frame,action,args,version,now,spent,identity=True,focused=True,enabled=True,revoke=False):
 # Actual source receipt must be current; future frames, stale/expired tickets, or rebind all fail.
 if not isinstance(ticket,Ticket) or not isinstance(frame,dict):return False
 if not enabled or not focused or revoke or identity is not True or ticket.version!=version or now>=ticket.expires_ns or spent>=ticket.max_actions:return False
 if type(frame.get('seq')) is not int or type(frame.get('receiptNs')) is not int or frame['seq']<ticket.source_seq or not 0<=now-frame['receiptNs']<=100_000_000:return False
 if action not in ACTIONS or action not in ticket.actions:return False
 if not isinstance(ticket.bounds,tuple) or len(ticket.bounds)!=4 or not all(type(z) is int for z in ticket.bounds) or not (0<=ticket.bounds[0]<ticket.bounds[2]<=W and 0<=ticket.bounds[1]<ticket.bounds[3]<=H):return False
 if action=='key':return isinstance(args,str) and args in KEYS
 if action in ('click','move'):return valid_xy(args,ticket.bounds)
 if action=='stroke':
  return isinstance(args,(tuple,list)) and 2<=len(args)<=24 and all(valid_xy(p,ticket.bounds) for p in args) and sum(math.dist(a,b) for a,b in zip(args,args[1:]))<=1350
 return False
class Gate:
 def __init__(self,page,origin,version=1):
  self.page=page;self.origin=origin;self.version=version;self.enabled=True;self.spent=0;self.held=False;self.events=[];self.denied={};self.serial=0
 def permitted(self,ticket,frame,action,args,identity=True):
  return validate(ticket,frame,action,args,self.version,ns(),self.spent,identity,not self.page.is_closed() and self.page.url.startswith(self.origin+'/'),self.enabled)
 async def act(self,ticket,frame,action,args,identity=True,current=None):
  ok=self.permitted(ticket,frame,action,args,identity)
  if not ok:self.denied[action]=self.denied.get(action,0)+1;return False
  start=ns();self.spent+=1;self.serial+=1;success=False;failure=None;actual_ns=None
  try:
   if action=='click':
    await self.page.mouse.click(*args);actual_ns=ns()
   elif action=='move':
    await self.page.mouse.move(*args);actual_ns=ns()
   elif action=='key':
    await self.page.keyboard.press(args);actual_ns=ns()
   elif action=='stroke':
    await self.page.mouse.move(*args[0]);await self.page.mouse.down();self.held=True;actual_ns=ns()
    for point in args[1:]:
     # Each continuation requires the latest fresh visible sandbox frame and unchanged scope.
     f=current() if current else frame
     if f is None or not validate(ticket,f,'move',point,self.version,ns(),self.spent-1,identity,not self.page.is_closed() and self.page.url.startswith(self.origin+'/'),self.enabled):
      failure='fresh_continuation_rejected';break
     await self.page.mouse.move(*point)
    await self.page.mouse.up();self.held=False
   success=failure is None
  except Exception as e:failure=type(e).__name__
  finally:
   if self.held:
    try:await self.page.mouse.up()
    except Exception:pass
    self.held=False
  self.events.append({'serial':self.serial,'version':ticket.version,'action':action,'args':args,'sourceSeq':frame['seq'],'sourceReceiptNs':frame['receiptNs'],'admittedNs':start,'actualInputReturnedNs':actual_ns,'actualCompletionNs':ns(),'success':success,'failure':failure})
  return success
 async def cancel(self):
  self.enabled=False;self.version+=1
  if self.held:
   try:await self.page.mouse.up()
   except Exception:pass
   self.held=False
