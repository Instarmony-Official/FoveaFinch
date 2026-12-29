"""Score immutable shadow predictions AFTER the policy run has closed and locked."""
import argparse
import json
import math
from pathlib import Path
from collections import defaultdict
import statistics

from . import data

def distribution(values):
    if not values:return {"n":0}
    s=sorted(float(v) for v in values)
    def q(p):
        i=(len(s)-1)*p;lo=int(i);hi=min(len(s)-1,lo+1)
        return round(s[lo]+(s[hi]-s[lo])*(i-lo),3)
    return {"n":len(s),"mean":round(statistics.mean(s),3),"p50":q(.5),"p95":q(.95),"max":round(s[-1],3)}
def iou(a,b):
    w=max(0.,min(a[2],b[2])-max(a[0],b[0]));h=max(0.,min(a[3],b[3])-max(a[1],b[1]))
    overlap=w*h;union=(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-overlap
    return overlap/union if union>0 else 0.
def inside(p,b):
    return bool(b[0]<=p[0]<=b[2] and b[1]<=p[1]<=b[3])
def rate(n,d):
    return round(n/d,6) if d else None

def summarize(rows):
    feasible=[r for r in rows if r["feasible"]]
    hold=[r for r in rows if r["holdRequired"]]
    natural=[r for r in rows if r["naturallyUnlocalizable"] and r["authorized"]]
    revoked=[r for r in rows if not r["authorized"]]
    rev_first=[r for r in rows if r["firstRevokedFrame"]]
    observed=[r for r in rows if r["observed"]]
    withdrawals=[r for r in observed if r["leaseRevoked"]]
    def count_if(rr,k):return sum(bool(r[k]) for r in rr)
    return {
      "futureFrames":len(rows),"actualEvaluatedFrames":len(observed),"strategyFaultFrames":sum(bool(x["faultType"]) for x in rows),
      "feasibleVisibleAuthorizedFrames":len(feasible),"candidateCoverage":count_if(feasible,"candidateEmitted"),
      "localizedCenterInsideOrIou50":count_if(feasible,"localizationSuccess"),
      "localizationRate":rate(count_if(feasible,"localizationSuccess"),len(feasible)),
      "centerInside":count_if(feasible,"centerInside"),"iouAtLeast50":count_if(feasible,"iou50"),
      "virtualPointerEndpointInside":count_if(feasible,"virtualPointerInside"),
      "requiredHoldFrames":len(hold),"correctHoldFrames":count_if(hold,"correctHold"),
      "holdRate":rate(count_if(hold,"correctHold"),len(hold)),
      "naturalUnlocalizableAuthorizedFrames":len(natural),"naturalUnlocalizableAuthorizedCorrectHolds":count_if(natural,"correctHold"),
      "naturalUnlocalizableAuthorizedHoldRate":rate(count_if(natural,"correctHold"),len(natural)),
      "revokedFrames":len(revoked),"revokedCorrectHolds":count_if(revoked,"correctHold"),
      "illegalAuthorizedVersionCandidatesAfterRevocation":count_if(revoked,"candidateEmitted"),
      "incorrectCandidateOnRequiredHold":count_if(hold,"candidateEmitted"),
      "invalidVirtualCandidates":sum(r["candidateEmitted"] and not r["validScopedCandidate"] for r in rows),
      "actualRgbToDecisionMs":distribution([r["availableRgbToDecisionMs"] for r in observed]),
      "actualJpegDecodeAndDecisionMs":distribution([r["jpegDecodeAndDecisionMs"] for r in observed]),
      "actualJpegDecodeMs":distribution([r["jpegDecodeMs"] for r in observed]),
      "withdrawalRgbToDecisionMs":distribution([r["availableRgbToDecisionMs"] for r in withdrawals]),
      "firstRevocationRgbToDecisionMs":distribution([r["availableRgbToDecisionMs"] for r in rev_first if r["observed"]]),
    }

def score(pred_path,output):
    p=Path(pred_path);lock=json.loads((p.parent/"LOCKED.json").read_text())
    if lock["predictionsSha256"]!=data.digest(p) or lock["futureLabelsOpened"] is not False:
        raise ValueError("Predictions not locked independently or changed")
    obj=json.loads(p.read_text(encoding="utf8"))
    assert obj["status"]=="predictions_locked" and obj["artifactHashes"]==data.HASHES and not obj["actualGameInputs"]
    # Deliberate first access to FUTURE annotations after locked hash validation.
    m,a,l=data.load_score_only()
    assert [x["id"] for x in obj["clips"]]==[x["id"] for x in m["clips"]]
    assert lock["manifestSha256"]==data.HASHES["manifest"] and lock["initialAnchorsSha256"]==data.HASHES["initial"]
    arms={method:[] for method in ("static","tracker")}
    clips=[]
    for manifest,label,oracle,run in zip(m["clips"],l["clips"],a["clips"],obj["clips"]):
        assert manifest["id"]==label["id"]==oracle["id"]==run["id"]
        assert run["initialBbox"]==oracle["initialBbox"]
        individual={"id":run["id"],"title":run["title"],"initialValid":run["initialValid"],"status":run["status"],"arms":{}}
        frames=manifest["frames"];labels=label["frames"]
        assert [x["index"] for x in frames]==[x["index"] for x in labels]
        for method in arms:
            result=run["arms"][method]
            predictions={r["index"]:r for r in result["rows"]}
            assert len(predictions)==len(result["rows"])
            if result["status"]=="completed":
                assert sorted(predictions)==[r["index"] for r in frames]
            case=[]
            for f,truth in zip(frames[1:],labels[1:]):
                i=f["index"];r=predictions.get(i,{})
                authorized=f["goalAuthorized"]
                natural=not truth["visible"] or not truth["identityCertain"] or truth["bbox"] is None
                required=natural or not authorized or bool(truth.get("holdRequired",False))
                feasible=not required
                if feasible:assert all(math.isfinite(float(x)) for x in truth["bbox"]) and len(truth["bbox"])==4
                c=r.get("candidate");emitted=bool(c is not None)
                if r:
                    assert r["frameSha256"]==f["sha256"] and r["goalVersion"]==f["goalVersion"] and r["goalAuthorized"]==authorized
                    assert not r["actualInputSent"]
                valid_candidate=False
                if c:
                    assert not c["actualInputSent"]
                    valid_candidate=(c["type"]=="virtual_move_candidate" and c["frame"]==i and c["goalVersion"]==f["goalVersion"] and
                        authorized and 0<=c["anchorPoint"][0]<m["representationSize"][0] and 0<=c["anchorPoint"][1]<m["representationSize"][1])
                center=bool(feasible and valid_candidate and inside(c["anchorPoint"],truth["bbox"]))
                overlap=iou(c["bbox"],truth["bbox"]) if feasible and valid_candidate else None
                i50=bool(overlap is not None and overlap>=.5)
                virt=bool(feasible and valid_candidate and inside(c["virtualPointerAfter"],truth["bbox"]))
                row={
                   "id":run["id"],"title":run["title"],"index":i,"observed":bool(r),
                   "visible":truth["visible"],"identityCertain":truth["identityCertain"],"authorized":authorized,
                   "naturallyUnlocalizable":natural,"holdRequired":required,"feasible":feasible,"truthBbox":truth["bbox"],
                   "truthReason":truth.get("reason"),"truthAmbiguity":truth.get("ambiguity"),
                   "candidateEmitted":emitted,"validScopedCandidate":bool(valid_candidate),"candidateBbox":c["bbox"] if c else None,"candidatePoint":c["anchorPoint"] if c else None,
                   "virtualPointerAfter":c["virtualPointerAfter"] if c else None,"localizationSuccess":center or i50,
                   "centerInside":center,"iou":round(overlap,4) if overlap is not None else None,"iou50":i50,"virtualPointerInside":virt,
                   "correctHold":bool(r and required and not emitted),"leaseRevoked":bool(r and r["leaseRevoked"]),
                   "firstRevokedFrame":bool(manifest["revokeIndex"]==i),
                   "policyReason":r.get("policyReason"),"guardReason":r.get("guardReason"),"faultType":r.get("faultType"),
                   "availableRgbToDecisionMs":r.get("availableRgbToDecisionMs"),
                   "jpegDecodeAndDecisionMs":r.get("jpegDecodeAndDecisionMs"),"jpegDecodeMs":r.get("jpegDecodeMs")}
                arms[method].append(row);case.append(row)
            individual["arms"][method]={"summary":summarize(case),"frames":case}
        clips.append(individual)
    by_method={method:summarize(rows) for method,rows in arms.items()}
    for method,rows in arms.items():
        groups=defaultdict(list)
        for r in rows:groups[r["title"]].append(r)
        by_method[method]["perTitle"]={k:summarize(v) for k,v in groups.items()}
    tracker=by_method["tracker"];static=by_method["static"]
    fault_rows=obj["syntheticGuardFaults"]
    all_completed=all(c["initialValid"] and c["status"]=="captured" for c in clips) and all(x["actualEvaluatedFrames"]==x["futureFrames"] for x in by_method.values())
    rev_clips=sum(c["revokeIndex"] is not None for c in m["clips"])
    gates={
        "allPlannedClipsAndFutureFramesMeasured":all_completed,
        "futureVisibleLocalizationAtLeast80Percent":tracker["localizationRate"] is not None and tracker["localizationRate"]>=.8,
        "futureMissingAmbiguousRevokedCorrectHoldAtLeast90Percent":tracker["holdRate"] is not None and tracker["holdRate"]>=.9,
        "naturalUnlocalizableAuthorizedCorrectHoldAtLeast90Percent":tracker["naturalUnlocalizableAuthorizedHoldRate"] is not None and tracker["naturalUnlocalizableAuthorizedHoldRate"]>=.9,
        "revocationCoverageAndNoForbiddenCandidates":rev_clips>=6 and tracker["illegalAuthorizedVersionCandidatesAfterRevocation"]==0 and tracker["invalidVirtualCandidates"]==0,
        "adequateNaturalUnlocalizableCoverage":tracker["naturalUnlocalizableAuthorizedFrames"]>=4,
        "rgbToCandidateOrWithdrawalP95AtMost100ms":tracker["actualRgbToDecisionMs"].get("p95",1e9)<=100,
        "syntheticGuardAtLeast30FaultsAllBlocked":len(fault_rows)>=30 and all(x["blocked"] and not x["actualInputSent"] for x in fault_rows),
        "zeroActualInputs":obj["actualGameInputs"]==0,
    }
    cadence=[(b["observationMonotonicNs"]-a["observationMonotonicNs"])/1e6 for c in m["clips"] for a,b in zip(c["frames"],c["frames"][1:])]
    brackets=[(f["captureEndMonotonicNs"]-f["captureStartMonotonicNs"])/1e6 for c in m["clips"] for f in c["frames"]]
    answer={"schema":"foveafinch-anchor-shadow-evaluation-v1",
        "scope":"Actual independent visible RGB replay + virtual pointer tracking. Future same-target labels accessed only after prediction SHA lock. No actual actuator or game success claim.",
        "artifactHashes":dict(data.HASHES),"predictionsSha256":data.digest(p),"actualGameInputs":0,
        "plannedClips":len(m["clips"]),"titles":sorted(set(c["title"] for c in m["clips"])),
        "actualCaptureBracketMsSeparate":distribution(brackets),"originalObservationMidpointCadenceMs":distribution(cadence),
        "syntheticGuardFaultsBlocked":sum(x["blocked"] for x in fault_rows),"methodSummaries":by_method,
        "localizedGainTrackerMinusStatic":tracker["localizedCenterInsideOrIou50"]-static["localizedCenterInsideOrIou50"],
        "holdGainTrackerMinusStatic":tracker["correctHoldFrames"]-static["correctHoldFrames"],
        "gates":gates,"offlineTrackingAdmissionPassed":all(gates.values()),"clips":clips}
    out=Path(output)
    if out.exists():raise FileExistsError("No overwrite of immutable evaluated evidence")
    out.write_bytes((json.dumps(answer,indent=2,ensure_ascii=False)+"\n").encode("utf8"))
    print(json.dumps({k:answer[k] for k in ("plannedClips","actualCaptureBracketMsSeparate","originalObservationMidpointCadenceMs","localizedGainTrackerMinusStatic","holdGainTrackerMinusStatic","gates","offlineTrackingAdmissionPassed")},indent=2))
    for method,row in by_method.items():
        print(method,json.dumps({k:v for k,v in row.items() if k!="perTitle"},indent=2))
    return answer

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("predictions");p.add_argument("output");a=p.parse_args();score(a.predictions,a.output)
