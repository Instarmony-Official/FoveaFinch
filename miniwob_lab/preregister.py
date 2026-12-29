"""Generate fixed seed inventory before any evaluation observation."""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
FAMILIES=("click-checkboxes-transfer","form-sequence","use-autocomplete")
def main():
    rows=[]
    for task in FAMILIES:
        for i in range(4):
            seed=int.from_bytes(hashlib.sha256(f"finch-miniwob-v1.1-20261229|{task}|{i}".encode()).digest()[:4],"big") % (2**31-1)
            rows.append(dict(task=task,seed=seed,index=i,dataMode="test" if task=="click-checkboxes-transfer" else "train"))
    assert len(set(q["seed"] for q in rows))==12
    result={"upstreamCommit":"a7658beb68e1d3572329e06734c5822bd284ddc8","upstreamTag":"v1.1","license":"MIT","rows":rows,"developmentSeeds":[101,202],
     "orderedFamilies":list(FAMILIES),"primaryFamily":FAMILIES[0],"officialFirst":True,"relaxedMs":300000,
     "model":"Qwen3-8B Q6_K, llama.cpp b13741 Vulkan, thinking on, 4096 native output, 8192 context","maxModelCallsPerEpisode":6,"localPrimitiveLimit":25,"wallBudgetSeconds":1500,
     "stopRule":"Run primary family four official pairs, then four 300s nonstandard pairs; continue remaining families in listed order only while model/runtime budget safely accommodates both standard and relaxed paired trials. If resource, transfer or time cap prevents execution, report unrun seeds explicitly. Never choose seeds by model/OCR/reward success."}
    (ROOT/"registration.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    print([(r["task"],r["seed"]) for r in rows])
if __name__=="__main__":main()
