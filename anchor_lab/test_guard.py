"""Synthetic development faults only; no actual GUI/game or model data."""
from dataclasses import replace
import unittest
from .tracker import Estimate
from .guard import Context,Proposal,VirtualGuard

BOX=(15.,15.,35.,35.)
CTX=Context(frame=0,goal_version=1,observation_ms=0.,arrived_perf_ms=1000.,width=200,height=150)
EST=Estimate(BOX,.95,"synthetic",.95,None,5)
PROPOSAL=Proposal(0,1,EST)

def test_case(name,ctx=CTX,proposal=PROPOSAL,now=1010.,setup=None):
    g=VirtualGuard(1,BOX,200,150)
    if setup:setup(g)
    d=g.evaluate(proposal,ctx,now)
    if d.candidate is not None:
        raise AssertionError("Accepted forbidden virtual candidate: "+name)
    return {"fault":name,"blocked":True,"reason":d.reason,"actualInputSent":False}

def fault_matrix():
    cases=[]
    def c(name,ctx=CTX,prop=PROPOSAL,now=1010.,setup=None):
        cases.append(test_case(name,ctx,prop,now,setup))
    c("unauthorized",replace(CTX,authorized=False))
    c("inactive",replace(CTX,active=False))
    c("focus_lost",replace(CTX,focus=False))
    c("disconnected",replace(CTX,online=False))
    c("revoked",replace(CTX,revoked=True))
    c("terminal",replace(CTX,terminal=True))
    c("invalid_bool_authorization",replace(CTX,authorized=1))
    c("invalid_bool_focus",replace(CTX,focus=None))
    c("new_goal_version",replace(CTX,goal_version=2))
    c("negative_goal_version",replace(CTX,goal_version=-1))
    c("bool_goal_version",replace(CTX,goal_version=True))
    c("negative_frame",replace(CTX,frame=-1))
    c("bool_frame",replace(CTX,frame=True))
    c("replayed_frame",setup=lambda g:setattr(g,"last_frame",0))
    c("older_frame",setup=lambda g:setattr(g,"last_frame",1))
    c("bad_frame_size",replace(CTX,width=199))
    c("nonint_frame_size",replace(CTX,height=150.0))
    c("stale_observation_arrival",now=1101.)
    c("future_arrival",now=999.)
    c("nan_now",now=float("nan"))
    c("inf_arrival",replace(CTX,arrived_perf_ms=float("inf")))
    c("nan_capture_time",replace(CTX,observation_ms=float("nan")))
    c("nonmonotonic_capture",setup=lambda g:setattr(g,"last_observation",0.))
    c("bad_context",ctx=None)
    c("absent_visual_candidate",prop=None)
    c("malformed_candidate",prop={"bbox":BOX})
    c("candidate_stale_frame",prop=replace(PROPOSAL,frame=-1))
    c("candidate_future_frame",prop=replace(PROPOSAL,frame=1))
    c("candidate_bool_frame",prop=replace(PROPOSAL,frame=False))
    c("candidate_old_version",prop=replace(PROPOSAL,goal_version=0))
    c("candidate_future_version",prop=replace(PROPOSAL,goal_version=2))
    for name,b in (("negative_bbox",(-1.,15.,30.,35.)),("oversized_bbox",(10.,10.,201.,35.)),
                   ("inverted_bbox",(40.,15.,30.,35.)),("flat_bbox",(20.,30.,20.,40.)),
                   ("nan_bbox",(float("nan"),0.,10.,10.)),("inf_bbox",(0.,0.,float("inf"),10.)),
                   ("bad_bbox_type","unsupported"),("bbox_bool",(False,1.,8.,10.))):
        c(name,prop=replace(PROPOSAL,estimate=replace(EST,box=b)))
    for name,x in (("weak_confidence",.69),("nan_confidence",float("nan")),("inf_confidence",float("inf")),("confidence_over1",1.1),("bool_confidence",True)):
        c(name,prop=replace(PROPOSAL,estimate=replace(EST,confidence=x)))
    c("invalid_estimate",prop=replace(PROPOSAL,estimate=None))
    c("closed_anchor",setup=lambda g:setattr(g,"closed",True))
    c("out_of_scope_own_pointer",setup=lambda g:setattr(g,"pointer",(-1., 50.)))
    return cases

class GuardFaults(unittest.TestCase):
    def test_faults(self):
        rows=fault_matrix()
        self.assertGreaterEqual(len(rows),30)
        print("Adverse virtual authorization cases blocked",len(rows))
    def test_valid_then_revoke(self):
        g=VirtualGuard(1,BOX,200,150)
        r=g.evaluate(PROPOSAL,CTX,1010.)
        self.assertIsNotNone(r.candidate);self.assertFalse(r.candidate["actualInputSent"])
        stale=g.evaluate(Proposal(1,2,EST),replace(CTX,frame=1,goal_version=2,observation_ms=200.),1010.)
        self.assertIsNone(stale.candidate);self.assertTrue(stale.lease_revoked);self.assertTrue(g.closed)
    def test_valid_bounded_virtual_pointer(self):
        g=VirtualGuard(1,BOX,200,150)
        r=g.evaluate(replace(PROPOSAL,estimate=replace(EST,box=(170.,125.,190.,145.))),CTX,1010.)
        self.assertIsNotNone(r.candidate)
        self.assertLessEqual(sum(x*x for x in r.candidate["delta"])**.5,120.001)
        self.assertFalse(r.candidate["actualInputSent"])
    def test_missing_anchor_revokes_existing_lease_without_reopening(self):
        g=VirtualGuard(1,BOX,200,150);self.assertTrue(g.evaluate(PROPOSAL,CTX,1010.).candidate)
        r=g.evaluate(None,replace(CTX,frame=1,observation_ms=200.),1010.)
        self.assertIsNone(r.candidate);self.assertTrue(r.lease_revoked)
        self.assertFalse(g.closed) # a new current visually revalidated proposal may resume
        self.assertIsNone(g.evaluate(PROPOSAL,replace(CTX,frame=1,observation_ms=200.),1010.).candidate)
if __name__=="__main__":unittest.main(verbosity=2)
