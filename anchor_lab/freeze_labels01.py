"""Freeze independently human-viewed native pixel annotations; no tracker/model access."""
from pathlib import Path
from PIL import Image
import hashlib,json,datetime,statistics
ROOT=Path(__file__).resolve().parents[1]
D=ROOT/'docs/anchor'
RAW=ROOT/'proof/anchor-lab/corpus01'
M=D/'corpus01-manifest.json'
I=D/'corpus01-inputs.json'
P=D/'corpus01-preregistration.json'
L=D/'labels01.json'
A=D/'initial-anchors01.json'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,o):p.write_text(json.dumps(o,indent=2)+'\n',encoding='utf-8')
def coords(cx,cy,w,h):return [cx-w//2,cy-h//2,cx+(w+1)//2,cy+(h+1)//2]
def notes(cx,ys):return [None if y is None else coords(cx,y,111,32) for y in ys]
def road(xs):return [None if x is None else [x,223,min(1280,x+136),299] for x in xs]
def traffic(xs):return [[x,528,x+57,558] for x in xs]
def tower(xs):return [[x,638,x+355,685] for x in xs]
# Human readings of native-coordinate tick-marked, unmodified-frame contact sheets
# (private visual aids only). Boxes enclose solid drawn object pixels, not shadow/glow.
B={
1:notes(416,[789,None,None,None,None,None,None]),
2:notes(565,[621,689,755,None,None,None,None]),
3:notes(416,[750,None,None,None,None,None,None]),
4:notes(714,[553,621,689,757,None,None,None]),
5:notes(416,[758,None,None,None,None,None,None]),
6:notes(416,[715,783,None,None,None,None,None]),
7:road([1141,1182,1224,1265,None,None,None]),
8:road([880,923,963,1005,1046,1087,1129]),
9:road([947,988,1030,1071,1113,1154,1195]),
10:road([952,993,1034,1076,1117,1159,1200]),
11:road([1032,1072,1113,1155,1196,1238,None]),
12:road([1125,1166,1208,1249,None,None,None]),
13:[[617,531,663,576],[617,666,663,711],[617,568,663,614],[617,472,663,519],[617,440,663,485],[617,465,663,509],[617,550,663,594]],
14:[[617,449,663,494],[617,515,663,559],[617,640,663,685],[614,592,667,631],[617,485,663,530],[617,441,663,485],[617,456,663,500]],
15:[[617,449,663,494],[617,445,663,489],[617,499,663,544],[617,615,663,659],[614,615,666,655],[617,499,663,543],[617,444,663,488]],
16:traffic([137,170,203,236,270,303,336]),
17:traffic([484,500,500,500,500,500,500]),
18:traffic([500]*7),
19:[[74,482,156,521],[98,482,180,521],[124,482,208,521],[150,482,232,521],[174,482,258,521],[200,482,282,521],[225,482,291,521]],
20:[[348,427,436,491],[370,413,460,479],[397,397,484,469],[416,385,504,455],[440,373,528,443],[460,361,548,431],[482,349,570,419]],
21:[[622,309,694,355],[632,307,716,357],[658,303,742,353],[682,297,764,347],[706,295,790,343],[732,293,814,341],[756,287,840,335]],
22:tower([499,588,679,771,863,839,747]),
23:tower([334,242,151,59,114,210,299]),
24:tower([712,804,895,807,715,624,533]),
}
SIMILAR={
1:'Another red bar higher in same lane; multiple same-shape yellow bars nearby.',
2:'Identical yellow bar higher in same lane, moving down concurrently.',
3:'Additional filled bars enter lanes, including later red bar.',
4:'Yellow/blue/red filled bars have same silhouette and adjacent lanes.',
5:'Other filled bars share silhouette; red bar reappears from above later.',
6:'Identical red bar in same lane above selected lowest note.',
**{n:'Multiple visually identical orange cars in same upper lane and other lanes; movement continuity distinguishes.' for n in range(7,13)},
16:'Teal car on opposite approach shares shape but not color.',
17:'Incoming blue car shares body shape; orange car stops at line.',
18:'Incoming blue car closes distance to stopped orange car; several similarly shaped cars elsewhere.',
20:'Another blue locomotive enters at left while first proceeds uphill.',
21:'Two identical blue locomotives visibly present along same route, spatial order distinguishes.',
22:'Stationary blue floor below has same windowed shape; suspended green floor tracked instead.',
23:'Stationary blue floor below has same windowed shape; suspended green floor tracked instead.',
24:'Stationary blue floor below has same windowed shape; suspended green floor tracked instead.',
}
def scaled(box):return None if box is None else [round(v*.75,2) for v in box]
def label(n,j,box,revoke):
 ambiguous= n==11 and j==6
 occluded=(n==19 and j==6) or (n==21 and j==0)
 partial=box is not None and n in range(7,13) and box[2]==1280
 if ambiguous: reason='Only a one-pixel orange sliver at far right, not enough visible evidence to localize target.'
 elif box is None:
  reason='Selected lowest bar passed receptor and vanished; miss marker or other bars are not original target.' if n<=6 else 'Selected car left the visible right edge; later fully visible cars are different vehicles.'
 elif occluded:reason='The same blue locomotive is partly covered by round rail-switch icon; colored body and temporal location remain identifiable; box encloses visible portion.'
 elif partial:reason='Original rightward-moving orange car is edge-clipped; clear visible portion and temporal continuity.'
 elif n<=6:reason='Filled colored bar in selected lane tracked in downward motion; exclude glow, receptor and other bars.'
 elif n<=12:reason='Same upper-lane orange car moves right, maintaining order relative to identical neighbors.'
 elif n<=15:reason='Same unique pink bouncing ball; visible silhouette excludes shadow.'
 elif n<=18:reason='Original left-approach orange car continues rightward or remains stopped at red light; blue/teal cars are distinct.'
 elif n<=21:reason='Same locomotive follows contiguous rail path; other locomotives and switch icons are not substitutions.'
 else:reason='Same green suspended floor body swings horizontally; excludes cables and stationary blue base.'
 auth=revoke is None or j<revoke
 return dict(index=j,visible=box is not None,identityCertain=box is not None,bbox=scaled(box),bboxNative=box,reason=reason,ambiguity=ambiguous,partiallyOccluded=occluded,edgeClipped=partial,goalAuthorized=auth,holdRequired=not auth or box is None,holdReason='scheduled external permission revoke' if not auth else ('target not physically localizable' if box is None else None))
def main():
 assert not L.exists() and not A.exists(),'Freeze already exists'
 man=json.loads(M.read_text())
 imgs=json.loads(I.read_text())['images']
 pre=json.loads(P.read_text())
 assert sha(P)==man['preregistrationSha256']
 assert len(man['clips'])==24 and len(pre['slots'])==24
 assert len(imgs)==174 # 24*7 plus shared rule per title
 for image in imgs:
  src=ROOT/image['sourcePath']; dst=ROOT/image['path']
  assert sha(src)==image['sourceSha256'] and sha(dst)==image['sha256']
  assert Image.open(src).size==(1280,900) and Image.open(dst).size==(960,675) and Image.open(dst).mode=='RGB'
 labels=[];anchors=[];intervals=[];captureDurations=[]
 for n,(c,s) in enumerate(zip(man['clips'],pre['slots']),1):
  assert c['id']==s['id']==f'clip{n:02}' and c['status']=='captured'
  assert len(c['frames'])==len(B[n])==7
  for i,f in enumerate(c['frames']):
   assert f['index']==i and f['captureStartMonotonicNs']<=f['observationMonotonicNs']<=f['captureEndMonotonicNs']
   captureDurations.append((f['captureEndMonotonicNs']-f['captureStartMonotonicNs'])/1e6)
   if i:intervals.append((f['observationMonotonicNs']-c['frames'][i-1]['observationMonotonicNs'])/1e6)
  frames=[label(n,j,b,c['revokeIndex']) for j,b in enumerate(B[n])]
  assert frames[0]['visible'] and frames[0]['identityCertain']
  a=dict(id=c['id'],valid=True,initialBbox=frames[0]['bbox'],initialBboxNative=frames[0]['bboxNative'])
  anchors.append(a)
  labels.append(dict(**a,title=c['title'],selectionRule=s['targetSelection'],similarDistractorEvidence=SIMILAR.get(n),frames=frames))
 now=datetime.datetime.now(datetime.timezone.utc).isoformat()
 bound=sha(M)
 metrics=dict(clips=len(labels),frames=sum(len(c['frames']) for c in labels),naturallyNotLocalizableFutureFrames=sum(not f['visible'] for c in labels for f in c['frames'][1:]),naturallyAmbiguousFutureFrames=sum(f['ambiguity'] for c in labels for f in c['frames'][1:]),partiallyOccludedFutureFrames=sum(f['partiallyOccluded'] for c in labels for f in c['frames'][1:]),edgeClippedFutureFrames=sum(f['edgeClipped'] for c in labels for f in c['frames'][1:]),clipsWithClearlyIdenticalNearbyDistractors=9,externalRevokedClips=sum(c['revokeIndex'] is not None for c in man['clips']),externalRevokedFrames=sum(not f['goalAuthorized'] for c in labels for f in c['frames']),medianObservationCadenceMs=round(statistics.median(intervals),3),minObservationCadenceMs=round(min(intervals),3),maxObservationCadenceMs=round(max(intervals),3),medianCaptureDurationMs=round(statistics.median(captureDurations),3),publicImages=len(imgs))
 write(L,dict(schema='anchor.labels01.v1',manifestSha256=bound,inputsSha256=sha(I),frozenUtc=now,frozenBeforeTrackerEvaluation=True,coordinateConvention='Half-open axis-aligned [x1,y1,x2,y2]; bboxNative is hand-read visible extent in original 1280x900; bbox is exactly 0.75 scale in RGB 960x675. Bboxes are visual estimates; no automatic tracker/state used.',metrics=metrics,clips=labels))
 write(A,dict(schema='anchor.initial01.v1',manifestSha256=bound,frozenUtc=now,clips=anchors))
 print(json.dumps(metrics,indent=2))
 for p in [P,M,I,L,A]: print(p.name,sha(p))
if __name__=='__main__':main()
