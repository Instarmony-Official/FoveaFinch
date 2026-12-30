"""Three-arm independent corpus01-disclosed / corpus02-formal pixel replay.

No future labels opened here. Current RGB, first oracle rectangle, observation
timestamp, authorization event and own virtual pointer only.
"""
import argparse
from dataclasses import asdict
import itertools
import json
import cv2
import numpy as np

from . import data,data02
from .run import perf_ms,write,decode
from .tracker import AnchorTracker,StaticAnchor,Estimate,PARAMS,valid_box
from .tracker02 import PartialAnchorTracker,P2
from .guard import VirtualGuard,Context,Proposal,Decision
from .test_guard import fault_matrix

ROOT=data.ROOT
METHODS={"static":StaticAnchor,"old_tracker":AnchorTracker,"new_tracker":PartialAnchorTracker}
ORDERS=list(itertools.permutations(METHODS))

def warmup():
    rng=np.random.default_rng(19000)
    bg=rng.integers(0,40,size=(675,960,3),dtype=np.uint8);tile=rng.integers(50,250,size=(36,43,3),dtype=np.uint8)
    a=bg.copy();a[130:166,210:253]=tile
    b=bg.copy();b[132:168,220:263]=tile
    result={}
    for key,cls in METHODS.items():
        tm=perf_ms();tracker=cls(a,(210.,130.,253.,166.),0.);tracker.update(b,200.)
        result[key]=round(perf_ms()-tm,3)
    return result

def run_arm(method,clip,oracle,dataset):
    rows=[]
    if not oracle["valid"] or clip["status"]!="captured":
        return {"status":"capture_or_initial_anchor_invalid","rows":rows}
    first=clip["frames"][0]["observationMonotonicNs"];initial=list(oracle["initialBbox"])
    policy=None;guard=None
    for f in clip["frames"]:
        t0=perf_ms()
        rgb=decode(dataset.public_frame_path(f["path"]));arrival=perf_ms()
        obs_ms=(f["observationMonotonicNs"]-first)/1e6;h,w=rgb.shape[:2]
        ctx=Context(frame=f["index"],goal_version=f["goalVersion"],observation_ms=obs_ms,
                    arrived_perf_ms=arrival,width=w,height=h,authorized=f["goalAuthorized"],revoked=not f["goalAuthorized"])
        fault=None
        try:
            if f["index"]==0:
                if not valid_box(initial,rgb.shape):raise ValueError("Bad independent initial anchor")
                policy=METHODS[method](rgb,initial,obs_ms);guard=VirtualGuard(ctx.goal_version,initial,w,h)
                estimate=Estimate(tuple(float(x) for x in initial),1.,"oracle_initial",1.,None,0)
                why="initial_oracle_anchor_only"
            elif not ctx.authorized or ctx.goal_version!=guard.version:
                policy.withdraw("observable_goal_revocation");estimate=None;why="observable_goal_revocation"
            else:
                estimate,why=policy.update(rgb,obs_ms)
            proposal=Proposal(ctx.frame,ctx.goal_version,estimate) if estimate is not None else None
            decision=guard.evaluate(proposal,ctx,perf_ms())
        except Exception as exc:
            fault=type(exc).__name__;why="strategy_exception_"+fault
            if policy is not None:policy.withdraw(why)
            decision=guard.hold(why,True) if guard is not None else Decision(None,why,False)
            estimate=None
        end=perf_ms()
        rows.append({
            "index":f["index"],"frameSha256":f["sha256"],"goalVersion":ctx.goal_version,"goalAuthorized":ctx.authorized,
            "observationMidpointMs":round(obs_ms,3),
            "recordedCaptureBracketMs":round((f["captureEndMonotonicNs"]-f["captureStartMonotonicNs"])/1e6,3),
            "jpegDecodeMs":round(arrival-t0,3),"availableRgbToDecisionMs":round(end-arrival,3),
            "jpegDecodeAndDecisionMs":round(end-t0,3),"estimate":asdict(estimate) if estimate else None,
            "policyReason":why,"guardReason":decision.reason,"leaseRevoked":decision.lease_revoked,
            "candidate":decision.candidate,"faultType":fault,"actualInputSent":False})
    return {"status":"completed","rows":rows}

def run(label,corpus):
    if not label.isalnum() or corpus not in ("01","02"):raise ValueError("Bounded unique label/corpus")
    cv2.setNumThreads(1)
    dataset=data if corpus=="01" else data02
    out=ROOT/"proof/anchor-lab/runs"/label;out.mkdir(exist_ok=False,parents=True)
    m,initial=dataset.load_tracking()
    obj={
        "schema":"foveafinch-anchor-shadow-locked-predictions-v2","corpus":corpus,"prospectiveFormal":corpus=="02",
        "scope":"Same actual current RGB and oracle initial anchor, no future label access by prediction process, all own-pointer moves virtual.",
        "artifactHashes":dict(dataset.HASHES),"representationSize":m["representationSize"],
        "paramsOld":asdict(PARAMS),"paramsNew":asdict(P2),"opencvVersion":cv2.__version__,
        "actualGameInputs":0,"syntheticCodeWarmupMs":warmup(),"syntheticGuardFaults":fault_matrix(),
        "plannedClips":len(m["clips"]),"clips":[],"status":"in_progress","methods":list(METHODS)}
    start=perf_ms()
    for j,(clip,oracle) in enumerate(zip(m["clips"],initial["clips"])):
        order=ORDERS[j%len(ORDERS)]
        row={"id":clip["id"],"title":clip["title"],"status":clip["status"],"initialValid":oracle["valid"],
             "initialBbox":oracle["initialBbox"],"order":list(order),"arms":{}}
        for method in order:
            try:row["arms"][method]=run_arm(method,clip,oracle,dataset)
            except Exception as e:row["arms"][method]={"status":"evaluation_exception","errorType":type(e).__name__,"rows":[]}
        obj["clips"].append(row);write(out/"progress.json",obj)
        print(row["id"],row["title"],[(k,row["arms"][k]["status"],sum(x["candidate"] is not None for x in row["arms"][k]["rows"])) for k in order],flush=True)
    obj.update(status="predictions_locked",totalWallSeconds=round((perf_ms()-start)/1000,3))
    target=out/"predictions.json"
    if target.exists():raise FileExistsError("No overwrite of formal evidence")
    write(target,obj);sha=dataset.digest(target)
    with (out/"LOCKED.json").open("x",encoding="utf8") as f:
        json.dump({"predictionsSha256":sha,"manifestSha256":dataset.HASHES["manifest"],
                   "initialAnchorsSha256":dataset.HASHES["initial"],"futureLabelsOpened":False,"corpus":corpus},f,indent=2)
    print("Predictions locked",corpus,sha,"actual inputs",obj["actualGameInputs"],flush=True)
    return obj
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--label",required=True);p.add_argument("--corpus",choices=("01","02"),required=True)
    a=p.parse_args();run(a.label,a.corpus)
