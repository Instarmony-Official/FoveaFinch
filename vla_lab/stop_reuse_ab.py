"""Matched calibration A/B: same exact official stopping criterion, reuse only.

Two independent earlier calibration screens, four seeded paired calls, balanced
AB/BA order. Same input hashes, same model, sampling, token limit, actual logits
and generated token sequence. No formal corpus re-scoring, no real input.
"""
import argparse
import gc
import hashlib
import json
import time

from .corpus import CORPUS, ROOT, load_frozen
from .messages import make_image, make_messages, PREFILL
from .run_shadow import ensure_checkpoint, loading_json, write
from .shadow_guard import MARKER_END, ParseError, parse

PAIRS=[("mole",17001,("baseline","reuse")),
       ("tennis",17002,("reuse","baseline")),
       ("mole",17003,("reuse","baseline")),
       ("tennis",17004,("baseline","reuse"))]

def tensor_bytes(tensor, torch):
    return tensor.detach().cpu().contiguous().view(torch.uint8).numpy().tobytes()

def input_hash(inputs, torch):
    h=hashlib.sha256()
    for key,v in sorted(inputs.items()):
        h.update(key.encode());h.update(str(v.dtype).encode());h.update(str(tuple(v.shape)).encode());h.update(tensor_bytes(v,torch))
    return h.hexdigest()

