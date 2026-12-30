"""One actual persistent native OmDet worker; identical thread/process protocol."""
import time,hashlib,math,sys,os
from types import SimpleNamespace
import numpy as np,cv2
from PIL import Image
from .event_data01 import packet
from .run04 import decode
from .open_vocab_detector01 import OmDet,scope,PROMPTS,THRESHOLD,NMS,MAX_RAW
from .vision_candidates01 import ARENA
from .geometry05 import propose,iou
from .geometry_artifact05 import serialize
from .run_open_vocab01 import select
from .vision_heads01 import permit_score
from .event_discovery01 import EP

BIND_THRESHOLD=.50
def now():return time.perf_counter_ns()
def ms(x):return x/1e6
class SemanticWorker:
    def __init__(self,threads):
        assert threads in (1,2);cv2.setNumThreads(1)
        import torch,psutil
        torch.set_num_threads(threads);torch.set_float32_matmul_precision('highest')
        self.v=OmDet('fp32');self.t=self.v.torch;self.t.set_num_threads(threads);self.p=self.v.processor
        self.cache={};self.cpu_cache={};self.cache_setup=[];self.proc=psutil.Process();self.events=[self.t.cuda.Event(enable_timing=True) for _ in range(4)]
        self.actualForwards=0;self.threads=threads
    def cached_inputs(self,rgb,title):
        if title in self.cache:return
        st=now();x=self.p(images=Image.fromarray(rgb),text=scope(title),return_tensors='pt')
        cpu={k:z.detach().cpu().clone() for k,z in x.items() if k.startswith(('tasks_','classes_'))}
        assert set(cpu)=={'classes_structure','classes_input_ids','classes_attention_mask','tasks_input_ids','tasks_attention_mask'}
        self.cpu_cache[title]=cpu;self.cache[title]={k:z.to(self.v.device) for k,z in cpu.items()};self.t.cuda.synchronize()
        self.cache_setup.append({'title':title,'actualTextPreparationMs':ms(now()-st),'exactTokenShapes':{k:list(z.shape) for k,z in cpu.items()}})
    def infer(self,raw,wanted,title,need_geometry=True):
        t=self.t;t0=now();assert hashlib.sha256(raw).hexdigest()==wanted;verified=now()
        rgb=decode(raw);decoded=now();a,b,c,d=ARENA;im=rgb[b:d,a:c];self.cached_inputs(im,title);cached=now()
        x=self.p.image_processor(images=Image.fromarray(im),return_tensors='pt');pre=now()
        self.events[0].record();inputs=self.cache[title]|{k:z.to(self.v.device) for k,z in x.items()};self.events[1].record();t.cuda.synchronize();trans=now()
        assert inputs['pixel_values'].shape==(1,3,640,640)
        fstart=now();self.events[2].record()
        with t.inference_mode():
            self.actualForwards+=1;self.v.actual_forwards+=1;out=self.v.model(**inputs)
        self.events[3].record();t.cuda.synchronize();fend=now();gpu_ms=self.events[2].elapsed_time(self.events[3])
        z=SimpleNamespace(decoder_coord_logits=out.decoder_coord_logits.detach().float().cpu(),decoder_class_logits=out.decoder_class_logits.detach().float().cpu(),classes_structure=out.classes_structure.detach().cpu())
        assert t.isfinite(z.decoder_coord_logits).all() and t.isfinite(z.decoder_class_logits).all();moved=now()
        labels=scope(title);r=self.p.post_process_grounded_object_detection(z,text_labels=labels,target_sizes=[im.shape[:2]],threshold=THRESHOLD,nms_threshold=NMS,max_num_det=MAX_RAW)[0]
        cand=[]
        for k,(box,score,lab) in enumerate(zip(r['boxes'].tolist(),r['scores'].tolist(),r['labels'].tolist())):
            x1,y1,x2,y2=box;assert len(box)==4 and all(math.isfinite(float(x)) for x in box) and math.isfinite(float(score))
            q={'candidateId':k,'box':[x1+a,y1+b,x2+a,y2+b],'point':[(x1+x2)/2+a,(y1+y2)/2+b],'classLabel':labels[int(lab)],'labelIndex':int(lab),'score':float(score),'rawClassActive':labels[int(lab)] in PROMPTS[title]['positive'],'actualInputSent':False};cand.append(q)
        cand.sort(key=lambda x:(-x['score'],x['classLabel'],x['box']));sel,disp=select(cand,True,True);selected=now()
        proofs=[];geom_disp=[]
        if need_geometry:
            for q in (v for v in cand if v['candidateId'] in sel):
                start=now()
                if not permit_score(q['score'],BIND_THRESHOLD):
                    geom_disp.append({'candidateId':q['candidateId'],'reason':'below_existing_identity_bind_score_threshold','actualGeometryMs':ms(now()-start)});continue
                g,why=propose(rgb,q['point'])
                if g is None or iou(g.box,q['box'])<.25:
                    geom_disp.append({'candidateId':q['candidateId'],'reason':'no_agreeing_current_source_geometry_'+why,'actualGeometryMs':ms(now()-start)});continue
                gd=serialize(g);proofs.append({'candidateId':q['candidateId'],'box':gd['box'],'point':[(gd['box'][0]+gd['box'][2])/2,(gd['box'][1]+gd['box'][3])/2],'source':'actual_detector_point_conditioned_source_geometry','score':q['score'],'threshold':BIND_THRESHOLD,'maskPngBase64':gd['maskPngBase64'],'maskSha256':gd['maskSha256'],'originalDetectorBox':q['box'],'classLabel':q['classLabel'],'actualInputSent':False})
                geom_disp.append({'candidateId':q['candidateId'],'reason':'actual_source_geometry_available','actualGeometryMs':ms(now()-start)})
        ended=now()
        return {'actualRawDetections':cand,'selectedCandidateIds':sel,'selectorDispositions':disp,'sourceGeometryCandidates':proofs,'geometryDispositions':geom_disp,
                'forwardStartedNs':fstart,'forwardFinishedNs':fend,'workerTiming':{'hashMs':ms(verified-t0),'jpegDecodeMs':ms(decoded-verified),'actualTokenSetupMs':ms(cached-decoded),'cpuPreprocessMs':ms(pre-cached),'transferWallMs':ms(trans-pre),'transferCudaEventMs':self.events[0].elapsed_time(self.events[1]),'forwardSynchronizedWallMs':ms(fend-fstart),'forwardCudaEventMs':gpu_ms,'readbackWallMs':ms(moved-fend),'cpuNmsSelectorMs':ms(selected-moved),'sourceGeometryMs':ms(ended-selected),'actualWorkerServiceMs':ms(ended-t0),'actualPeakAllocatedBytes':t.cuda.max_memory_allocated(),'actualPeakReservedBytes':t.cuda.max_memory_reserved()},'ownWorkerRssBytes':self.proc.memory_info().rss,'workerReadyToReturnNs':ended,'rawSourceSha256Verified':wanted,'actualModelForward':True,'actualInputSent':False}
    def close(self):self.v.close()
