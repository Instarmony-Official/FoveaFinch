"""Actual label-free OmDet service timing and numerical equivalence."""
import argparse,collections,contextlib,math,random,threading,time
from pathlib import Path
from types import SimpleNamespace
import cv2,numpy as np
from PIL import Image
from .event_data01 import ROOT,D,read,digest,write,packet
from .run04 import decode
from .vision_candidates01 import ARENA
from .vision_label_rule01 import iou
from .open_vocab_detector01 import OmDet,scope,PROMPTS,THRESHOLD,NMS,MAX_RAW
from .run_open_vocab01 import select
from .score import distribution
SRC=D/'runtime27-dev-sources.json';SRC_SHA='c20f9f03869be18f485c745c511b4ee61eac95f147c5001fe8e07b6f7cb3f9eb'
PROTO=ROOT/'anchor_lab/PROTOCOL_RUNTIME27.md'
ARMS=('official','cached_cpu','cached_gpu','cached_cpu_tf32','cached_gpu_tf32')
def ns():return time.perf_counter_ns()
def ms(x):return x/1e6

class Sampler:
    def __init__(self):
        import psutil,pynvml as nv
        self.ps=psutil;self.nv=nv;nv.nvmlInit()
        self.h=nv.nvmlDeviceGetHandleByIndex(0);self.proc=psutil.Process();self.proc.cpu_percent(None);psutil.cpu_percent(None)
        self.records=[];self.stop=threading.Event();self.unsafe=None;self.err=None;self.t0=ns()
        self.th=threading.Thread(target=self.run,daemon=True);self.th.start()
    def run(self):
        n=self.nv
        while not self.stop.is_set():
            start=ns()
            try:
                mem=n.nvmlDeviceGetMemoryInfo(self.h);u=n.nvmlDeviceGetUtilizationRates(self.h);temp=n.nvmlDeviceGetTemperature(self.h,n.NVML_TEMPERATURE_GPU)
                if temp>=86 or mem.free<3*1024**3:self.unsafe='gpu_temperature_or_free_memory_safety_boundary'
                x={'relativeMs':ms(start-self.t0),'gpuTemperatureC':temp,'gpuUsedBytes':int(mem.used),'gpuFreeBytes':int(mem.free),'gpuUtilizationPercent':int(u.gpu),'gpuMemoryUtilizationPercent':int(u.memory),'gpuSmClockMHz':int(n.nvmlDeviceGetClockInfo(self.h,n.NVML_CLOCK_SM)),'gpuMemClockMHz':int(n.nvmlDeviceGetClockInfo(self.h,n.NVML_CLOCK_MEM)),'gpuPowerMw':int(n.nvmlDeviceGetPowerUsage(self.h)),'aggregateCpuPercent':self.ps.cpu_percent(None),'ownProcessCpuPercent':self.proc.cpu_percent(None),'ownProcessRssBytes':self.proc.memory_info().rss,'availableHostRamBytes':self.ps.virtual_memory().available}
                x['samplerOverheadMs']=ms(ns()-start);self.records.append(x)
            except Exception as e:self.err=type(e).__name__;break
            self.stop.wait(.5)
    def check(self):
        if self.unsafe:raise RuntimeError('resource safety boundary reached')
    def close(self):
        self.stop.set();self.th.join(3.);self.nv.nvmlShutdown()
    def summary(self):
        keys=['gpuTemperatureC','gpuUsedBytes','gpuFreeBytes','gpuUtilizationPercent','gpuSmClockMHz','gpuMemClockMHz','gpuPowerMw','aggregateCpuPercent','ownProcessCpuPercent','ownProcessRssBytes','availableHostRamBytes','samplerOverheadMs']
        return {'actualAggregateSamples':self.records,'summary':{k:distribution([r[k] for r in self.records]) for k in keys},'samplerError':self.err,'unsafe':self.unsafe,'noOtherProcessIdentityRead':True}
