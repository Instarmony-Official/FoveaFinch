"""Bounded, resumable download of one pinned, hash-verified public VLA artifact.

Uses the original verified segment manifest, no tokens or executable downloads.
ModelScope publishes the identical exact safetensors SHA as the pinned HF LFS
file. Never change revision, source, or segment hashes implicitly. Stop on
403/429, incorrect range, content encoding, hash mismatch or expired budget.
"""
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode, urlsplit
import argparse
import hashlib
import json
import os
import shutil
import threading
import time

import requests
from requests.auth import AuthBase

from . import transfer_parts as t
from .fetch import hash_file

MODELSCOPE_REVISION = "059f13663ceff3b483d4db78c54a6246f9af706c"
SOURCES = {
    "modelscope": "https://modelscope.cn/api/v1/models/" + t.SPEC["repo"] + "/repo?" + urlencode({
        "Revision": MODELSCOPE_REVISION, "FilePath": "model.safetensors"}),
    "official": "https://huggingface.co/" + t.SPEC["repo"] + "/resolve/" + t.SPEC["revision"] + "/model.safetensors",
}
CHECKPOINT_INTERVAL = 8 * 1024**2
BLOCK = 256 * 1024
MAX_ATTEMPTS_PER_PART = 4

class PublicOnly(AuthBase):
    """No .netrc API credentials; honor existing ordinary network configuration."""
    def __call__(self, request):
        return request

class PublicSession(requests.Session):
    def rebuild_auth(self, prepared_request, response):
        # Normal redirects only, do not consult .netrc at a redirect target.
        prepared_request.headers.pop("Authorization",None)

def public_session():
    session = PublicSession()
    session.auth = PublicOnly()
    session.headers.update({"User-Agent": "FoveaFinch-reproducible-research/0.3", "Accept-Encoding": "identity"})
    return session

def atomic_json(path, data):
    temp = path.with_name(path.name+".writing")
    temp.write_bytes((json.dumps(data,indent=2)+"\n").encode("utf8"))
    os.replace(temp,path)

def hash_prefix(path, n):
    h = hashlib.sha256()
    with path.open("rb") as f:
        left = n
        while left:
            b = f.read(min(8*1024**2, left))
            if not b:
                raise IOError("Partial unexpectedly short")
            h.update(b);left -= len(b)
    return h

class StopDownload(Exception):
    pass

class TransferControl:
    def __init__(self, stop, deadline, rate):
        self.stop = stop
        self.deadline = deadline
        self.rate = rate
        self.event = threading.Event()
        self.lock = threading.Lock()
        self.next_slot = time.monotonic()
        self.reason = None

    def cancel(self, reason):
        with self.lock:
            if self.reason is None:
                self.reason = reason
        self.event.set()

    def check(self):
        if self.stop.exists():
            self.cancel("stop_file")
        if time.time() >= self.deadline:
            self.cancel("deadline")
        if self.event.is_set():
            raise StopDownload(self.reason)

    def delay(self, seconds):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            self.check()
            self.event.wait(min(.25, max(0, end-time.monotonic())))
        self.check()

    def throttle(self, n):
        self.check()
        with self.lock:
            now = time.monotonic()
            self.next_slot = max(now, self.next_slot) + n/self.rate
            wait_seconds = self.next_slot-now
        self.delay(wait_seconds)

def load_checkpoint(folder, row):
    """A partial is never verified model data; validate its last durable prefix."""
    part = folder/(row["file"]+".partial")
    receipt = folder/(row["file"]+".checkpoint.json")
    if part.is_symlink() or receipt.is_symlink():
        raise ValueError("Unexpected symlink in partial cache")
    size = part.stat().st_size if part.exists() else 0
    if size > row["bytes"]:
        raise ValueError("Partial larger than frozen range")
    if receipt.exists():
        state = json.loads(receipt.read_text("utf8"))
        if (state.get("index"),state.get("offset"),state.get("expectedBytes"),state.get("expectedSha256")) != (
                row["index"],row["offset"],row["bytes"],row["sha256"]):
            raise ValueError("Partial checkpoint identity mismatch")
        saved = state.get("checkpointBytes")
        if type(saved) is not int or not 0 <= saved <= size:
            raise ValueError("Invalid checkpoint byte count")
        if saved:
            if hash_prefix(part,saved).hexdigest() != state.get("checkpointSha256"):
                raise ValueError("Partial prefix changed")
    elif size:
        raise ValueError("Untracked partial; refuse to resume")
    h = hash_prefix(part,size) if size else hashlib.sha256()
    return part, receipt, size, h

