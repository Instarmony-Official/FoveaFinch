"""Independent exact native chart evaluator; only after locked controller stop."""
import argparse,json,sys
from pathlib import Path
from score_common import *
REPO=HERE.parents[2]
def native(starter,final,r):
 sys.path.insert(0,str(REPO))
 from diagram31_lab.score import score_native,read_graph_model
 z=score_native(final,starter,r["fixture"],r)
 try:
  g=read_graph_model(final)
  if (g.get("pageWidth"),g.get("pageHeight"))!=("900","550"):z["failureReasons"].append("Native diagram page size changed.")
 except Exception as e:z["failureReasons"].append("Native page invalid: "+type(e).__name__)
 z["pass"]=not z["failureReasons"];return z
def main():
 p=argparse.ArgumentParser();p.add_argument("--lock",type=Path,required=True);a=p.parse_args()
 n,tr,starter,r,_=lock_inputs(a.lock,"diagram");x=native(starter,n,r);c=diagram_chronology(tr,r)
 print(json.dumps({"pass":x["pass"] and c["pass"],"native":x,"chronology":c,"artifactSha256":sha(n),"runLockSha256":sha(a.lock)},indent=2))
if __name__=="__main__":main()
