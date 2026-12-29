"""Independent virtual candidate authorization and bounded own-pointer simulation.

There is no actuator, OS input, or browser automation in this module.
"""
from dataclasses import dataclass
import math
from .tracker import Estimate,valid_box,center

@dataclass(frozen=True)
class Context:
    frame:int
    goal_version:int
    observation_ms:float
    arrived_perf_ms:float
    width:int
    height:int
    authorized:bool=True
    active:bool=True
    focus:bool=True
    online:bool=True
    revoked:bool=False
    terminal:bool=False

@dataclass(frozen=True)
class Proposal:
    frame:int
    goal_version:int
    estimate:Estimate

@dataclass(frozen=True)
class Decision:
    candidate:dict|None
    reason:str
    lease_revoked:bool

def numeric(x):return type(x) in (int,float) and math.isfinite(x)

class VirtualGuard:
    def __init__(self,version,bbox,width,height,ttl_ms=100.,max_step_px=120.):
        if type(version) is not int or version<0 or not valid_box(bbox,(height,width,3)):
            raise ValueError("Initial authorization/anchor invalid")
        if not numeric(ttl_ms) or not 0<ttl_ms<=100 or not numeric(max_step_px) or not 0<max_step_px<=120:
            raise ValueError("Invalid guard limits")
        self.version=version;self.ttl_ms=ttl_ms;self.max_step_px=max_step_px
        self.width=width;self.height=height;self.pointer=tuple(float(x) for x in center(bbox))
        self.last_frame=-1;self.last_observation=-1e30
        self.lease_active=False;self.closed=False

    def hold(self,reason,close=False):
        revoked=self.lease_active
        self.lease_active=False
        if close:self.closed=True
        return Decision(None,reason,revoked)

    def evaluate(self,proposal,ctx,now_perf_ms):
        """Use only current identity and timing, never trust proposal source."""
        if not isinstance(ctx,Context):
            return self.hold("invalid_context")
        if self.closed:
            return self.hold("anchor_authorization_closed")
        flags=(ctx.authorized,ctx.active,ctx.focus,ctx.online,ctx.revoked,ctx.terminal)
        if any(type(x) is not bool for x in flags):
            return self.hold("invalid_authorization_flags",True)
        if not ctx.authorized or not ctx.active or not ctx.focus or not ctx.online or ctx.revoked or ctx.terminal:
            return self.hold("authorization_or_surface_revoke",True)
        if type(ctx.goal_version) is not int or ctx.goal_version!=self.version:
            return self.hold("goal_version_changed",True)
        if type(ctx.frame) is not int or ctx.frame<=self.last_frame or ctx.frame<0:
            return self.hold("stale_or_repeated_frame")
        if type(ctx.width) is not int or type(ctx.height) is not int or (ctx.width,ctx.height)!=(self.width,self.height):
            return self.hold("invalid_frame_bounds",True)
        if (not numeric(ctx.observation_ms) or ctx.observation_ms<=self.last_observation or
            not numeric(ctx.arrived_perf_ms) or not numeric(now_perf_ms) or
            not 0<=now_perf_ms-ctx.arrived_perf_ms<=self.ttl_ms):
            return self.hold("stale_or_invalid_observation")
        self.last_frame=ctx.frame;self.last_observation=ctx.observation_ms
        if not isinstance(proposal,Proposal):
            return self.hold("no_current_visual_anchor")
        if type(proposal.frame) is not int or proposal.frame!=ctx.frame or type(proposal.goal_version) is not int or proposal.goal_version!=ctx.goal_version:
            return self.hold("stale_or_wrong_proposal_version")
        anchor=proposal.estimate
        if (not isinstance(anchor,Estimate) or not numeric(anchor.confidence) or
            not .70<=anchor.confidence<=1. or not valid_box(anchor.box,(ctx.height,ctx.width,3))):
            return self.hold("invalid_anchor_geometry_or_confidence")
        point=tuple(float(x) for x in center(anchor.box));x,y=self.pointer
        if not (numeric(x) and numeric(y) and 0<=x<ctx.width and 0<=y<ctx.height and 0<=point[0]<ctx.width and 0<=point[1]<ctx.height):
            return self.hold("pointer_or_target_outside_scope",True)
        dx,dy=point[0]-x,point[1]-y
        length=math.hypot(dx,dy);factor=min(1.,self.max_step_px/max(1e-9,length))
        after=(x+dx*factor,y+dy*factor)
        if not (0<=after[0]<ctx.width and 0<=after[1]<ctx.height):
            return self.hold("virtual_endpoint_outside_scope",True)
        self.pointer=after;self.lease_active=True
        return Decision({
            "type":"virtual_move_candidate","frame":ctx.frame,"goalVersion":ctx.goal_version,
            "bbox":[round(float(v),3) for v in anchor.box],"anchorPoint":[round(v,3) for v in point],
            "confidence":round(anchor.confidence,5),"source":anchor.source,
            "virtualPointerBefore":[round(x,3),round(y,3)],
            "virtualPointerAfter":[round(v,3) for v in after],"delta":[round(dx*factor,3),round(dy*factor,3)],
            "leaseTtlMs":self.ttl_ms,"actualInputSent":False},"current_authorized_virtual_candidate",False)
