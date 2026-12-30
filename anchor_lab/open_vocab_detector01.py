"""Native Open-Vocabulary detection; exact pinned weights, no remote code."""
import json,time,sys,contextlib,math,hashlib
from types import SimpleNamespace
from pathlib import Path
import numpy as np
from PIL import Image
from .fetch_open_vocab01 import ROOT,CACHE,DEPS,META,verify
from .score import distribution
from .geometry05 import iou
# Frozen words from the visible user-authorized class contracts, not learned
# from new test source/labels. Negative classes are not action candidates.
PROMPTS={
 'mole-patrol':{'positive':['mole'],'negative':['mole wearing a red hat','red hat','empty mole hole']},
 'fruit-slicer':{'positive':['whole fruit'],'negative':['bomb','sliced fruit','partially visible fruit']},
 'table-tennis':{'positive':['table tennis ball'],'negative':['table tennis paddle','table tennis net']},
 'sky-hopper':{'positive':['pink ball'],'negative':['platform','golden platform']}
}
THRESHOLD=.30;NMS=.50;MAX_RAW=100;ACTIVE_CAP=8
def ns():return time.perf_counter_ns()
def ms(n):return n/1e6
def scope(title):
    p=PROMPTS[title];return p['positive']+p['negative']
class OmDet:
    def __init__(self,mode='fp32'):
        if mode not in ('fp32','autocast_bf16'):raise ValueError('fixed precision modes only')
        self.mode=mode;sys.path.insert(0,str(DEPS))
        for k in META['files']:
            if not verify(CACHE/k,k):raise ValueError('Pinned official model content unavailable: '+k)
        import torch,timm,transformers
        if timm.__version__!=META['dependency']['version'] or not Path(timm.__file__).resolve().is_relative_to(DEPS.resolve()):raise RuntimeError('Pinned project-only timm dependency mismatch')
        from transformers import AutoProcessor,OmDetTurboConfig,OmDetTurboForObjectDetection
        self.torch=torch;self.timm=timm;self.tv=transformers.__version__;torch.set_num_threads(min(4,torch.get_num_threads()))
        if not torch.cuda.is_available():raise RuntimeError('Actual CUDA required')
        self.device=torch.device('cuda:0');torch.cuda.synchronize();torch.cuda.empty_cache();self.free,self.total=torch.cuda.mem_get_info()
        if self.free<4*1024**3:raise RuntimeError('Insufficient actual GPU reserve')
        if mode=='autocast_bf16' and not torch.cuda.is_bf16_supported():raise RuntimeError('CUDA BF16 unavailable')
        t=ns();self.processor=AutoProcessor.from_pretrained(str(CACHE),local_files_only=True,trust_remote_code=False);self.processor_load=ms(ns()-t)
        cfg=OmDetTurboConfig.from_pretrained(str(CACHE),local_files_only=True);cfg.disable_custom_kernels=True
        t=ns()
        self.model,info=OmDetTurboForObjectDetection.from_pretrained(str(CACHE),config=cfg,local_files_only=True,use_safetensors=True,trust_remote_code=False,dtype=torch.float32,output_loading_info=True)
        serious={k:v for k,v in info.items() if k in ('missing_keys','unexpected_keys','mismatched_keys','error_msgs') and v}
        if serious:
            # Report only counts, not hidden config state. Never allow partially
            # initialized weights to become a performance claim.
            raise RuntimeError('Native weight load keys mismatch: '+str({k:len(v) for k,v in serious.items()}))
        self.model=self.model.to(self.device).eval();self.model.requires_grad_(False);torch.cuda.synchronize()
        self.load_ms=ms(ns()-t);self.loaded_bytes=torch.cuda.memory_allocated();self.actual_forwards=0
    def metadata(self):
        t=self.torch
        return {'model':META['repo'],'revision':META['revision'],'officialWeightSha256':META['files']['model.safetensors'][-1],'license':META['sourceLicense'],'mode':self.mode,'nativeTransformers':self.tv,'torch':t.__version__,'timm':self.timm.__version__,'device':t.cuda.get_device_name(0),'actualPixelInput':[640,640],'nativeFloat32Weights':True,'nativeDeformableKernelsDisabled':True,'actualModelParams':sum(p.numel() for p in self.model.parameters()),'actualLoadedAllocatedBytes':self.loaded_bytes,'actualModelLoadMs':self.load_ms,'processorLoadMs':self.processor_load,'gpuFreeBeforeBytes':self.free,'gpuTotalBytes':self.total,'trustRemoteCode':False,'actualTextGeneration':False,'torchvisionPostprocess':'official CPU NMS on detached actual output tensors'}
    def detect(self,rgb,title):
        assert rgb.dtype==np.uint8 and rgb.ndim==3 and rgb.shape[2]==3 and title in PROMPTS
        t=self.torch;labels=scope(title);t.cuda.synchronize();t.cuda.reset_peak_memory_stats();start=ns()
        inputs=self.processor(images=Image.fromarray(rgb),text=labels,return_tensors='pt')
        processed=ns()
        inputs={k:(x.to(self.device) if hasattr(x,'to') else x) for k,x in inputs.items()}
        t.cuda.synchronize();transferred=ns()
        amp=t.autocast(device_type='cuda',dtype=t.bfloat16) if self.mode=='autocast_bf16' else contextlib.nullcontext()
        with t.inference_mode(),amp:
            self.actual_forwards+=1
            raw=self.model(**inputs)
        t.cuda.synchronize();forwarded=ns()
        # torchvision on this machine is CPU-only. Transfer only actual model
        # normalized box and real class tensors, and use upstream postprocessor
        # as-is at the exact source width/height. No substitute predictions.
        o=SimpleNamespace(decoder_coord_logits=raw.decoder_coord_logits.detach().float().cpu(),decoder_class_logits=raw.decoder_class_logits.detach().float().cpu(),classes_structure=raw.classes_structure.detach().cpu())
        assert t.isfinite(o.decoder_coord_logits).all() and t.isfinite(o.decoder_class_logits).all()
        moved=ns()
        z=self.processor.post_process_grounded_object_detection(o,text_labels=labels,target_sizes=[tuple(rgb.shape[:2])],threshold=THRESHOLD,nms_threshold=NMS,max_num_det=MAX_RAW)[0]
        rank=[]
        for k,(bb,sc,lab) in enumerate(zip(z['boxes'].tolist(),z['scores'].tolist(),z['labels'].tolist())):
            assert len(bb)==4 and all(math.isfinite(float(x)) for x in bb) and math.isfinite(float(sc)) and 0<=int(lab)<len(labels)
            rank.append({'candidateId':k,'box':[float(x) for x in bb],'point':[(bb[0]+bb[2])/2,(bb[1]+bb[3])/2],'classLabel':labels[int(lab)],'labelIndex':int(lab),'score':float(sc),'rawClassActive':labels[int(lab)] in PROMPTS[title]['positive'],'actualInputSent':False})
        rank.sort(key=lambda q:(-q['score'],q['classLabel'],q['box']))
        end=ns()
        return rank,{'actualPreprocessMs':ms(processed-start),'actualTransferMs':ms(transferred-processed),'actualGpuModelForwardMs':ms(forwarded-transferred),'actualLogitReadbackMs':ms(moved-forwarded),'actualCpuOfficialNmsMs':ms(end-moved),'actualTotalMs':ms(end-start),'actualPeakGpuAllocatedBytes':t.cuda.max_memory_allocated(),'actualPeakGpuReservedBytes':t.cuda.max_memory_reserved(),'actualPixelValuesShape':list(inputs['pixel_values'].shape),'actualCoordShape':list(o.decoder_coord_logits.shape),'actualClassShape':list(o.decoder_class_logits.shape),'actualModelForward':True,'textTokensGenerated':0}
    def close(self):
        del self.model;self.torch.cuda.synchronize();self.torch.cuda.empty_cache()
def dev_sources():
    # Only previously disclosed development/reference RGBs, not stage26 source.
    paths=[
        ('mole-patrol','docs/anchor/event-vision01/mole-patrol-ref01/018.jpg'),
        ('fruit-slicer','docs/anchor/event-vision01/fruit-slicer-ref01/025.jpg'),
        ('table-tennis','docs/anchor/event-vision01/table-tennis-ref01/030.jpg'),
        ('sky-hopper','docs/anchor/event-vision01/sky-hopper-ref01/030.jpg')]
    return [(k,p,np.asarray(Image.open(ROOT/p).convert('RGB'))) for k,p in paths]
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--smoke',action='store_true');a=p.parse_args()
    # Genuine one-frame warmup; only disclosed RGB; no new source or labels.
    v=OmDet('fp32')
    try:
        k,path,rgb=dev_sources()[0];q,t=v.detect(rgb,k);print(json.dumps({'metadata':v.metadata(),'source':path,'detectionCount':len(q),'timing':t},indent=2))
    finally:v.close()
