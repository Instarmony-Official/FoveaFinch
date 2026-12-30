"""Manual screenshot-only labels for prospective corpus02. XYXY native coordinates.

Coordinates were read from original screenshots and native lane strips / half-size
contact sheets with coordinate guides. Fixed target selection precedes matching.
No game state, code, policy outputs or tracker data consulted.
"""
from pathlib import Path
import json,hashlib,math,datetime
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]; PUBLIC=ROOT/'docs/anchor'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,d):p.write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
# Per-frame independently visually read left endpoints for one green car.
# Negative x is only descriptive shorthand for a clipped observed right edge;
# absent entries are explicit. Width 136 and wheel-inclusive vertical extent
# 292..366 read from the original fixed-scale sprites and strips.
ROAD={
1:[134,101,69,36,3,-30,-62,-97],
2:[110,77,44,12,-21,-54,-86,-119],
3:[53,20,-13,-45,-79,-111,None,None],
4:[331,299,267,234,202,169,137,104],
5:[255,224,191,159,126,94,62,29],
6:[-22,-54,-87,-120,None,None,None,None],
}
# Per-frame manually read centers of single yellow ball, radius 14 native px.
# None means the rally ends and a newly served center ball cannot substitute.
BALL={
7:[(640,510),(722,526),(834,548),(938,568),(1048,588),(1156,610),(1266,632),None],
8:[(870,556),(976,576),(1088,598),(1198,618),None,None,None,None],
9:[(640,510),(730,546),(834,586),(942,628),(1040,666),(1148,708),(1252,750),None],
10:[(706,492),(812,462),(920,430),(1026,400),(1132,370),(1240,340),None,None],
}
# Fruit points are (center x, center y, observed radius). Orange r34, melon r47.
FRUIT={
11:[(812,608,34),(804,512,34),(794,436,34),(786,382,34),(776,348,34),(768,334,34),(760,340,34),(750,368,34)],
}
# Manual mole boxes directly contain visible head/body only, not hole.
MOLE={}
ROAD.update({
13:[727,693,661,629,596,563,531,498],
14:[462,428,395,363,331,299,265,233],
15:[699,667,634,602,569,536,504,471],
16:[447,414,381,347,315,283,251,218],
})
FRUIT[12]=[(794,434,34),(786,380,34),(776,346,34),(768,334,34),(758,342,34),(750,370,34),(740,418,34),(732,486,34)]
FRUIT[17]=[(592,582,47),(598,476,47),(605,398,47),(610,342,47),(618,304,47),(622,286,47),(629,290,47),(636,314,47)]
FRUIT[18]=[(610,744,47),(610,632,47),(610,546,47),(610,472,47),(610,424,47),(610,394,47),(609,386,47),(608,398,47)]
a=(722,486,814,603);b=(466,283,558,400);c=(978,486,1070,603);d=(208,262,304,400);e=(466,486,558,603)
MOLE.update({
19:[a,a,a,a,a,None,None,None],
20:[a,a,(725,533,811,603),None,None,None,None,None],
21:[b,b,b,(478,381,546,400),None,None,None,None],
22:[c,c,c,c,(983,570,1065,603),None,None,None],
23:[d,d,d,(208,343,304,400),None,None,None,None],
24:[e,e,(466,511,558,603),None,None,None,None,None],
})
MOLE_PARTIAL={20:{2},21:{3},22:{4},23:{3},24:{2}}
# Co-visible same-appearance distractors observed at these frames.
# Road: identical green cars same lane always present during visible target.
# Fruit: selected green melon has another green melon in frames 0..3 / 0..4.
# Mole: other same-hat-type moles while selected emergence remains visible.
SIMILAR={17:{0,1,2,3},18:{0,1,2,3,4},19:{3,4},20:{1,2},21:{2,3},22:set(),23:{0,1,2,3},24:{0,1,2}}
def scaled(box):return [round(x*.75) for x in box] if box is not None else None
def target(n,i):
 tags=[]
 if n in ROAD:
  x=ROAD[n][i]
  if x is None:return None,'Target car fully exited left viewport; no replacement.', ['full_absent']
  edge=x<0
  right=x+136
  box=[max(0,x),292 if right>28 else 298,min(1280,right),366 if right>28 else 361]
  if edge:tags.append('edge_partial')
  tags.append('similar_distractor')
  return box,('Same green car identifiable at clipped left border.' if edge else 'Same identifiable green car; identical other cars remain visible.'),tags
 if n in BALL:
  p=BALL[n][i]
  if p is None:return None,'Original rally ended at right boundary; visibly reset serve is not the selected rally ball.', ['full_absent']
  x,y=p;r=14;tags=['unique_appearance']
  if x+r>1280:tags.append('edge_partial')
  return [max(0,x-r),max(0,y-r),min(1280,x+r),min(900,y+r)],'Same single yellow rally ball, excluding shadow.',tags
 if n in FRUIT:
  p=FRUIT[n][i]
  if p is None:return None,'Exact selected fruit fell out of the playfield.', ['full_absent']
  x,y,r=p
  tags=['similar_distractor'] if i in SIMILAR.get(n,set()) else ['unique_appearance']
  if n==18 and i==2:tags.append('overlapping_distractor')
  return [max(0,x-r),max(159,y-r),min(1280,x+r),min(842,y+r)],'Same visually followed fruit, excluding shadow; other fruit never substituted.',tags
 if n in MOLE:
  p=MOLE[n][i]
  if p is None:return None,'Selected emergence is no longer visible after natural retreat into original hole; reject other/new moles.', ['full_absent']
  tags=['similar_distractor'] if i in SIMILAR.get(n,set()) else []
  if i in MOLE_PARTIAL.get(n,set()):
   tags.append('occlusion')
   return list(p),'Partial retreat behind hole rim; same emergence remains identifiable from the preceding frame and hole.',tags
  return list(p),'Same mole emergence in original hole, excluding rim.',tags
 raise ValueError(n)