def save_checkpoint(receipt, row, size, digest):
    atomic_json(receipt, {
        "index":row["index"],"offset":row["offset"],"expectedBytes":row["bytes"],"expectedSha256":row["sha256"],
        "checkpointBytes":size,"checkpointSha256":digest,
        "partialOnlyUntilExactFullSegmentSha":True,
    })

def one_part(url, folder, row, control, report, total_bytes=None, require_original_part_sha=True):
    total_bytes = t.TOTAL if total_bytes is None else total_bytes
    dst = folder/row["file"]
    expected_sha = row["sha256"]
    report.update(index=row["index"],expectedBytes=row["bytes"],attempts=[],verified=False,bytes=0,newNetworkBytes=0)
    try:
        control.check()
        if require_original_part_sha and expected_sha is None:
            raise ValueError("Original fixed part SHA required")
        report["officialOriginalPartShaAvailable"] = expected_sha is not None
        if dst.exists():
            if dst.is_symlink() or dst.stat().st_size != row["bytes"]:
                raise ValueError("Existing final segment identity mismatch")
            actual_sha = t.digest(dst)
            if expected_sha is None:
                # An observed digest is only local transport provenance, not
                # upstream authenticity: full pinned LFS hash remains mandatory.
                receipt=folder/(row["file"]+".checkpoint.json")
                state=json.loads(receipt.read_text("utf8"))
                if (state.get("index"),state.get("offset"),state.get("expectedBytes"),state.get("expectedSha256"),
                    state.get("checkpointBytes"),state.get("checkpointSha256")) != (
                    row["index"],row["offset"],row["bytes"],None,row["bytes"],actual_sha):
                    raise ValueError("Completed segment checkpoint mismatch")
            elif actual_sha != expected_sha:
                raise ValueError("Existing final segment hash mismatch")
            report.update(verified=True,bytes=row["bytes"],sha256=actual_sha,cached=True)
            return
        part, receipt, size, digest = load_checkpoint(folder,row)
        report["bytes"] = size
        if not receipt.exists():
            save_checkpoint(receipt,row,size,digest.hexdigest())
        session = public_session()
        try:
            for i in range(MAX_ATTEMPTS_PER_PART):
                control.check()
                if size == row["bytes"]:
                    break
                first = row["offset"] + size
                last = row["offset"] + row["bytes"] - 1
                attempt = {"attempt":i+1,"first":first,"last":last,"networkBodyBytes":0}
                report["attempts"].append(attempt)
                start = time.perf_counter()
                retry = False
                retry_after = None
                try:
                    with session.get(url,headers={"Range":f"bytes={first}-{last}"},stream=True,timeout=(12,25)) as response:
                        attempt["status"] = response.status_code
                        if response.status_code in (401,403,429):
                            if response.headers.get("Retry-After"):
                                attempt["retryAfterPresent"] = True
                            control.cancel("http_"+str(response.status_code))
                            raise StopDownload(control.reason)
                        if response.status_code in (408,500,502,503,504):
                            retry = True
                            retry_after = response.headers.get("Retry-After")
                            attempt["error"] = "transient_http"
                        elif (response.status_code != 206 or response.headers.get("Content-Range") !=
                              f"bytes {first}-{last}/{total_bytes}" or response.headers.get("Content-Encoding","identity").lower() not in ("","identity")
                              or urlsplit(response.url).scheme != "https"):
                            raise ValueError("Unverified range/response encoding")
                        else:
                            attempt["exactContentRange"] = True
                            saved = size
                            with part.open("ab") as f:
                                try:
                                    for b in response.iter_content(chunk_size=BLOCK):
                                        if not b:
                                            continue
                                        control.check()
                                        if size+len(b)>row["bytes"]:
                                            raise ValueError("Range payload larger than expected")
                                        f.write(b);size+=len(b);digest.update(b)
                                        attempt["networkBodyBytes"]+=len(b);report["newNetworkBytes"]+=len(b);report["bytes"]=size
                                        if size-saved>=CHECKPOINT_INTERVAL:
                                            f.flush();os.fsync(f.fileno())
                                            save_checkpoint(receipt,row,size,digest.hexdigest());saved=size
                                        control.throttle(len(b))
                                finally:
                                    f.flush();os.fsync(f.fileno())
                                    save_checkpoint(receipt,row,size,digest.hexdigest())
                            retry = size < row["bytes"]
                            if retry:
                                attempt["error"] = "short_read"
                except (requests.exceptions.ConnectionError,requests.exceptions.Timeout,requests.exceptions.ChunkedEncodingError) as exc:
                    attempt["error"] = type(exc).__name__
                    retry = size < row["bytes"]
                finally:
                    attempt["elapsedSeconds"] = round(time.perf_counter()-start,3)
                if size == row["bytes"]:
                    break
                if not retry:
                    raise IOError("Incomplete segment")
                if i == MAX_ATTEMPTS_PER_PART-1:
                    raise IOError("Finite per-part retry budget exhausted")
                # Respect explicit Retry-After: no new request if unparsable.
                pause = (4,10,20)[i]
                if retry_after:
                    try:
                        pause = max(pause,int(retry_after))
                    except ValueError:
                        control.cancel("server_retry_after_not_numeric")
                        raise StopDownload(control.reason)
                attempt["backoffSeconds"] = pause
                control.delay(pause)
        finally:
            session.close()
        control.check()
        actual_sha=digest.hexdigest()
        if size != row["bytes"] or t.digest(part)!=actual_sha or (expected_sha is not None and actual_sha!=expected_sha):
            raise ValueError("Segment SHA/length mismatch")
        save_checkpoint(receipt,row,size,actual_sha)
        t.promote_noreplace(part,dst)
        report.update(verified=True,bytes=size,sha256=actual_sha,cached=False)
    except StopDownload:
        report["error"] = control.reason or "stopped"
    except Exception as exc:
        report["error"] = type(exc).__name__
        control.cancel("part_"+str(row["index"])+"_"+type(exc).__name__)

