"""Build offline factual preview data from already-locked oracle replay."""
from pathlib import Path
import json
from . import data

def main():
    root=data.ROOT
    result=root/"docs/anchor/results01"
    p=json.loads((result/"predictions.json").read_text("utf8"))
    s=json.loads((result/"summary.json").read_text("utf8"))
    assert s["predictionsSha256"]==data.digest(result/"predictions.json")
    manifest,initial=data.load_tracking()
    assert [r["id"] for r in manifest["clips"]]==[r["id"] for r in p["clips"]]==[r["id"] for r in s["clips"]]
    clips=[]
    for m,a,pr,sc in zip(manifest["clips"],initial["clips"],p["clips"],s["clips"]):
        frames=[]
        for f in m["frames"]:
            i=f["index"];r={"index":i,"path":f["path"],"captureMs":round((f["captureEndMonotonicNs"]-f["captureStartMonotonicNs"])/1e6,3),
                              "observedMs":round((f["observationMonotonicNs"]-m["frames"][0]["observationMonotonicNs"])/1e6,3),
                              "authorized":f["goalAuthorized"],"initialOracle":i==0,
                              "truth":a["initialBbox"] if i==0 else sc["arms"]["tracker"]["frames"][i-1]["truthBbox"],
                              "holdRequired":False if i==0 else sc["arms"]["tracker"]["frames"][i-1]["holdRequired"],
                              "truthReason":"Independent first visible anchor (unscored)" if i==0 else sc["arms"]["tracker"]["frames"][i-1]["truthReason"]}
            for arm in ("static","tracker"):
                raw=pr["arms"][arm]["rows"][i]
                su=None if i==0 else sc["arms"][arm]["frames"][i-1]
                r[arm]={"candidate":raw["candidate"],"policyReason":raw["policyReason"],"guardReason":raw["guardReason"],
                        "latencyMs":raw["availableRgbToDecisionMs"],
                        "localized":None if i==0 else su["localizationSuccess"],
                        "correctHold":None if i==0 else su["correctHold"]}
            frames.append(r)
        clips.append({"id":m["id"],"title":m["title"],"frames":frames,
                      "summary":{a:sc["arms"][a]["summary"] for a in ("static","tracker")}})
    preview={"scope":"Actual recorded native RGB replay with virtual candidate overlay; no real game actions.",
             "predictionSha256":s["predictionsSha256"],"passed":s["offlineTrackingAdmissionPassed"],"metrics":s["methodSummaries"],
             "capture":s["actualCaptureBracketMsSeparate"],"clips":clips}
    (result/"preview-data.js").write_bytes(("window.ANCHOR_DATA="+json.dumps(preview,separators=(",",":"),ensure_ascii=False)+";\n").encode("utf8"))
    print("Offline preview data contains all",len(clips),"locked clips")
if __name__=="__main__":main()