class Probe:
    def __init__(self,v,src,sampler):
        self.v=v;self.t=v.torch;self.p=v.processor;self.device=v.device;self.sampler=sampler;self.cpu_tokens={};self.gpu_tokens={};self.arm_counts=collections.Counter();self.cache_records=[]
        self.events=[self.t.cuda.Event(enable_timing=True) for _ in range(8)]
        for sample in src['samples']:
            title=sample['title']
            if title in self.cpu_tokens:continue
            a,b,c,d=ARENA;rgb=decode(packet(sample['current'],True))[b:d,a:c];t0=ns()
            x=self.p(images=Image.fromarray(rgb),text=scope(title),return_tensors='pt')
            cpu={k:y.detach().cpu().clone() for k,y in x.items() if k.startswith(('classes_','tasks_'))}
            assert set(cpu)=={'classes_structure','classes_input_ids','classes_attention_mask','tasks_input_ids','tasks_attention_mask'},list(cpu)
            self.cpu_tokens[title]=cpu;self.gpu_tokens[title]={k:z.to(self.device) for k,z in cpu.items()}
            self.t.cuda.synchronize();self.cache_records.append({'title':title,'exactCpuAndGpuTokenShapes':{k:list(y.shape) for k,y in cpu.items()},'preparationActualMs':ms(ns()-t0),'staticTokenCacheBytes':sum(y.numel()*y.element_size() for y in cpu.values())})
    def event_start(self,i):self.events[i].record()
    def event_end(self,i):self.events[i+1].record();self.t.cuda.synchronize();return self.events[i].elapsed_time(self.events[i+1])
    def call(self,sample,arm,snapshot=False):
        assert arm in ARMS;self.sampler.check();t=self.t;title=sample['title'];labels=scope(title)
        t.cuda.synchronize();t.cuda.reset_peak_memory_stats();st=ns()
        precision='high' if arm.endswith('tf32') else 'highest';t.set_float32_matmul_precision(precision)
        settingdone=ns();raw=packet(sample['current'],False);rd=ns();full=decode(raw);decoded=ns();a,b,c,d=ARENA;rgb=full[b:d,a:c]
        gpu_prep='cached_gpu' in arm;cached=arm!='official'
        cpu_start=ns();gpuprep_wall=0.;gpuprep_event=0.;to_wall=0.;to_event=0.
        if not cached:
            inputs=self.p(images=Image.fromarray(rgb),text=labels,return_tensors='pt');cpu_end=ns()
            self.event_start(0);inputs={k:z.to(self.device) for k,z in inputs.items()};to_event=self.event_end(0);to_wall=ms(ns()-cpu_end)
        elif gpu_prep:
            # Official fast processor on actual uint8 CUDA RGB, no replacement
            # interpolation/normalization, no previous-pixel cache.
            host=t.from_numpy(np.ascontiguousarray(rgb)).permute(2,0,1).contiguous();cpu_end=ns()
            self.event_start(0);image=host.to(self.device);to_event=self.event_end(0);to_wall=ms(ns()-cpu_end)
            pp=ns();self.event_start(2)
            x=self.p.image_processor(images=image,return_tensors='pt',device=self.device,input_data_format='channels_first')
            gpuprep_event=self.event_end(2);gpuprep_wall=ms(ns()-pp)
            inputs=self.gpu_tokens[title]|{k:z for k,z in x.items()};assert inputs['pixel_values'].is_cuda
        else:
            x=self.p.image_processor(images=Image.fromarray(rgb),return_tensors='pt');cpu_end=ns()
            self.event_start(0);inputs=self.gpu_tokens[title]|{k:z.to(self.device) for k,z in x.items()};to_event=self.event_end(0);to_wall=ms(ns()-cpu_end)
        assert inputs['pixel_values'].shape==(1,3,640,640)
        fstart=ns();self.event_start(4)
        with t.inference_mode():
            self.v.actual_forwards+=1;self.arm_counts[arm]+=1;raw=self.v.model(**inputs)
        gpu_forward_event=self.event_end(4);fend=ns()
        self.event_start(6)
        o=SimpleNamespace(decoder_coord_logits=raw.decoder_coord_logits.detach().float().cpu(),decoder_class_logits=raw.decoder_class_logits.detach().float().cpu(),classes_structure=raw.classes_structure.detach().cpu())
        rb_event=self.event_end(6);readback=ns()
        assert t.isfinite(o.decoder_coord_logits).all() and t.isfinite(o.decoder_class_logits).all()
        actual=self.p.post_process_grounded_object_detection(o,text_labels=labels,target_sizes=[tuple(rgb.shape[:2])],threshold=THRESHOLD,nms_threshold=NMS,max_num_det=MAX_RAW)[0];rank=[]
        for k,(bb,sc,lab) in enumerate(zip(actual['boxes'].tolist(),actual['scores'].tolist(),actual['labels'].tolist())):
            assert len(bb)==4 and all(math.isfinite(float(x)) for x in bb) and math.isfinite(float(sc))
            x1,y1,x2,y2=bb;b1=[x1+a,y1+b,x2+a,y2+b]
            rank.append({'candidateId':k,'box':b1,'point':[(b1[0]+b1[2])/2,(b1[1]+b1[3])/2],'classLabel':labels[int(lab)],'labelIndex':int(lab),'score':float(sc),'rawClassActive':labels[int(lab)] in PROMPTS[title]['positive'],'actualInputSent':False})
        rank.sort(key=lambda q:(-q['score'],q['classLabel'],q['box']))
        nms=ns();selected,why=select(rank,True,True);end=ns()
        result={'sampleId':sample['id'],'title':title,'arm':arm,'relativeStartMs':ms(st-self.sampler.t0),'relativeFinishMs':ms(end-self.sampler.t0),'precision':precision,'timing':{'settingMs':ms(settingdone-st),'jpegReadHashMs':ms(rd-settingdone),'jpegDecodeMs':ms(decoded-rd),'cpuPreprocessMs':ms(cpu_end-cpu_start),'h2dWallMs':to_wall,'h2dCudaEventMs':to_event,'gpuPreprocessWallMs':gpuprep_wall,'gpuPreprocessCudaEventMs':gpuprep_event,'forwardSynchronizedWallMs':ms(fend-fstart),'forwardCudaEventMs':gpu_forward_event,'logitReadbackWallMs':ms(readback-fend),'logitReadbackCudaEventMs':rb_event,'cpuOfficialNmsMs':ms(nms-readback),'staticCandidateSelectionMs':ms(end-nms),'totalActualCurrentMs':ms(end-st),'peakAllocatedBytes':t.cuda.max_memory_allocated(),'peakReservedBytes':t.cuda.max_memory_reserved()},'actualDetections':rank,'selectedIds':selected,'dispositions':why,'actualForward':True,'actualNativeInputs':0}
        snap=None
        if snapshot:
            # Comparison readback is deliberately AFTER the actual measured
            # inference; expensive pixel/regression checks are not latency.
            snap={'pixel':inputs['pixel_values'].detach().float().cpu().numpy().copy(),'text':{k:z.detach().cpu().numpy().copy() for k,z in inputs.items() if k.startswith(('classes_','tasks_'))},'boxes':o.decoder_coord_logits.numpy().copy(),'logits':o.decoder_class_logits.numpy().copy()}
        self.sampler.check();return result,snap

