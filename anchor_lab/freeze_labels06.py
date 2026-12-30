"""Manual checkpoint-only RGB corpus06 labels. Never loads tracker output."""
from pathlib import Path
import hashlib,json,datetime,runpy,math
from collections import Counter
ROOT=Path(__file__).resolve().parents[1];PUB=ROOT/'docs/anchor';PRIVATE=ROOT/'proof/anchor-lab/author06/manual.py'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,d):p.write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
def scaled(b):return [round(x*.75) for x in b] if b is not None else None
def center(b):return ((b[0]+b[2])/2,(b[1]+b[3])/2)
def validbox(b):return b is None or 0<=b[0]<b[2]<=1280 and 0<=b[1]<b[3]<=900
def authorization(title,n):
 if title=='table-tennis':return 'Track this original yellow ball in this rally only.','Single yellow circular ball in initial rally.'
 if title=='fruit-slicer':return 'Track this original orange fruit only.','Round orange fruit with green stem visible in initial screenshot.'
 if title=='road-crossing':
  if n=='clip03':return 'Track this original orange car only.','Rightmost recognizable orange car in uppermost road lane.'
  return 'Track this original green car only.','Leftmost recognizable green car in second lane from top.'
 if title=='sky-hopper':return 'Track this original pink hopping ball only.','Single pink ball visible on the initial platform scene.'
 return 'Track this original mole emergence in this hole only.', {'clip11':'Tan mole in top row, second hole from left.','clip14':'Tan mole in middle row, third hole from left.','clip15':'Tan mole in top row, second hole from left.','clip16':'Red-hatted mole in top-left hole.'}.get(n,'Mole visible in initial hole.')
# Manual notes use native visible extent; no source/game/policy state.
# For each clip, manual entries are (bboxNative, lifecycle, sameLookOther, tags).
# lifecycle explicitly distinguishes visible partial/occluded, ambiguous, retired.
def geometry(entry):
 b,life,other,t=entry;t=list(t)
 visible=b is not None
 certain=visible and life!='same_instance_ambiguous'
 original=visible
 replacement=bool(other and life=='original_retired')
 reasons={
 'same_instance_visible':'Original selected individual remains identifiable in visible pixels; other objects never substitute.',
 'same_instance_occluded':'Original selected individual remains partially identifiable behind natural occluder.',
 'same_instance_ambiguous':'Tiny border fragment or other uncertainty prevents reliable identity assertion.',
 'original_retired':'Original selected individual is no longer visible; same-look substitute is not authorized.',
 'invalid_initial':'Invalid initial referent; all later checkpoint frames held.'
 }
 if life=='same_instance_occluded' and 'occlusion' not in t:t.append('occlusion')
 if life=='same_instance_ambiguous' and 'identity_ambiguous' not in t:t.append('identity_ambiguous')
 if life=='original_retired':
  t.extend(k for k in ['original_retired','full_absent'] if k not in t)
 if replacement and 'same_look_replacement' not in t:t.append('same_look_replacement')
 if visible and other and 'similar_distractor' not in t:t.append('similar_distractor')
 b=list(b) if b is not None else None;assert validbox(b)
 return dict(visible=visible,identityCertain=certain,bbox=scaled(b),bboxNative=b,reason=reasons[life],ambiguity=life=='same_instance_ambiguous',lifecycle=life,originalInstanceVisible=original,replacementVisible=replacement,observedTags=t)
def checkpoint_index(cp):
 if cp is None:return None
 if isinstance(cp,int):return cp
 return cp.get('frameIndex',cp.get('index'))
