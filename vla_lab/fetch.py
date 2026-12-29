"""Fetch only pinned official safe tensor/config files with integrity and deadline checks."""
import argparse,hashlib,json,shutil,time
from pathlib import Path
import requests
ROOT=Path(__file__).resolve().parents[1]
META=json.loads((ROOT/"vla_lab/model_manifest.json").read_text())
CACHE=ROOT/".tools/vla-models"
def hash_file(p,spec):
    size,kind,wanted=spec
    if p.stat().st_size!=size:return False
    h=hashlib.sha256() if kind=="sha256" else hashlib.sha1()
    if kind=="gitsha1":h.update(("blob "+str(size)+"\0").encode("ascii"))
    with p.open("rb") as f:
        for b in iter(lambda:f.read(8*1024*1024),b""):h.update(b)
    return h.hexdigest()==wanted
def fetch(model,seconds=1100,metadata_only=False):
    m=META["models"][model]
    dst=CACHE/model
    dst.mkdir(parents=True,exist_ok=True)
    t0=time.monotonic()
    session=requests.Session()
    # Public files: no user token/explicit credentials, never execute repository files.
    session.headers.update({"User-Agent":"FoveaFinch-reproducible-research/0.3"})
    chosen={k:v for k,v in m["files"].items() if not metadata_only or k!="model.safetensors"}
    missing=sum(spec[0] for k,spec in chosen.items() if not (dst/k).is_file())
    if shutil.disk_usage(dst).free < missing+18*1024**3:raise OSError("Insufficient free disk reserve")
    log=[]
    for name,spec in chosen.items():
        p=dst/name; size=spec[0]; st=time.monotonic()
        if p.is_file():
            if not hash_file(p,spec):raise ValueError("Existing file hash mismatch: "+name)
            log.append({"file":name,"bytes":size,"verified":True,"cached":True});continue
        part=dst/(name+".part")
        offset=part.stat().st_size if part.exists() else 0
        if offset>size:raise ValueError("Partial file exceeds official size")
        if offset==size:
            if not hash_file(part,spec):raise ValueError("Partial hash mismatch "+name)
            part.replace(p);continue
        url="https://huggingface.co/"+m["repo"]+"/resolve/"+m["revision"]+"/"+name
        last=st
        try:
            headers={"Range":f"bytes={offset}-{size-1}","Accept-Encoding":"identity"}
            with session.get(url,headers=headers,stream=True,timeout=(15,25)) as r:
                if r.status_code not in (200,206):raise RuntimeError("HTTP "+str(r.status_code))
                if r.status_code==200 and offset:raise RuntimeError("Server failed to resume partial range; keep bytes, no overwrite")
                if r.status_code==206 and r.headers.get("Content-Range")!=f"bytes {offset}-{size-1}/{size}":raise RuntimeError("Unexpected official byte range")
                with part.open("ab" if offset else "wb") as f:
                    for b in r.iter_content(chunk_size=4*1024**2):
                        if not b:continue
                        if time.monotonic()-t0>seconds:raise TimeoutError("Registered download deadline")
                        offset+=len(b)
                        if offset>size:raise RuntimeError("Official byte bound exceeded")
                        f.write(b)
                        if time.monotonic()-last>20:
                            print(name,offset,"/",size,"bytes",flush=True);last=time.monotonic()
            if not hash_file(part,spec):raise ValueError("Official integrity verification failed: "+name)
            part.replace(p);print("Verified",name,size,"bytes",flush=True)
            log.append({"file":name,"bytes":size,"verified":True,"seconds":round(time.monotonic()-st,2)})
        except Exception as e:
            # Never persist exception URL/redirect metadata.
            log.append({"file":name,"bytesDownloaded":offset,"verified":False,"error":type(e).__name__})
            (dst/"fetch-log.json").write_text(json.dumps(log,indent=2))
            print("Download stopped",name,type(e).__name__,offset,flush=True)
            raise RuntimeError("Bounded fetch stopped; see numeric local log") from None
    (dst/"fetch-log.json").write_text(json.dumps(log,indent=2))
    print("Verified official model metadata/files",model,"seconds",round(time.monotonic()-t0,2))
    return dst
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("model",choices=META["models"]);p.add_argument("--seconds",type=int,default=1100);p.add_argument("--metadata-only",action="store_true")
    a=p.parse_args()
    if not 0<a.seconds<=1200:raise ValueError("Bounded download only")
    fetch(a.model,a.seconds,a.metadata_only)