def worker_main(requests,results,threads,warm_samples):
    start=now();w=None
    try:
        w=SemanticWorker(threads);warm=[]
        for s in warm_samples:
            f=s['current'];r=w.infer(packet(f,False),f['sha256'],s['title'],need_geometry=False)
            warm.append({'id':s['id'],'title':s['title'],'currentSha256':f['sha256'],'actualDetections':r['actualRawDetections'],'selectedIds':r['selectedCandidateIds'],'timing':r['workerTiming'],'verifiedActualSource':r['rawSourceSha256Verified']})
        results.put({'kind':'ready','workerStartedNs':start,'workerReadyNs':now(),'metadata':w.v.metadata(),'threads':w.t.get_num_threads(),'textCache':w.cache_setup,'actualWarmups':warm,'actualForwardCount':w.actualForwards},timeout=15)
        while True:
            cmd=requests.get()
            if cmd is None:break
            arrive=now()
            try:
                raw=cmd.pop('raw');q=w.infer(raw,cmd['sourceSha256'],cmd['title'])
                results.put({'kind':'result','jobId':cmd['jobId'],'epoch':cmd['epoch'],'clipId':cmd['clipId'],'title':cmd['title'],'sourceIndex':cmd['sourceIndex'],'sourceSha256':cmd['sourceSha256'],'sourceReceiptNs':cmd['sourceReceiptNs'],'dueNs':cmd['dueNs'],'submittedNs':cmd['submittedNs'],'goalVersion':cmd['goalVersion'],'workerReceivedNs':arrive}|q,timeout=15)
            except Exception as e:
                results.put({'kind':'result','jobId':cmd.get('jobId'),'epoch':cmd.get('epoch'),'clipId':cmd.get('clipId'),'sourceIndex':cmd.get('sourceIndex'),'sourceReceiptNs':cmd.get('sourceReceiptNs'),'workerReceivedNs':arrive,'workerReadyToReturnNs':now(),'errorType':type(e).__name__,'actualInputSent':False},timeout=15)
    except Exception as e:
        try:results.put({'kind':'error','errorType':type(e).__name__},timeout=8)
        except Exception:pass
    finally:
        if w:w.close()
