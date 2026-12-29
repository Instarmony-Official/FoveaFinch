"""Installed native Transformers class/processor compatibility, not model loading."""
import inspect,json
from pathlib import Path
import torch,transformers
from transformers import AutoConfig,AutoModelForMultimodalLM,AutoProcessor,GenerationConfig
from .fetch import CACHE,META,ROOT,hash_file
from .corpus import PUBLIC,load_public,public_images
from .messages import make_messages,PREFILL
def main():
    meta=META["models"]["2b"];p=CACHE/"2b"
    for name,spec in meta["files"].items():
        if name!="model.safetensors" and not hash_file(p/name,spec):raise ValueError("Metadata hash mismatch")
    cfg=AutoConfig.from_pretrained(str(p),local_files_only=True,trust_remote_code=False)
    cls=AutoModelForMultimodalLM._model_mapping[type(cfg)]
    signature=inspect.signature(cls.forward)
    fields={k:k in signature.parameters for k in ("input_ids","attention_mask","pixel_values","image_grid_thw","mm_token_type_ids")}
    proc=AutoProcessor.from_pretrained(str(p),local_files_only=True,trust_remote_code=False)
    m,_=load_public();r=m["attempts"][0]
    msgs=make_messages(r,PUBLIC,m["rule_transcriptions"]["mole"]["rule"],public_images(r))
    prefix=proc.apply_chat_template(msgs,tokenize=False,continue_final_message=True,add_generation_prompt=False)
    inputs=proc.apply_chat_template(msgs,tokenize=True,return_dict=True,return_tensors="pt",continue_final_message=True,add_generation_prompt=False)
    result={"scope":"Native mapping, processor and generation API fields statically/processor verified; no model weights loaded, no actual generation.",
      "transformersInstalled":transformers.__version__,"torchInstalled":torch.__version__,"declaredCheckpointTransformers":cfg.transformers_version,
      "mappedConfig":type(cfg).__name__,"mappedClass":cls.__name__,"processorClass":type(proc).__name__,"forwardSignatureHasProcessorFields":fields,
      "officialEmptyThinkPrefillExact":prefix.endswith(PREFILL),"actualPublicFrameInputShapes":{k:list(v.shape) for k,v in inputs.items()},
      "generationConfigHasStopStrings":hasattr(GenerationConfig(),"stop_strings"),"generationConfigHasMaxTime":hasattr(GenerationConfig(),"max_time"),
      "cudaAvailable":torch.cuda.is_available()}
    (PUBLIC/"native-interface.json").write_text(json.dumps(result,indent=2),encoding="utf8")
    assert all(fields.values()) and result["officialEmptyThinkPrefillExact"] and result["actualPublicFrameInputShapes"]["image_grid_thw"]==[6,3]
    print(json.dumps(result,indent=2))
if __name__=="__main__":main()
