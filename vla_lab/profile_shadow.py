"""Three actual independent calibration diagnostics; not formal shadow results."""
import argparse
import gc
import importlib.util
import json
import time

from .corpus import CORPUS, ROOT, load_frozen
from .messages import make_image, make_messages, PREFILL
from .run_shadow import ensure_checkpoint, loading_json, write
from .shadow_guard import MARKER_END, ParseError, parse
from .timing import dist

def run(label, seconds=120):
    if not label.isalnum() or not 30<=seconds<=180:
        raise ValueError("Bounded diagnostic only")
    import torch
    from transformers import AutoProcessor, AutoModelForMultimodalLM
    from transformers.generation.streamers import BaseStreamer
    torch.set_num_threads(min(4,torch.get_num_threads()))
    out=ROOT/"proof/vla-shadow/runs"/label
    out.mkdir(parents=True,exist_ok=False)
    result={
        "scope":"Separate actual calibration, not frozen 30-clip formal corpus scoring. First-forward CUDA synchronization and token-streamer instrumentation add overhead.",
        "model":"THUSI-Lab/GameScaling-0.8B-S3","status":"started",
        "actualModelCalls":0,"actualGameInputs":0,"rows":[],
        "runtime":{"torch":torch.__version__,"cuda":torch.version.cuda,
                   "optionalModulePresent":{x:importlib.util.find_spec(x) is not None for x in ("fla","causal_conv1d","triton","bitsandbytes")}}
    }
    path=out/"profile.json";write(path,result)
    model=None;start=time.perf_counter();deadline=start+seconds
    try:
        if not torch.cuda.is_available():raise RuntimeError("CUDA unavailable")
        cpu_info,model_meta=ensure_checkpoint("08b")
        if torch.cuda.mem_get_info()[0]<model_meta["files"]["model.safetensors"][0]+2*1024**3:
            raise RuntimeError("GPU reserve insufficient")
        frozen,_=load_frozen()
        # Same earlier, separate actual calibration as official warmup. Do not
        # use any of the formal 30 clips or semantic labels in the prompt.
        calibration=ROOT/"proof/skydive-calibration"
        warm_paths=[calibration/f"mole-active{i}.png" for i in range(4)]
        if all(p.is_file() for p in warm_paths):
            images=[make_image(p) for p in warm_paths]
        else:
            images=[make_image(ROOT/"docs/skydive/evidence/dev01-mole/request-1.png")]
        clip={"id":"mole-warmup","title":"Mole Patrol","launch_pointer_px":[143,405],"frames":[]}
        rule=frozen["rule_transcriptions"]["mole"]["rule"]
        torch.cuda.empty_cache();torch.cuda.reset_peak_memory_stats()
        load_start=time.perf_counter()
        processor=AutoProcessor.from_pretrained(str(cpu_info),local_files_only=True,trust_remote_code=False)
        model,info=AutoModelForMultimodalLM.from_pretrained(str(cpu_info),dtype=torch.bfloat16,device_map={"":0},use_safetensors=True,
            trust_remote_code=False,local_files_only=True,low_cpu_mem_usage=True,output_loading_info=True)
        result["loadingInfo"]={k:loading_json(info.get(k,[])) for k in ("missing_keys","unexpected_keys","mismatched_keys","error_msgs")}
        if any(result["loadingInfo"].values()):raise RuntimeError("Weights loading mismatch")
        if {str(x.device) for x in model.parameters()}!={"cuda:0"}:raise RuntimeError("Not fully native CUDA")
        model.eval();torch.cuda.synchronize()
        result["coldLoadSeconds"]=round(time.perf_counter()-load_start,3)
        for i in range(3):
            if time.perf_counter()>=deadline:break
            torch.manual_seed(240160+i);torch.cuda.manual_seed_all(240160+i)
            torch.cuda.synchronize();torch.cuda.reset_peak_memory_stats()
            t0=time.perf_counter()
            msg=make_messages(clip,CORPUS,rule,images)
            inp=processor.apply_chat_template(msg,tokenize=True,return_dict=True,return_tensors="pt",
                continue_final_message=True,add_generation_prompt=False)
            tokens=int(inp["input_ids"].shape[-1]);n_images=int(inp["image_grid_thw"].shape[0])
            gpu=inp.to("cuda");torch.cuda.synchronize()
            t1=time.perf_counter();markers={};token_times=[]
            class TimestampStreamer(BaseStreamer):
                def __init__(self):self.prompt_seen=False;self.prompt_count=None
                def put(self,value):
                    now=time.perf_counter()
                    if not self.prompt_seen:
                        self.prompt_seen=True;self.prompt_count=int(value.numel());return
                    token_times.extend([now]*int(value.numel()))
                def end(self):pass
            stream=TimestampStreamer()
            def before_first(module,args):
                if "pre" not in markers:
                    torch.cuda.synchronize();markers["pre"]=time.perf_counter()
            def after_first(module,args,output):
                if "post" not in markers:
                    torch.cuda.synchronize();markers["post"]=time.perf_counter()
            h1=model.register_forward_pre_hook(before_first)
            h2=model.register_forward_hook(after_first)
            try:
                t2=time.perf_counter()
                result["actualModelCalls"]+=1
                with torch.inference_mode():
                    seq=model.generate(**gpu,do_sample=True,temperature=1.0,top_p=1.0,max_new_tokens=128,
                        stop_strings=[MARKER_END],tokenizer=processor.tokenizer,max_time=max(.5,min(30,deadline-t2)),use_cache=True,
                        return_dict_in_generate=True,streamer=stream)
                torch.cuda.synchronize();t3=time.perf_counter()
            finally:
                h1.remove();h2.remove()
            generated=seq.sequences[0,tokens:].detach().cpu()
            actual=int(generated.numel())
            continuation=processor.tokenizer.decode(generated,skip_special_tokens=False,clean_up_tokenization_spaces=False)
            try:parse(PREFILL+continuation);valid=True
            except ParseError:valid=False
            if stream.prompt_count!=tokens or len(token_times)!=actual:
                raise ValueError("Streamer token accounting mismatch")
            def ms(x):return round(x*1000,3)
            row={
                "index":i+1,"firstCalibrationInThisProcess":i==0,
                "images":n_images,"actualInputTokens":tokens,"actualGeneratedTokens":actual,"nativeActionFormatValid":valid,
                "processorAndCudaMs":ms(t1-t0),"instrumentedGenerationMs":ms(t3-t2),
                "firstForwardStartMs":ms(markers["pre"]-t2) if "pre" in markers else None,
                "firstForwardPrefillMs":ms(markers["post"]-markers["pre"]) if {"pre","post"}<=markers.keys() else None,
                "timeToFirstGeneratedTokenMs":ms(token_times[0]-t2) if token_times else None,
                "firstTokenToLastTokenMs":ms(token_times[-1]-token_times[0]) if token_times else None,
                "lastTokenToGenerationReturnMs":ms(t3-token_times[-1]) if token_times else None,
                "interTokenGapMs":dist([ms(b-a) for a,b in zip(token_times,token_times[1:])]),
                "peakCudaAllocatedBytes":torch.cuda.max_memory_allocated(),"peakCudaReservedBytes":torch.cuda.max_memory_reserved(),
            }
            result["rows"].append(row);write(path,result);print(json.dumps(row,ensure_ascii=False),flush=True)
            del seq,gpu,inp,generated
        result["status"]="calibration_complete" if len(result["rows"])==3 else "calibration_incomplete"
    except Exception as exc:
        result.update(status="calibration_stopped",errorType=type(exc).__name__,description=str(exc)[:180])
        print(result["status"],result["errorType"],flush=True)
    finally:
        result["totalSeconds"]=round(time.perf_counter()-start,3)
        if model is not None:del model
        gc.collect()
        if torch.cuda.is_available():torch.cuda.empty_cache()
        write(path,result)
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--label",required=True);p.add_argument("--seconds",type=int,default=120)
    a=p.parse_args()
    raise SystemExit(0 if run(a.label,a.seconds)["status"]=="calibration_complete" else 2)
