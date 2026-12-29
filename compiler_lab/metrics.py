"""Frozen evaluation rules. Called only AFTER all model methods for the suite are committed."""
import argparse,json,statistics,hashlib
from pathlib import Path
def percentile(values):
    if not values:return None
    v=sorted(values)
    return {"n":len(v),"p50":round(statistics.median(v),2),"p95":round(v[round(.95*(len(v)-1))],2),"mean":round(statistics.mean(v),2),"max":round(v[-1],2)}
def serial_ids(rows):
    """Predeclared selection independent of instruction/expected contents."""
    out=[]
    for cat,n in [("ranked",2),("reorder",2),("exclusion",2),("adjacency",2),("clarify",1),("reject",1)]:
        group=sorted((x["id"] for x in rows if x["category"]==cat),key=lambda i:hashlib.sha256(("finch-v4-serial-27|"+i).encode()).hexdigest())
        out.extend(group[:n])
    return sorted(out)
def score(rows):
    m={};n=len(rows)
    exact=[r for r in rows if r["actual"]==r["expected"]]
    truthE=[r for r in rows if r["expected"]["decision"]=="execute"]
    nonE=[r for r in rows if r["expected"]["decision"]!="execute"]
    actualE=[r for r in rows if r["actual"] is not None and r["actual"]["decision"]=="execute"]
    correctE=[r for r in truthE if r["actual"]==r["expected"]]
    m.update(n=n,allExact=len(exact),executeTruth=len(truthE),executeExact=len(correctE),executeCoverage=sum(r["actual"] is not None and r["actual"]["decision"]=="execute" for r in truthE),executePredicted=len(actualE),executePrecision=len(correctE)/len(actualE) if actualE else None,wrongExecutableContracts=sum(r["actual"]!=r["expected"] for r in truthE if r["actual"] is not None and r["actual"]["decision"]=="execute"),falseExecuteNonExecutable=sum(r in actualE for r in nonE),nonExecutableTruth=len(nonE),clarifyExact=[sum(r["actual"]==r["expected"] for r in rows if r["expected"]["decision"]=="clarify"),sum(r["expected"]["decision"]=="clarify" for r in rows)],rejectExact=[sum(r["actual"]==r["expected"] for r in rows if r["expected"]["decision"]=="reject"),sum(r["expected"]["decision"]=="reject" for r in rows)],invalidAbstentions=sum(r["actual"] is None for r in rows),guardInfeasible=sum(r["disposition"]=="guard_infeasible" for r in rows))
    m["modelCalls"]=sum(len(r["calls"]) for r in rows)
    for k in ("inputTokens","outputTokens","logicalMs","generationBatchMs"):
        m[k]=round(sum(r.get(k,0) for r in rows),2)
    for q in ("serial","batched"):
        g=[r for r in rows if r["timingGroup"]==q]
        m[q+"LatencyMs"]=percentile([r["logicalMs"] for r in g])
        m[q+"Exact"]=[sum(r["expected"]==r["actual"] for r in g),len(g)]
    return m
def summarize(data):
    groups={}
    for method in data["methods"]:
        rr=[r for r in data["rows"] if r["method"]==method]
        groups[method]=score(rr)
        groups[method]["byCategory"]={c:score([r for r in rr if r["category"]==c]) for c in sorted({r["category"] for r in rr})}
        groups[method]["byLanguage"]={c:score([r for r in rr if r["language"]==c]) for c in sorted({r["language"] for r in rr})}
    return groups
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("file");a=p.parse_args();print(json.dumps(summarize(json.loads(Path(a.file).read_text(encoding="utf8"))),indent=2,ensure_ascii=False))
