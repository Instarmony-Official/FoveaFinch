"""After entire formal study ends, hash all actual original evidence (including full videos).
No native score JSON parsing; independent score module reads only after this lock.
"""
import argparse,datetime,hashlib,json,pathlib,subprocess
from .host import ROOT
FREEZE='286dac8b70a99132f4a85addcc71824301b4faf3'
def hash_file(p):
 h=hashlib.sha256();n=0
 with p.open('rb') as f:
  while b:=f.read(1024*1024):h.update(b);n+=len(b)
 return h.hexdigest(),n
def lock(out):
 out=pathlib.Path(out).resolve();base=(ROOT/'proof').resolve()
 if not out.is_relative_to(base) or not out.is_dir():raise ValueError('Expected local proof study directory')
 p=out/'STUDY-LOCK.json'
 if p.exists():raise FileExistsError('Preserve original formal lock')
 m=json.loads((out/'manifest.json').read_bytes())
 if not m.get('formalFinishUtc'):raise RuntimeError('Study not finished; do not open scores')
 if len(m['plannedOrder'])!=9 or len({(r['task'],r['strategy']) for r in m['plannedOrder']})!=9:raise RuntimeError('Missing planned rows')
 files=[]
 for q in sorted(out.rglob('*')):
  if q.is_symlink():raise ValueError('Unexpected symlink')
  if not q.is_file():continue
  if q.suffix.lower() not in ('.json','.jsonl','.gz','.webm','.png','.jpeg','.jpg','.mp4'):raise ValueError('Unexpected proof file type')
  digest,n=hash_file(q)
  files.append({'path':q.relative_to(out).as_posix(),'sha256':digest,'bytes':n})
 for a in m['plannedOrder']:
  if a['status'].startswith('unrun'):continue
  if not (out/(a['task']+'-'+a['strategy'])/'trial.json').is_file():raise RuntimeError('Attempted trial missing final metadata')
 d={'schema':'arena34-study-lock-v1','lockedUtc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'protocolSha256':hash_file(ROOT/'docs/arena34/PROTOCOL.md')[0],'controllerFreezeCommit':FREEZE,'files':files,'allPlannedRowsRetained':True}
 tmp=p.with_suffix('.partial')
 with tmp.open('x',encoding='utf8') as f:json.dump(d,f,indent=2);f.write('\n')
 tmp.replace(p);print('study lock',hash_file(p)[0],len(files),'files',sum(z['bytes'] for z in files),'bytes')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();lock(a.output)
