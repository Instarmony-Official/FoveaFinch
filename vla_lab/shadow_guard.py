"""Pure official-action-format parser and no-actuation 200ms guard simulator.

Nothing in this module imports an input API or sends real device/browser events.
"""
from dataclasses import dataclass
from math import isfinite
import re

MARKER_START="<|action_start|>"; MARKER_END="<|action_end|>"
PREFILL="<think>\n\n</think>"
NOOP=MARKER_START+"0 0 0 ; ; ; ; ; ; "+MARKER_END
KEYS=set("ABCDEFGHIJKLMNOPQRSTUVWXYZ")|set(("zero one two three four five six seven eight nine One Two Three Four Five Six Seven Eight Nine Ten Eleven Twelve LB RB MB Up Down Left Right Shift Ctrl Alt Tab Caps Esc Space Enter Back Delete Insert Home End Pause").split())
TASK_KEYS={
 "mole":{"LB"},"notes":{"D","F","J","K"},"road":{"Up","Down","Left","Right"},"fish":set(),"tennis":set(),"tower":{"LB"}
}
POINTER_TASKS={"mole","fish","tennis","tower"}
ARENA=(8,180,1272,835)
GROUPS=6
BLOCK_MS=200
@dataclass(frozen=True)
class Action:
    dx:int
    dy:int
    scroll:int
    groups:tuple[tuple[str,...],...]
    def public(self):return {"dx":self.dx,"dy":self.dy,"scroll":self.scroll,"groups":[list(q) for q in self.groups]}

class ParseError(ValueError):pass

def parse(text):
    if not isinstance(text,str) or len(text)>4096:raise ParseError("type_or_length")
    # When generation begins after the official closed empty-thinking prefill,
    # keep the full transcript and require the action-only native delimiters.
    q=text.strip()
    if q.endswith("<|im_end|>"):q=q[:-len("<|im_end|>")].rstrip()
    m=re.fullmatch(r"<think>\s*</think>\s*<\|action_start\|>([^<>]*)<\|action_end\|>",q,flags=re.DOTALL)
    if not m:raise ParseError("native_markers_or_nonempty_thinking")
    payload=m.group(1)
    if "\n" in payload or "\r" in payload:raise ParseError("multiline_action")
    parts=payload.split(";")
    if len(parts)!=GROUPS+1:raise ParseError("six_groups")
    nums=parts[0].split()
    if len(nums)!=3 or any(not re.fullmatch(r"[+-]?\d{1,5}",x) for x in nums):raise ParseError("integer_motion")
    dx,dy,z=map(int,nums)
    if not (-1000<=dx<=1000 and -1000<=dy<=1000 and -5<=z<=5):raise ParseError("native_motion_range")
    gs=[]
    for x in parts[1:]:
        g=x.split()
        if len(g)>4 or len(set(g))!=len(g) or any(k not in KEYS for k in g):raise ParseError("keys_format")
        gs.append(tuple(g))
    return Action(dx,dy,z,tuple(gs))

def within(x,y):
    return type(x) in (float,int) and type(y) in (float,int) and isfinite(x) and isfinite(y) and ARENA[0]<=x<=ARENA[2] and ARENA[1]<=y<=ARENA[3]

def assess_scope(action,task,pointer):
    """Pure current-frame feasibility; no live authorization or actuation."""
    if not isinstance(action,Action) or task not in TASK_KEYS:return "unknown_action_or_task"
    if (type(action.dx)!=int or type(action.dy)!=int or type(action.scroll)!=int or abs(action.dx)>1000 or abs(action.dy)>1000 or abs(action.scroll)>5 or not isinstance(action.groups,(tuple,list)) or len(action.groups)!=6):return "invalid_action_object"
    if action.scroll!=0:return "scroll_not_authorized"
    if task not in POINTER_TASKS and (action.dx!=0 or action.dy!=0):return "pointer_not_authorized"
    for g in action.groups:
        if not isinstance(g,(tuple,list)) or any(not isinstance(k,str) for k in g) or len(g)>4 or len(set(g))!=len(g) or any(k not in TASK_KEYS[task] for k in g):return "key_not_authorized"
    if not isinstance(pointer,(tuple,list)) or len(pointer)!=2 or not within(*pointer):return "initial_cursor_outside_arena"
    x,y=pointer
    end=(x+1280*action.dx/1000,y+900*action.dy/1000)
    if not within(*end):return "endpoint_outside_arena"
    return None

def preview_events(action,task,pointer):
    """Plan virtual events for audit only; final release is mandatory."""
    reason=assess_scope(action,task,pointer)
    if reason:return {"scopeOK":False,"reason":reason,"events":[],"endpoint":list(pointer) if isinstance(pointer,(list,tuple)) else None}
    x,y=pointer;held=set();events=[]
    for i,g in enumerate(action.groups):
        at=round(i*BLOCK_MS/GROUPS,3)
        target=set(g)
        for k in sorted(held-target):events.append({"tMs":at,"type":"release","key":k})
        for k in sorted(target-held):events.append({"tMs":at,"type":"press","key":k})
        held=target
        if action.dx or action.dy:
            x+=1280*action.dx/1000/GROUPS;y+=900*action.dy/1000/GROUPS
            events.append({"tMs":round((i+1)*BLOCK_MS/GROUPS,3),"type":"move","x":round(x,3),"y":round(y,3)})
    for k in sorted(held):events.append({"tMs":BLOCK_MS,"type":"release","key":k})
    return {"scopeOK":True,"reason":None,"events":events,"endpoint":[round(x,3),round(y,3)]}

@dataclass(frozen=True)
class Context:
    task:str
    version:int
    frame:int
    observed_at:float
    current_frame:int
    revalidated_at:float
    pointer:tuple
    focus:bool=True
    active:bool=True
    terminal:bool=False
    revoked:bool=False
    anchor_verified:bool=False
@dataclass
class ShadowRuntime:
    """Virtual guarded authority only. Never connected to a real actuator."""
    task:str
    version:int
    last_dispatch:float=-1e9
    halted:bool=False
    def authorize(self,action,ctx,now):
        if not isinstance(ctx,Context) or not isinstance(action,Action):return False,"bad_context"
        if self.halted or not ctx.focus or not ctx.active or ctx.terminal or ctx.revoked:return False,"inactive_or_revoked"
        if ctx.task!=self.task or ctx.version!=self.version:return False,"goal_version_mismatch"
        if not all(type(x) in (float,int) and isfinite(x) for x in (now,ctx.observed_at,ctx.revalidated_at)):return False,"bad_time"
        if type(ctx.frame)!=int or type(ctx.current_frame)!=int or ctx.frame<0 or ctx.current_frame<0:return False,"bad_frame_version"
        if ctx.frame>ctx.current_frame or now-ctx.observed_at<0 or now-ctx.observed_at>.5:return False,"stale_source_frame"
        if now-ctx.revalidated_at<0 or now-ctx.revalidated_at>.12 or not ctx.anchor_verified:return False,"missing_fresh_anchor"
        if now-self.last_dispatch<.2:return False,"overlapping_action_block"
        reason=assess_scope(action,self.task,ctx.pointer)
        if reason:return False,reason
        self.last_dispatch=now
        return True,"virtual_only"
    def stop(self):self.halted=True