def exact_match(a,b):
    if len(a)!=len(b):return {'sameCount':False,'matched':0,'countA':len(a),'countB':len(b),'pass':False,'minIou':None,'maxScoreDifference':None}
    used=set();matches=[]
    for x in a:
        possible=[(iou(x['box'],y['box']),abs(x['score']-y['score']),i) for i,y in enumerate(b) if i not in used and y['classLabel']==x['classLabel']]
        if not possible:return {'sameCount':True,'matched':len(matches),'countA':len(a),'countB':len(b),'pass':False,'minIou':None,'maxScoreDifference':None}
        # highest IoU then closest score
        z,d,i=sorted(possible,key=lambda p:(-p[0],p[1],p[2]))[0];used.add(i);matches.append((z,d))
    lo=min((z for z,d in matches),default=1.);hi=max((d for z,d in matches),default=0.)
    return {'sameCount':True,'matched':len(matches),'countA':len(a),'countB':len(b),'minIou':float(lo),'maxScoreDifference':float(hi),'pass':lo>=.98 and hi<=.01}
def compare(ref,rs,c,s,arm):
    diff=s['pixel']-rs['pixel'];pxmax=float(np.max(np.abs(diff)));pxrms=float(np.sqrt(np.mean(diff*diff)));exact=bool(np.array_equal(s['pixel'],rs['pixel']))
    text_equal=set(rs['text'])==set(s['text']) and all(np.array_equal(rs['text'][k],s['text'][k]) for k in rs['text'])
    md=exact_match(ref['actualDetections'],c['actualDetections'])
    sel=lambda z:[q for q in z['actualDetections'] if q['candidateId'] in z['selectedIds']]
    ss=exact_match(sel(ref),sel(c))
    pixel_pass=(pxmax<=.0351 and pxrms<=.005) if 'cached_gpu' in arm else exact
    return {'sampleId':ref['sampleId'],'arm':arm,'textExact':text_equal,'pixelBitwiseExact':exact,'pixelEqualFraction':float(np.mean(diff==0)),'maxPixelDeviation':pxmax,'rmsPixelDeviation':pxrms,'rawCoordMaxAbsoluteDifference':float(np.max(np.abs(s['boxes']-rs['boxes']))),'rawLogitMaxAbsoluteDifference':float(np.max(np.abs(s['logits']-rs['logits']))),'detectorOutputMatching':md,'selectedOutputMatching':ss,'pass':bool(text_equal and pixel_pass and md['pass'] and ss['pass'])}
