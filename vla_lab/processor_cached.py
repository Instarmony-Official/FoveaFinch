"""CPU/GPU-copy diagnostic of reusable history image cache; NO model inference."""
import hashlib,json,time
from io import BytesIO
from pathlib import Path
from PIL import Image
import torch
from transformers import AutoProcessor
from .corpus import load_frozen,CORPUS,ROOT,PUBLIC
from .messages import RESOLUTION,make_messages
from .fetch import CACHE,META,hash_file
from .timing import dist

def convert(im):
    buf=BytesIO();im.convert("RGB").resize(RESOLUTION,Image.Resampling.LANCZOS).save(buf,format="JPEG",quality=90)
    b=buf.getvalue()
    return Image.open(BytesIO(b)).convert("RGB"),hashlib.sha256(b).hexdigest()
def main():
    model=META["models"]["2b"];path=CACHE/"2b"
    for name,spec in model["files"].items():
        if name!="model.safetensors" and not hash_file(path/name,spec):raise ValueError("Metadata hash mismatch")
    m,_=load_frozen();rules=m["rule_transcriptions"]
    public=json.loads((PUBLIC/"corpus01-model-inputs.json").read_text())
    hashes={f["sourceRawPNG"]:f["modelRepresentationSha256"] for f in public["files"]}
    torch.set_num_threads(min(4,torch.get_num_threads()));cuda=torch.cuda.is_available()
    processor=AutoProcessor.from_pretrained(str(path),local_files_only=True,trust_remote_code=False)
    rows=[]
    for r in m["attempts"]:
        # Separate warm prior-frame cache: actual same historical screenshots,
        # exact same RGB/JPEG representation. Disk I/O and earlier frames are
        # paid/recorded before the current-frame cycle.
        prev_t=time.perf_counter();previous=[]
        for f in r["frames"][:-1]:
            im=Image.open(CORPUS/f["filename"]).convert("RGB")
            ready,digest=convert(im);assert digest==hashes[f["filename"]]
            previous.append(ready)
        history_ms=(time.perf_counter()-prev_t)*1000
        f=r["frames"][-1]
        read_t=time.perf_counter();current_raw=Image.open(CORPUS/f["filename"]).convert("RGB")
        source_read_ms=(time.perf_counter()-read_t)*1000
        if cuda:torch.cuda.synchronize()
        st=time.perf_counter();current,digest=convert(current_raw)
        after_img=time.perf_counter();assert digest==hashes[f["filename"]]
        messages=make_messages(r,CORPUS,rules[r["id"].split("-")[0]]["rule"],previous+[current])
        inputs=processor.apply_chat_template(messages,tokenize=True,return_dict=True,return_tensors="pt",continue_final_message=True,add_generation_prompt=False)
        after_proc=time.perf_counter()
        if cuda:
            device=inputs.to("cuda");torch.cuda.synchronize();after_copy=time.perf_counter();del device
        else:after_copy=after_proc
        rows.append({"id":r["id"],"prior5ImageCacheBuildMs":round(history_ms,3),"actualCurrentDiskReadMsExcluded":round(source_read_ms,3),
          "currentInMemoryImagePreparationMs":round(1000*(after_img-st),3),"processorMs":round(1000*(after_proc-after_img),3),
          "cudaCopyMs":round(1000*(after_copy-after_proc),3) if cuda else None,"cachedHistoryPreModelCycleMs":round(1000*(after_copy-st),3),
          "inputTokens":int(inputs["input_ids"].shape[-1]),"identicalJPEGHashes":True,"modelCalls":0})
        del current,current_raw,previous,messages,inputs
    if cuda:torch.cuda.synchronize();torch.cuda.empty_cache()
    report={"method":"diagnostic only: previously converted five true history frames cached; one actual current RGB memory frame converted then same full processor/CUDA copy. All JPEG hashes identical. Prior cache build and disk read excluded from cycle but separately recorded. No model, no live capture, no action, no KV/prefill cache claim.","rows":rows}
    for k in ("prior5ImageCacheBuildMs","actualCurrentDiskReadMsExcluded","currentInMemoryImagePreparationMs","processorMs","cudaCopyMs","cachedHistoryPreModelCycleMs"):
        report[k+"Distribution"]=dist([r[k] for r in rows if r[k] is not None])
    (PUBLIC/"processor-cached-history.json").write_text(json.dumps(report,indent=2),encoding="utf8")
    print(json.dumps({k:v for k,v in report.items() if k!="rows"},indent=2))
if __name__=="__main__":main()
