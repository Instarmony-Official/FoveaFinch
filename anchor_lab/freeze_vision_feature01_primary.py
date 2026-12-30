"""Independent manual RGB labels for all 80 preregistered rows (79 actual)."""
from pathlib import Path
import hashlib,json,datetime
from collections import Counter
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];P=ROOT/'docs/anchor'
SHA='97dc1a6fea0c37b4184c81ea76706c7644752ac3e76568b21953dcff53da0225'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def I(cls,vis,box,eligible=False,reason=None):
 b=[int(x) for x in box];assert 0<=b[0]<b[2]<=960 and 0<=b[1]<b[3]<=675
 return dict(classLabel=cls,visibility=vis,bbox=b,actionable=eligible,allowed=eligible,forbidden=not eligible,reason=reason or ('Clearly visible whole authorized visual class.' if eligible else 'Outside allowed visual class or not clearly whole; hold.'))
def mole(h,red=False,top=None):
 x=192*((h-1)%4+1);r=(h-1)//4;w=36 if red else 35
 return I('friendly_red_hat' if red else 'normal_mole','partial_identifiable' if top is not None else 'full_clear',[x-w,top if top is not None else ((197 if red else 213)+152*r),x+w,300+152*r],not red and top is None)
def N(h):return mole(h)
def R(h,top=None):return mole(h,True,top)
M=[
 [],[],[],[],
 [N(2),N(7)],[N(2)],[N(2),N(8)],[N(8)],
 [R(1),R(11)],[R(1),R(7)],[R(1,232),R(7)],[N(6),R(7)],
 [],[],[N(7)],[N(7)],
 [N(8)],[N(8),R(11)],[R(1,215),R(11)],[R(1),R(11)]
]
def O(x,y):return I('ordinary_fruit_orange','full_clear',[x-26,y-26,x+26,y+26],True)
def W(x,y):return I('ordinary_fruit_watermelon','full_clear',[x-36,y-36,x+36,y+36],True)
def B(x,y):return I('bomb','full_clear',[x-26,y-45,x+34,y+26])
def part(cls,b):return I(cls,'partial_identifiable',b)
def amb(b,cls='ambiguous_object'):return I(cls,'ambiguous_partial',b)
F=[
 [],[],[],[],
 [O(587,272),part('ordinary_fruit_watermelon',[300,573,372,632])],
 [O(574,251),W(361,418)],
 [W(386,287),O(559,293),part('bomb',[708,603,756,632])],
 [W(411,222),O(546,397),B(692,464)],
 [W(456,274),B(560,356),W(515,589),part('ordinary_fruit_orange',[786,585,839,632])],
 [W(465,220),O(789,440),B(528,478)],
 [W(473,218),O(764,321),amb([501,624,532,632])],
 [W(482,293),O(740,265),W(458,584)],
 [],[O(617,547)],[O(603,387)],[O(590,288)],
 [W(445,229),B(650,323),part('ordinary_fruit_orange',[502,595,555,632])],
 [W(469,302),B(618,281),W(440,526)],
 [B(585,299),W(449,361),W(495,439)],
 [W(458,257),B(552,377),O(807,571),part('ordinary_fruit_watermelon',[485,600,556,632])]
]
# Road center x values manually read from each exact RGB grid, lane-specific measured widths/heights.
# Negative or off-edge centers represent visible clipped extent only, never infer absent vehicles.
STATIC=[[-39,237,493,758],[306,661],[207,467,794],[317,670],[278,673],[236,490,767],[298,720]]
ROAD=[
 STATIC,STATIC,STATIC,[[-28,250,504,770],[298,652],[217,477,803],[306,662],[290,686],[248,500,778],[310,731]],
 [[186,462,718,985],[130,486,878],[110,395,656,983],[171,527,901],[138,511,906],[140,460,713,991],[159,532,951]],
 [[250,525,780],[80,436,827],[162,448,710],[130,486,860],[203,577,974],[205,524,777],[226,597]],
 [[-12,309,586,841],[31,387,779],[-34,214,498,760],[91,447,823],[266,640],[-7,266,584,837],[-39,289,662]],
 [[49,372,648,902],[-18,338,730],[19,266,551,811],[51,407,782],[-20,331,705],[57,327,646,900],[29,354,725]],
 [[35,303,626,900],[139,531,902],[231,479,764],[245,620],[245,595,969],[32,311,580,900],[294,620,992]],
 [[100,367,689,964],[89,481,852],[285,532,818],[205,580,968],[311,661],[96,375,644,963],[360,687]],
 [[162,429,751],[39,432,804],[11,337,585,869],[165,540,930],[-20,376,725],[159,437,706],[2,425,752]],
 [[-31,223,490,812],[-9,384,756],[62,388,636,921],[126,502,890],[43,440,790],[-37,219,496,767],[67,489,815]],
 [[-20,256,512,779],[292,648],[222,484,809],[302,659],[297,693],[253,507,785],[317,738]],
 [[43,319,575,842],[243,599,991],[-10,275,536,862],[262,618,993],[-10,362,759],[-3,318,571,849],[11,383,804]],
 [[105,382,636,902],[194,549,942],[42,327,589,914],[221,578,952],[54,428,823],[62,380,633,912],[76,448,870]],
 [[167,443,698,964],[145,501,893],[94,379,640,966],[183,539,913],[117,491,887],[121,440,694,972],[139,511,932]],
 [[132,453,730,985],[274,666],[87,335,619,880],[-2,355,730],[65,416,790],[139,408,727,981],[114,440,812]],
 [[193,516,792],[225,617,991],[140,387,672,933],[316,691],[131,480,856],[201,471,790],[179,505,877]],
 [[-12,254,577,852],[177,569,942],[191,439,723,984],[277,652],[194,545,921],[-17,262,532,850],[241,569,941]],
 [[50,318,641,915],[128,520,892],[244,492,777],[237,612],[260,610,984],[46,326,594,914],[308,636,1008]]
]
# measured visual extent, inclusive of wheels/bumper but not shadows.
LANES=[('orange_car',195,52,28),('green_car',247,51,27),('orange_car',298,41,22),('red_car',350,38,22),('red_car',452,42,22),('orange_car',504,53,28),('orange_car',555,55,28)]
def road(i):
 out=[]
 countdown=i<3
 for lane,(cls,y,w,h) in zip(ROAD[i],LANES):
  for x in lane:
   l=max(0,x-w);r=min(960,x+w)
   if r<=l:continue
   # At the edge, tiny unrecognizable colored slivers remain ambiguous.
   if r-l<=8:out.append(amb([l,y-h,r,y+h],'ambiguous_vehicle_fragment'));continue
   partial=x-w<0 or x+w>960
   vis='partial_identifiable' if partial or countdown else 'full_clear'
   out.append(I(cls,vis,[l,y-h,r,y+h],cls=='orange_car' and vis=='full_clear',reason='Countdown overlay dims scene and central text obscures some pixels; conservative hold.' if countdown else None))
 out.append(I('player_turtle','partial_identifiable' if countdown else 'full_clear',[484,581,527,626]))
 return out
