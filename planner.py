"""Local LLM -> declarative selector -> ticket. No remote inference or arbitrary tools."""
import os,time,threading
from pathlib import Path
os.environ.setdefault("HF_HUB_OFFLINE","1")
os.environ.setdefault("TRANSFORMERS_OFFLINE","1")
LOCK=threading.Lock();STATE={}
def modelpath():
    root=Path(__file__).resolve().parent/".models"
    big=root/"Qwen3-4B-Instruct-2507"
    return os.getenv("FOVEA_MODEL",str(big if all((big/f"model-{i:05d}-of-00003.safetensors").is_file() for i in range(1,4)) else root/"Qwen3-0.6B"))
def local_model():
    if STATE:return STATE
    import torch
    from transformers import AutoTokenizer,AutoModelForCausalLM
    t=time.perf_counter();path=modelpath()
    tok=AutoTokenizer.from_pretrained(path,local_files_only=True,trust_remote_code=False);tok.padding_side="left"
    dev="cuda:0" if torch.cuda.is_available() else "cpu"
    mdl=AutoModelForCausalLM.from_pretrained(path,local_files_only=True,trust_remote_code=False,dtype=torch.bfloat16 if dev.startswith("cuda") and torch.cuda.is_bf16_supported() else (torch.float16 if dev.startswith("cuda") else torch.float32)).to(dev).eval()
    STATE.update(tok=tok,model=mdl,device=dev,path=path,loadMs=round((time.perf_counter()-t)*1000));return STATE
def decide(req):
    start=time.perf_counter()
    with LOCK:
        import torch
        st=local_model();tok=st['tok']
        colors={'red':'coral','blue':'teal','yellow':'gold'};rev={v:k for k,v in colors.items()}
        # Grounding is exclusively a transformer of current visible pixels, never the game world.
        scene=[s for s in req['scene'] if s['color'] in rev]
        evidence='; '.join(f"{rev[s['color']]}: horizontal position {s['x']:.2f}, distance to beam {s['distance']:.2f}" for s in scene)
        prev=req.get('previous','')[:140]
        goal=req['goal'][:240]
        latest=f"Current instruction: {goal}"
        common="You interpret directions for a photographer. Paper birds are red, blue (teal), and yellow (gold). "
        # Factor semantic reasoning from exact coordinate comparisons. One batched forward pass.
        tasks=[
          (common+"Classify the requested selection method: direct = target one particular color; near = choose the nearest bird to the light; far = choose the farthest; stop = pause, no request, impossible, or cannot identify target. '不要红，改蓝' means direct. Only output direct, near, far, or stop.",["direct","near","far","stop"]),
          ("You select a bird for a photograph. The colors are red, blue, and yellow. Follow the latest user request. If the request is to stop, answer none. Output only the English color name (red, blue, yellow) or none.",["red","blue","yellow","none"]),
          (common+"Which color does the latest request explicitly FORBID photographing? Report only a rejected color and never a requested color. If there is no explicitly excluded color, answer none. 'Ignore red' means red. '拍最近的一只' means none. Only output red, blue, yellow, or none.",["red","blue","yellow","none"])
        ]
        prompts=[]
        for system,_ in tasks:
            # Scores concern language semantics only. Exact position ranking is grounded externally
            # from the fresh pixel scene, so numeric evidence cannot distract the small LM.
            user=goal  # Explicit replacement semantics: prior task is revoked, not appended.
            prompts.append(tok.apply_chat_template([{"role":"system","content":system},{"role":"user","content":user}],tokenize=False,add_generation_prompt=True,enable_thinking=False))
        enc=tok(prompts,padding=True,return_tensors="pt").to(st['device']);before=time.perf_counter()
        with torch.inference_mode():logits=st['model'](**enc,use_cache=False).logits[:,-1,:].float()
        answers=[]
        for i,(_,words) in enumerate(tasks):
            ids=[tok.encode(w,add_special_tokens=False) for w in words]
            if any(len(x)!=1 for x in ids):raise ValueError("incompatible tokenizer")
            answers.append(words[int(logits[i,[x[0] for x in ids]].argmax().item())])
        mode,want,avoid=answers;color=colors.get(want);exclude=colors.get(avoid)
        if mode in ['near','far']:
            eligible=[s for s in scene if s['color']!=exclude]
            color=(min if mode=='near' else max)(eligible,key=lambda s:s['distance'])['color'] if eligible else None
        elif mode=='stop' or color==exclude:color=None
        return {"color":color,"selector":{"mode":mode,"requested":colors.get(want),"excluded":exclude},"backend":Path(st['path']).name,"device":st["device"],"inferenceMs":round((time.perf_counter()-before)*1000,1),"totalMs":round((time.perf_counter()-start)*1000,1),"inputTokens":int(enc['attention_mask'].sum().item()),"outputChoices":3,"modelLoadMs":st["loadMs"]}
