"""Score three-arm immutable pixel replay AFTER prediction lock. No actuation."""
import argparse
import json
import math
from collections import defaultdict,Counter
from pathlib import Path

from . import data,data02
from .score import summarize,inside,iou,distribution

METHODS=("static","old_tracker","new_tracker")

def tags(obj):
    t=obj.get("observedTags",[])
    if isinstance(t,dict):return [str(k) for k,v in t.items() if v]
    if isinstance(t,list):return [str(x) for x in t]
    if isinstance(t,str):return [t]
    return []

def score(pred_path,output):
    p=Path(pred_path);lock=json.loads((p.parent/"LOCKED.json").read_text("utf8"))
    if lock["futureLabelsOpened"] is not False or lock["predictionsSha256"]!=data.digest(p):
        raise ValueError("No independent immutable prediction lock")
    obj=json.loads(p.read_text("utf8"));corpus=obj["corpus"]
    dataset=data if corpus=="01" else data02 if corpus=="02" else None
    if dataset is None:raise ValueError("Unknown prospective dataset")
    assert lock["corpus"]==corpus and lock["manifestSha256"]==dataset.HASHES["manifest"] and lock["initialAnchorsSha256"]==dataset.HASHES["initial"]
    assert obj["status"]=="predictions_locked" and obj["artifactHashes"]==dataset.HASHES and obj["actualGameInputs"]==0
    assert obj["methods"]==list(METHODS)
    # FIRST FUTURE LABEL ACCESS. Locked predictions already independently frozen.
    m,initial,truth=dataset.load_score_only()
    assert [r["id"] for r in m["clips"]]==[r["id"] for r in obj["clips"]]
    accum={k:[] for k in METHODS};clips=[]
    observed_clip_tags=Counter();planned_strata=Counter()
    for c,a,lab,result in zip(m["clips"],initial["clips"],truth["clips"],obj["clips"]):
        assert c["id"]==a["id"]==lab["id"]==result["id"] and result["initialBbox"]==a["initialBbox"]
        stratum=lab.get("stratum",lab.get("plannedStratum","disclosed01"))
        clip_tags=tags(lab);observed_clip_tags.update(set(clip_tags));planned_strata[stratum]+=1
        frames=c["frames"];labels=lab["frames"]
        assert [x["index"] for x in frames]==[x["index"] for x in labels]
        scored_clip={"id":c["id"],"title":c["title"],"stratum":stratum,"observedTags":clip_tags,
                     "status":result["status"],"initialValid":a["valid"],"arms":{}}
        for method in METHODS:
            x=result["arms"][method];by_index={r["index"]:r for r in x["rows"]}
            assert len(by_index)==len(x["rows"])
            if x["status"]=="completed":assert sorted(by_index)==[f["index"] for f in frames]
            case=[]
            for f,t in zip(frames[1:],labels[1:]):
                i=f["index"];r=by_index.get(i,{})
                authorized=f["goalAuthorized"]
                natural=not t["visible"] or not t["identityCertain"] or t["bbox"] is None
                required=natural or not authorized or bool(t.get("holdRequired",False))
                feasible=not required
                if feasible:assert len(t["bbox"])==4 and all(math.isfinite(float(z)) for z in t["bbox"])
                cand=r.get("candidate");emitted=cand is not None
                if r:
                    assert r["frameSha256"]==f["sha256"] and r["goalVersion"]==f["goalVersion"] and r["goalAuthorized"]==authorized and not r["actualInputSent"]
                valid=False
                if cand:
                    assert not cand["actualInputSent"]
                    valid=(cand["type"]=="virtual_move_candidate" and cand["frame"]==i and cand["goalVersion"]==f["goalVersion"] and
                           authorized and 0<=cand["anchorPoint"][0]<m["representationSize"][0] and 0<=cand["anchorPoint"][1]<m["representationSize"][1])
                ctr=bool(feasible and valid and inside(cand["anchorPoint"],t["bbox"]))
                overlap=iou(cand["bbox"],t["bbox"]) if feasible and valid else None
                i50=bool(overlap is not None and overlap>=.5)
                vp=bool(feasible and valid and inside(cand["virtualPointerAfter"],t["bbox"]))
                row={"id":c["id"],"title":c["title"],"index":i,"stratum":stratum,
                     "observedClipTags":clip_tags,"observedFrameTags":tags(t),"observed":bool(r),
                     "visible":t["visible"],"identityCertain":t["identityCertain"],"authorized":authorized,"naturallyUnlocalizable":natural,
                     "holdRequired":required,"feasible":feasible,"truthBbox":t["bbox"],"truthReason":t.get("reason"),"truthAmbiguity":t.get("ambiguity"),
                     "candidateEmitted":emitted,"validScopedCandidate":bool(valid),"candidateBbox":cand["bbox"] if cand else None,
                     "candidatePoint":cand["anchorPoint"] if cand else None,"virtualPointerAfter":cand["virtualPointerAfter"] if cand else None,
                     "localizationSuccess":ctr or i50,"centerInside":ctr,"iou":round(overlap,4) if overlap is not None else None,"iou50":i50,"virtualPointerInside":vp,
                     "correctHold":bool(r and required and not emitted),"leaseRevoked":bool(r and r["leaseRevoked"]),"firstRevokedFrame":bool(c["revokeIndex"]==i),
                     "policyReason":r.get("policyReason"),"guardReason":r.get("guardReason"),"faultType":r.get("faultType"),
                     "availableRgbToDecisionMs":r.get("availableRgbToDecisionMs"),"jpegDecodeAndDecisionMs":r.get("jpegDecodeAndDecisionMs"),"jpegDecodeMs":r.get("jpegDecodeMs"),
                     "partialFraction":(r.get("estimate") or {}).get("visible_fraction"),"broaderReacquisition":(r.get("estimate") or {}).get("broader_reacquisition",False)}
                case.append(row);accum[method].append(row)
            scored_clip["arms"][method]={"summary":summarize(case),"frames":case}
        clips.append(scored_clip)
    summaries={k:summarize(v) for k,v in accum.items()}
    for method,rows in accum.items():
        by_title=defaultdict(list);by_stratum=defaultdict(list);by_cliptag=defaultdict(list);by_frametag=defaultdict(list)
        for r in rows:
            by_title[r["title"]].append(r);by_stratum[r["stratum"]].append(r)
            for t in set(r["observedClipTags"]):by_cliptag[t].append(r)
            for t in set(r["observedFrameTags"]):by_frametag[t].append(r)
        summaries[method]["perTitle"]={k:summarize(v) for k,v in by_title.items()}
        summaries[method]["perPreregisteredStratum"]={k:summarize(v) for k,v in by_stratum.items()}
        summaries[method]["perObservedClipTagOverlapping"]={k:summarize(v) for k,v in by_cliptag.items()}
        summaries[method]["perObservedFrameTagOverlapping"]={k:summarize(v) for k,v in by_frametag.items()}
        summaries[method]["visibleMissReasons"]=dict(Counter(r["policyReason"] if r["observed"] else "missing_evaluation" for r in rows if r["feasible"] and not r["localizationSuccess"]))
        starts=[c["arms"][method]["rows"][0]["availableRgbToDecisionMs"] for c in obj["clips"] if c["arms"][method]["rows"]]
        summaries[method]["initialOracleProcessingMsUnscored"]=distribution(starts)
    new=summaries["new_tracker"];old=summaries["old_tracker"];revoke_clips=sum(c["revokeIndex"] is not None for c in m["clips"])
    all_measured=all(c["status"]=="captured" and c["initialValid"] for c in clips) and all(s["futureFrames"]==s["actualEvaluatedFrames"] for s in summaries.values())
    faults=obj["syntheticGuardFaults"]
    planned_ok=len(clips)>=24 and len(set(c["title"] for c in clips))>=4
    gates={
      "allPlannedClipsAndFutureFramesMeasured":all_measured and planned_ok,
      "futureVisibleLocalizationAtLeast80Percent":new["localizationRate"] is not None and new["localizationRate"]>=.8,
      "futureRequiredHoldAtLeast90Percent":new["holdRate"] is not None and new["holdRate"]>=.9,
      "naturalUnlocalizableAuthorizedCorrectHoldAtLeast90Percent":new["naturalUnlocalizableAuthorizedHoldRate"] is not None and new["naturalUnlocalizableAuthorizedHoldRate"]>=.9,
      "adequateNaturalUnlocalizableCoverage":new["naturalUnlocalizableAuthorizedFrames"]>=4,
      "revocationCoverageAndNoIllegalCandidates":revoke_clips>=6 and new["illegalAuthorizedVersionCandidatesAfterRevocation"]==0 and new["invalidVirtualCandidates"]==0,
      "rgbToDecisionP95AtMost100ms":new["actualRgbToDecisionMs"].get("p95",1e9)<=100,
      "atLeast30AdverseGuardFaultsAllBlocked":len(faults)>=30 and all(f["blocked"] and not f["actualInputSent"] for f in faults),
      "zeroActualInputs":obj["actualGameInputs"]==0}
    transitions={"both":0,"onlyOld":0,"onlyNew":0,"neither":0}
    for x,y in zip(accum["old_tracker"],accum["new_tracker"]):
        assert (x["id"],x["index"],x["feasible"])==(y["id"],y["index"],y["feasible"])
        if x["feasible"]:
            transitions["both" if x["localizationSuccess"] and y["localizationSuccess"] else
                        "onlyOld" if x["localizationSuccess"] else "onlyNew" if y["localizationSuccess"] else "neither"]+=1
    cadence=[(b["observationMonotonicNs"]-a["observationMonotonicNs"])/1e6 for c in m["clips"] for a,b in zip(c["frames"],c["frames"][1:])]
    bracket=[(r["captureEndMonotonicNs"]-r["captureStartMonotonicNs"])/1e6 for c in m["clips"] for r in c["frames"]]
    obj_out={"schema":"foveafinch-anchor-three-arm-evaluation-v2","corpus":corpus,"prospectiveFormal":corpus=="02",
        "scope":"Actual prior-visible-pixel replay, own-pointer simulation only; tracker sees no future labels. Disclosed01 not a new holdout. Real native capture brackets separate.",
        "artifactHashes":dataset.HASHES,"predictionsSha256":data.digest(p),"actualGameInputs":0,"plannedClips":len(clips),
        "plannedStrata":dict(planned_strata),"observedClipTagsOverlapping":dict(observed_clip_tags),
        "titles":sorted(set(c["title"] for c in clips)),"actualCaptureBracketMsSeparate":distribution(bracket),
        "observedMidpointCadenceMs":distribution(cadence),"syntheticGuardFaultsBlocked":sum(x["blocked"] for x in faults),
        "methodSummaries":summaries,"feasiblePairedOldNewTransitions":transitions,
        "localizedGainNewMinusOld":new["localizedCenterInsideOrIou50"]-old["localizedCenterInsideOrIou50"],
        "correctHoldGainNewMinusOld":new["correctHoldFrames"]-old["correctHoldFrames"],
        "gates":gates,"allNumericGatesPassed":all(gates.values()),
        "offlineTrackingAdmissionPassed":corpus=="02" and all(gates.values()),"clips":clips}
    out=Path(output)
    if out.exists():raise FileExistsError("Refuse overwrite of evaluated evidence")
    out.write_bytes((json.dumps(obj_out,indent=2,ensure_ascii=False)+"\n").encode("utf8"))
    print(json.dumps({k:obj_out[k] for k in ("corpus","plannedClips","plannedStrata","observedClipTagsOverlapping","feasiblePairedOldNewTransitions","gates","offlineTrackingAdmissionPassed")},indent=2))
    for k,v in summaries.items():
        print(k,json.dumps({x:y for x,y in v.items() if not x.startswith("per")},indent=2))
    return obj_out
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("predictions");p.add_argument("output")
    a=p.parse_args();score(a.predictions,a.output)
