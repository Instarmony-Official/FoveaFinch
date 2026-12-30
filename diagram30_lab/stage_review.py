"""Prepare anonymous copies of every available actual visible final screenshot after run lock."""
import argparse,json,hashlib,random,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def load(p):return json.loads(Path(p).read_bytes())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',required=True);a=p.parse_args();r=Path(a.root);l=load(r/'run-lock.json');assert l['rubricOpened'] is False;out=ROOT/'proof/diagram30-blind-review';out.mkdir(exist_ok=False,parents=True);pr=random.Random(3033);rows=[];mapping=[]
 for t in load(ROOT/'docs/diagram30/tasks.json')['tasks']:
  id=t['id'];modes=['direct_coordinates','layered_contract'];pr.shuffle(modes)
  for i,mode in enumerate(modes):
   k=id+'-'+chr(ord('A')+i);raw=next(q for q in l['trials'] if q['taskId']==id and q['mode']==mode);p=r/id/mode/'trial.json';final=r/id/mode/'final.png';initial=r/id/mode/'initial.png'
   if raw.get('trialSha256'):assert sha(p)==raw['trialSha256']
   rr={'reviewId':k,'taskId':id,'instruction':t['instruction'],'revision':t['revision'],'initialImage':None,'finalImage':None}
   for f,n in ((initial,'initial'),(final,'final')):
    if f.exists():q=out/(k+'-'+n+'.png');shutil.copyfile(f,q);assert sha(f)==sha(q);rr[n+'Image']=q.name
   rows.append(rr);mapping.append({'reviewId':k,'mode':mode,'availableFinal':rr['finalImage'] is not None})
 (out/'review-manifest.json').write_text(json.dumps({'rows':rows,'actualRunLockSha256':sha(r/'run-lock.json')},indent=2)+'\n',encoding='utf8');priv=ROOT/'.tools/diagram30/review-mapping.json';assert not priv.exists();priv.write_text(json.dumps(mapping,indent=2)+'\n',encoding='utf8');print('Anonymous actual screenshot pairs',len(rows),'available finals',sum(x['finalImage'] is not None for x in rows))
