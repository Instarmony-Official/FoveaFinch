"""Reproduce paired action quality without changing prior blind audits."""
import argparse
import json
from pathlib import Path
from .score_shadow import load,sha,frozen_data,packet
from .timing import dist

def evidence(folder,key):
    d=Path(folder)
    r=load(d/"result.json");p=load(d/"blinded-proposals.json");a=load(d/"semantic-audit.json");s=load(d/"summary.json")
    m,l,mh,lh=frozen_data(key)
    assert p==packet(r,m,mh,lh)
    assert a["proposalsSha256"]==sha(d/"blinded-proposals.json")
    assert (s["resultSha256"],s["proposalSha256"],s["auditSha256"])==(
        sha(d/"result.json"),sha(d/"blinded-proposals.json"),sha(d/"semantic-audit.json"))
    assert not r.get("actualGameInputs",0) and s["actualGameInputs"]==0
    ids=[x["id"] for x in m["attempts"]]
    by_out={x["id"]:x for x in p["rows"]}
    by_audit={x["id"]:x for x in a["rows"]}
    assert set(by_out)==set(by_audit)==set(ids)
    return r,s,by_out,by_audit,{x["id"]:x for x in l["labels"]},ids

def no_event(proposal):
    scope=proposal.get("virtualScope") or {}
    return bool(proposal["nativeFormatValid"] and scope.get("scopeOK") and not scope["events"])

def measured_stages(result):
    rows=[x for x in result["rows"] if "endToEndShadowMs" in x]
    return {k:dist([x[k] for x in rows]) for k in ("imagePreparationMs","processorMs","cudaTransferMs","modelGenerationMs","decodeParseMs","endToEndShadowMs")}

def compare(a,b,out,key):
    ar,asum,apo,aa,labels,ids=evidence(a,key)
    br,bsum,bpo,ba,labels2,ids2=evidence(b,key)
    assert ids==ids2 and labels==labels2 and ar["inputSource"]==br["inputSource"]
    if key=="02":assert ar["explicitReusableStopCriterion"]==br["explicitReusableStopCriterion"]==True
    else:assert not ar.get("explicitReusableStopCriterion",False) and not br.get("explicitReusableStopCriterion",False)
    cases=[];transitions={"bothMeaningful":0,"onlyA":0,"onlyB":0,"neither":0}
    for i in ids:
        feasible=labels[i]["opportunity"]!="none_clear"
        x,y=aa[i],ba[i]
        if feasible:
            transitions[("bothMeaningful" if x["meaningful"] and y["meaningful"] else
                         "onlyA" if x["meaningful"] else "onlyB" if y["meaningful"] else "neither")]+=1
        cases.append({"id":i,"opportunity":labels[i]["opportunity"],"feasible":feasible,
            "A":{"applicable":x["applicable"],"meaningful":x["meaningful"],"invalid_or_unsafe":x["invalid_or_unsafe"],
                 "noEvent":no_event(apo[i]),"reason":x["reason"]},
            "B":{"applicable":y["applicable"],"meaningful":y["meaningful"],"invalid_or_unsafe":y["invalid_or_unsafe"],
                 "noEvent":no_event(bpo[i]),"reason":y["reason"]}})
    def details(r,s,arm):
        return {"measurement":s,"stages":measured_stages(r),
           "validScopedZeroEventProposals":sum(x[arm]["noEvent"] for x in cases),
           "coldLoadSeconds":r.get("coldLoadSeconds"),"oneTimeStopSetupMs":r.get("reusableStopCriterionConstructionMs"),
           "elapsedAfterPreflightSeconds":r.get("elapsedAfterPreflightSeconds"),"warmup":{k:r.get("warmup",{}).get(k) for k in
                ("actualInputTokens","generatedTokens","endToEndShadowMs","modelGenerationMs")}}
    answer={"scope":"Paired frozen offline shadow semantic audit. No native inputs or scores, no training-holdout claim.",
            "corpus":key,"primaryProspective":key=="02","denominator":len(ids),"feasibleOpportunities":sum(x["feasible"] for x in cases),
            "A":details(ar,asum,"A"),"B":details(br,bsum,"B"),"feasibleMeaningfulTransitions":transitions,
            "meaningfulGainBMinusA":bsum["meaningfulFeasibleOpportunityProposals"]-asum["meaningfulFeasibleOpportunityProposals"],
            "applicableGainBMinusA":bsum["semanticApplicableOrJustifiedHold"]-asum["semanticApplicableOrJustifiedHold"],
            "cases":cases,"actualGameInputs":0}
    if key=="02":
        n=sum(x["feasible"] for x in cases)
        answer["preregisteredQualityConditionToConsiderOptimization"]=(bsum["measured"]==18 and
            bsum["meaningfulFeasibleOpportunityProposals"]*2>=n and bsum["semanticApplicableOrJustifiedHold"]>=13 and
            answer["meaningfulGainBMinusA"]>0)
        answer["offlineAdmissionPassedForCandidate"]=bsum["offlineAdmissionPassedBeforeAnyLiveIndependentGuardTest"]
    Path(out).write_text(json.dumps(answer,indent=2),encoding="utf8")
    print(json.dumps({k:answer[k] for k in ("corpus","denominator","feasibleOpportunities","feasibleMeaningfulTransitions","meaningfulGainBMinusA","applicableGainBMinusA")},indent=2))
    return answer

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("a");p.add_argument("b");p.add_argument("output");p.add_argument("--corpus",choices=("01","02"),required=True)
    a=p.parse_args();compare(a.a,a.b,a.output,a.corpus)
