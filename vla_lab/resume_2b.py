"""Pinned 2B public ModelScope transfer: observed segment hashes, full LFS authority.

Unlike the 0.8B preregistered 17 hashes, no independent upstream part hashes
exist for this 2B source. Range checkpoints prove local offset/provenance only.
A complete file is never authenticated or usable until full official length and
SHA match. No model load, API credentials, rate-limit bypass or GPU use.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import time
from urllib.parse import urlencode

from .fetch import CACHE,META,hash_file
from . import transfer_parts as t
from .resume_download import (MAX_ATTEMPTS_PER_PART, TransferControl, StopDownload,
    one_part, save_checkpoint, atomic_json)

SPEC=META["models"]["2b"]
TOTAL=SPEC["files"]["model.safetensors"][0]
FULL_SHA=SPEC["files"]["model.safetensors"][2]
MS_REVISION="1dc5c67fd181790d3b99cf483ffcbc1a64019002"
URL="https://modelscope.cn/api/v1/models/"+SPEC["repo"]+"/repo?"+urlencode({
    "Revision":MS_REVISION,"FilePath":"model.safetensors"})
PREFIX="GameScaling-2B-S3_"+SPEC["revision"][:8]
PART_BYTES=128*1024**2
COUNT=(TOTAL+PART_BYTES-1)//PART_BYTES

def fixed_plan():
    rows=[]
    for i,first in enumerate(range(0,TOTAL,PART_BYTES)):
        rows.append({"index":i+1,"offset":first,"bytes":min(PART_BYTES,TOTAL-first),
                     "file":f"{PREFIX}.part{i+1:02d}.bin","sha256":None})
    return {"schema":"foveafinch-observed-weight-segments-v1","repository":SPEC["repo"],"hfRevision":SPEC["revision"],
            "modelscopeFileRevision":MS_REVISION,"officialBytes":TOTAL,"officialLfsSha256":FULL_SHA,
            "partBytes":PART_BYTES,"originalPartHashesAvailable":False,"parts":rows}

def get_plan(folder):
    p=folder/"plan.json";m=fixed_plan()
    if p.exists():
        if json.loads(p.read_text("utf8"))!=m:raise ValueError("Pinned 2B range plan changed")
    else:atomic_json(p,m)
    return m

def seed_verified_transport_probe(folder, row):
    # Reuse only the already fetched public range; authenticated solely by
    # later whole-file SHA. Keep original 1MiB as separate observed evidence.
    probe=json.loads((folder/"probe.json").read_text("utf8"))
    if (probe.get("modelscopeFileRevision",probe.get("fileRevision")),probe.get("officialWeightBytes"),
        probe.get("officialLfsSha256"),probe.get("contentRange"),probe.get("httpStatus"),
        probe.get("retainedPrefixForFullShaGatedAssembly"),probe.get("bytes")) != (
        MS_REVISION,TOTAL,FULL_SHA,f"bytes 0-1048575/{TOTAL}",206,True,1048576):
        raise ValueError("Exact prior 1 MiB range probe identity mismatch")
    src=folder/"probe-prefix.bin"
    if src.is_symlink() or src.stat().st_size!=1048576 or t.digest(src)!=probe["sha256"]:
        raise ValueError("Prior probe bytes changed")
    first=folder/row["file"];part=folder/(row["file"]+".partial")
    receipt=folder/(row["file"]+".checkpoint.json")
    if not first.exists() and not part.exists():
        if receipt.exists():raise ValueError("Orphaned first-range checkpoint")
        with part.open("xb") as f,src.open("rb") as p:
            shutil.copyfileobj(p,f);f.flush();os.fsync(f.fileno())
        if t.digest(part)!=probe["sha256"]:raise ValueError("Prior public probe copy mismatch")
        save_checkpoint(receipt,row,1048576,probe["sha256"])
    return 1048576

def assemble_observed(rows,folder,dst,control):
    """All observed part hashes checked, final official LFS digest is authority."""
    if dst.exists():
        if hash_file(dst,SPEC["files"]["model.safetensors"]):return dst
        raise FileExistsError("Refuse overwrite of nonverified original weight")
    if shutil.disk_usage(dst.parent).free<TOTAL+18*1024**3:
        raise OSError("Disk reserve insufficient for final assembly")
    temp=dst.with_name(dst.name+".modelscope-assembled")
    if temp.exists():raise FileExistsError("Existing assembly partial; inspect rather than reuse")
    total=0;whole=hashlib.sha256()
    with temp.open("xb") as output:
        for row in rows:
            control.check()
            p=folder/row["file"]
            rec=json.loads((folder/(row["file"]+".checkpoint.json")).read_text("utf8"))
            if (rec.get("index"),rec.get("offset"),rec.get("expectedBytes"),rec.get("expectedSha256"),rec.get("checkpointBytes"))!=(
                    row["index"],row["offset"],row["bytes"],None,row["bytes"]):
                raise ValueError("Segment receipt mismatch")
            if total!=row["offset"] or not p.is_file() or p.is_symlink() or p.stat().st_size!=row["bytes"]:
                raise ValueError("Unexpected observed segment layout")
            h=hashlib.sha256();piece=0
            with p.open("rb") as part:
                for b in iter(lambda:part.read(8*1024**2),b""):
                    control.check();h.update(b);whole.update(b);piece+=len(b);total+=len(b);output.write(b)
            if piece!=row["bytes"] or h.hexdigest()!=rec.get("checkpointSha256"):
                raise ValueError("Observed segment changed since transfer")
        output.flush();os.fsync(output.fileno())
    if total!=TOTAL or whole.hexdigest()!=FULL_SHA:
        raise ValueError("Full official 2B LFS SHA mismatch; refuse promotion")
    control.check();t.promote_noreplace(temp,dst)
    if not hash_file(dst,SPEC["files"]["model.safetensors"]):raise IOError("Post-promote official verification failed")
    print("Official full 2B checkpoint verified and promoted",TOTAL,FULL_SHA,flush=True)
    return dst

def run(seconds=7200,workers=2,mib_per_second=4.0):
    if not 60<=seconds<=7200 or not 1<=workers<=2 or not .25<=mib_per_second<=4:
        raise ValueError("Bounded 2B download: <=2h, <=2 normal streams, <=4MiB/s")
    root=CACHE/"2b";dst=root/"model.safetensors";folder=root/"modelscope-resume17"
    if dst.exists():
        if not hash_file(dst,SPEC["files"]["model.safetensors"]):raise ValueError("Existing model hash mismatch")
        print("Exact official 2B already verified");return True
    if not folder.is_dir():raise FileNotFoundError("The exact 2B public range probe prerequisite is absent")
    if shutil.disk_usage(folder).free<TOTAL*2+18*1024**3:
        raise OSError("Free disk reserve insufficient")
    stop=folder/"STOP_DOWNLOAD"
    if stop.exists():raise StopDownload("Explicit stop file exists; no auto restart")
    pidfile=folder/"active.lock";fd=os.open(pidfile,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
    os.write(fd,str(os.getpid()).encode());os.close(fd)
    start=time.time();deadline=start+seconds;control=TransferControl(stop,deadline,mib_per_second*1024**2)
    status=folder/"status.json"
    reports=[{} for _ in range(COUNT)]
    state={"status":"preflight","pid":os.getpid(),"source":"modelscope","model":SPEC["repo"],
           "hfRevision":SPEC["revision"],"modelscopeFileRevision":MS_REVISION,"officialBytes":TOTAL,
           "officialLfsSha256":FULL_SHA,"authoritativeOriginalPartHashes":False,
           "startEpoch":start,"deadlineEpoch":deadline,"startUtc":datetime.fromtimestamp(start,timezone.utc).isoformat(),
           "deadlineUtc":datetime.fromtimestamp(deadline,timezone.utc).isoformat(),"workers":workers,
           "maxAggregateMiBPerSecond":mib_per_second,"maxAttemptsPerPart":MAX_ATTEMPTS_PER_PART,
           "officialFullVerified":False}
    def persist():
        state.update(completedLocallyHashedParts=sum(bool(r.get("verified")) for r in reports),
                     locallyHashedBytes=sum(r.get("expectedBytes",0) for r in reports if r.get("verified")),
                     observedLocalBytes=sum(r.get("bytes",0) for r in reports),
                     newlyDownloadedBodyBytes=sum(r.get("newNetworkBytes",0) for r in reports),
                     elapsedSeconds=round(time.time()-start,3),stopReason=control.reason)
        state["rows"]=[dict(r,attempts=[a.copy() for a in r.get("attempts",[])]) for r in (x.copy() for x in reports)]
        atomic_json(status,state)
        print("Locally hashed",state["completedLocallyHashedParts"],"/",COUNT,"parts",state["locallyHashedBytes"],
              "observed bytes",state["observedLocalBytes"],"new bytes",state["newlyDownloadedBodyBytes"],
              "elapsed",state["elapsedSeconds"],state["status"],flush=True)
    try:
        control.check();m=get_plan(folder);rows=m["parts"]
        state["reusedTransportProbeBytes"]=seed_verified_transport_probe(folder,rows[0])
        state["status"]="downloading";persist()
        with ThreadPoolExecutor(max_workers=workers) as pool:
            todo=iter(range(len(rows)));active=set()
            def spawn():
                try:k=next(todo)
                except StopIteration:return
                active.add(pool.submit(one_part,URL,folder,rows[k],control,reports[k],TOTAL,False))
            for _ in range(workers):spawn()
            while active:
                done,active=wait(active,timeout=10,return_when=FIRST_COMPLETED)
                for f in done:f.result()
                persist()
                if not control.event.is_set():
                    for _ in done:spawn()
            if control.event.is_set() or not all(r.get("verified") for r in reports):
                state["status"]="stopped";persist();return False
        control.check();state["status"]="assembling";persist()
        assemble_observed(rows,folder,dst,control)
        state.update(status="complete_verified",officialFullVerified=True);persist();return True
    except Exception as exc:
        control.cancel(type(exc).__name__);state["status"]="stopped";persist();return False
    finally:
        if pidfile.is_file() and pidfile.read_text()==str(os.getpid()):
            pidfile.unlink()

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--seconds",type=int,default=7200);p.add_argument("--workers",type=int,default=2)
    p.add_argument("--mib-per-second",type=float,default=4)
    a=p.parse_args()
    raise SystemExit(0 if run(a.seconds,a.workers,a.mib_per_second) else 2)
