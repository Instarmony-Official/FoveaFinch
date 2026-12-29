"""Native Transformers offline-only visual-action inference.

Exact official weight hashes and prospectively frozen visible inputs/labels
required. No browser, input transport, OS events, or remote inference.
"""
import argparse,gc,json,time
from .fetch import ROOT,CACHE,META,hash_file
from .corpus import CORPUS,PUBLIC,load_frozen,load_public,public_images
from .messages import make_messages,make_image,PREFILL
from .shadow_guard import parse,ParseError,preview_events,MARKER_END
from .timing import dist

def loading_json(value):
    """Preserve actual loading diagnostics across Transformers versions."""
    if isinstance(value,(set,frozenset)):
        return [loading_json(x) for x in sorted(value,key=repr)]
    if isinstance(value,(list,tuple)):
        return [loading_json(x) for x in value]
    if isinstance(value,dict):
        return {str(k):loading_json(v) for k,v in value.items()}
    return value

def write(path,obj):
    tmp=path.with_name(path.name+".writing")
    tmp.write_text(json.dumps(obj,indent=2,ensure_ascii=False),encoding="utf8")
    tmp.replace(path)

def ensure_checkpoint(key):
    m=META["models"][key];d=CACHE/key
    for name,spec in m["files"].items():
        p=d/name
        if not p.is_file():raise FileNotFoundError("Verified checkpoint file absent: "+name)
        if not hash_file(p,spec):raise ValueError("Official exact hash mismatch: "+name)
    return d,m

class SampleFailure(Exception):
    def __init__(self,stage,invoked,cause):
        self.stage=stage;self.invoked=invoked;self.cause_name=type(cause).__name__
        super().__init__(self.cause_name+" at "+stage)

def sample(model,processor,torch,clip,corpus,rule,index,deadline,source="raw_png",images=None,public_image_loader=public_images,stop_criterion=None):
    invoked=False;stage="setup"
    try:
        torch.manual_seed(24014+index);torch.cuda.manual_seed_all(24014+index)
        torch.cuda.synchronize();torch.cuda.reset_peak_memory_stats()
        ts=time.perf_counter();stage="image_prepare"
        if images is None and source=="public_jpeg":images=public_image_loader(clip)
        messages=make_messages(clip,corpus,rule,images)
        t1=time.perf_counter();stage="processor"
        inp=processor.apply_chat_template(messages,tokenize=True,return_dict=True,return_tensors="pt",continue_final_message=True,add_generation_prompt=False)
        t2=time.perf_counter();stage="cuda_transfer"
        ids=int(inp["input_ids"].shape[-1]);n_images=int(inp["image_grid_thw"].shape[0])
        gpu=inp.to("cuda");torch.cuda.synchronize();t3=time.perf_counter()
        if time.perf_counter()>=deadline:raise TimeoutError("Session deadline before actual model invocation")
        time_budget=max(.5,min(30,deadline-t3));stage="generation"
        stop_options={"stop_strings":[MARKER_END]}
        if stop_criterion is not None:
            from transformers.generation.stopping_criteria import StoppingCriteriaList
            stop_options={"stop_strings":None,"stopping_criteria":StoppingCriteriaList([stop_criterion])}
        invoked=True
        with torch.inference_mode():
            seq=model.generate(**gpu,**stop_options,do_sample=True,temperature=1.0,top_p=1.0,max_new_tokens=128,
                tokenizer=processor.tokenizer,max_time=time_budget,use_cache=True,return_dict_in_generate=True)
        torch.cuda.synchronize(); t4=time.perf_counter();stage="decode_parse"
        generated=seq.sequences[0,ids:].detach().cpu()
        continuation=processor.tokenizer.decode(generated,skip_special_tokens=False,clean_up_tokenization_spaces=False)
        transcript=PREFILL+continuation
        a=None;scope=None;err=None
        try:a=parse(transcript);scope=preview_events(a,clip["id"].split("-",1)[0],clip["launch_pointer_px"])
        except ParseError as e:err=str(e)
        t5=time.perf_counter()
        row={"id":clip["id"],"inputSource":source,"actualModelRequests":1,"actualGameInputSent":False,"actualInputTokens":ids,
          "imageCount":n_images,"generatedTokens":int(generated.numel()),"rawGeneratedContinuation":continuation,
          "nativeActionFormatValid":a is not None,"parseError":err,"parsed":a.public() if a else None,"scope":scope,
          "finish":"action_end" if MARKER_END in continuation else "no_action_end",
          "imagePreparationMs":round((t1-ts)*1000,3),"processorMs":round((t2-t1)*1000,3),
          "cudaTransferMs":round((t3-t2)*1000,3),"modelGenerationMs":round((t4-t3)*1000,3),
          "decodeParseMs":round((t5-t4)*1000,3),"endToEndShadowMs":round((t5-ts)*1000,3),
          "peakCudaAllocatedBytes":torch.cuda.max_memory_allocated(),"peakCudaReservedBytes":torch.cuda.max_memory_reserved(),
          "cudaFreeBytesAfter":torch.cuda.mem_get_info()[0]}
        del seq,gpu,inp,messages,generated
        return row
    except Exception as e:raise SampleFailure(stage,invoked,e) from None

