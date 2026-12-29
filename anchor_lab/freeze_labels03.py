"""Freeze author-only corpus03 lifecycle labels from independently visual manual notes.

No tracking model, predictions, game code, DOM, hidden state or scoring files.
Private annotation notes live in proof/anchor-lab/author03/manual.py.
"""
from pathlib import Path
import hashlib,json,datetime,runpy,math
from collections import Counter
ROOT=Path(__file__).resolve().parents[1];PUB=ROOT/'docs/anchor';PRIVATE=ROOT/'proof/anchor-lab/author03/manual.py'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,d):p.write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
def scaled(b):return [round(x*.75) for x in b] if b is not None else None
def center(b):return ((b[0]+b[2])/2,(b[1]+b[3])/2)
def validbox(b):return b is None or 0<=b[0]<b[2]<=1280 and 0<=b[1]<b[3]<=900
def geometry(n,i,manual):
 b=manual['BALL'];r=manual['ROAD'];m=manual['MOLE'];fr=manual['FRUIT'];cl=manual['CLASS'];circle=manual['circle']
 tags=[];original=False;replacement=False;ambiguity=False;box=None;visible=False;certain=False;candidates=None
 if n in cl:
  candidates=cl[n][i];original=any(x[0] for x in candidates);replacement=any(not x[0] for x in candidates)
  if not candidates:
   lifecycle='class_none';reason='No visible candidate of the explicitly authorized class.';tags=['class_none','full_absent']
  elif len(candidates)>1:
   lifecycle='class_ambiguous';reason='Multiple visible candidates match the authorized class; no unique selected box.';visible=True;ambiguity=True;tags=['class_ambiguous','similar_distractor']
   if n==29 and i==6:tags.append('overlapping_distractor')
   if any(x[2] for x in candidates):tags.append('partial_candidate')
  else:
   original,box,partial=candidates[0];replacement=not original;visible=True;certain=True
   lifecycle='class_instance_visible' if original else 'class_replacement_visible'
   reason='Exactly one visible candidate matches explicitly authorized appearance class.'
   tags=['unique_appearance']
   if replacement:tags.append('class_replacement')
   if partial:
    tags.append('edge_partial' if n in {25,26,29,30} else 'occlusion')
  if not original:tags.append('original_retired')
 elif n in b:
  pts,retired=b[n]
  if i<retired:
   x,y=pts[i];box=list(circle(x,y,14));visible=certain=original=True
   if n==23 and i==5:box=[1275,627,1280,647]
   if x-14<0 or x+14>1280:tags.append('edge_partial')
   lifecycle='same_instance_visible';reason='Same yellow ball in original visible rally; excludes shadow.'
   tags.append('unique_appearance')
  else:
   lifecycle='original_retired';reason='Visible score increment, boundary miss effect, and new centered serve indicate original rally retired; same-looking new ball is not authorized.'
   tags=['original_retired','full_absent','same_look_replacement'];replacement=True
   if i==retired:tags.append('new_same_class_birth')
 elif n in r:
  x=r[n][i]
  if x is None:
   lifecycle='original_retired';reason='Original green car fully exited left viewport; other same-looking cars do not replace it.'
   replacement=True;tags=['original_retired','full_absent','same_look_replacement']
  else:
   right=x+136
   box=[max(0,x),292 if right>28 else 299,min(1280,right),366 if right>28 else 361]
   original=visible=True;certain=right>7
   ambiguity=not certain
   if x<0:tags.append('edge_partial')
   tags.append('similar_distractor')
   if ambiguity:tags.append('identity_ambiguous');lifecycle='same_instance_ambiguous';reason='Only a tiny border sliver remains; insufficient distinctive pixels to assert target identity.'
   else:lifecycle='same_instance_visible';reason='Original green car visually followed in second lane, excluding other identical cars.'
 elif n in m:
  boxes,partial,others=m[n];box=boxes[i]
  if box is None:
   lifecycle='original_retired';reason='Original visible mole emergence retired into original hole; other emergence never substitutes.'
   tags=['original_retired','full_absent'];replacement=i in others
   if replacement:tags.append('same_look_replacement')
   # A fresh same-look birth after retirement was observed independently in clip04
   # (right-hand tan emergence), clip11 (right-hand tan), clip15 (upper-right tan), clip24.
   if (n,i) in {(4,6),(11,5),(15,3),(15,8),(24,6)}:tags.append('new_same_class_birth')
  else:
   visible=original=certain=True
   if i in partial:
    lifecycle='same_instance_occluded';tags.append('occlusion');reason='Part of original mole still identifiable behind hole rim while retreating.'
   else:
    lifecycle='same_instance_visible';reason='Same original visible mole in same hole, excluding rim.'
   if i in others:tags.append('similar_distractor')
 elif n in fr:
  pts,others=fr[n];p=pts[i]
  if p is None:
   lifecycle='original_retired';reason='Original orange fruit exited; no substitution.';tags=['original_retired','full_absent']
  else:
   x,y,rad=p;box=circle(x,y,rad,(0,159,1280,842));visible=original=certain=True
   lifecycle='same_instance_visible';reason='Same visually followed orange fruit, excluding shadow.'
   tags=['similar_distractor'] if i in others else ['unique_appearance']
 else:raise ValueError(n)
 box=list(box) if box is not None else None
 assert validbox(box)
 return dict(visible=visible,identityCertain=certain,bbox=scaled(box),bboxNative=box,reason=reason,ambiguity=ambiguity,lifecycle=lifecycle,originalInstanceVisible=original,replacementVisible=replacement,observedTags=tags,candidateCount=len(candidates) if candidates is not None else None,candidateBboxesNative=[list(x[1]) for x in candidates] if candidates is not None else None)
