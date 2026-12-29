"""Verify pinned, unmodified official benchmark distribution; fetch only on explicit flag."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
UPSTREAM=ROOT/".tools/skydive-v2"
META=json.loads((ROOT/"docs/skydive/upstream.json").read_text(encoding="utf8"))
def verify_upstream(fetch=False):
    if not UPSTREAM.is_dir():
        if not fetch:raise FileNotFoundError("Missing benchmark. Explicitly use --fetch or provide pinned checkout.")
        UPSTREAM.parent.mkdir(exist_ok=True,parents=True)
        subprocess.run(["git","clone","--depth","1","--branch",META["version"],"https://github.com/waple0820/skydive-game-bench.git",str(UPSTREAM)],check=True)
    commit=subprocess.check_output(["git","-C",str(UPSTREAM),"rev-parse","HEAD"],text=True).strip()
    if commit!=META["commit"]:raise ValueError("Wrong exact upstream commit; do not modify/fetch gameplay during tests")
    for name,expected in META["filesSha256"].items():
        if hashlib.sha256((UPSTREAM/name).read_bytes()).hexdigest()!=expected:raise ValueError("Unmodified upstream file hash mismatch: "+name)
    print("Verified exact original upstream",META["version"],commit)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--fetch",action="store_true")
    verify_upstream(p.parse_args().fetch)
