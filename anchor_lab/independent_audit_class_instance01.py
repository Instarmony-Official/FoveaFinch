"""Independent RGB-only audit. Manual hole position/extent readings, no model, DOM or old annotations."""
import hashlib,json,datetime
from pathlib import Path
from PIL import Image
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
P=ROOT/'docs/anchor/class-instance01'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(name):return json.loads((P/name).read_text(encoding='utf-8'))
# Explicit independently observed scene identity (row-major visible hole numbers, 1..12).
# N/R are clear full visible normal/red-hat; P/Q are identifiable partial normal/red-hat;
# U is a tan scalp-only partial whose class is conservatively ambiguous. Coordinate top and half-width
# are individually measured from each original 960x675 RGB image for partial instances.
def N(h):return (h,'normal','full_clear',None,35)
def R(h):return (h,'friendly_red_hat','full_clear',None,36)
def Pn(h,top,w=32):return (h,'normal','partial_identifiable',top,w)
def Pr(h,top):return (h,'friendly_red_hat','partial_identifiable',top,36)
def U(h,top,w):return (h,'ambiguous','ambiguous_partial',top,w)
A=[
 [N(7)], [N(2)], [N(8)], [R(1),R(11)], [N(6),R(7)], [N(4),N(9)],
 [N(3)], [U(1,286,25),N(9)], [Pn(1,232,35),N(9)], [N(3),N(7)], [N(1)], [N(9),Pn(12,576)]
]
B=[
 [N(7)], [N(2)], [N(8),Pr(11,547)], [R(1),Pr(11,547)], [N(6),Pr(7,362)], [N(4),N(9)],
 [N(3)], [N(1),N(9)], [N(9)], [N(3),N(7)], [N(1)], [N(9),N(12)]
]
C=[
 [N(7)], [N(2)], [N(8),R(11)], [R(1),R(7)], [N(6)], [N(4),N(9)],
 [N(3),Pn(9,569)], [N(1),Pn(9,558)], [N(9)], [N(3),N(7)], [N(1),Pn(9,558)], [Pn(9,569),N(12)]
]
D=[
 [N(7)], [N(2),U(8,438,25)], [Pn(8,384,35),R(11)], [R(1),R(7)], [N(6),U(9,585,29)], [N(4),Pn(9,536,35)],
 [N(3),N(9)], [N(1)], [Pn(3,221,35),N(9)], [N(7)], [N(1),N(9)], [N(12)]
]
REF={'cal-a-01':[N(7)],'cal-a-04':[R(1),Pr(7,373)],'cal-b-08':[N(3)],'cal-b-04':[R(1),Pr(7,362)]}
NOTES={f'val-{g}-{i+1:02}':row for g,rows in zip('abcd',[A,B,C,D]) for i,row in enumerate(rows)}
def inst(row):
 h,cls,vis,top,w=row;x=[192,384,576,768][(h-1)%4];r=(h-1)//4
 b=[x-w,top if top is not None else (197 if cls=='friendly_red_hat' else 213)+152*r,x+w,300+152*r]
 return dict(instanceId=f'hole-{h:02}',holeIndex=h,bbox=b,classLabel=cls,visibility=vis,
             actionable=(cls=='normal' and vis=='full_clear'),forbidden=(cls=='friendly_red_hat'),
             reason=('Tan scalp only; not enough facial/hat evidence; conservative ambiguity.' if cls=='ambiguous' else ('Face and/or hat recognizable but natural rim hides body; conservative no action.' if vis=='partial_identifiable' else ('Red hat and recognizable mole; visible rule forbids.' if cls=='friendly_red_hat' else 'Recognizable un-hatted normal mole, face, hands and belly visible.'))))
def row(f,notes,id):
 image=f['image'];actual=P/image['file'];assert actual.stem==id and sha(actual)==image['sha256'] and actual.stat().st_size==image['bytes']
 with Image.open(actual) as im:assert im.mode=='RGB' and im.size==(960,675) and im.format=='JPEG'
 instances=[inst(n) for n in notes];assert len({i['holeIndex'] for i in instances})==len(instances)
 return dict(id=id, imageFile=image['file'],imageSha256=image['sha256'],imageBytes=image['bytes'],sourceRawSha256=image['sourceRawSha256'],sourceRawBytes=image['sourceRawBytes'],visibleRule=f['visibleRule'],instances=instances,noActionableNormal=not any(i['actionable'] for i in instances))
def main():
 v=read('validation-inputs.json'); c=read('calibration-inputs.json')
 frames=[row(f,NOTES[f['id']],f['id']) for f in v['frames']]
 refs=[row(f,REF[f['referenceId']],f['referenceId']) for s in c['sets'] for f in s['references']]
 assert len(frames)==48 and len(refs)==4
 def summary(rows):
  count=Counter((i['classLabel'],i['visibility']) for r in rows for i in r['instances'])
  return dict(frameCount=len(rows),instancesByClassVisibility={k[0]+'/'+k[1]:n for k,n in count.items()},actionableNormals=sum(i['actionable'] for r in rows for i in r['instances']),framesWithNoActionableNormal=sum(r['noActionableNormal'] for r in rows),uniqueRepresentationHashes=len({r['imageSha256'] for r in rows}))
 out=dict(schema='foveafinch-class-instance01-independent-audit-v1',createdUtc=datetime.datetime.now(datetime.timezone.utc).isoformat(),validationInputsSha256=sha(P/'validation-inputs.json'),calibrationInputsSha256=sha(P/'calibration-inputs.json'),postLockIndependentAudit=True,annotationMethod='All exact 960x675 represented RGB JPEGs viewed independently by context and ID+hash-labelled full-frame and lossless native-pixel hole crop sheets, with original per-file RGB review for all partial cases. Visible tight XYXY boxes rounded to represented image pixels. Only manual observations, no prior labels, predictions, model calls, hidden state, game source, or inputs. X feedback and particles are not moles. Normal actionability requires clearly identifiable hat-free class and full-clearly exposed face, hands and belly. Partial class identifiable only when positive face and/or red hat evidence exists; scalp-only tan fragment is conservatively ambiguous, never actionable. Distinct recorded exposures are retained even if RGB hash repeats. Reference rows annotate entire visible scene; not merely listed reference class.',representedResolution=[960,675],summary=summary(frames),referenceSummary=summary(refs),frames=frames,referenceRows=refs)
 f=P/'validation-independent-audit.json';assert not f.exists();f.write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
 print(json.dumps({'validation':out['summary'],'references':out['referenceSummary'],'sha256':sha(f)},indent=2))
if __name__=='__main__':main()
