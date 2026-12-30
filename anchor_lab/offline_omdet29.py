"""Exact offline native backbone construction from already pinned config.

Upstream legacy config consolidation probes repo_exists(backbone) even when
local_files_only=True. The pinned model explicitly names a local timm backbone
with pretrained=False. Supply the supported equivalent TimmBackboneConfig
explicitly instead of allowing this unnecessary network metadata probe.
No monkeypatch, package modifications, extra weights, or random backbone.
"""
import json,sys
from pathlib import Path
from .open_vocab_detector01 import OmDet,ns,ms
from .fetch_open_vocab01 import CACHE,DEPS,META,verify
from .service28_worker import SemanticWorker
class OfflineOmDet(OmDet):
    def __init__(self,mode='fp32'):
        assert mode=='fp32';self.mode=mode;sys.path.insert(0,str(DEPS))
        for k in META['files']:
            if not verify(CACHE/k,k):raise ValueError('Pinned official model content unavailable: '+k)
        import torch,timm,transformers
        from transformers import AutoProcessor,OmDetTurboConfig,OmDetTurboForObjectDetection,TimmBackboneConfig
        if timm.__version__!=META['dependency']['version'] or not Path(timm.__file__).resolve().is_relative_to(DEPS.resolve()):raise RuntimeError('Pinned project-only timm dependency mismatch')
        self.torch=torch;self.timm=timm;self.tv=transformers.__version__;torch.set_num_threads(min(4,torch.get_num_threads()));assert torch.cuda.is_available()
        self.device=torch.device('cuda:0');torch.cuda.synchronize();torch.cuda.empty_cache();self.free,self.total=torch.cuda.mem_get_info()
        if self.free<4*1024**3:raise RuntimeError('Insufficient actual GPU reserve')
        t=ns();self.processor=AutoProcessor.from_pretrained(str(CACHE),local_files_only=True,trust_remote_code=False);self.processor_load=ms(ns()-t)
        obj=json.loads((CACHE/'config.json').read_text('utf8'));name=obj['backbone'];kwargs=obj['backbone_kwargs']
        assert obj.get('backbone_config') is None and obj['use_timm_backbone'] is True and obj['use_pretrained_backbone'] is False and name=='swin_tiny_patch4_window7_224' and kwargs=={'always_partition':True,'img_size':640,'out_indices':[1,2,3]}
        # The pinned local config contains legacy timm kwargs; this is exactly
        # the official consolidation fallback when backbone is a local timm ID.
        bb=TimmBackboneConfig(backbone=name,**kwargs);obj['backbone_config']=bb.to_dict()
        cfg=OmDetTurboConfig.from_dict(obj);cfg.disable_custom_kernels=True
        assert cfg.backbone_config.to_dict()==bb.to_dict() and cfg.timm_kwargs=={'img_size':640,'always_partition':True}
        t=ns();self.model,info=OmDetTurboForObjectDetection.from_pretrained(str(CACHE),config=cfg,local_files_only=True,use_safetensors=True,trust_remote_code=False,dtype=torch.float32,output_loading_info=True)
        serious={k:v for k,v in info.items() if k in ('missing_keys','unexpected_keys','mismatched_keys','error_msgs') and v}
        if serious:raise RuntimeError('Native weight load keys mismatch: '+str({k:len(v) for k,v in serious.items()}))
        self.model=self.model.to(self.device).eval();self.model.requires_grad_(False);torch.cuda.synchronize();self.load_ms=ms(ns()-t);self.loaded_bytes=torch.cuda.memory_allocated();self.actual_forwards=0
        self.offlineConfig={'explicitNativeTimmBackbone':name,'equivalentLegacyBackboneKwargs':kwargs,'pinnedNativeConfigSha256':META['files']['config.json'][-1],'usePretrainedBackbone':False,'allNativeStateDictKeysLoaded':True,'noRemoteBackboneMetadataProbe':True}
    def metadata(self):return super().metadata()|self.offlineConfig
class OfflineSemanticWorker(SemanticWorker):
    def __init__(self,threads):
        import torch,psutil,cv2
        assert threads in (1,2);cv2.setNumThreads(1);torch.set_num_threads(threads);torch.set_float32_matmul_precision('highest')
        self.v=OfflineOmDet('fp32');self.t=self.v.torch;self.t.set_num_threads(threads);self.p=self.v.processor
        self.cache={};self.cpu_cache={};self.cache_setup=[];self.proc=psutil.Process();self.events=[self.t.cuda.Event(enable_timing=True) for _ in range(4)];self.actualForwards=0;self.threads=threads
