"""Checksum-first transfer segmentation for the one pinned official 0.8B checkpoint.

No downloader, credentials, Library identifiers, user file deletion, model
loading or input actuation. Transfer receipts remain on authorized machines.
"""
from pathlib import Path
import argparse,hashlib,json,os,re,shutil,time
from .fetch import CACHE,META,ROOT,hash_file
SPEC=META["models"]["08b"]
TOTAL=SPEC["files"]["model.safetensors"][0]
FULL_SHA=SPEC["files"]["model.safetensors"][2]
PART_BYTES=128*1024**2
PREFIX="GameScaling-0.8B-S3_"+SPEC["revision"][:8]
COUNT=(TOTAL+PART_BYTES-1)//PART_BYTES

def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(8*1024**2),b""):h.update(b)
    return h.hexdigest()
def part_name(i):return f"{PREFIX}.part{i+1:02d}.bin"

def check_budget(deadline=None,stop=None):
    if stop is not None and Path(stop).exists():raise InterruptedError("Transfer stop requested")
    if deadline is not None and time.time()>=deadline:raise TimeoutError("Absolute transfer deadline")
def promote_noreplace(temp,dst):
    # Both paths are in the same directory. Hard-link creation is atomic and
    # cannot overwrite an existing destination on Windows or POSIX.
    os.link(temp,dst);temp.unlink()
def make_parts(source,directory,deadline=None,stop=None):
    """Called only after the entire official safetensors checkpoint verifies."""
    check_budget(deadline,stop)
    source=Path(source); d=Path(directory)
    if not source.is_file() or not hash_file(source,SPEC["files"]["model.safetensors"]):
        raise ValueError("Full official weight missing or identity mismatch; do not split")
    d.mkdir(parents=True,exist_ok=True)
    if shutil.disk_usage(d).free<TOTAL+2*1024**3:raise OSError("Insufficient space for parts")
    rows=[];offset=0
    with source.open("rb") as f:
        for i in range(COUNT):
            size=min(PART_BYTES,TOTAL-offset);name=part_name(i);dst=d/name;temp=d/(name+".writing")
            if dst.exists() or temp.exists():raise FileExistsError("Refuse unverified pre-existing segment "+name)
            h=hashlib.sha256();remaining=size
            with temp.open("xb") as p:
                while remaining:
                    block=f.read(min(8*1024**2,remaining))
                    if not block:raise IOError("Unexpected checkpoint EOF")
                    p.write(block);h.update(block);remaining-=len(block)
            promote_noreplace(temp,dst)
            rows.append({"index":i+1,"offset":offset,"bytes":size,"file":name,"sha256":h.hexdigest()})
            offset+=size
    if offset!=TOTAL:raise ValueError("Unexpected split total")
    m={"schema":"foveafinch-official-weight-parts-v1","repo":SPEC["repo"],"revision":SPEC["revision"],"totalBytes":TOTAL,
      "officialLfsSha256":FULL_SHA,"partBytes":PART_BYTES,"parts":rows}
    validate_manifest(m)
    mp=d/"parts-manifest.json";mp_tmp=d/"parts-manifest.json.writing"
    if mp.exists() or mp_tmp.exists():raise FileExistsError("Refuse replacing existing transfer manifest")
    mp_tmp.write_text(json.dumps(m,indent=2),encoding="utf8");promote_noreplace(mp_tmp,mp)
    print("Full verified official checkpoint split",len(rows),"parts",flush=True)
    return m