def times(rows):
    z={k:distribution([r['timing'][k] for r in rows]) for k in rows[0]['timing']} if rows else {}
    if rows:
        z['actualWithin100ms']=sum(r['timing']['totalActualCurrentMs']<=100 for r in rows);z['actualCount']=len(rows)
    return z
def paired(rows,other):
    grouped={}
    for r in rows:
        key=(r['repeat'],r['sampleIndex']);grouped.setdefault(key,{})[r['arm']]=r
    a=[];b=[];diff=[];by_order={'candidate_first':[],'baseline_first':[]}
    for key,g in grouped.items():
        if 'official' not in g or other not in g:continue
        x=g['official'];y=g[other];ta=x['timing']['totalActualCurrentMs'];tb=y['timing']['totalActualCurrentMs'];a.append(ta);b.append(tb);diff.append(ta-tb);by_order['candidate_first' if y['armPosition']<x['armPosition'] else 'baseline_first'].append(ta-tb)
    base=distribution(a);cand=distribution(b)
    return {'pairedCount':len(a),'baselineTotalMs':base,'candidateTotalMs':cand,'actualPairedSavingMs':distribution(diff),'orderStrataSavingMs':{k:distribution(v) for k,v in by_order.items()},'candidateFasterPairs':sum(x>0 for x in diff),'baselineWithin100ms':sum(x<=100 for x in a),'candidateWithin100ms':sum(x<=100 for x in b),'relativeP95Improvement':1-cand['p95']/base['p95'] if a else None}
def qualifies(q):
    a=q['baselineTotalMs'];b=q['candidateTotalMs'];return bool(q['pairedCount']>=48 and b['p95']<=100 and b['p95']<a['p95'] and (q['relativeP95Improvement']>=.20 or (a['p95']>100 and b['p50']<a['p50'])))
def perblock(probe,src,blocks,arms):
    out=[]
    for j,b in enumerate(blocks):
        s=src['samples'][b['sampleIndex']]
        for pos,arm in enumerate(x for x in b['armOrder'] if x in arms):
            q,_=probe.call(s,arm);out.append(q|{'repeat':b['repeat'],'sampleIndex':b['sampleIndex'],'armPosition':pos})
        if (j+1)%16==0:print('Actual blocks',j+1,'/',len(blocks),'arms',len(arms),flush=True)
    return out
