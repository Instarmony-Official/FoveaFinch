"""Frozen official local GameScaling vision tower only. No LM or action generation.
Pinned public checkpoint integrity checked, only model.visual.* tensors materialized.
"""
import argparse,json,time,hashlib,math
from pathlib import Path
import cv2,numpy as np
from PIL import Image
from vla_lab.fetch import CACHE,META,hash_file
ROOT=Path(__file__).resolve().parents[1]
CROP=256

def ms(ns):return ns/1e6
def now():return time.perf_counter_ns()
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,o):Path(p).write_bytes((json.dumps(o,indent=2,ensure_ascii=False)+'\n').encode('utf8'))

def square_crop(rgb,box,side=CROP):
    """Generic centered current neighborhood; no class/label or game input."""
    a,b,c,d=map(float,box);cx=(a+c)/2;cy=(b+d)/2;extent=max(24.,1.50*max(c-a,d-b));n=max(2,int(round(extent)));x=int(round(cx-n/2));y=int(round(cy-n/2));w=rgb.shape[1];h=rgb.shape[0];lx,ly,rx,ry=max(0,x),max(0,y),min(w,x+n),min(h,y+n)
    if rx<=lx or ry<=ly:raise ValueError('No current RGB crop')
    patch=np.full((n,n,3),114,np.uint8);patch[ly-y:ry-y,lx-x:rx-x]=rgb[ly:ry,lx:rx]
    return cv2.resize(patch,(side,side),interpolation=cv2.INTER_AREA if n>side else cv2.INTER_LINEAR)