def run(source, seconds=10800, workers=2, mib_per_second=4.0):
    if source not in SOURCES or not 60<=seconds<=14400 or not 1<=workers<=4 or not .25<=mib_per_second<=8:
        raise ValueError("Bounded sources, time, concurrency and rate only")
    root=t.CACHE/"08b"
    manifest=t.read_manifest(t.ROOT/"docs/vla/official-08b-parts-manifest.json")
    rows=t.validate_manifest(manifest)
    dst=root/"model.safetensors"
    if dst.exists():
        if not hash_file(dst,t.SPEC["files"]["model.safetensors"]):
            raise ValueError("Existing official checkpoint hash mismatch")
        print("Exact official checkpoint already verified",flush=True)
        return True
    folder=root/("modelscope-resume16" if source=="modelscope" else "official-resume16")
    folder.mkdir(exist_ok=True)
    if shutil.disk_usage(folder).free < t.TOTAL*2+18*1024**3:
        raise OSError("Local free disk reserve insufficient")
    # Trust only the original exact validated local segment; no duplicated prefix download.
    first=t.verify_part(manifest,1,root/"cloud-segments15")
    local_first=folder/rows[0]["file"]
    if not local_first.exists():
        os.link(first,local_first)
    if t.digest(local_first)!=rows[0]["sha256"] or local_first.stat().st_size != rows[0]["bytes"]:
        raise ValueError("Trusted local prefix differs")
    stop=folder/"STOP_DOWNLOAD"
    if stop.exists():
        raise StopDownload("Explicit stop file already exists; no auto restart")
    pidfile=folder/"active.lock"
    fd=os.open(pidfile,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
    os.write(fd,str(os.getpid()).encode());os.close(fd)
    start=time.time(); deadline=start+seconds
    control=TransferControl(stop,deadline,mib_per_second*1024**2)
    reports=[{} for row in rows]
    state={
        "status":"downloading","pid":os.getpid(),"source":source,"model":t.SPEC["repo"],
        "hfRevision":t.SPEC["revision"],"modelscopeFileRevision":MODELSCOPE_REVISION if source=="modelscope" else None,
        "officialBytes":t.TOTAL,"officialLfsSha256":t.FULL_SHA,"startEpoch":start,"deadlineEpoch":deadline,
        "startUtc":datetime.fromtimestamp(start,timezone.utc).isoformat(),"deadlineUtc":datetime.fromtimestamp(deadline,timezone.utc).isoformat(),
        "workers":workers,"maxAggregateMiBPerSecond":mib_per_second,"maxAttemptsPerPart":MAX_ATTEMPTS_PER_PART,
        "officialFullVerified":False,"rows":reports,
    }
    status=folder/"status.json"
    def persist():
        state.update(verifiedBytes=sum(r.get("expectedBytes",0) for r in reports if r.get("verified")),
                     verifiedParts=sum(bool(r.get("verified")) for r in reports),
                     observedLocalBytes=sum(r.get("bytes",0) for r in reports),
                     newlyDownloadedBodyBytes=sum(r.get("newNetworkBytes",0) for r in reports),
                     elapsedSeconds=round(time.time()-start,3),stopReason=control.reason)
        # Snapshot changing worker reports without serializing live dicts.
        state["rows"] = [
            dict(r,attempts=[a.copy() for a in r.get("attempts",[])])
            for r in (x.copy() for x in reports)
        ]
        atomic_json(status,state)
        print("Parts",state["verifiedParts"],"/",len(rows),"verified bytes",state["verifiedBytes"],
              "observed bytes",state["observedLocalBytes"],"new bytes",state["newlyDownloadedBodyBytes"],
              "elapsed",state["elapsedSeconds"],state["status"],flush=True)
    try:
        persist()
        with ThreadPoolExecutor(max_workers=workers) as pool:
            todo=iter(range(len(rows)))
            active=set()
            def spawn():
                try:k=next(todo)
                except StopIteration:return
                active.add(pool.submit(one_part,SOURCES[source],folder,rows[k],control,reports[k]))
            for _ in range(workers):spawn()
            while active:
                done,active=wait(active,timeout=10,return_when=FIRST_COMPLETED)
                for f in done:f.result()
                persist()
                if not control.event.is_set():
                    for _ in done:spawn()
            if control.event.is_set() or not all(r.get("verified") for r in reports):
                state["status"]="stopped";persist();return False
        control.check()
        state["status"]="assembling";persist()
        completed=t.assemble(manifest,folder,deadline=deadline,stop=stop)
        if not hash_file(completed,t.SPEC["files"]["model.safetensors"]):
            raise ValueError("Final official verification failed")
        state.update(status="complete_verified",officialFullVerified=True);persist();return True
    except Exception as exc:
        control.cancel(type(exc).__name__);state["status"]="stopped";persist();return False
    finally:
        if pidfile.is_file() and pidfile.read_text()==str(os.getpid()):
            pidfile.unlink()

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--source",choices=SOURCES,default="modelscope")
    p.add_argument("--seconds",type=int,default=10800)
    p.add_argument("--workers",type=int,default=2)
    p.add_argument("--mib-per-second",type=float,default=4)
    a=p.parse_args()
    raise SystemExit(0 if run(a.source,a.seconds,a.workers,a.mib_per_second) else 2)
