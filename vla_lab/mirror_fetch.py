"""Bounded normal segmented public HTTPS transfer with official LFS SHA verification.

No auth, alternative model, executable artifact, proxy change, payment or
rate-limit workaround. Abort on any 429/forbidden or unexpected content range.
Mirror is only a byte source; official pinned LFS hash decides trust.
"""
import argparse,hashlib,json,shutil,subprocess,time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from .fetch import CACHE,META,hash_file

MIRROR="https://hf-mirror.com"
WORKERS=4
def segment(url,path,first,last,total,deadline):
    expected=last-first+1
    if path.exists() and path.stat().st_size==expected:return {"ok":True,"bytes":expected,"cached":True}
    if time.monotonic()>=deadline:return {"ok":False,"error":"deadline"}
    st=time.monotonic(); secs=max(1,int(deadline-st))
    cmd=["curl.exe","--silent","--show-error","--fail","--location","--range",f"{first}-{last}","--max-time",str(secs),"--max-filesize",str(expected),"--header","Accept-Encoding: identity","--output",str(path),"--write-out","%{http_code} %{size_download} %{speed_download} %header{content-range}",url]
    try:r=subprocess.run(cmd,capture_output=True,text=True,timeout=secs+3)
    except subprocess.TimeoutExpired:return {"ok":False,"error":"timeout"}
    fields=r.stdout.strip().split()
    ok=r.returncode==0 and len(fields)>=5 and fields[0]=="206" and fields[1]==str(expected) and " ".join(fields[3:])==f"bytes {first}-{last}/{total}" and path.exists() and path.stat().st_size==expected
    return {"ok":ok,"bytes":path.stat().st_size if path.exists() else 0,"httpStatus":fields[0] if fields else None,"seconds":round(time.monotonic()-st,3),"error":None if ok else "range_or_transfer_failed"}
def run(model,seconds,probe=False):
    m=META["models"][model]; size,_,wanted=m["files"]["model.safetensors"]; root=CACHE/model; root.mkdir(parents=True,exist_ok=True)
    dst=root/"model.safetensors"
    if dst.exists():
        if not hash_file(dst,m["files"]["model.safetensors"]):raise ValueError("Existing model hash mismatch")
        print("Already official-hash verified",model);return
    url=MIRROR+"/"+m["repo"]+"/resolve/"+m["revision"]+"/model.safetensors"
    folder=root/("mirror-probe" if probe else "mirror-segments");folder.mkdir(exist_ok=True)
    # 4 normal parallel requests, no retries to bypass any server restriction.
    if probe:
        length=4*1024**2
        jobs=[(folder/f"probe{i}.part",(size*i)//4,(size*i)//4+length-1) for i in range(WORKERS)]
    else:
        if shutil.disk_usage(folder).free<2*size+18*1024**3:raise OSError("Disk reserve too small")
        chunk=128*1024**2
        jobs=[(folder/f"segment-{first:012d}.part",first,min(size-1,first+chunk-1)) for first in range(0,size,chunk)]
    st=time.monotonic();deadline=st+seconds; rows=[]; failed=False
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        for i in range(0,len(jobs),WORKERS):
            if failed or time.monotonic()>deadline:break
            batch=jobs[i:i+WORKERS]
            futures=[pool.submit(segment,url,p,a,b,size,deadline) for p,a,b in batch]
            group=[f.result() for f in futures];rows.extend(group)
            failed=any(not r["ok"] for r in group)
            done=sum(r.get("bytes",0) for r in rows if r["ok"])
            print("verified-length byte ranges",i+len(batch),"of",len(jobs),"bytes",done,"wall",round(time.monotonic()-st,1),flush=True)
            if failed:break
    wall=time.monotonic()-st; counted=sum(r.get("bytes",0) for r in rows if r["ok"])
    report={"source":"public HF mirror; identity only by official pinned LFS SHA256","probe":probe,"model":model,"bytes":counted,"seconds":round(wall,3),"aggregateBytesPerSecond":round(counted/max(wall,.001)),"ranges":rows}
    (root/("mirror-probe.json" if probe else "mirror-download.json")).write_text(json.dumps(report,indent=2))
    if failed or len(rows)!=len(jobs):print("Bounded range transfer stopped",flush=True);raise SystemExit(2)
    if probe:
        print("Probe aggregate bytes/s",report["aggregateBytesPerSecond"],"projected seconds",round(size/max(report["aggregateBytesPerSecond"],1)),flush=True);return
    # Contiguous full assembly, no execution before exact official identity.
    part=root/"model.safetensors.assembled"
    h=hashlib.sha256();total=0
    with part.open("wb") as out:
        for p,a,b in jobs:
            with p.open("rb") as f:
                for chunk in iter(lambda:f.read(8*1024**2),b""):
                    total+=len(chunk);h.update(chunk);out.write(chunk)
    if total!=size or h.hexdigest()!=wanted:raise ValueError("Official LFS identity mismatch; no load")
    part.replace(dst);report.update(verifiedOfficialSha256=wanted,verifiedBytes=total)
    (root/"mirror-download.json").write_text(json.dumps(report,indent=2))
    print("Official exact SHA256 verified",model,total,flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("model",choices=META["models"]);p.add_argument("--seconds",type=int,default=1200);p.add_argument("--probe",action="store_true");a=p.parse_args()
    if not 0<a.seconds<=1800:raise ValueError("Bounded transfer only")
    run(a.model,a.seconds,a.probe)
