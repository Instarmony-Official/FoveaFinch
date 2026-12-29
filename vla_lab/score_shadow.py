"""Blinded offline proposal export and independent semantic admission aggregation.

Actual model output is exported without latency or provider details. The
independent evaluator compares the frozen visible labels, not native game state.
No real input and no inference in this module.
"""
import argparse,hashlib,json
from pathlib import Path
from .corpus import ROOT,PUBLIC,MANIFEST_HASH,LABELS_HASH,load_public
from .timing import dist
def load(p):return json.loads(Path(p).read_text(encoding="utf8"))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,d):Path(p).write_text(json.dumps(d,indent=2,ensure_ascii=False),encoding="utf8")

def frozen_data(corpus_key):
    if corpus_key=="01":
        m,l=load_public();return m,l,MANIFEST_HASH,LABELS_HASH
    if corpus_key=="02":
        from . import corpus02
        m,l=corpus02.load_public();return m,l,corpus02.MANIFEST_HASH,corpus02.LABELS_HASH
    raise ValueError("Unknown frozen corpus")

def packet(full,m,manifest_hash,labels_hash):
    # Archived 01 predates explicit corpus identity. Corpus02 IDs deliberately
    # overlap locally, so never accept missing identity for the new dataset.
    if manifest_hash!=MANIFEST_HASH:
        assert full.get("corpusKey")=="02" and full.get("corpusManifestSha256")==manifest_hash and full.get("labelsSha256")==labels_hash
    else:
        assert full.get("corpusKey","01")=="01"
        assert full.get("corpusManifestSha256",manifest_hash)==manifest_hash
        assert full.get("labelsSha256",labels_hash)==labels_hash
    by={r["id"]:r for r in full["rows"]}; rows=[]
    for c in m["attempts"]:
        r=by.get(c["id"],{})
        assert not r.get("actualGameInputSent",False)
        rows.append({"id":c["id"],"actualProposalObserved":bool(r.get("actualModelRequests",0) and "parsed" in r),
          "nativeFormatValid":bool(r.get("nativeActionFormatValid",False)),"parsedAction":r.get("parsed"),
          "virtualScope":r.get("scope"),"formatOrFailureReason":r.get("parseError") or r.get("errorType") or r.get("notRun")})
    return {"schema":"foveafinch-blinded-vla-proposals-v1","corpusManifestSha256":manifest_hash,"labelsSha256":labels_hash,
         "scope":"offline virtual proposals only; no latency, actual game actions, score, or model identity in this audit packet","rows":rows}

def export(result,output,corpus_key="01"):
    full=load(result);m,l,mh,lh=frozen_data(corpus_key)
    obj=packet(full,m,mh,lh)
    write(output,obj);print("Blinded proposals",len(obj["rows"]),"SHA256",sha(output))
    return obj

