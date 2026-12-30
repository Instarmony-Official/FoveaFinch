"""Bounded shuffled service schedule; only one independent run process at a time."""
import argparse,collections,json,subprocess,sys,time
from pathlib import Path
from .event_data01 import ROOT,D,read,digest,write
from .service28_run import PLAN,PIN
from .score import distribution
def run(root,maxseconds):
    root=Path(root);root.mkdir(exist_ok=True,parents=True);assert digest(PLAN)==PIN
    config=read(PLAN);start=time.monotonic();logs=[]
    for spec in config['runs']:
        if time.monotonic()-start>maxseconds:print('Bounded overall run deadline; remaining configs explicitly missing',flush=True);break
        dest=root/spec['runId'];file=dest/'run.json'
        if file.exists():
            q=read(file);assert q['spec']==spec and q['planSha256']==PIN
            print('Retaining already executed run',spec['runId'],digest(file),q['status'],flush=True)
        else:
            assert not dest.exists(),'incomplete output dir: retain and inspect before continuation'
            try:
                r=subprocess.run([sys.executable,'-m','anchor_lab.service28_run','--run-id',spec['runId'],'--outdir',str(dest)],cwd=ROOT,capture_output=True,text=True,encoding='utf8',errors='replace',timeout=145)
                # Raw stderr may include local Python installation path; store
                # only ignored local orchestration log, not public output.
                log=ROOT/'proof/anchor-lab/service28-dev-orchestration';log.mkdir(exist_ok=True,parents=True)
                (log/(spec['runId']+'.log')).write_text(r.stdout+'\n'+r.stderr,encoding='utf8')
                if r.returncode or not file.exists():
                    print('STOP: run process failed without verified result',spec['runId'],'exit',r.returncode,flush=True);break
                q=read(file);assert q['spec']==spec
            except subprocess.TimeoutExpired:
                print('STOP: independent run process timed out',spec['runId'],flush=True);break
        jobs=q['jobs'];active=[x for e in q['epochs'] for x in e['rows'] if x['activeTrackingAttempt']]
        print('ACTUAL_CELL',spec['runId'],'status',q['status'],'epochs',len(q['epochs']),'eligible',sum(e['eligible'] for e in q['events']),'jobs',len(jobs),'timely_holds_and_proofs',sum(x.get('disposition') in ('current_validated_hold','current_verified_proofs') for x in jobs),'current_proofs',sum(len(x.get('actualCurrentProofs',[])) for x in jobs),'semantic_p95',distribution([x['actualOriginToValidationMs'] for x in jobs if 'actualOriginToValidationMs' in x]).get('p95'),'ROI_active_p95',distribution([x['actualReceiptToFastMs'] for x in active]).get('p95'),'realOverlapFrames',sum(x['actualActiveRoiForwardOverlap'] for x in active),'GPUmaxC',q['resource']['summary']['gpuTemperatureC'].get('max'),flush=True)
        if q['status']!='completed':
            print('STOP: incomplete actual run, retain result and investigate safely',spec['runId'],q['errorType'],q['resource'].get('unsafe'),flush=True);break
    print('Orchestration stopped after',round(time.monotonic()-start,1),'seconds,',sum((root/z['runId']/'run.json').exists() for z in config['runs']),'of',len(config['runs']),'locked runs',flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',required=True);p.add_argument('--maxseconds',type=int,default=2300);a=p.parse_args();assert 30<=a.maxseconds<=2700;run(a.root,a.maxseconds)