def run(label,seconds=180):
    if not label.isalnum() or not 30<=seconds<=240:
        raise ValueError("Bounded calibration only")
    import torch
    import transformers
    from transformers import AutoProcessor,AutoModelForMultimodalLM
    from transformers.generation.stopping_criteria import StopStringCriteria,StoppingCriteriaList
    torch.set_num_threads(min(4,torch.get_num_threads()))
    out=ROOT/"proof/vla-shadow/runs"/label;out.mkdir(parents=True,exist_ok=False)
    result={"scope":"Actual matched 0.8B same-calibration AB/BA, exact stop-string criterion reuse only. Logits capture enabled in both arms; not formal model admission or live input.",
            "model":"THUSI-Lab/GameScaling-0.8B-S3","status":"started","pairsPlanned":len(PAIRS),"actualModelCalls":0,
            "actualGameInputs":0,"rows":[],"torch":torch.__version__,"transformers":transformers.__version__}
    path=out/"result.json";write(path,result)
    start=time.perf_counter();deadline=start+seconds;model=None
    try:
        local,meta=ensure_checkpoint("08b")
        if not torch.cuda.is_available():raise RuntimeError("Native CUDA unavailable")
        if torch.cuda.mem_get_info()[0]<meta["files"]["model.safetensors"][0]+2*1024**3:
            raise RuntimeError("GPU reserve insufficient")
        frozen,_=load_frozen()
        c=ROOT/"proof/skydive-calibration"
        frames={key:[c/f"{key}-active{i}.png" for i in range(4)] for key in ("mole","tennis")}
        if not all(p.is_file() for paths in frames.values() for p in paths):
            raise FileNotFoundError("Actual independent calibration frames absent")
        load_start=time.perf_counter()
        processor=AutoProcessor.from_pretrained(str(local),local_files_only=True,trust_remote_code=False)
        model,info=AutoModelForMultimodalLM.from_pretrained(str(local),dtype=torch.bfloat16,device_map={"":0},use_safetensors=True,
            trust_remote_code=False,local_files_only=True,low_cpu_mem_usage=True,output_loading_info=True)
        result["loadingInfo"]={k:loading_json(info.get(k,[])) for k in ("missing_keys","unexpected_keys","mismatched_keys","error_msgs")}
        if any(result["loadingInfo"].values()) or {str(x.device) for x in model.parameters()}!={"cuda:0"}:
            raise RuntimeError("Official model loading mismatch or not fully native CUDA")
        model.eval();torch.cuda.synchronize()
        result["coldLoadSeconds"]=round(time.perf_counter()-load_start,3)
        prompts={}
        for key,title,ptr in (("mole","Mole Patrol",[143,405]),("tennis","Table Tennis",[650,425])):
            clip={"id":key+"-calibration","title":title,"launch_pointer_px":ptr,"frames":[]}
            images=[make_image(p) for p in frames[key]]
            messages=make_messages(clip,CORPUS,frozen["rule_transcriptions"][key]["rule"],images)
            prompts[key]=processor.apply_chat_template(messages,tokenize=True,return_dict=True,return_tensors="pt",
                continue_final_message=True,add_generation_prompt=False)
        criterion=None
        def sample(key,seed,arm):
            nonlocal criterion
            if time.perf_counter()>=deadline:raise TimeoutError("Calibration deadline")
            inp=prompts[key]
            digest=input_hash(inp,torch);num_input=int(inp["input_ids"].shape[-1])
            gpu={k:v.to("cuda") for k,v in inp.items()}
            torch.manual_seed(seed);torch.cuda.manual_seed_all(seed)
            torch.cuda.synchronize();torch.cuda.reset_peak_memory_stats()
            extra=({"stop_strings":[MARKER_END]} if arm=="baseline" else
                   {"stop_strings":None,"stopping_criteria":StoppingCriteriaList([criterion])})
            result["actualModelCalls"]+=1
            t0=time.perf_counter()
            with torch.inference_mode():
                seq=model.generate(**gpu,**extra,tokenizer=processor.tokenizer,do_sample=True,
                    temperature=1.0,top_p=1.0,max_new_tokens=128, max_time=30,use_cache=True,
                    return_dict_in_generate=True,output_logits=True)
            torch.cuda.synchronize();t1=time.perf_counter()
            tokens=seq.sequences[0,num_input:].detach().cpu()
            continuation=processor.tokenizer.decode(tokens,skip_special_tokens=False,clean_up_tokenization_spaces=False)
            try:parse(PREFILL+continuation);native_valid=True
            except ParseError:native_valid=False
            if not seq.logits or len(seq.logits)!=int(tokens.numel()):
                raise ValueError("Actual generation logits count mismatch")
            hashes=[hashlib.sha256(tensor_bytes(x,torch)).hexdigest() for x in seq.logits]
            row={"arm":arm,"calibration":key,"seed":seed,"inputSha256":digest,"actualInputTokens":num_input,
                 "generatedTokenIds":tokens.tolist(),"actualGeneratedTokens":int(tokens.numel()),"logitStepSha256":hashes,
                 "nativeActionFormatValid":native_valid,"rawGeneratedContinuation":continuation,
                 "stopOutcome":"marker" if MARKER_END in continuation else ("eos" if len(tokens) and int(tokens[-1])==model.generation_config.eos_token_id else "other"),
                 "generationMs":round((t1-t0)*1000,3),"peakCudaAllocatedBytes":torch.cuda.max_memory_allocated(),
                 "peakCudaReservedBytes":torch.cuda.max_memory_reserved()}
            del seq,gpu,tokens
            return row
        warm=sample("mole",17000,"baseline")
        result["warmup"]=warm
        construct=time.perf_counter()
        criterion=StopStringCriteria(processor.tokenizer,[MARKER_END])
        result["reusableCriterionOneTimeConstructionMs"]=round((time.perf_counter()-construct)*1000,3)
        write(path,result)
        for key,seed,order in PAIRS:
            a,b=[sample(key,seed,arm) for arm in order]
            by={x["arm"]:x for x in (a,b)}
            base,reuse=by["baseline"],by["reuse"]
            same={
                "inputs":base["inputSha256"]==reuse["inputSha256"],
                "tokenIds":base["generatedTokenIds"]==reuse["generatedTokenIds"],
                "everyLogitStepBitwise":base["logitStepSha256"]==reuse["logitStepSha256"],
                "termination":base["stopOutcome"]==reuse["stopOutcome"]=="marker",
                "decodedContinuation":base["rawGeneratedContinuation"]==reuse["rawGeneratedContinuation"],
                "nativeFormat":base["nativeActionFormatValid"]==reuse["nativeActionFormatValid"]}
            pair={"calibration":key,"seed":seed,"order":list(order),"A_baseline":base,"B_reuse":reuse,"same":same,
                  "allSame":all(same.values()),"savedActualGenerationMs":round(base["generationMs"]-reuse["generationMs"],3)}
            result["rows"].append(pair);write(path,result)
            print(key,seed,"baseline",base["generationMs"],"reuse",reuse["generationMs"],"allSame",pair["allSame"],flush=True)
        result["status"]="complete";result["allPairedOutputsLogitsAndStopsIdentical"]=len(result["rows"])==len(PAIRS) and all(x["allSame"] for x in result["rows"])
        result["totalBaselineGenerationMs"]=round(sum(x["A_baseline"]["generationMs"] for x in result["rows"]),3)
        result["totalReuseGenerationMs"]=round(sum(x["B_reuse"]["generationMs"] for x in result["rows"]),3)
        result["totalReuseIncludingSetupMs"]=round(result["totalReuseGenerationMs"]+result["reusableCriterionOneTimeConstructionMs"],3)
    except Exception as e:
        result.update(status="stopped",errorType=type(e).__name__,description=str(e)[:200])
        print(result["status"],result["errorType"],flush=True)
    finally:
        result["totalSeconds"]=round(time.perf_counter()-start,3)
        if model is not None:del model
        gc.collect()
        if torch.cuda.is_available():torch.cuda.empty_cache()
        write(path,result)
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--label",required=True);p.add_argument("--seconds",type=int,default=180)
    a=p.parse_args();r=run(a.label,a.seconds)
    raise SystemExit(0 if r["status"]=="complete" and r["allPairedOutputsLogitsAndStopsIdentical"] else 2)
