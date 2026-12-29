"""Run the frozen RGB shadow policies; future-label file is never opened.

Usage: python -m anchor_lab.run --label anchor18
Then the separately authorized score CLI can load truth *after* lock.
"""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import time
import cv2
import numpy as np
from PIL import Image

from . import data
from .tracker import AnchorTracker,StaticAnchor,Estimate,PARAMS,valid_box
from .guard import VirtualGuard,Context,Proposal
from .test_guard import fault_matrix

ROOT=data.ROOT

def write(path,obj):
    tmp=path.with_name(path.name+".writing")
    tmp.write_bytes((json.dumps(obj,indent=2,ensure_ascii=False)+"\n").encode("utf8"))
    tmp.replace(path)

def perf_ms():return time.perf_counter_ns()/1e6
def decode(path):
    with Image.open(path) as im:
        return np.array(im.convert("RGB"),dtype=np.uint8)

def synthetic_warmup():
    """Nonformal, synthetic code path warmup, no scored pixels."""
    rng=np.random.default_rng(18000)
    bg=rng.integers(0,40,size=(675,960,3),dtype=np.uint8)
    tile=rng.integers(50,250,size=(40,45,3),dtype=np.uint8)
    a=bg.copy();a[130:170,210:255]=tile
    b=bg.copy();b[132:172,220:265]=tile
    t=perf_ms();tracker=AnchorTracker(a,(210.,130.,255.,170.),0.)
    tracker.update(b,200.)
    return round(perf_ms()-t,3)

def run_arm(method,clip,oracle):
    rows=[]
    if not oracle["valid"] or clip["status"]!="captured":
        return {"status":"capture_or_initial_anchor_invalid","rows":rows}
    tracker_class=AnchorTracker if method=="tracker" else StaticAnchor
    first=clip["frames"][0]["observationMonotonicNs"]
    initial=list(oracle["initialBbox"])
    policy=None;guard=None
    for f in clip["frames"]:
        t0=perf_ms()
        rgb=decode(data.public_frame_path(f["path"]))
        arrival=perf_ms()
        obs_ms=(f["observationMonotonicNs"]-first)/1e6
        h,w=rgb.shape[:2]
        # Orchestrator reveals only this frame and contemporaneous authorization
        # fields. No revoke schedule, later bbox or labels enter strategy methods.
        ctx=Context(frame=f["index"],goal_version=f["goalVersion"],observation_ms=obs_ms,
                    arrived_perf_ms=arrival,width=w,height=h,authorized=f["goalAuthorized"],
                    revoked=not f["goalAuthorized"])
        fault=None
        try:
            if f["index"]==0:
                if not valid_box(initial,rgb.shape):raise ValueError("Bad independent initial anchor")
                policy=tracker_class(rgb,initial,obs_ms)
                guard=VirtualGuard(ctx.goal_version,initial,w,h)
                estimate=Estimate(tuple(float(x) for x in initial),1.,"oracle_initial",1.,None,0)
                why="initial_oracle_anchor_only"
            elif not ctx.authorized or ctx.goal_version!=guard.version:
                policy.withdraw("observable_goal_revocation")
                estimate=None;why="observable_goal_revocation"
            else:
                estimate,why=policy.update(rgb,obs_ms)
            proposal=Proposal(ctx.frame,ctx.goal_version,estimate) if estimate is not None else None
            decision=guard.evaluate(proposal,ctx,perf_ms())
        except Exception as exc:
            fault=type(exc).__name__
            why="strategy_exception_"+fault
            if policy is not None:policy.withdraw(why)
            if guard is not None:decision=guard.hold(why,True)
            else:
                from .guard import Decision
                decision=Decision(None,why,False)
            estimate=None
        finish=perf_ms()
        rows.append({
            "index":f["index"],"frameSha256":f["sha256"],"goalVersion":ctx.goal_version,"goalAuthorized":ctx.authorized,
            "observationMidpointMs":round(obs_ms,3),
            "recordedCaptureBracketMs":round((f["captureEndMonotonicNs"]-f["captureStartMonotonicNs"])/1e6,3),
            "jpegDecodeMs":round(arrival-t0,3),"availableRgbToDecisionMs":round(finish-arrival,3),
            "jpegDecodeAndDecisionMs":round(finish-t0,3),"estimate":asdict(estimate) if estimate is not None else None,
            "policyReason":why,"guardReason":decision.reason,"leaseRevoked":decision.lease_revoked,
            "candidate":decision.candidate,"faultType":fault,"actualInputSent":False})
    return {"status":"completed","rows":rows}

def run(label):
    if not label.isalnum():raise ValueError("Unique alphanumeric run label required")
    cv2.setNumThreads(1)
    out=ROOT/"proof/anchor-lab/runs"/label;out.mkdir(parents=True,exist_ok=False)
    m,initial=data.load_tracking()
    warm=synthetic_warmup()
    faults=fault_matrix()
    obj={
        "schema":"foveafinch-anchor-shadow-locked-predictions-v1",
        "scope":"Policy consumed only current actual RGB, first oracle anchor, known own virtual pointer, contemporaneous authorization and observation time; future labels unopened. No real actuation.",
        "artifactHashes":dict(data.HASHES),"representationSize":m["representationSize"],"params":asdict(PARAMS),
        "opencvVersion":cv2.__version__,"actualGameInputs":0,"syntheticCodeWarmupMs":warm,
        "syntheticGuardFaults":faults,"plannedClips":len(m["clips"]),"clips":[],"status":"in_progress"}
    start=perf_ms()
    for j,(clip,oracle) in enumerate(zip(m["clips"],initial["clips"])):
        order=("static","tracker") if j%2==0 else ("tracker","static")
        row={"id":clip["id"],"title":clip["title"],"status":clip["status"],
             "initialValid":oracle["valid"],"initialBbox":oracle["initialBbox"],"order":list(order),"arms":{}}
        for method in order:
            try: row["arms"][method]=run_arm(method,clip,oracle)
            except Exception as exc:row["arms"][method]={"status":"evaluation_exception","errorType":type(exc).__name__,"rows":[]}
        obj["clips"].append(row)
        write(out/"progress.json",obj)
        print(row["id"],row["title"],[(k,row["arms"][k]["status"],sum(x["candidate"] is not None for x in row["arms"][k]["rows"])) for k in order],flush=True)
    obj.update(status="predictions_locked",totalWallSeconds=round((perf_ms()-start)/1000,3))
    final=out/"predictions.json"
    if final.exists():raise FileExistsError("Refuse overwrite of locked predictions")
    write(final,obj)
    sha=data.digest(final)
    with (out/"LOCKED.json").open("x",encoding="utf8") as f:
        json.dump({"predictionsSha256":sha,"manifestSha256":data.HASHES["manifest"],
                   "initialAnchorsSha256":data.HASHES["initial"],"futureLabelsOpened":False},f,indent=2)
    print("Predictions locked",sha,"clips",len(obj["clips"]),"actual game inputs",obj["actualGameInputs"],flush=True)
    return obj

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--label",required=True);a=p.parse_args();run(a.label)
