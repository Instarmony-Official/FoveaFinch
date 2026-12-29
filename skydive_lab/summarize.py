"""Generate reproducible formal result tables from captured numeric and visible-only audit."""
import gzip,json,statistics
from pathlib import Path
from .collect import dist
ROOT=Path(__file__).resolve().parents[1]
P=ROOT/"docs/skydive/evidence"
def val(x):
    if x is None:return "—"
    if isinstance(x,(int,str)):return str(x).replace("|","/")
    if isinstance(x,float):return f"{x:.3f}"
    if isinstance(x,dict):return ", ".join(f"{k}={v}" for k,v in x.items())
    return str(x)
def main():
    m=json.loads((P/"manifest.json").read_text());a=json.loads((P/"native-audit.json").read_text())
    audits={r["id"]:r for r in a["rows"]}
    formal=[r for r in m["episodes"] if r["id"].startswith("formal-")]
    measured=[r for r in formal if r["status"]=="measured"]
    lines=["| Title / arm | Native visible terminal | Final progress | Peak | Native steps / misses | Dispatches | Actual calls | Known in / out tokens | First input s | Wall s | Received-frame→input p95 ms |","|---|---|---|---:|---|---:|---:|---|---:|---:|---:|"]
    for r in formal:
        o=audits.get(r["id"],{})
        if r["status"]!="measured":
            lines.append(f'| {r["case"]} / {r["mode"]} | {r["status"]} | — | — | — | — | — | — | — | — | — |')
            continue
        toks=f'{r["inputTokens"]} / {r["outputTokens"]}'+(" *" if r["unknownUsageReplies"] else "")
        cells=[r["case"]+" / "+r["mode"],o.get("nativeResult"),o.get("progress"),o.get("maxProgress"),f'{o.get("steps")} / {o.get("misses")}',r["actualDispatchedInputs"],r["actualModelCalls"],toks,r["firstInputSeconds"],r["observedElapsedSeconds"],r["screenReceiveToInputMs"]["p95"]]
        lines.append("| "+" | ".join(val(x) for x in cells)+" |")
    groups={}
    for mode in ("direct","persistent"):
        rs=[r for r in measured if r["mode"]==mode]
        models=[]
        for r in rs:
            raw=json.loads(gzip.decompress((P/r["id"]/"result.json.gz").read_bytes()))
            models.extend(q["response"]["elapsedMs"]/1000 for q in raw["modelReplies"])
        groups[mode]={
          "measured":len(rs),"passed":sum(audits.get(r["id"],{}).get("nativeResult","").lower().startswith("passed") for r in rs),
          "calls":sum(r["actualModelCalls"] for r in rs),"validReplies":sum(r["validModelReplies"] for r in rs),
          "lateReplies":sum(r["lateReplies"] for r in rs),"unknownUsage":sum(r["unknownUsageReplies"] for r in rs),
          "inputTokensKnown":sum(r["inputTokens"] for r in rs),"outputTokensKnown":sum(r["outputTokens"] for r in rs),
          "reasoningTokensReported":sum(r["reasoningTokensReported"] for r in rs),
          "wallSeconds":round(sum(r["observedElapsedSeconds"] for r in rs),3),
          "actualDispatchedInputs":sum(r["actualDispatchedInputs"] for r in rs),
          "inputsWhileModelInFlight":sum(r["inputsWhileModelInFlight"] for r in rs),
          "firstInputSecondsConditional":dist([r["firstInputSeconds"] for r in rs if r["firstInputSeconds"] is not None]),
          "noInputEpisodes":sum(r["firstInputSeconds"] is None for r in rs),"modelLatencySeconds":dist(models),
        }
    agg={"formalGroups":groups,"allActualRequestsInclProbeAndDevelopment":m["probeCalls"]+sum(r["actualModelCalls"] for r in m["episodes"] if r["status"]=="measured")}
    (P/"aggregate.json").write_text(json.dumps(agg,indent=2),encoding="utf8")
    table="\n".join(lines)
    (P/"formal-table.md").write_text(table+"\n\n* Known token totals only: one or more actual requests in this row did not return usage. Do not interpret unknown usage as zero charge. Native peak is video-observed and may differ from final reset; separately reported actual dispatched controls are not native counted steps.\n",encoding="utf8")
    print(json.dumps(agg,indent=2))
    print(table)
if __name__=="__main__":main()