def main(outdir):
    out=Path(outdir);out.mkdir(exist_ok=True,parents=True);assert not any((out/f).exists() for f in ('baseline.json','equivalence.json','comparison.json','confirmation.json','summary.json'))
    assert digest(SRC)==SRC_SHA;src=read(SRC);cv2.setNumThreads(1)
    for s in src['samples']:packet(s['current'],True)
    sampler=Sampler();v=None;probe=None;failure=None
    try:
        v=OmDet('fp32');probe=Probe(v,src,sampler);warm=[];seen=set()
        for x in src['samples']:
            if x['title'] not in seen:
                seen.add(x['title']);q,_=probe.call(x,'official');warm.append(q)
        start=ns();base=perblock(probe,src,src['baselineOrder'],['official']);base_summary=times(base)
        b={'schema':'runtime27-official-actual-baseline-v1','sourceSha256':SRC_SHA,'protocolSha256':digest(PROTO),'model':v.metadata(),'actualWarmups':warm,'cachePreparation':probe.cache_records,'rows':base,'summary':base_summary,'resourceSamplesAtBaselineEnd':sampler.summary(),'actualBaselineWallSeconds':(ns()-start)/1e9,'actualNativeInputs':0}
        write(out/'baseline.json',b);print('LOCKED BASELINE',digest(out/'baseline.json'),base_summary['totalActualCurrentMs'],flush=True)
        # Equivalent input/output tests, label-free. Preserve failed modes.
        ref={};refs=[]
        for s in src['samples']:
            r,x=probe.call(s,'official',True);ref[s['id']]=(r,x);refs.append(r)
        eq={};valid=['official']
        for arm in ARMS[1:]:
            rows=[];runs=[];err=None
            try:
                for s in src['samples']:
                    r,x=probe.call(s,arm,True);rr,rs=ref[s['id']];runs.append(r);rows.append(compare(rr,rs,r,x,arm))
            except Exception as e:
                err=type(e).__name__;print('Candidate compatibility stopped',arm,err,str(e)[:150],flush=True)
            ok=len(rows)==16 and all(r['pass'] for r in rows) and not err
            if ok:valid.append(arm)
            eq[arm]={'passedAll16':ok,'errorType':err,'actualRows':rows,'runs':runs}
            print('EQUIVALENCE',arm,len(rows),'passed',sum(r['pass'] for r in rows),'error',err,flush=True)
        write(out/'equivalence.json',{'sourceSha256':SRC_SHA,'baselineSha256':digest(out/'baseline.json'),'officialReferenceRuns':refs,'candidates':eq,'compatibleArms':valid,'actualNativeInputs':0})
        # Warm every feasible mode once with each class before randomized block.
        warm2=[];seen=set()
        for s in src['samples']:
            if s['title'] not in seen:
                seen.add(s['title'])
                for arm in valid:
                    r,_=probe.call(s,arm);warm2.append(r)
        comp=perblock(probe,src,src['comparisonOrder'],valid);arm_stats={k:times([r for r in comp if r['arm']==k]) for k in valid};pairs={k:paired(comp,k) for k in valid if k!='official'}
        good=[k for k,q in pairs.items() if qualifies(q)];chosen=min(good,key=lambda k:pairs[k]['candidateTotalMs']['p95']) if good else None
        c={'sourceSha256':SRC_SHA,'equivalenceSha256':digest(out/'equivalence.json'),'actualModeWarmups':warm2,'rows':comp,'arms':arm_stats,'actualPairedStats':pairs,'chosenArm':chosen,'actualNativeInputs':0}
        write(out/'comparison.json',c);print('PAIRED CHOICE',chosen,{k:{'p95':q['candidateTotalMs']['p95'],'pairedBaseP95':q['baselineTotalMs']['p95'],'p95Gain':q['relativeP95Improvement']} for k,q in pairs.items()},flush=True)
        conf=None;passed=False
        if chosen:
            rr=perblock(probe,src,src['confirmationOrder'],['official',chosen]);q=paired(rr,chosen);passed=qualifies(q)
            conf={'sourceSha256':SRC_SHA,'comparisonSha256':digest(out/'comparison.json'),'chosenArm':chosen,'rows':rr,'paired':q,'confirmationPassed':passed}
            write(out/'confirmation.json',conf);print('CONFIRMATION',q,passed,flush=True)
        final={'sourceSha256':SRC_SHA,'protocolSha256':digest(PROTO),'baselineSha256':digest(out/'baseline.json'),'equivalenceSha256':digest(out/'equivalence.json'),'comparisonSha256':digest(out/'comparison.json'),'confirmationSha256':digest(out/'confirmation.json') if conf else None,'qualifiedChoice':chosen if passed else None,'actualModelForwardsByArm':dict(probe.arm_counts),'preliminaryChoice':chosen,'confirmed':passed,'baseline':base_summary,'compatibleArms':valid,'paired':pairs,'confirmation':conf['paired'] if conf else None,'resource':sampler.summary(),'actualNativeInputs':0,'actualModelApiCalls':0}
        write(out/'summary.json',final);print('LOCKED RUNTIME DIAGNOSIS',digest(out/'summary.json'),'confirmed',final['qualifiedChoice'],flush=True)
    except Exception as e:
        failure=type(e).__name__;print('Runtime diagnosis stopped',failure,str(e)[:150],flush=True);raise
    finally:
        if v:v.close()
        sampler.close()
        if failure:write(out/'failure.json',{'errorType':failure,'resource':sampler.summary(),'actualForwardCounts':dict(probe.arm_counts) if probe else {},'actualNativeInputs':0})
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--outdir',required=True);a=p.parse_args();main(a.outdir)