TENNIS=[None,None,None,(480,383),(722,430),(888,462),(480,383),(480,383),(480,383),(480,383),(547,364),(703,319),(480,383),(480,383),(524,391),(687,425),(612,435),(767,495),(919,554),(480,383)]
def tennis(i):
 vis='partial_identifiable' if i<3 else 'full_clear'
 out=[I('red_paddle',vis,[35,333,54,434]),I('blue_paddle',vis,[909,333,929,434]),I('net',vis,[477,127,484,639])]
 if TENNIS[i]:
  x,y=TENNIS[i];out.append(I('table_tennis_ball','full_clear',[x-11,y-11,x+11,y+11],True))
 else:
  out.append(amb([470,373,490,393],'ambiguous_ball_occluded_by_countdown'))
 return out
def main():
 inp=P/'vision-feature01-inputs.json';assert sha(inp)==SHA
 a=json.loads(inp.read_text());assert len(a['frames'])==80
 notes={'mole-patrol':M,'fruit-slicer':F,'road-crossing':[road(i) for i in range(20)],'table-tennis':[tennis(i) for i in range(20)]}
 split={'reference':[],'heldout':[]};counts=Counter()
 for r in a['frames']:
  f=r['current'];n=int(r['contextId'][-2:])-1;j=int(r['id'][-2:])-1;i=n*4+j
  boxes=notes[r['title']][i] if f else []
  screen='missing_current' if not f else 'countdown' if i<3 else 'active_practice'
  if f:
   file=ROOT/f['path'];raw=ROOT/f['sourcePath'];assert sha(file)==f['sha256']==sha(raw)==f['sourceSha256'];assert file.read_bytes()==raw.read_bytes()
   with Image.open(file) as im:assert im.mode=='RGB' and im.size==(960,675) and hashlib.sha256(im.tobytes()).hexdigest()==f['rgbSha256']
  for k,inst in enumerate(boxes):inst=dict(inst);inst['instanceId']=f'obj-{k+1:02}';boxes[k]=inst
  row=dict(id=r['id'],contextId=r['contextId'],title=r['title'],split=r['split'],currentPath=f['path'] if f else None,currentSha256=f['sha256'] if f else None,currentRgbSha256=f['rgbSha256'] if f else None,sourceSha256=f['sourceSha256'] if f else None,currentSourcePath=f['sourcePath'] if f else None,status=r['status'],screenStatus=screen,visibleRule=r['visibleRule'],visualScope=r['visualScope'],instances=boxes,noActionableTarget=not any(b['actionable'] for b in boxes),backgroundImplicitHardNegative=True)
  split[r['split']].append(row)
 for name,rows in split.items():
  summary={'plannedRows':len(rows),'actualCurrentRows':sum(bool(r['currentPath']) for r in rows),'screenStatus':dict(Counter(r['screenStatus'] for r in rows)),'noActionableTargetRows':sum(r['noActionableTarget'] for r in rows),'actionableInstances':sum(b['actionable'] for r in rows for b in r['instances']),'instancesByClassVisibility':dict(Counter(b['classLabel']+'/'+b['visibility'] for r in rows for b in r['instances']))}
  out=dict(schema='foveafinch-vision-feature01-primary-labels-v1',split=name,createdUtc=datetime.datetime.now(datetime.timezone.utc).isoformat(),inputsSha256=SHA,manifestSha256=a['manifestSha256'],representationSize=[960,675],annotationMethod='Blind primary manual exact RGB-only image identity check, full-frame review and visible XYXY extent measured using annotated coordinate-grid contact sheets with original source available; no hidden state, other author, or model/predictions. All backgrounds implicit hard negatives. Countdown scene conservatively held; visible class geometries preserved even when dim or overlaid. Missing row retained.',summary=summary,frames=rows)
  file=P/f'vision-feature01-{name}-primary-labels.json';assert not file.exists()
  file.write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8');print(file.name,sha(file),json.dumps(summary))
if __name__=='__main__':main()
