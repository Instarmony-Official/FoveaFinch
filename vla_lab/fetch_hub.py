"""Bounded official Hugging Face hub downloader (existing native hf_xet, no token)."""
import argparse,os,subprocess,sys,time,shutil,json
from pathlib import Path
from .fetch import CACHE,META,hash_file,ROOT
def worker(model):
    # Ensure standard hub and Xet caches are on the authorized project disk.
    # No private HF token, no alternative provider, no paid service.
    os.environ["HF_HOME"]=str(CACHE/"hf-home")
    os.environ["HF_XET_CACHE"]=str(CACHE/"hf-home"/"xet")
    os.environ["HF_HUB_DISABLE_IMPLICIT_TOKEN"]="1"
    os.environ["HF_HUB_DISABLE_TELEMETRY"]="1"
    os.environ["HF_HUB_DOWNLOAD_TIMEOUT"]="30"
    os.environ["HF_HUB_VERBOSITY"]="error"
    os.environ.pop("HF_XET_HIGH_PERFORMANCE",None)
    os.environ.pop("HF_HUB_DISABLE_XET",None)
    from huggingface_hub import hf_hub_download
    m=META["models"][model]; dst=CACHE/model; dst.mkdir(parents=True,exist_ok=True)
    name="model.safetensors"; p=dst/name; spec=m["files"][name]
    if p.exists():
        if not hash_file(p,spec):raise RuntimeError("Local existing official hash mismatch")
        print("Already verified",name,flush=True);return
    if shutil.disk_usage(dst).free<2*spec[0]+18*1024**3:
        raise OSError("Insufficient reserve for official cache")
    st=time.monotonic()
    try:
        path=Path(hf_hub_download(repo_id=m["repo"],filename=name,revision=m["revision"],local_dir=str(dst),token=False))
        if path.resolve()!=p.resolve() or not hash_file(p,spec):raise ValueError("Exact model integrity mismatch")
        print("Verified official hub-download weights",model,spec[0],"bytes in",round(time.monotonic()-st,2),"seconds",flush=True)
        (dst/"weights-fetch-hub.json").write_text(json.dumps({"method":"official huggingface_hub with installed hf_xet","verified":True,"bytes":spec[0],"seconds":round(time.monotonic()-st,2)},indent=2))
    except Exception as e:
        print("Official hub download stopped",type(e).__name__,flush=True)
        raise SystemExit(2) from None
def main():
    p=argparse.ArgumentParser();p.add_argument("model",choices=META["models"]);p.add_argument("--seconds",type=int,default=900);p.add_argument("--worker",action="store_true")
    a=p.parse_args()
    if a.worker:worker(a.model);return
    if not 0<a.seconds<=1100:raise ValueError("Bounded official hub download")
    try:
        subprocess.run([sys.executable,"-m","vla_lab.fetch_hub",a.model,"--worker"],cwd=ROOT,check=True,timeout=a.seconds)
    except subprocess.TimeoutExpired:
        print("Official download deadline hit; own worker stopped, retain verified partial transfer only.",flush=True);raise SystemExit(2)
if __name__=="__main__":main()