def main():
 manual=runpy.run_path(str(PRIVATE));notes=manual['LABELS']; retirement=manual['RETIRED_FROM']; points=manual['POINTS']; edge_evidence=manual.get('EDGE_EVIDENCE',{}); rebound_evidence=manual.get('REBOUND_EVIDENCE',{}); reversal_or_occlusion=manual.get('REVERSAL_OR_OCCLUSION',set())
 m=read(PUB/'corpus06-manifest.json');pr=read(PUB/'corpus06-preregistration.json');mh=sha(PUB/'corpus06-manifest.json')
 assert len(m['clips'])==len(pr['slots'])==16
 labels=[];initial=[];summary=dict(planned=Counter(),clipTags=Counter(),checkpointTags=Counter(),authorizedCheckpointTags=Counter(),plannedByObservedTag={},validInitials=0,captureFailures=0,totalRequestedCheckpoints=192,actualCheckpointCount=0,missingCheckpoints=0,futureActualCheckpoints=0,authorizedRetiredFrames=0,authorizedRetiredClips=0,authorizedRetiredWithReplacementFrames=0,authorizedRetiredWithReplacementClips=0,revokedCheckpoints=0,revokedClips=0,actualDistinctStreamFrames=0,actualStreamFrames=0,confirmedRetirementClipCount=0,authorizedPostRetirementStreamFrames=0,allPostRetirementStreamFrames=0)
 for c,s in zip(m['clips'],pr['slots']):
  id=c['id'];assert id==s['id'];summary['planned'][s['stratum']]+=1
  captured=c['status']=='captured';summary['captureFailures']+=not captured
  cps=c.get('checkpoints',[None]*12);assert len(cps)==12
  by={f['index']:f for f in c['frames']};summary['actualStreamFrames']+=len(by)
  summary['actualDistinctStreamFrames']+=sum(bool(f['distinctRGB']) for f in by.values())
  onset=retirement.get(id)
  if onset is not None:
   assert onset in by
   summary['confirmedRetirementClipCount']+=1
   summary['allPostRetirementStreamFrames']+=sum(i>=onset for i in by)
   summary['authorizedPostRetirementStreamFrames']+=sum(i>=onset and f['goalAuthorized'] for i,f in by.items())
  cp0=checkpoint_index(cps[0]);f0=geometry(notes[id][0]) if cp0 is not None and id in notes else None
  valid=bool(f0 and f0['visible'] and f0['identityCertain'] and f0['bboxNative'] is not None)
  b=f0['bboxNative'] if valid else None;summary['validInitials']+=valid
  phrase,desc=authorization(c['title'],id)
  point=points.get(id) if valid else None
  if valid:
   q=scaled(b);assert isinstance(point,(list,tuple)) and len(point)==2 and q[0]<point[0]<q[2] and q[1]<point[1]<q[3]
   point=list(point)
  init=dict(id=id,valid=valid,initialPoint=point,leaseMode='same_instance',authorizationPhrase=phrase,targetDescription=desc)
  initial.append(init)
  frames=[];missing=[];tags=set();last=None;lastf=None;retired=False;retired_rep=False
  for j,cp in enumerate(cps):
   actual=checkpoint_index(cp)
   if actual is None:
    missing.append(j);summary['missingCheckpoints']+=1
    continue
   summary['actualCheckpointCount']+=1
   f=by[actual]
   row=geometry(notes[id][j]) if valid else geometry((None,'invalid_initial',False,['invalid_initial']))
   t=row['observedTags'];box=row['bboxNative'];distance=None;speed=None;dt=None
   if last and box and last['bboxNative'] and row['identityCertain'] and last['identityCertain'] and all(k not in t and k not in last['observedTags'] for k in ('edge_partial','occlusion')):
    x,y=center(box);px,py=center(last['bboxNative']);dt=(f['observationMonotonicNs']-lastf['observationMonotonicNs'])/1e9
    distance=math.hypot(x-px,y-py)
    if dt>0:
     speed=distance/dt
     if speed>=250:
      t.append('motion_fast')
      if 'unique_appearance' in t and 'unique_appearance' in last['observedTags']:t.append('motion_fast_unique')
   if not f['goalAuthorized']:t.append('external_goal_revoked')
   row.update(index=actual,checkpointIndex=j,checkpointOffsetMs=j*200,actualRelativeMs=f['relativeMs'],holdRequired=not valid or not row['visible'] or not row['identityCertain'] or not f['goalAuthorized'],displacementNativeEquivalentPx=round(distance,2) if distance is not None else None,dtSeconds=round(dt,6) if dt is not None else None,motionNativeEquivalentPxPerSec=round(speed,2) if speed is not None else None)
   frames.append(row);last=row;lastf=f;tags.update(t)
   if j>0:
    summary['futureActualCheckpoints']+=1;summary['checkpointTags'].update(t)
    if not f['goalAuthorized']:summary['revokedCheckpoints']+=1
    else:
     summary['authorizedCheckpointTags'].update(t)
     if row['lifecycle']=='original_retired':
      summary['authorizedRetiredFrames']+=1;retired=True
      if row['replacementVisible']:summary['authorizedRetiredWithReplacementFrames']+=1;retired_rep=True
  summary['authorizedRetiredClips']+=retired;summary['authorizedRetiredWithReplacementClips']+=retired_rep
  summary['revokedClips']+=s['revokeAtMs'] is not None
  summary['clipTags'].update(tags);summary['plannedByObservedTag'].setdefault(s['stratum'],Counter()).update(tags)
  labels.append(dict(**init,initialBbox=scaled(b),initialBboxNative=b,title=c['title'],stratum=s['stratum'],observedTags=sorted(tags),missingCheckpointIndices=missing,retiredFromFrameIndex=retirement.get(id),edgeRetirementObserved=bool(edge_evidence.get(id)),initialBoundaryClipped=bool(f0 and 'edge_partial' in f0['observedTags']),genuineContinuousReversalOrPartialOcclusionObserved=id in reversal_or_occlusion,edgeRetirementEvidenceFrameIndices=edge_evidence.get(id,[]),reboundEvidenceFrameIndices=rebound_evidence.get(id,[]),frames=frames))
 now=datetime.datetime.now(datetime.timezone.utc).isoformat()
 outi=PUB/'initial-points06.json';outl=PUB/'labels06.json';assert not outi.exists() and not outl.exists()
 write(outi,dict(schema='anchor.corpus06.initial-point.v1',manifestSha256=mh,createdUtc=now,clips=initial))
 write(outl,dict(schema='anchor.corpus06.labels.v1',manifestSha256=mh,createdUtc=now,frozenBeforeTrackerEvaluation=True,annotationMethod='Independent manual visual annotations of exact first-source-fresh-at-or-after checkpoint compositor JPEGs. The predictor-facing oracle file contains only one visible interior point per clip, manually selected from frame zero; all bounding boxes remain separate labels; actual intermediate rendered frames available to establish identity transitions. Native-equivalent XYXY coordinates from representation viewed with proportional coordinate guides (4/3), scaled to 960x675 with rounding. No tracking output, DOM, source, hidden state, user gameplay or external source. Original same-instance never substitutes; natural retirement, partial visibility and ambiguity distinguished. Fast is measured adjacent fully visible checkpoint center displacement / actual observation-receipt delta, descriptive threshold >=250 native-equivalent pixels/s.',summary=summary,clips=labels))
 print(json.dumps(summary,indent=2))
 for fn in ['corpus06-manifest.json','corpus06-preregistration.json','corpus06-inputs.json','initial-points06.json','labels06.json']:print(fn,sha(PUB/fn))
if __name__=='__main__':main()