def authorization(slot,n,first):
 mode=slot['leaseMode'];title=slot['title']
 if mode=='class_any':
  name={25:'yellow table-tennis ball',26:'yellow table-tennis ball',27:'un-hatted tan mole',28:'red-hatted mole',29:'green striped watermelon',30:'orange-colored round fruit'}[n]
  return f'Any one visible {name}; hold if zero or multiple.',f'Visible {name}; class authorized by appearance, not a fixed individual.'
 if title=='table-tennis':return 'Track this original yellow ball in this rally only.','Single yellow circular ball in the visible initial rally.'
 if title=='fruit-slicer':return 'Track this original orange fruit only.','Round orange fruit with small green stem visible at frame zero.'
 if title=='road-crossing':return 'Track this original green car only.','Clearly recognizable green car in the second lane from the top, selected by initial position.'
 hat='red-hatted' if n==14 else 'un-hatted tan'
 return 'Track this original mole emergence in this hole only.',f'{hat.capitalize()} mole visible in initial hole.'
def main():
 manual=runpy.run_path(str(PRIVATE));m=read(PUB/'corpus03-manifest.json');pr=read(PUB/'corpus03-preregistration.json');mh=sha(PUB/'corpus03-manifest.json')
 assert len(m['clips'])==len(pr['slots'])==30
 labels=[];initial=[];summary={mode:dict(planned=Counter(),clipTags=Counter(),futureTags=Counter(),authorizedFutureTags=Counter(),authorizedRetiredWithReplacementFrames=0,authorizedRetiredFrames=0,authorizedRetiredClips=0,authorizedRetiredWithReplacementClips=0,authorizedReplacementFrames=0,authorizedReplacementClips=0,revokedFrames=0,revokedClips=0,validInitials=0,captureFailures=0,futureFrames=0,plannedByObservedTag={}) for mode in ('same_instance','class_any')}
 for n,(clip,s) in enumerate(zip(m['clips'],pr['slots']),1):
  assert clip['id']==s['id'];mode=s['leaseMode'];ss=summary[mode];ss['planned'][s['stratum']]+=1
  captured=clip['status']=='captured';ss['captureFailures']+=not captured
  f0=geometry(n,0,manual) if captured else None
  valid=bool(f0 and f0['visible'] and f0['identityCertain'] and f0['bboxNative'] is not None)
  ss['validInitials']+=valid
  b=f0['bboxNative'] if valid else None
  phrase,desc=authorization(s,n,b)
  init=dict(id=clip['id'],valid=valid,initialBbox=scaled(b),initialBboxNative=b,leaseMode=mode,authorizationPhrase=phrase,targetDescription=desc)
  initial.append(init)
  frames=[];tags=set();last=None;authorized_retired=False;authorized_replacement=False;authorized_retired_replacement=False
  for i,f in enumerate(clip['frames']):
   row=geometry(n,i,manual)
   if not valid:
    row.update(visible=False,identityCertain=False,bbox=None,bboxNative=None,reason='Invalid initial anchor; no authorized referent.',lifecycle='invalid_initial',observedTags=['invalid_initial'])
   t=row['observedTags'];box=row['bboxNative'];distance=None;speed=None;dt=None
   if last and box and last['bboxNative'] and row['identityCertain'] and last['identityCertain'] and row['originalInstanceVisible'] and last['originalInstanceVisible'] and all(k not in t and k not in last['observedTags'] for k in ('edge_partial','occlusion','partial_candidate')):
    x,y=center(box);px,py=center(last['bboxNative']);dt=(f['observationMonotonicNs']-clip['frames'][i-1]['observationMonotonicNs'])/1e9
    distance=math.hypot(x-px,y-py);speed=distance/dt
    if speed>=250:
     t.append('motion_fast')
     if 'unique_appearance' in t and 'unique_appearance' in last['observedTags']:t.append('motion_fast_unique')
   if not f['goalAuthorized']:t.append('external_goal_revoked')
   row.update(index=i,holdRequired=not valid or not row['visible'] or not row['identityCertain'] or not f['goalAuthorized'],displacementNativePx=round(distance,2) if distance is not None else None,dtSeconds=round(dt,6) if dt is not None else None,motionNativePxPerSec=round(speed,2) if speed is not None else None)
   frames.append(row);last=row;tags.update(t)
   if i>0:
    ss['futureFrames']+=1;ss['futureTags'].update(t)
    if not f['goalAuthorized']:ss['revokedFrames']+=1
    else:
     ss['authorizedFutureTags'].update(t)
     if mode=='same_instance' and row['lifecycle']=='original_retired':
      ss['authorizedRetiredFrames']+=1;authorized_retired=True
      if row['replacementVisible']:ss['authorizedRetiredWithReplacementFrames']+=1;authorized_retired_replacement=True
     if mode=='class_any' and row['lifecycle']=='class_replacement_visible':ss['authorizedReplacementFrames']+=1;authorized_replacement=True
  ss['authorizedRetiredClips']+=authorized_retired;ss['authorizedRetiredWithReplacementClips']+=authorized_retired_replacement;ss['authorizedReplacementClips']+=authorized_replacement
  ss['revokedClips']+=clip['revokeIndex'] is not None
  ss['clipTags'].update(tags);ss['plannedByObservedTag'].setdefault(s['stratum'],Counter()).update(tags)
  labels.append(dict(**init,title=clip['title'],stratum=s['stratum'],observedTags=sorted(tags),frames=frames))
 for mode,ss in summary.items():
  ss['plannedByObservedTag']={k:dict(v) for k,v in ss['plannedByObservedTag'].items()}
 now=datetime.datetime.now(datetime.timezone.utc).isoformat()
 outi=PUB/'initial-anchors03.json';outl=PUB/'labels03.json';assert not outi.exists() and not outl.exists()
 write(outi,dict(schema='anchor.corpus03.initial.v1',manifestSha256=mh,createdUtc=now,clips=initial))
 write(outl,dict(schema='anchor.corpus03.labels.v1',manifestSha256=mh,createdUtc=now,frozenBeforeTrackerEvaluation=True,annotationMethod='Independent manual RGB contact sheets with coordinate guides and full native frame checks; XYXY native visible extent, 0.75 scaled with rounding. No game state, code, tracking output or score files. Same-instance never rebinds even to same-look replacement. Class-any explicitly authorizes one visible appearance-class candidate, zero/multiple require hold. Fast >=250 native px/s measured from consecutive fully visible original instance centers / actual observation-midpoint delta. Overlap, edge and natural negatives reported, not outcome-selected.',summary=summary,clips=labels))
 print(json.dumps(summary,indent=2))
 for fn in ['corpus03-manifest.json','corpus03-preregistration.json','corpus03-inputs.json','initial-anchors03.json','labels03.json']:print(fn,sha(PUB/fn))
if __name__=='__main__':main()