def run(key,label,seconds,public_frames=False,corpus_key="01",reuse_stop=False):
    if not label.isalnum() or not 30<=seconds<=1500 or corpus_key not in ("01","02"):
        raise ValueError("Valid label, frozen corpus and bounded duration required")
    from . import corpus as original
    if corpus_key=="02":
        from . import corpus02 as dataset
    else:dataset=original
    out=ROOT/"proof/vla-shadow/runs"/label
    out.mkdir(parents=True,exist_ok=False)
    source="public_jpeg" if public_frames else "raw_png"
    status={"modelKey":key,"model":META["models"][key]["repo"],"revision":META["models"][key]["revision"],"status":"preflight",
      "inputSource":source,"actualModelRequests":0,"actualGameInputs":0,"rows":[],
      "corpusKey":corpus_key,"corpusManifestSha256":dataset.MANIFEST_HASH,"labelsSha256":dataset.LABELS_HASH,
      "explicitReusableStopCriterion":bool(reuse_stop)}
    path=out/"result.json";write(path,status)
    try:
        corpus,_=(dataset.load_public() if public_frames else dataset.load_frozen()) # only integrity; no labels passed to model.
        planned=len(corpus["attempts"]);minimum_format=29 if corpus_key=="01" else (95*planned+99)//100
        status.update(planned=planned,nativeFormatThreshold=minimum_format)
        rules=corpus["rule_transcriptions"]
        st=time.perf_counter();local,model_meta=ensure_checkpoint(key)
        status["officialHashVerificationSeconds"]=round(time.perf_counter()-st,3)
    except Exception as e:
        status.update(status="blocked_before_model_load",blockerType=type(e).__name__,blocker=str(e)[:240])
        write(path,status);print(status["status"],status["blocker"],flush=True);return status
    import torch
    from transformers import AutoProcessor,AutoModelForMultimodalLM
    torch.set_num_threads(min(4,torch.get_num_threads()))
    if not torch.cuda.is_available():
        status.update(status="blocked_no_native_cuda");write(path,status);return status
    torch.cuda.synchronize();torch.cuda.empty_cache()
    free,total=torch.cuda.mem_get_info()
    status.update(cudaDevice=torch.cuda.get_device_name(0),cudaDeviceTotalBytes=total,cudaFreeBeforeLoadBytes=free)
    if free<model_meta["files"]["model.safetensors"][0]+2*1024**3:
        status.update(status="blocked_gpu_memory_reserve");write(path,status);return status
    t0=time.perf_counter();deadline=t0+seconds;model=None
    try:
        torch.cuda.reset_peak_memory_stats()
        processor=AutoProcessor.from_pretrained(str(local),local_files_only=True,trust_remote_code=False)
        loaded=AutoModelForMultimodalLM.from_pretrained(str(local),dtype=torch.bfloat16,device_map={"":0},use_safetensors=True,
            trust_remote_code=False,local_files_only=True,low_cpu_mem_usage=True,output_loading_info=True)
        if not isinstance(loaded,tuple) or len(loaded)!=2:raise RuntimeError("Loading integrity information unavailable")
        model,info=loaded;del loaded
        status["loadingInfo"]={k:loading_json(info.get(k,[])) for k in ("missing_keys","unexpected_keys","mismatched_keys","error_msgs")}
        if any(status["loadingInfo"].values()):raise RuntimeError("Checkpoint/model loading mismatch")
        model.eval();torch.cuda.synchronize()
        devices={str(p.device) for p in model.parameters()}
        if devices!={"cuda:0"}:raise RuntimeError("Parameters not fully on native CUDA; no CPU/offload claim")
        status.update(status="loaded",coldLoadSeconds=round(time.perf_counter()-t0,3),modelClass=type(model).__name__,
          parameterDevices=list(devices),coldLoadPeakCudaAllocatedBytes=torch.cuda.max_memory_allocated(),coldLoadPeakCudaReservedBytes=torch.cuda.max_memory_reserved())
        write(path,status)
        if time.perf_counter()>=deadline:raise TimeoutError("Deadline during cold load")
        # Separate real previous calibration frames, no evaluated clip repeated as warmup.
        calibration=ROOT/"proof/skydive-calibration"
        warm_paths=[calibration/f"mole-active{i}.png" for i in range(4)]
        warm_clip={"id":"mole-warmup","title":"Mole Patrol","launch_pointer_px":[143,405],"frames":[]}
        if all(p.is_file() for p in warm_paths):warm_images=[make_image(p) for p in warm_paths]
        else:warm_images=[make_image(ROOT/"docs/skydive/evidence/dev01-mole/request-1.png")]
        prefill=processor.apply_chat_template(make_messages(warm_clip,CORPUS,rules["mole"]["rule"],warm_images),tokenize=False,continue_final_message=True,add_generation_prompt=False)
        if not prefill.endswith(PREFILL):raise ValueError("Official empty-thinking prefix incompatible")
        try:
            warm=sample(model,processor,torch,warm_clip,CORPUS,rules["mole"]["rule"],-1,deadline,"actual_calibration",warm_images)
        except SampleFailure as e:
            status.update(status="warmup_failed_before_admission",actualModelRequests=int(e.invoked),warmupFailure={"stage":e.stage,"errorType":e.cause_name,"actualModelRequests":int(e.invoked)})
            write(path,status);return status
        status.update(warmup=warm,actualModelRequests=1);write(path,status)
        stop_criterion=None
        if reuse_stop:
            from transformers.generation.stopping_criteria import StopStringCriteria
            setup_start=time.perf_counter()
            stop_criterion=StopStringCriteria(processor.tokenizer,[MARKER_END])
            status["reusableStopCriterionConstructionMs"]=round((time.perf_counter()-setup_start)*1000,3)
            write(path,status)
        for i,r in enumerate(corpus["attempts"]):
            if time.perf_counter()>=deadline:
                status["rows"].append({"id":r["id"],"notRun":"wall_deadline","actualModelRequests":0});continue
            try:
                row=sample(model,processor,torch,r,dataset.CORPUS,rules[r["id"].split("-")[0]]["rule"],i,deadline,source,
                    public_image_loader=dataset.public_images,stop_criterion=stop_criterion)
            except SampleFailure as e:
                row={"id":r["id"],"actualModelRequests":int(e.invoked),"actualGameInputSent":False,"errorType":e.cause_name,"stage":e.stage,"nativeActionFormatValid":False}
                status["rows"].append(row);status["actualModelRequests"]+=int(e.invoked)
                # Never repeat OOM/unknown generation failure on a live GPU.
                status.update(status="failed_during_inference",errorType=e.cause_name)
                for q in corpus["attempts"][i+1:]:status["rows"].append({"id":q["id"],"notRun":"inference_error","actualModelRequests":0})
                write(path,status);break
            status["rows"].append(row);status["actualModelRequests"]+=1;write(path,status)
            print(r["id"],"end-to-end ms",row["endToEndShadowMs"],"valid",row["nativeActionFormatValid"],"scope",bool(row["scope"]["scopeOK"]) if row.get("scope") else False,flush=True)
        measured=[r for r in status["rows"] if "endToEndShadowMs" in r]
        valid=sum(r.get("nativeActionFormatValid",False) for r in measured)
        scope_ok=sum(bool(r.get("scope",{}).get("scopeOK")) for r in measured if r.get("scope"))
        lat=dist([r["endToEndShadowMs"] for r in measured])
        status["status"]="shadow_completed" if len(measured)==planned else ("shadow_incomplete" if status.get("status")=="loaded" else status.get("status"))
        status["summary"]={"measured":len(measured),"planned":planned,"nativeFormatValid":valid,"scopeOK":scope_ok,"fullEndToEndShadowLatencyMs":lat,
          "latencyFormatAdmissionOnly":len(measured)==planned and valid>=minimum_format and lat.get("p95",1e9)<=500,
          "semanticAdmission":"pending independent pre-frozen label audit; not a game score",
          "actualGameInputs":0,"neverAutomaticallyLive":True,"maxCudaAllocatedBytes":max((r.get("peakCudaAllocatedBytes",0) for r in measured),default=0)}
        print(json.dumps(status["summary"],indent=2),flush=True)
    except Exception as e:
        status.update(status="native_load_or_warmup_blocked",errorType=type(e).__name__,errorDescription=str(e)[:240])
        print(status["status"],status["errorType"],flush=True)
    finally:
        status["elapsedAfterPreflightSeconds"]=round(time.perf_counter()-t0,3)
        if model is not None:del model
        gc.collect();torch.cuda.empty_cache();write(path,status)
    return status
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("model",choices=META["models"]);p.add_argument("--label",required=True);p.add_argument("--seconds",type=int,default=900);p.add_argument("--public-frames",action="store_true")
    p.add_argument("--corpus",choices=("01","02"),default="01");p.add_argument("--reuse-stop",action="store_true");a=p.parse_args()
    result=run(a.model,a.label,a.seconds,a.public_frames,a.corpus,a.reuse_stop)
    if result["status"]!="shadow_completed":raise SystemExit(2)