def validate_manifest(m):
    if not isinstance(m,dict) or m.get("schema")!="foveafinch-official-weight-parts-v1" or m.get("repo")!=SPEC["repo"] or m.get("revision")!=SPEC["revision"] or m.get("totalBytes")!=TOTAL or m.get("officialLfsSha256")!=FULL_SHA or m.get("partBytes")!=PART_BYTES:
        raise ValueError("Unexpected weight identity/transfer schema")
    rows=m.get("parts")
    if not isinstance(rows,list) or len(rows)!=COUNT:raise ValueError("Wrong part count")
    offset=0
    for i,row in enumerate(rows):
        n=min(PART_BYTES,TOTAL-offset)
        if not isinstance(row,dict) or type(row.get("index")) is not int or row.get("index")!=i+1 or type(row.get("offset")) is not int or row.get("offset")!=offset or type(row.get("bytes")) is not int or row.get("bytes")!=n or row.get("file")!=part_name(i) or not isinstance(row.get("sha256"),str) or not re.fullmatch(r"[0-9a-f]{64}",row["sha256"]):
            raise ValueError("Invalid fixed segment metadata at "+str(i+1))
        offset+=n
    if offset!=TOTAL:raise ValueError("Noncontiguous transfer parts")
    return rows
def read_manifest(path):return json.loads(Path(path).read_text(encoding="utf8"))

def verify_part(m,index,directory):
    rows=validate_manifest(m)
    if not 1<=index<=COUNT:raise ValueError("Invalid segment index")
    r=rows[index-1];p=Path(directory)/r["file"]
    if not p.is_file() or p.is_symlink() or p.resolve().parent!=Path(directory).resolve():raise FileNotFoundError("Segment missing or unsafe local path: "+r["file"])
    if p.stat().st_size!=r["bytes"] or digest(p)!=r["sha256"]:raise ValueError("Segment bytes/hash mismatch: "+r["file"])
    print("Verified segment",index,p.stat().st_size,r["sha256"],flush=True)
    return p

def assemble(m,directory,deadline=None,stop=None):
    """Promote only completely verified official bytes; no partial checkpoint load."""
    rows=validate_manifest(m)
    dst=CACHE/"08b"/"model.safetensors";dst.parent.mkdir(parents=True,exist_ok=True)
    if dst.exists():
        if hash_file(dst,SPEC["files"]["model.safetensors"]):
            print("Exact official checkpoint already present; no overwrite",flush=True);return dst
        raise FileExistsError("Refuse overwrite of existing nonverified checkpoint")
    if shutil.disk_usage(dst.parent).free<TOTAL+18*1024**3:raise OSError("Insufficient local assembly reserve")
    temp=dst.parent/"model.safetensors.cloud-assembled"
    if temp.exists():raise FileExistsError("Existing assembly partial; inspect rather than replace")
    parts=[]
    for i in range(COUNT):
        check_budget(deadline,stop);parts.append(verify_part(m,i+1,directory))
    h=hashlib.sha256();total=0
    with temp.open("xb") as f:
        for p in parts:
            with p.open("rb") as src:
                for b in iter(lambda:src.read(8*1024**2),b""):
                    check_budget(deadline,stop);total+=len(b);h.update(b);f.write(b)
    if total!=TOTAL or h.hexdigest()!=FULL_SHA:raise ValueError("Full official assembly hash mismatch; no promotion")
    check_budget(deadline,stop)
    if dst.exists():raise FileExistsError("Checkpoint appeared during transfer; no overwrite")
    promote_noreplace(temp,dst)
    if not hash_file(dst,SPEC["files"]["model.safetensors"]):raise IOError("Post-promotion checkpoint verification failed")
    print("Official full checkpoint verified and promoted",TOTAL,FULL_SHA,flush=True)
    return dst
def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest="mode",required=True)
    s=sub.add_parser("split");s.add_argument("source");s.add_argument("directory");s.add_argument("--deadline-epoch",type=float);s.add_argument("--stop-file")
    v=sub.add_parser("verify-part");v.add_argument("manifest");v.add_argument("index",type=int);v.add_argument("directory")
    a=sub.add_parser("assemble");a.add_argument("manifest");a.add_argument("directory");a.add_argument("--deadline-epoch",type=float);a.add_argument("--stop-file")
    q=p.parse_args()
    if q.mode=="split":make_parts(q.source,q.directory,q.deadline_epoch,q.stop_file)
    elif q.mode=="verify-part":verify_part(read_manifest(q.manifest),q.index,q.directory)
    elif q.mode=="assemble":assemble(read_manifest(q.manifest),q.directory,q.deadline_epoch,q.stop_file)
if __name__=="__main__":main()
