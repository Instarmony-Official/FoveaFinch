"""Real native processor and tiny CUDA-copy timings; explicitly NO model inference."""
import json,statistics,time
from pathlib import Path
import torch
from transformers import AutoProcessor
from .corpus import load_frozen,load_public,public_images,CORPUS,ROOT
from .messages import make_messages,PREFILL
from .fetch import CACHE,META,hash_file
def dist(a):
    a=sorted(a)
    if not a:return {"n":0}
    def q(x):
        i=(len(a)-1)*x; lo=int(i);hi=min(lo+1,len(a)-1)
        return round(a[lo]+(a[hi]-a[lo])*(i-lo),3)
    return {"n":len(a),"mean":round(statistics.mean(a),3),"p50":q(.5),"p95":q(.95),"max":round(a[-1],3)}

def main(public_frames=False):
    # Validate all nonweight official metadata; no model files required or loaded.
    model=META["models"]["2b"];path=CACHE/"2b"
    for name,spec in model["files"].items():
        if name!="model.safetensors" and not hash_file(path/name,spec):raise ValueError("Metadata hash mismatch "+name)
    m,_=(load_public() if public_frames else load_frozen());rules=m["rule_transcriptions"]
    torch.set_num_threads(min(4,torch.get_num_threads()))
    cuda=torch.cuda.is_available()
    if cuda:torch.cuda.synchronize();torch.cuda.empty_cache()
    st=time.perf_counter()
    processor=AutoProcessor.from_pretrained(str(path),local_files_only=True,trust_remote_code=False)
    load_ms=1000*(time.perf_counter()-st)
    rows=[]; prefix_exact=False
    for i,r in enumerate(m["attempts"]):
        if cuda:torch.cuda.synchronize()
        ts=time.perf_counter()
        messages=make_messages(r,CORPUS,rules[r["id"].split("-")[0]]["rule"],public_images(r) if public_frames else None)
        t1=time.perf_counter()
        if i==0:
            text=processor.apply_chat_template(messages,tokenize=False,continue_final_message=True,add_generation_prompt=False)
            prefix_exact=text.endswith(PREFILL)
            if not prefix_exact:raise ValueError("Official empty-thinking prefill incompatible")
            t1=time.perf_counter() # first row includes one diagnostic prefill verification
        inputs=processor.apply_chat_template(messages,tokenize=True,return_dict=True,return_tensors="pt",continue_final_message=True,add_generation_prompt=False)
        t2=time.perf_counter()
        if cuda:
            torch.cuda.reset_peak_memory_stats()
            device=inputs.to("cuda");torch.cuda.synchronize(); t3=time.perf_counter()
            peak=torch.cuda.max_memory_allocated()
            del device
        else:t3=t2;peak=None
        rows.append({"id":r["id"],"inputTokens":int(inputs["input_ids"].shape[-1]),"imageCount":int(inputs["image_grid_thw"].shape[0]),"pixelValuesShape":list(inputs["pixel_values"].shape),
            "imagePreparationMs":round((t1-ts)*1000,3),"processorMs":round((t2-t1)*1000,3),"cudaCopyMs":round((t3-t2)*1000,3) if cuda else None,
            "preModelTotalMs":round((t3-ts)*1000,3),"cudaPeakAllocatedBytesWithoutModel":peak,"actualModelCalls":0})
        del inputs,messages
    if cuda:torch.cuda.synchronize();torch.cuda.empty_cache()
    out={"inputSource":"public_preencoded_JPEG" if public_frames else "raw_native_PNG","method":"actual official metadata Qwen3VLProcessor, 6 real screen frames per clip; image preparation + tokenization + optional native CUDA copy only. NO weights loaded, NO generation, NO action, not model performance.","exactPrefillVerified":prefix_exact,"processorClass":type(processor).__name__,"processorLoadMs":round(load_ms,3),"cudaUsedOnlyForInputCopy":cuda,"cpuThreads":torch.get_num_threads(),"rows":rows}
    for k in ("imagePreparationMs","processorMs","cudaCopyMs","preModelTotalMs","inputTokens"):
        out[k+"Distribution"]=dist([r[k] for r in rows if r[k] is not None])
    p=ROOT/"docs/vla"/("processor-public-replay.json" if public_frames else "processor-only.json");p.write_text(json.dumps(out,indent=2),encoding="utf8")
    print(json.dumps({k:v for k,v in out.items() if k!="rows"},indent=2))
if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--public-frames",action="store_true");main(p.parse_args().public_frames)
