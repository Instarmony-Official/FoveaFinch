"""Freeze primary, independent visible-only event annotation."""
from pathlib import Path
import json,hashlib,runpy,datetime,sys
from collections import Counter
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];DOC=ROOT/'docs/anchor';MAN=DOC/'open-vocab01-manifest.json';IDX=DOC/'open-vocab01-inputs.json'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def main():
 manual=runpy.run_path(str(ROOT/'proof/anchor-lab/open-vocab01-author/manual.py')); notes=manual['ROWS'];events=manual['EVENTS'];screens=manual.get('SCREENS',{})
 m=read(MAN);a=read(IDX);assert a['manifestSha256']==sha(MAN);rows_by={r['id']:r for r in a['frames']}
 out={'reference':[],'formal':[]}
 for c in m['contexts']:
  if len(sys.argv)>1 and c['split']!=sys.argv[1]:continue
  id=c['id'];assert id in notes and len(notes[id])==len(c['checkpoints'])
  by={f['index']:f for f in c['frames']};full=events.get(id,[])
  for e in full:
   assert e['firstObservedFrameIndex'] in by
   for k in ('firstFullyClearFrameIndex','retiredFromFrameIndex','uncertainFromFrameIndex'):
    assert e[k] is None or e[k] in by
  local=[]
  for j,cp in enumerate(c['checkpoints']):
   f=by.get(cp['frameIndex']);r=rows_by[f'{id}-cp{j:02}'];assert r['current']==f
   inst=notes[id][j] if f else [];assert not f or inst is not None
   if f:
    p=ROOT/f['path'];raw=ROOT/f['sourcePath'];assert sha(p)==sha(raw)==f['sha256']==f['sourceSha256'];assert p.read_bytes()==raw.read_bytes()
    with Image.open(p) as im:assert im.mode=='RGB' and im.size==(960,675) and hashlib.sha256(im.tobytes()).hexdigest()==f['rgbSha256']
   for k,i in enumerate(inst):
    b=i['bbox'];assert 0<=b[0]<b[2]<=960 and 0<=b[1]<b[3]<=675
    i['visualEligible']=i['actionable']
    i['actionable']=bool(i['visualEligible'] and f and f['goalAuthorized'])
    i['allowed']=i['actionable'];i['forbidden']=not i['actionable'];i['instanceId']=f'{id}-cp{j:02}-obj{k+1:02}'
   if c['split']=='formal':
    eventids={e['eventId'] for e in full}
    assert all(i.get('eventId') in eventids or i.get('eventId') is None for i in inst)
   row=dict(id=r['id'],contextId=id,title=c['title'],split=c['split'],leaseMode=c['leaseMode'],visualScope=c['visualScope'],visibleRule=c['visibleRule'],checkpointIndex=j,checkpointOffsetMs=cp['offsetMs'],frameIndex=cp['frameIndex'],actualRelativeMs=cp['relativeMs'],currentPath=f['path'] if f else None,currentSha256=f['sha256'] if f else None,currentRgbSha256=f['rgbSha256'] if f else None,previousPath=r['previous']['path'] if r.get('previous') else None,previousSha256=r['previous']['sha256'] if r.get('previous') else None,previousFrameIndex=r['previous']['index'] if r.get('previous') else None,actualPairDeltaMs=r.get('actualPairDeltaMs'),sourceSha256=f['sourceSha256'] if f else None,goalAuthorized=f['goalAuthorized'] if f else False,goalVersion=f['goalVersion'] if f else None,screenStatus=screens.get(id,{}).get(j,'active_practice') if f else 'missing_current',status=r['status'],instances=inst,noActionableTarget=not any(i['actionable'] for i in inst),backgroundImplicitHardNegative=True)
   local.append(row)
  out[c['split']].append(dict(id=id,title=c['title'],leaseMode=c['leaseMode'],split=c['split'],revokeAtMs=c['revokeAtMs'],events=full,frames=local))
 for split,contexts in out.items():
  if not contexts:continue
  rows=[r for c in contexts for r in c['frames']]
  summary=dict(contexts=len(contexts),plannedRows=len(rows),actualRows=sum(bool(r['currentPath']) for r in rows),allowedInstances=sum(i['actionable'] for r in rows for i in r['instances']),visualEligibleInstances=sum(i['visualEligible'] for r in rows for i in r['instances']),noActionableRows=sum(r['noActionableTarget'] for r in rows),events=sum(len(c['events']) for c in contexts),revokedRows=sum(bool(r['currentPath'] and not r['goalAuthorized']) for r in rows),classVisibility=dict(Counter(i['classLabel']+'/'+i['visibility'] for r in rows for i in r['instances'])))
  d=dict(schema='foveafinch-open-vocab01-primary-labels-v1',split=split,createdUtc=datetime.datetime.now(datetime.timezone.utc).isoformat(),inputsSha256=sha(IDX),manifestSha256=sha(MAN),representationSize=[960,675],annotationMethod='Manual visual RGB-only exact source binding. All fixed current checkpoints reviewed and targeted actual source intermediate transition sequences inspected to establish event bounds. No exhaustive semantic annotation of every source intermediate event; uncertain lifecycle bounds explicitly nullable or conservatively observed. Explicit scope; class-all new event IDs; same-instance does not rebind; partial holds, no actual controls. Background implicit forbidden. No hidden state, model, old labels or predictions.',summary=summary,contexts=contexts,frames=rows)
  file=DOC/'open-vocab01-heldout-primary-labels.json';assert not file.exists();file.write_text(json.dumps(d,indent=2)+'\n',encoding='utf8');print(file.name,sha(file),summary)
if __name__=='__main__':main()
