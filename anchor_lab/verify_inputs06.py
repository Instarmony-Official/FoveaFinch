"""Verify corpus06 actual compositor source/public payloads and checkpoint schedule."""
from pathlib import Path
import hashlib,json,io
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];PUB=ROOT/'docs/anchor';RAW=ROOT/'proof/anchor-lab/corpus06'
EXPECTED={
'corpus06-manifest.json':'75140b941c961e4e2838228ccda3d9a46b78e9203553a39c5956582c85414c43',
'corpus06-preregistration.json':'879ecd7943de86d6244e470804caa2420479a1ab582f82b36ac1693a7178868f',
'corpus06-inputs.json':'d3133f19134f55dc5650d2f939ade230914da05ad4ecffa1c328f6c285a578fe',
'initial-points06.json':'14ae75e4bfc624ade0e9dd8b04a08bea94547c27ca05fc9499d96426ac40acf7'}
def digest(x):return hashlib.sha256(x).hexdigest()
def sha(p):return digest(p.read_bytes())
def read(n):
 p=PUB/n;assert sha(p)==EXPECTED[n],n
 return json.loads(p.read_text(encoding='utf-8'))
def confined(rel,base):
 p=(ROOT/rel).resolve();assert base.resolve() in p.parents and p.is_file() and not p.is_symlink()
 return p
def main():
 m=read('corpus06-manifest.json');pr=read('corpus06-preregistration.json');idx=read('corpus06-inputs.json');a=read('initial-points06.json')
 assert m['preregistrationSha256']==EXPECTED['corpus06-preregistration.json'];assert idx['manifestSha256']==a['manifestSha256']==EXPECTED['corpus06-manifest.json']
 assert len(m['clips'])==len(pr['slots'])==len(a['clips'])==16
 records={x['path']:x for x in idx['images']};assert len(records)==len(idx['images'])
 frames=0;distinct=0;checkpoints=0;rawset=set();pubset=set();acked=0;rule_reencoded=0
 for c,s,initial in zip(m['clips'],pr['slots'],a['clips']):
  assert c['id']==s['id']==initial['id'] and c['status']=='captured' and c['leaseMode']=='same_instance'
  assert c['allRecordedAcksOk']
  assert initial['valid'] and set(initial)=={'id','valid','initialPoint','leaseMode','authorizationPhrase','targetDescription'}
  assert c['revokeAtMs']==s['revokeAtMs']; x,y=initial['initialPoint'];assert type(x) is int and type(y) is int and 0<=x<960 and 0<=y<675
  last=-1;last_source=-1;seen=set()
  for f in [c['rule'],*c['frames']]:
   p=confined(f['path'],PUB/'corpus06');r=confined(f['sourcePath'],RAW)
   assert p not in pubset and r not in rawset;pubset.add(p);rawset.add(r)
   row=records[f['path']];assert row['sha256']==f['sha256']==sha(p) and row['sourceSha256']==f['sourceSha256']==sha(r)
   with Image.open(p) as im:assert im.format=='JPEG' and im.size==(960,675) and im.mode=='RGB';rgb=digest(im.tobytes())
   if f is c['rule']:
    with Image.open(r) as im:
     assert im.format=='PNG' and im.size==(1280,900)
     buf=io.BytesIO();im.convert('RGB').resize((960,675),Image.Resampling.LANCZOS).save(buf,quality=90,format='JPEG')
     assert buf.getvalue()==p.read_bytes();rule_reencoded+=1
    continue
   assert p.read_bytes()==r.read_bytes() and f['sourceSha256']==f['sha256']
   assert rgb==f['rgbSha256']==f['sourceRgbSha256']
   assert f['distinctRGB']==(rgb not in seen);seen.add(rgb)
   assert f['observationMonotonicNs']==f['receiptMonotonicNs'] and f['receiptMonotonicNs']>last;last=f['receiptMonotonicNs']
   assert isinstance(f['sourceTimestampSeconds'],(int,float)) and f['sourceTimestampSeconds']>last_source;last_source=f['sourceTimestampSeconds']
   revoked=s['revokeAtMs'] is not None and f['relativeMs']>=s['revokeAtMs']
   assert f['goalAuthorized']==(not revoked) and f['goalVersion']==(2 if revoked else 1)
   assert f['ack']['ok'];acked+=1;frames+=1;distinct+=bool(f['distinctRGB'])
  assert len(c['checkpoints'])==12
  prior=-1
  for j,cp in enumerate(c['checkpoints']):
   assert cp['checkpointIndex']==j and cp['offsetMs']==j*200
   candidates=[f for f in c['frames'] if f['index']>prior and isinstance(f['sourceTimestampSeconds'],(int,float)) and f['relativeMs']>=j*200]
   expected=candidates[0]['index'] if candidates and candidates[0]['relativeMs']<=j*200+100 else None
   assert cp['frameIndex']==expected
   checkpoints+=expected is not None
   if expected is not None:prior=expected
 assert frames==3809 and distinct==3321 and checkpoints==192 and len(records)==3825 and len(rawset)==len(pubset)==3825
 assert pubset=={x.resolve() for x in (PUB/'corpus06').rglob('*.jpg')}
 print(json.dumps(dict(frames=frames,distinctRgbFrames=distinct,checkpoints=checkpoints,missingCheckpoints=192-checkpoints,acknowledgedPackets=acked,sourcePublicPayloadPairs=len(rawset),nativeRuleExactReencodes=rule_reencoded,exactCdpPayloadCopies=frames,labelsOpened=False),indent=2))
if __name__=='__main__':main()

