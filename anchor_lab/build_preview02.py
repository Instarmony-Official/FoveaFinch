"""Build all-case offline evidence from locked Lab019 formal predictions only."""
import json
from . import data02

def main():
    root=data02.ROOT;d=root/"docs/anchor/results02/formal"
    pred=json.loads((d/"predictions.json").read_text("utf8"));score=json.loads((d/"summary.json").read_text("utf8"))
    assert score["predictionsSha256"]==data02.digest(d/"predictions.json")
    m,a=data02.load_tracking()
    assert [x["id"] for x in m["clips"]]==[x["id"] for x in pred["clips"]]==[x["id"] for x in score["clips"]]
    clips=[];examples={}
    for j,(c,init,raw,result) in enumerate(zip(m["clips"],a["clips"],pred["clips"],score["clips"])):
        frames=[]
        for f in c["frames"]:
            i=f["index"];truth=None if i==0 else result["arms"]["new_tracker"]["frames"][i-1]
            row={"index":i,"path":f["path"],"initialOracle":i==0,"authorized":f["goalAuthorized"],
                 "observedMs":round((f["observationMonotonicNs"]-c["frames"][0]["observationMonotonicNs"])/1e6,3),
                 "captureMs":round((f["captureEndMonotonicNs"]-f["captureStartMonotonicNs"])/1e6,3),
                 "truth":init["initialBbox"] if not truth else truth["truthBbox"],
                 "holdRequired":False if not truth else truth["holdRequired"],
                 "truthReason":"Independent initial oracle rect (unscored)" if not truth else truth["truthReason"],
                 "observedTags":[] if not truth else truth["observedFrameTags"]}
            for method in ("static","old_tracker","new_tracker"):
                q=raw["arms"][method]["rows"][i];r=None if i==0 else result["arms"][method]["frames"][i-1]
                row[method]={"candidate":q["candidate"],"estimate":q["estimate"],"policyReason":q["policyReason"],
                    "guardReason":q["guardReason"],"latencyMs":q["availableRgbToDecisionMs"],
                    "localized":None if not r else r["localizationSuccess"],"correctHold":None if not r else r["correctHold"]}
            if i>0:
                if not row["old_tracker"]["localized"] and row["new_tracker"]["localized"]:
                    if "edge_partial" in row["observedTags"] and "edge" not in examples:examples["edge"]=[j,i]
                    if "motion_fast_unique" in row["observedTags"] and "fast" not in examples:examples["fast"]=[j,i]
                if row["holdRequired"] and row["new_tracker"]["candidate"] and "identityFailure" not in examples:
                    examples["identityFailure"]=[j,i]
            frames.append(row)
        clips.append({"id":c["id"],"title":c["title"],"stratum":result["stratum"],"frames":frames})
    view={"scope":"Actual full three-arm locked replay, own pointer virtual only","sha":score["predictionsSha256"],
          "metrics":score["methodSummaries"],"gate":score["gates"],"capture":score["actualCaptureBracketMsSeparate"],
          "clips":clips,"examples":examples}
    (d/"preview-data.js").write_bytes(("window.ANCHOR19_DATA="+json.dumps(view,separators=(",",":"),ensure_ascii=False)+";\n").encode("utf8"))
    print("All 24 exact formal clip overlays, disclosed example shortcuts",examples)
if __name__=="__main__":main()
