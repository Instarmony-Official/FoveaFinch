"""CPU-only repeat construction diagnostic for the exact existing stop marker."""
import argparse
import json
import time
from .run_shadow import ensure_checkpoint
from .fetch import ROOT
from .shadow_guard import MARKER_END

def run(label):
    if not label.isalnum():raise ValueError("Valid diagnostic label required")
    from transformers import AutoTokenizer
    from transformers.generation.stopping_criteria import StopStringCriteria
    local,_=ensure_checkpoint("08b")
    tokenizer=AutoTokenizer.from_pretrained(str(local),local_files_only=True,trust_remote_code=False)
    out=ROOT/"proof/vla-shadow/runs"/label
    out.mkdir(parents=True,exist_ok=False)
    rows=[]
    for i in range(4):
        t=time.perf_counter()
        criterion=StopStringCriteria(tokenizer,[MARKER_END])
        rows.append({"index":i+1,"firstInProcess":i==0,"stopStringCriteriaConstructionMs":round((time.perf_counter()-t)*1000,3)})
        print(rows[-1],flush=True)
    result={"scope":"CPU-only construction of the very same stop-string matching criterion. No model loaded or inference; does not establish end-to-end speed savings.",
      "vocabSize":len(tokenizer),"stopString":MARKER_END,"actualModelRequests":0,"actualGameInputs":0,"rows":rows}
    (out/"stop-string-host-only.json").write_bytes(json.dumps(result,indent=2).encode())
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--label",required=True);a=p.parse_args();run(a.label)