class FrozenVision:
    def __init__(self,key='08b'):
        assert key in ('08b','2b');self.key=key;self.meta=META['models'][key];p=CACHE/key;self.path=p
        st=now()
        # Verify full official weights and metadata without materializing text.
        for name in ('config.json','preprocessor_config.json','model.safetensors'):
            if not hash_file(p/name,self.meta['files'][name]):raise ValueError('Pinned public checkpoint/config changed: '+name)
        self.hash_ms=ms(now()-st)
        import torch
        from safetensors import safe_open
        from transformers import AutoImageProcessor,__version__ as transformers_version
        from transformers.models.qwen3_5.configuration_qwen3_5 import Qwen3_5VisionConfig
        from transformers.models.qwen3_5.modeling_qwen3_5 import Qwen3_5VisionModel
        self.torch=torch;self.tv=transformers_version;torch.set_num_threads(min(4,torch.get_num_threads()));self.device=torch.device('cuda:0')
        if not torch.cuda.is_available() or not torch.cuda.is_bf16_supported():raise RuntimeError('Native CUDA BF16 unavailable')
        torch.cuda.synchronize();torch.cuda.empty_cache();self.free_before,self.total=torch.cuda.mem_get_info()
        if self.free_before<3*1024**3:raise RuntimeError('GPU reserve insufficient for isolated vision only')
        config=json.loads((p/'config.json').read_text('utf8'))['vision_config'];self.vision_config=config;vc=Qwen3_5VisionConfig(**config);vc._attn_implementation='sdpa'
        q=now();self.processor=AutoImageProcessor.from_pretrained(str(p),local_files_only=True,trust_remote_code=False,use_fast=True);self.processor_load_ms=ms(now()-q)
        q=now();default=torch.get_default_dtype()
        try:
            torch.set_default_dtype(torch.bfloat16);model=Qwen3_5VisionModel(vc)
        finally:torch.set_default_dtype(default)
        with safe_open(p/'model.safetensors',framework='pt',device='cpu') as f:
            names=[k for k in f.keys() if k.startswith('model.visual.')];state={k.removeprefix('model.visual.'):f.get_tensor(k) for k in names};self.tensor_count=len(state);self.tensor_bytes=sum(v.numel()*v.element_size() for v in state.values())
            mismatch=model.load_state_dict(state,strict=True);assert not mismatch.missing_keys and not mismatch.unexpected_keys
        del state
        self.model=model.to(device=self.device,dtype=torch.bfloat16).eval();self.model.requires_grad_(False);torch.cuda.synchronize();self.model_load_ms=ms(now()-q);self.allocation_baseline=torch.cuda.memory_allocated();self.reserved_baseline=torch.cuda.memory_reserved()
        self.merge=vc.spatial_merge_size;self.output_size=vc.out_hidden_size;self.actual_forwards=0
    def meta_row(self):
        return {'modelKey':self.key,'officialModel':self.meta['repo'],'revision':self.meta['revision'],'fullCheckpointShaVerified':self.meta['files']['model.safetensors'][-1],'actualVisualTensorCount':self.tensor_count,'actualVisualTensorBytes':self.tensor_bytes,'actualLoadedTextTensors':0,'visionDepth':self.vision_config['depth'],'visionHidden':self.vision_config['hidden_size'],'visionOutput':self.output_size,'imageProcessorType':type(self.processor).__name__,'transformers':self.tv,'torch':self.torch.__version__,'device':self.torch.cuda.get_device_name(0),'attention':'native torch SDPA (no new kernel install)','dtype':'BF16','hashVerificationMs':round(self.hash_ms,3),'processorLoadMs':round(self.processor_load_ms,3),'visionOnlyLoadMs':round(self.model_load_ms,3),'gpuFreeBeforeBytes':self.free_before,'gpuTotalBytes':self.total,'gpuLoadedAllocatedBytes':self.allocation_baseline,'gpuLoadedReservedBytes':self.reserved_baseline,'cropSize':[CROP,CROP]}
    def embed(self,patches):
        torch=self.torch;n=len(patches)
        if not 1<=n<=8 or any(p.shape!=(CROP,CROP,3) or p.dtype!=np.uint8 for p in patches):raise ValueError('Expected 1..8 exact current RGB crops')
        torch.cuda.synchronize();torch.cuda.reset_peak_memory_stats();t0=now()
        # Official image processor from pinned local file, no tokenizer/LM.
        inp=self.processor(images=[Image.fromarray(p) for p in patches],return_tensors='pt');t1=now()
        grid=inp['image_grid_thw'];pixels=inp['pixel_values'];assert grid.shape==(n,3) and all(t==1 and h==CROP//self.vision_config['patch_size'] and w==h for t,h,w in grid.tolist())
        grid_gpu=grid.to(self.device);px=pixels.to(device=self.device,dtype=torch.bfloat16);torch.cuda.synchronize();t2=now()
        with torch.inference_mode():self.actual_forwards+=1;out=self.model(px,grid_thw=grid_gpu)
        torch.cuda.synchronize();t3=now()
        # Mean-pooled merged visual representation plus center pooled region.
        # Equal crop shape and separate image attention segments, no text.
        merged=out.pooler_output;per=(CROP//self.vision_config['patch_size'])//self.merge
        assert tuple(merged.shape)==(n*per*per,self.output_size) and tuple(out.last_hidden_state.shape)==(n*(per*self.merge)**2,self.vision_config['hidden_size'])
        with torch.inference_mode():
            z=merged.float().reshape(n,per,per,self.output_size);global_mean=z.mean((1,2));lo=per//4;hi=per-lo;central=z[:,lo:hi,lo:hi].mean((1,2));g=torch.nn.functional.normalize(global_mean,dim=-1);c=torch.nn.functional.normalize(central,dim=-1);feat=torch.nn.functional.normalize(torch.cat((g,c),dim=-1),dim=-1).cpu().numpy()
        torch.cuda.synchronize();t4=now();assert feat.shape==(n,self.output_size*2) and np.isfinite(feat).all() and np.allclose(np.linalg.norm(feat,axis=1),1,atol=.002)
        row={'batch':n,'processorMs':round(ms(t1-t0),3),'h2dMs':round(ms(t2-t1),3),'visionForwardMs':round(ms(t3-t2),3),'poolAndReadbackMs':round(ms(t4-t3),3),'actualCropBatchMs':round(ms(t4-t0),3),'pixelValuesShape':list(pixels.shape),'gridThw':grid.tolist(),'mergedShape':list(merged.shape),'embeddingShape':list(feat.shape),'peakCudaAllocatedBytes':torch.cuda.max_memory_allocated(),'peakCudaReservedBytes':torch.cuda.max_memory_reserved(),'actualVisualForward':True,'actualGeneration':False}
        return feat,row
    def close(self):
        del self.model;self.torch.cuda.synchronize();self.torch.cuda.empty_cache()

def development_crops():
    # Previously disclosed data and arbitrary old visible regions, no new heldout.
    refs=[('docs/anchor/corpus06/clip01/000.jpg',(0,220,90,280)),('docs/anchor/corpus06/clip04/040.jpg',(430,300,480,350)),('docs/anchor/corpus06/clip06/040.jpg',(450,360,500,410)),('docs/anchor/corpus06/clip08/040.jpg',(420,300,490,370)),('docs/anchor/corpus06/clip11/000.jpg',(348,213,421,299)),('docs/anchor/class-instance01/cal-a/cal-a-01.jpg',(540,363,612,452)),('docs/anchor/class-instance01/cal-a/cal-a-04.jpg',(156,200,230,298)),('docs/anchor/class-instance01/cal-b/cal-b-08.jpg',(542,211,612,300))];patches=[];rows=[]
    for f,box in refs:
        p=ROOT/f;rgb=np.asarray(Image.open(p).convert('RGB'));patches.append(square_crop(rgb,box));rows.append({'image':f,'sha256':digest(p),'arbitraryDevelopmentBox':box})
    return patches,rows

def profile(key,output,iterations=16):
    from .score import distribution
    if not 12<=iterations<=24:raise ValueError('bounded profile')
    cv2.setNumThreads(1);st=now();patches,refs=development_crops();load=now();v=FrozenVision(key);runs=[];first={};checks=[]
    try:
        for b in (1,4,8):
            f,row=v.embed(patches[:b]);first[str(b)]=row
            # Probe batch independence on exact same crop; record no invented equality.
            if b==1:baseline=f[0].copy()
            else:checks.append({'batch':b,'singleVsBatchCosine':float(np.dot(baseline,f[0])),'maxAbsDifference':float(np.max(np.abs(baseline-f[0])))})
            for i in range(iterations):
                x=[patches[(i+j)%len(patches)] for j in range(b)];_,r=v.embed(x);runs.append(r)
        summary={str(b):{k:distribution([r[k] for r in runs if r['batch']==b]) for k in ('processorMs','h2dMs','visionForwardMs','poolAndReadbackMs','actualCropBatchMs','peakCudaAllocatedBytes','peakCudaReservedBytes')} for b in (1,4,8)}
        o={'purpose':'Actual local frozen visual crop encoder only; prior disclosed developmental pixel crops, not new semantic test. Crop extraction and source capture are excluded from official input-batch timing; subsequent end-to-end frame benchmark must include candidate extraction/classification.','source':refs,'model':v.meta_row(),'cropPreparationMs':round(ms(load-st),3),'coldOrFirstBatch':first,'warmIterationsPerBatch':iterations,'sameCropBatchIndependence':checks,'allActualWarmBatches':runs,'warmDistributions':summary,'allFeaturesFiniteAndNormalized':True,'actualVisualForwards':v.actual_forwards,'actualTextGeneration':0,'actualGameInputs':0,'actualModelApiCalls':0,'totalWallSeconds':round((now()-st)/1e9,3)}
        target=Path(output);assert not target.exists();write(target,o);print(json.dumps({'metadata':o['model'],'firstBatches':{k:v['actualCropBatchMs'] for k,v in first.items()},'warm':{k:{'overall':r['actualCropBatchMs'],'gpuForward':r['visionForwardMs'],'peakAllocatedMiB':round(max(z['peakCudaAllocatedBytes'] for z in runs if str(z['batch'])==k)/2**20,2)} for k,r in summary.items()},'batchIndependence':checks,'actualVisualForwards':v.actual_forwards},indent=2),flush=True)
    finally:v.close()
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--model',required=True,choices=('08b','2b'));p.add_argument('--output',required=True);p.add_argument('--iterations',type=int,default=16);a=p.parse_args();profile(a.model,a.output,a.iterations)
