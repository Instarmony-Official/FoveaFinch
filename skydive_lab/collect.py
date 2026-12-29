"""Build a public replay bundle solely from sanitized recorded observations/actions."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import re
import shutil
import statistics
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
PUBLIC=ROOT/"docs/skydive/evidence"
PROOF=ROOT/"proof"
# Intentionally generic secret/schema guard. No user-specific private values in repo.
PRIVATE=re.compile(rb"(?i)(\bsk-[a-z0-9_-]{16,}\b|authorization\s*[:=]\s*bearer|\b(?:chatcmpl|req|request|trace)[-_][a-z0-9_-]{18,}\b|https?://(?:127\.0\.0\.1|localhost|10\.\d+\.\d+\.\d+)(?::\d+)?)")
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def guarded_bytes(path):
    data=path.read_bytes()
    if PRIVATE.search(data):raise ValueError("Potential private data in recorded artifact: "+path.name)
    return data
def write_json(path,val):
    raw=json.dumps(val,indent=2,ensure_ascii=False).encode("utf8")
    if PRIVATE.search(raw):raise ValueError("Potential private text in public summary")
    path.write_bytes(raw)
def q(values,n):
    if not values:return None
    v=sorted(values); idx=(len(v)-1)*n/100; lo=int(idx); hi=min(lo+1,len(v)-1)
    return round(v[lo]+(v[hi]-v[lo])*(idx-lo),3)
def dist(values):
    return {"n":len(values),"mean":round(statistics.mean(values),3) if values else None,"p50":q(values,50),"p95":q(values,95),"max":round(max(values),3) if values else None}

def episode(src,name,method):
    result_path=src/"result.json"
    if not result_path.is_file():return {"id":name,"status":"notRecorded"}
    dst=PUBLIC/name;dst.mkdir(exist_ok=True,parents=True)
    content=guarded_bytes(result_path); r=json.loads(content)
    (dst/"result.json.gz").write_bytes(gzip.compress(content,mtime=0))
    files={"result.json.gz":sha(dst/"result.json.gz")}
    # The full original raw videos and source 1280x900 screenshots remain in
    # proof; public request visuals are compressed from the actual saved frames.
    # Current formal model input JPEG = recorded RGB resized with Lanczos then
    # encoded quality 82, exactly as API module did. Older dev PNGs preserved.
    for f in sorted(src.glob("request-*.png")):
        if method=="initial-png":
            dest=dst/f.name;shutil.copyfile(f,dest)
        else:
            dest=dst/(f.stem+".jpg")
            Image.open(f).convert("RGB").resize((960,675),Image.Resampling.LANCZOS).save(dest,format="JPEG",quality=82)
        files[dest.name]=sha(dest)
    for f in sorted(src.glob("request-*-features.json")):
        dest=dst/f.name;dest.write_bytes(guarded_bytes(f));files[dest.name]=sha(dest)
    for n in ("rule.png","final.png","native-terminal.png","native-passed.png"):
        f=src/n
        if f.exists():
            dest=dst/n;shutil.copyfile(f,dest);files[n]=sha(dest)
    samples=[]
    for f in sorted(src.glob("sample-*.png")):
        dest=dst/(f.stem+".jpg")
        Image.open(f).convert("RGB").save(dest,format="JPEG",quality=68)
        files[dest.name]=sha(dest);samples.append(dest.name)
    videos=sorted((src/"video").glob("*.webm"))
    events=r["inputEvents"]; traces=r["observationTrace"]; replies=r["modelReplies"]
    return {"id":name,"case":r["case"],"mode":r["mode"],"method":method,"status":"measured",
      "rawResultSha256":hashlib.sha256(content).hexdigest(),"filesSha256":files,"sampleFiles":samples,
      "rawVideoSha256":[sha(v) for v in videos],"rawVideoBytes":[v.stat().st_size for v in videos],
      "nativeLimitSeconds":r["nativeLimitSeconds"],"registeredHarnessCapSeconds":r["registeredHarnessCapSeconds"],
      "observedElapsedSeconds":r["observedElapsedSeconds"],"stopReason":r["stopReason"],
      "actualModelCalls":r["actualModelCalls"],"validModelReplies":sum(x.get("typedValid",False) for x in replies),
      "lateReplies":sum(x.get("lateAfterStop",False) for x in replies),"inputTokens":r["inputTokens"],"outputTokens":r["outputTokens"],
      "unknownUsageReplies":sum(x["response"].get("inputTokens") is None or x["response"].get("outputTokens") is None for x in replies),
      "reasoningTokensReported":sum(x["response"].get("usage",{}).get("completion_tokens_details",{}).get("reasoning_tokens",0) or 0 for x in replies),
      "modelLatencySeconds":dist([x["response"]["elapsedMs"]/1000 for x in replies]),
      "actualDispatchedInputs":len(events),"firstInputSeconds":r["firstInputSeconds"],
      "inputsWhileModelInFlight":sum(max(0,x["events"]-pr["events"]) for pr,x in zip(traces,traces[1:]) if x["modelInFlight"]),
      "screenReceiveToInputMs":dist([a["captureToInputMs"] for a in events]),
      "captureMethodWaitMs":dist([x["captureMs"] for x in traces]),"perceptionMs":dist([x["perceptionMs"] for x in traces]),
      "observations":len(traces)}
def collect(formal):
    PUBLIC.mkdir(exist_ok=True,parents=True)
    probe=PROOF/"skydive-vision-probe/probe01"
    cap=PROOF/"skydive-calibration/capture-bench.json"
    for f,n in ((probe/"observed.png","image-probe.png"),(probe/"result.json","image-probe.json"),(cap,"capture-bench.json")):
        dest=PUBLIC/n
        if f.suffix==".json":dest.write_bytes(guarded_bytes(f))
        else:shutil.copyfile(f,dest)
    rows=[
      episode(PROOF/"skydive-development/dev01/dev-01","dev01-mole","initial-png"),
      episode(PROOF/"skydive-development/dev01/dev-02","dev01-tennis","initial-png"),
      episode(PROOF/"skydive-development/dev02/dev-01","dev02-mole","compositor-jpeg"),
    ]
    if formal:
        from .cases import FORMAL
        loc=PROOF/"skydive-study"/formal
        for idx,case in enumerate(FORMAL,1):
            for mode in (("direct","persistent") if idx%2 else ("persistent","direct")):
                part=f"{idx:02}-{mode}"
                row=episode(loc/part,"formal-"+part,"compositor-jpeg")
                if row["status"]!="measured":row.update(case=case["name"],mode=mode)
                rows.append(row)
    write_json(PUBLIC/"manifest.json",{"probeCalls":1,"episodes":rows,"nativeVisibleOutcomes":"see separate independent native scoring audit; not agent input","rawVideoStorage":"original silent local videos, hashes above; public uncut proof transcode linked in README"})
    print("Collected",sum(r["status"]=="measured" for r in rows),"measured; all other rows explicit.")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--formal")
    collect(p.parse_args().formal)
