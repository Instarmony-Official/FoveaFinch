"""Exact independent native diagram score; run only after artifact/run lock."""
from pathlib import Path
import argparse,json,sys
from score_common import *
REPO=HERE.parents[2]
def native(starter,final,r):
 sys.path.insert(0,str(REPO))
 from diagram31_lab.score import score_native,read_graph_model
 z=score_native(final,starter,r["fixture"],r)
 try:
  g=read_graph_model(final)
  if (g.get("pageWidth"),g.get("pageHeight"))!=("900","550"):z["failureReasons"].append("Native page size changed.")
 except Exception as e:z["failureReasons"].append("Native page parse failed: "+type(e).__name__)
 z["pass"]=not z["failureReasons"]
 return z
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("--lock",type=Path,required=True);a=ap.parse_args()
 final,tr,starter,r=lock_inputs(a.lock,"tool-library-handoff")
 n=native(starter,final,r);c=chronological(tr,r)
 print(json.dumps({"pass":n["pass"] and c["pass"],"native":n,"chronology":c,"artifactSha256":sha(final),"runLockSha256":sha(a.lock)},indent=2))
if __name__=="__main__":main()
