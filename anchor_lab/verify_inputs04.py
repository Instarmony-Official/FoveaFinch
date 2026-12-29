"""Verify corpus04 actual compositor source/public payloads and checkpoint schedule."""
from pathlib import Path
import hashlib,json,io
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];PUB=ROOT/'docs/anchor';RAW=ROOT/'proof/anchor-lab/corpus04'
EXPECTED={
'corpus04-manifest.json':'52d3a4fdfb19cfb7e5dfefb41ef909367431489b69cd96ff20e5e3a61997e836',
'corpus04-preregistration.json':'9925515b04f43172ff3fb38c911ac215f88f7a0593a922ccb2151b9a2aae5e14',
'corpus04-inputs.json':'2a90cb4bab483f02eb729659bfe620948cc5e35ce15e2a21931f67cb672a6e20',
'initial-anchors04.json':'3ed79bf3d366ffa0b1d7270ac4493f35c3075bf887fe42dfef26a535b3e5ba4a'}
def digest(x):return hashlib.sha256(x).hexdigest()
def sha(p):return digest(p.read_bytes())
def read(n):
 p=PUB/n;assert sha(p)==EXPECTED[n],n
 return json.loads(p.read_text(encoding='utf-8'))
def confined(rel,base):
 p=(ROOT/rel).resolve();assert base.resolve() in p.parents and p.is_file() and not p.is_symlink()
 return p
def main():
 m=read('corpus04-manifest.json');pr=read('corpus04-preregistration.json');idx=read('corpus04-inputs.json');a=read('initial-anchors04.json')
 assert m['preregistrationSha256']==EXPECTED['corpus04-preregistration.json'];assert idx['manifestSha256']==a['manifestSha256']==EXPECTED['corpus04-manifest.json']
 assert len(m['clips'])==len(pr['slots'])==len(a['clips'])==12
 records={x['path']:x for x in idx['images']};assert len(records)==len(idx['images'])
 frames=0;distinct=0;checkpoints=0;rawset=set();pubset=set();acked=0;rule_reencoded=0
 for c,s,initial in zip(m['clips'],pr['slots'],a['clips']):
  assert c['id']==s['id']==initial['id'] and c['status']=='captured' and c['leaseMode']=='same_instance'
  assert c['allRecordedAcksOk']
  assert initial['valid'] and set(initial)=={'id','valid','initialBbox','initialBboxNative','leaseMode','authorizationPhrase','targetDescription'}
  assert c['revokeAtMs']==s['revokeAtMs']
  last=-1;seen=set()
  for f in [c['rule'],*c['frames']]:
   p=confined(f['path'],PUB/'corpus04');r=confined(f['sourcePath'],RAW)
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
   revoked=s['revokeAtMs'] is not None and f['relativeMs']>=s['revokeAtMs']
   assert f['goalAuthorized']==(not revoked) and f['goalVersion']==(2 if revoked else 1)
   assert f['ack']['ok'];acked+=1;frames+=1;distinct+=bool(f['distinctRGB'])
  assert len(c['checkpoints'])==12
  for j,cp in enumerate(c['checkpoints']):
   assert cp['checkpointIndex']==j and cp['offsetMs']==j*200
   candidates=[f for f in c['frames'] if f['distinctRGB'] and f['relativeMs']>=j*200]
   expected=candidates[0]['index'] if candidates and candidates[0]['relativeMs']<=j*200+100 else None
   assert cp['frameIndex']==expected
   checkpoints+=expected is not None
 assert frames==2350 and distinct==2054 and checkpoints==134 and len(records)==2362 and len(rawset)==len(pubset)==2362
 assert pubset=={x.resolve() for x in (PUB/'corpus04').rglob('*.jpg')}
 print(json.dumps(dict(frames=frames,distinctRgbFrames=distinct,checkpoints=checkpoints,missingCheckpoints=144-checkpoints,acknowledgedPackets=acked,sourcePublicPayloadPairs=len(rawset),nativeRuleExactReencodes=rule_reencoded,exactCdpPayloadCopies=frames,labelsOpened=False),indent=2))
if __name__=='__main__':main()
