"""Build local inspection data only from locked actual trials and independent score."""
import argparse,json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];D=ROOT/'docs/diagram30'
def load(p):return json.loads(Path(p).read_bytes())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def rel(p):return str(Path(p).resolve().relative_to(ROOT.resolve())).replace('\\','/')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',required=True);a=p.parse_args();r=Path(a.root);s=load(r/'summary.json');l=load(r/'run-lock.json');assert s['actualRunLockSha256']==sha(r/'run-lock.json');tasks={x['id']:x for x in load(D/'tasks.json')['tasks']};metrics=load(r/'metrics.json');review=load(r/'blind-visual-review.json');vr={(x['taskId'],x['unblindedModeAfterReviewerReturned']):x for x in review['rows']};lr={(x['taskId'],x['mode']):x for x in l['trials']};rows=[]
 for pair in s['pairs']:
  id=pair['taskId'];t=tasks[id];out={'taskId':id,'title':t['title'],'instruction':t['instruction'],'modes':[]}
  for mode in ('direct_coordinates','layered_contract'):
   q=next(x for x in s['rows'] if x['taskId']==id and x['mode']==mode);trial=r/id/mode/'trial.json';z=load(trial) if trial.exists() else None
   if z:assert sha(trial)==lr[(id,mode)]['trialSha256'];b=trial.parent
   artifact=b/'final.drawio' if z else None
   if artifact and artifact.exists():assert q.get('actualNativeArtifactSha256')==sha(artifact) or not q['passed']
   def image(n):return rel(b/n) if z and (b/n).exists() else None
   out['modes'].append({k:v for k,v in q.items() if k!='finalVisibleNativeNodes'}|{'blindReview':{k:vr[(id,mode)][k] for k in ('availableFinal','visuallyMeetsTask','readableNonOverlapping','observations')},'initialImage':image('initial.png'),'finalImage':image('final.png') or image('incomplete.png'),'initialPageBox':z.get('initial',{}).get('pageBox') if z else None,'finalPageBox':z.get('final',{}).get('pageBox') if z else None,'nativeArtifact':rel(artifact) if artifact and artifact.exists() else None,'trialJson':rel(trial) if z else None,'actualMoves':[{'label':x.get('sourceLabel'),'verified':x.get('ok'),'actualMs':x.get('actualElapsedMs'),'actualInput':x.get('pointerDragSent'),'undo':x.get('undoSent'),'reason':x.get('reason'),'image':image('edit%02d-after.png'%x['seq'])} for x in z.get('edits',[])] if z else []})
  rows.append(out)
 data={'schema':'actual-diagram30-visual-workflow-viewer','runLockSha256':sha(r/'run-lock.json'),'scoreSha256':sha(r/'summary.json'),'modes':s['modes'],'tasks':rows,'actualCostsKnown':s['actualDollarCostsKnown'],'matchedBothPass':metrics['bothRubricPassedSubsetExplicit'],'blindReviewCounts':{k:review[k] for k in ('available','visuallyCompliant','readableNonOverlapping')}};(r/'preview-data.js').write_text('window.DIAGRAM30='+json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False)+';\n',encoding='utf8');print('Actual native diagram dashboard',len(rows),'tasks')