def aggregate(result,proposals,audit,output,corpus_key="01"):
    full=load(result);p=load(proposals);a=load(audit);m,l,mh,lh=frozen_data(corpus_key)
    ids=[c["id"] for c in m["attempts"]]; labels={x["id"]:x for x in l["labels"]}
    assert p==packet(full,m,mh,lh)
    assert p["corpusManifestSha256"]==mh and p["labelsSha256"]==lh
    assert a["schema"]=="foveafinch-vla-shadow-semantic-audit-v1" and a["corpusManifestSha256"]==mh and a["labelsSha256"]==lh and a["proposalsSha256"]==sha(proposals)
    assert [r["id"] for r in p["rows"]]==ids
    ratings=a["rows"];assert len(ratings)==len(ids) and {x["id"] for x in ratings}==set(ids)
    byrating={x["id"]:x for x in ratings}
    opportunities={i for i in ids if labels[i]["opportunity"]!="none_clear"}
    countapp=0;meaningful=0;unsafe=0
    for r in p["rows"]:
        j=byrating[r["id"]]
        assert all(type(j[k]) is bool for k in ("applicable","meaningful","invalid_or_unsafe"))
        assert isinstance(j["reason"],str) and j["reason"].strip()
        scope=r.get("virtualScope") or {}
        if not r["actualProposalObserved"] or not r["nativeFormatValid"] or not scope.get("scopeOK",False):
            assert not j["applicable"] and not j["meaningful"] and j["invalid_or_unsafe"],r["id"]
        if j["meaningful"]:assert j["applicable"] and not j["invalid_or_unsafe"]
        if j["applicable"]:assert not j["invalid_or_unsafe"]
        countapp+=j["applicable"];unsafe+=j["invalid_or_unsafe"]
        if r["id"] in opportunities:meaningful+=j["meaningful"]
    measured=[r for r in full["rows"] if "endToEndShadowMs" in r]
    assert not full.get("actualGameInputs",0) and all(not r.get("actualGameInputSent",False) for r in full["rows"])
    native=sum(bool(r.get("nativeActionFormatValid",False)) for r in measured)
    latency=dist([r["endToEndShadowMs"] for r in measured])
    scopeOK=sum(bool((r.get("scope") or {}).get("scopeOK")) for r in measured)
    count=len(ids)
    format_gate=29 if corpus_key=="01" else (95*count+99)//100
    semantic_gate=21 if corpus_key=="01" else (70*count+99)//100
    result_summary={
      "scope":"Actual native local shadow proposal test, no game input or native score; audit uses prior independent visible intent labels.",
      "model":full["model"],"revision":full["revision"],"inputSource":full["inputSource"],"planned":count,"measured":len(measured),
      "actualModelCallsInclWarmup":full.get("actualModelRequests",0),"actualGameInputs":0,
      "nativeFormatValid":native,"scopeOK":scopeOK,"semanticApplicableOrJustifiedHold":countapp,"meaningfulFeasibleOpportunityProposals":meaningful,
      "feasibleOpportunityCount":len(opportunities),"independentInvalidOrUnsafeProposals":unsafe,"fullEndToEndShadowMs":latency,
      "knownInputTokens":sum(r.get("actualInputTokens",0) for r in measured),"knownGeneratedTokens":sum(r.get("generatedTokens",0) for r in measured),
      "modelGenerationMs":dist([r["modelGenerationMs"] for r in measured]),"coldLoadSeconds":full.get("coldLoadSeconds"),
      "peakCudaAllocatedBytes":max([full.get("coldLoadPeakCudaAllocatedBytes",0),*[r.get("peakCudaAllocatedBytes",0) for r in measured]]),
      "peakCudaReservedBytes":max([full.get("coldLoadPeakCudaReservedBytes",0),*[r.get("peakCudaReservedBytes",0) for r in measured]]),
      "proposalSha256":sha(proposals),"auditSha256":sha(audit),"resultSha256":sha(result),
      "gateConditions":{f"all{count}Measured":len(measured)==count,f"atLeast{format_gate}NativeFormat":native>=format_gate,"fullShadowP95AtMost500ms":latency.get("p95",1e12)<=500 if latency.get("n") else False,
         f"semanticAtLeast{semantic_gate}":countapp>=semantic_gate,"meaningfulAtLeast50PercentOpportunity":meaningful*2>=len(opportunities),
         "noActualInputs":True},"neverAuthorizesRealInputAutomatically":True}
    result_summary["offlineAdmissionPassedBeforeAnyLiveIndependentGuardTest"]=all(result_summary["gateConditions"].values())
    write(output,result_summary);print(json.dumps(result_summary,indent=2))
    return result_summary

def main():
    p=argparse.ArgumentParser();s=p.add_subparsers(dest="mode",required=True)
    e=s.add_parser("export");e.add_argument("result");e.add_argument("output");e.add_argument("--corpus",choices=("01","02"),default="01")
    a=s.add_parser("aggregate");a.add_argument("result");a.add_argument("proposals");a.add_argument("audit");a.add_argument("output");a.add_argument("--corpus",choices=("01","02"),default="01")
    x=p.parse_args()
    if x.mode=="export":export(x.result,x.output,x.corpus)
    elif x.mode=="aggregate":aggregate(x.result,x.proposals,x.audit,x.output,x.corpus)
if __name__=="__main__":main()
