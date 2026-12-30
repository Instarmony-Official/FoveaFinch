"""Reproduce the corrected, predeclared two-run service attempt. No replacement."""
import argparse,collections,subprocess,sys,time
from pathlib import Path
from .service29_run import PLAN,PIN
from .event_data01 import read,digest,ROOT
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',required=True);a=p.parse_args();root=Path(a.root);root.mkdir(exist_ok=True,parents=True);assert digest(PLAN)==PIN;logs=ROOT/'proof/anchor-lab/service29-reproduction-orchestration';logs.mkdir(exist_ok=True,parents=True)
 for spec in read(PLAN)['runs']:
  f=root/spec['runId'];assert not f.exists(),'Retain existing artifact; use new output root, never replace a run.';st=time.monotonic()
  try:r=subprocess.run([sys.executable,'-m','anchor_lab.service29_run','--run-id',spec['runId'],'--outdir',str(f)],cwd=ROOT,capture_output=True,text=True,encoding='utf8',errors='replace',timeout=145)
  except subprocess.TimeoutExpired:print('STOP hard independent run limit',spec['runId'],flush=True);break
  (logs/(spec['runId']+'.log')).write_text(r.stdout+'\n'+r.stderr,encoding='utf8');print(r.stdout,flush=True)
  if r.returncode or not (f/'run.json').exists():print('STOP worker process abnormal',r.returncode,flush=True);break
  obj=read(f/'run.json');print('WALL',round(time.monotonic()-st,2),'status',obj['status'],'errors',obj['errorType'],'resource',obj['resource']['unsafe'],'actual job dispositions',collections.Counter(j.get('disposition') for j in obj['jobs']),flush=True)
  if obj['status']!='completed':print('STOP locked incomplete run; no replacement',flush=True);break