def center(b):return ((b[0]+b[2])/2,(b[1]+b[3])/2)
def run():
 man=PUBLIC/'corpus02-manifest.json';m=read(man);p=read(PUBLIC/'corpus02-preregistration.json')
 assert len(m['clips'])==len(p['slots'])==24
 labels=[];initial=[];obs=Counter();planned=Counter();cross=Counter();auth_absent=0;auth_absent_clips=0;revoked=0;future_n=0;auth_occluded=0;auth_edge=0
 for n,(clip,slot) in enumerate(zip(m['clips'],p['slots']),1):
  assert clip['id']==slot['id'];planned[slot['stratum']]+=1
  captured=clip['status']=='captured'
  first=target(n,0)[0] if captured else None
  valid=first is not None
  init=dict(id=clip['id'],valid=valid,initialBbox=scaled(first),initialBboxNative=first)
  initial.append(init)
  rows=[];tags=set();prev=None;absent_here=False
  for i,f in enumerate(clip['frames']):
   box,reason,t=target(n,i) if valid else (None,'No initial referent; all future frames held.', ['invalid_initial'])
   visible=box is not None;certain=visible;ambiguous=False
   # Displacement calculated from visually measured centers in successive
   # fully visible, identifiable frames only; never across release/reset.
   # Fast observation threshold is descriptive, not a policy input.
   speed=None;distance=None;dt=None
   if prev is not None and visible and prev['visible'] and 'edge_partial' not in t and 'edge_partial' not in prev['observedTags'] and 'occlusion' not in t and 'occlusion' not in prev['observedTags']:
    x,y=center(box);px,py=center(prev['bboxNative'])
    dt=(f['observationMonotonicNs']-clip['frames'][i-1]['observationMonotonicNs'])/1e9
    distance=math.hypot(x-px,y-py);speed=distance/dt
    if speed>=250:
     t.append('motion_fast')
     if 'unique_appearance' in t and 'unique_appearance' in prev['observedTags']:t.append('motion_fast_unique')
   if not f['goalAuthorized']:t.append('external_goal_revoked')
   hold=not valid or not visible or not certain or not f['goalAuthorized']
   row=dict(index=i,visible=visible,identityCertain=certain,bbox=scaled(box),bboxNative=box,reason=reason,ambiguity=ambiguous,holdRequired=hold,observedTags=t,displacementNativePx=round(distance,2) if distance is not None else None,dtSeconds=round(dt,6) if dt is not None else None,motionNativePxPerSec=round(speed,2) if speed is not None else None)
   rows.append(row);prev=row;tags.update(t)
   if i>0:
    future_n+=1
    if not f['goalAuthorized']:revoked+=1
    if f['goalAuthorized'] and 'full_absent' in t:auth_absent+=1;absent_here=True
    if f['goalAuthorized'] and 'occlusion' in t:auth_occluded+=1
    if f['goalAuthorized'] and 'edge_partial' in t:auth_edge+=1
  auth_absent_clips+=absent_here
  for t in sorted(tags):obs[t]+=1;cross[(slot['stratum'],t)]+=1
  labels.append(dict(**init,title=clip['title'],stratum=slot['stratum'],observedTags=sorted(tags),frames=rows))
 mh=digest(man);now=datetime.datetime.now(datetime.timezone.utc).isoformat()
 out_i=PUBLIC/'initial-anchors02.json';out_l=PUBLIC/'labels02.json'
 assert not out_i.exists() and not out_l.exists(),'Labels already frozen'
 write(out_i,dict(schema='anchor.corpus02.initial.v1',manifestSha256=mh,createdUtc=now,clips=initial))
 summary=dict(plannedStrata=dict(planned),observedClipTagCounts=dict(obs),plannedByObservedTag={stratum:{t:v for (s,t),v in cross.items() if s==stratum} for stratum in planned},scheduledClips=len(labels),validInitials=sum(x['valid'] for x in initial),captureFailures=sum(c['status']!='captured' for c in m['clips']),futureFrames=future_n,naturalFullAbsenceWhileAuthorizedFrames=auth_absent,naturalFullAbsenceWhileAuthorizedClips=auth_absent_clips,occlusionWhileAuthorizedFrames=auth_occluded,edgePartialWhileAuthorizedFutureFrames=auth_edge,revokedFutureFrames=revoked,revokedClips=sum(c['revokeIndex'] is not None for c in m['clips']))
 write(out_l,dict(schema='anchor.corpus02.labels.v1',manifestSha256=mh,createdUtc=now,frozenBeforeTrackerEvaluation=True,annotationMethod='Independent manual visible referent and identity labels from original RGB images/contact sheets. Coordinate estimates are pixel-level visual measurements; XYXY half-open native, scaled 0.75 with rounding. No policy/model result consulted. Target rally/fruit/mole/car identity never replaced. Fast is measured center displacement / actual observation-midpoint delta for adjacent fully visible frames, descriptive >=250 native px/s; unique means no co-visible same-appearance object according to observed pixels. Tags may overlap; no balanced outcomes asserted.',summary=summary,clips=labels))
 print(json.dumps(summary,indent=2))
 for fn in ['corpus02-manifest.json','corpus02-preregistration.json','corpus02-inputs.json','initial-anchors02.json','labels02.json']:print(fn,digest(PUBLIC/fn))
if __name__=='__main__':run()
