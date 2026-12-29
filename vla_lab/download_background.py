"""One cancellable, deadline-bounded official 0.8B public-file transfer.

No GPU, private credential, mirror, retry loop, or paid service. Intended to be
launched hidden with a monitor; only verified official LFS bytes are promoted.
"""
from pathlib import Path
from datetime import datetime,timezone
import argparse,hashlib,json,os,shutil,time
import requests
from .fetch import ROOT,CACHE,META,hash_file
STATUS=ROOT/"proof/vla-shadow/download-08b-status.json"
STOP=ROOT/"proof/vla-shadow/download-08b.stop"
MODEL=META["models"]["08b"]; NAME="model.safetensors"
SPEC=MODEL["files"][NAME]
SIZE,_,SHA=SPEC
DST=CACHE/"08b"; PART=DST/(NAME+".part");LOCK=DST/"background-download.lock"
def iso(epoch):return datetime.fromtimestamp(epoch,timezone.utc).isoformat()
def run(deadline):
    start=time.time()
    if deadline<=start or deadline-start>18005:raise ValueError("Absolute deadline must be within five hours")
    DST.mkdir(parents=True,exist_ok=True); STATUS.parent.mkdir(parents=True,exist_ok=True)
    lock=os.open(LOCK,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
    os.write(lock,str(os.getpid()).encode());os.close(lock)
    state={"pid":os.getpid(),"model":MODEL["repo"],"revision":MODEL["revision"],"officialSHA256":SHA,"targetBytes":SIZE,
      "startedUtc":iso(start),"startedEpoch":start,"deadlineUtc":iso(deadline),"deadlineEpoch":deadline,"transport":"single official public HTTPS connection, no auth/retry",
      "partialRelativePath":str(PART.relative_to(ROOT)).replace("\\","/"),"status":"starting","bytes":0}
    def report(status,offset,error=None,initial=0):
        elapsed=max(.001,time.time()-start);rate=max(0,offset-initial)/elapsed
        state.update(status=status,bytes=offset,lastUpdatedUtc=iso(time.time()),estimatedBytesPerSecond=round(rate),estimatedRemainingSeconds=round((SIZE-offset)/rate) if rate>0 and offset<SIZE else None)
        if error:state["error"]=error
        tmp=STATUS.with_suffix(".tmp")
        try:tmp.write_text(json.dumps(state,indent=2),encoding="utf8");tmp.replace(STATUS)
        except OSError:pass
        print(status,offset,"/",SIZE,"bytes",flush=True)
    offset=0;initial=0
    try:
        for name,spec in MODEL["files"].items():
            if name!=NAME and not hash_file(DST/name,spec):raise ValueError("Metadata hash mismatch")
        if (DST/NAME).exists():
            if hash_file(DST/NAME,SPEC):report("verified",SIZE);return
            raise ValueError("Existing checkpoint integrity failure")
        # Reuse the single prior official byte-range probe (4 MiB) if present.
        # Final full-file official hash, not this prefix, establishes identity.
        probe=DST/"range-test.part"
        if not PART.exists() and probe.exists() and probe.stat().st_size==4194304:
            shutil.copyfile(probe,PART)
        offset=PART.stat().st_size if PART.exists() else 0;initial=offset
        if offset>SIZE:raise ValueError("Partial bytes exceed model size")
        if shutil.disk_usage(DST).free < SIZE-offset+18*1024**3:raise OSError("Disk reserve")
        if STOP.exists():report("stopped_by_request",offset,initial=initial);return
        report("downloading",offset,initial=initial)
        if offset<SIZE:
            url="https://huggingface.co/"+MODEL["repo"]+"/resolve/"+MODEL["revision"]+"/"+NAME
            headers={"Range":f"bytes={offset}-{SIZE-1}","Accept-Encoding":"identity","User-Agent":"FoveaFinch-reproducible-research/0.3"}
            last=time.time()
            with requests.Session() as session:
                with session.get(url,headers=headers,timeout=(15,25),stream=True) as resp:
                    if resp.status_code==429:report("rate_limited_stopped",offset,"HTTP 429; no retries",initial);return
                    if resp.status_code!=206 or resp.headers.get("Content-Range")!=f"bytes {offset}-{SIZE-1}/{SIZE}":
                        report("http_stopped",offset,"unexpected official range response "+str(resp.status_code),initial);return
                    with PART.open("ab" if offset else "wb") as f:
                        for b in resp.iter_content(chunk_size=1024*1024):
                            if STOP.exists():report("stopped_by_request",offset,initial=initial);return
                            if time.time()>=deadline:report("deadline_stopped",offset,initial=initial);return
                            if not b:continue
                            if offset+len(b)>SIZE:raise ValueError("Official size bound exceeded")
                            f.write(b);f.flush();offset+=len(b)
                            if time.time()-last>=30:
                                report("downloading",offset,initial=initial);last=time.time()
        if offset!=SIZE:report("incomplete_stopped",offset,"connection ended before official size",initial);return
        report("verifying_official_sha256",offset,initial=initial)
        h=hashlib.sha256()
        with PART.open("rb") as f:
            for b in iter(lambda:f.read(8*1024**2),b""):
                if STOP.exists() or time.time()>=deadline:report("verification_stopped",offset,initial=initial);return
                h.update(b)
        if h.hexdigest()!=SHA:report("integrity_failed",offset,"official SHA256 mismatch; do not load",initial);return
        PART.replace(DST/NAME)
        report("verified",SIZE,initial=initial)
    except Exception as e:
        report("failed_stopped",offset,type(e).__name__,initial)
    finally:
        try:LOCK.unlink()
        except OSError:pass
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--deadline-epoch",required=True,type=float)
    run(p.parse_args().deadline_epoch)
