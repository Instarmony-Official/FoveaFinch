"""Verify prospective vision-feature01 source/public data without annotation reads."""
import hashlib,json,io
from pathlib import Path
from collections import Counter
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];P=ROOT/'docs/anchor'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(n,h):p=P/n;assert sha(p)==h;return json.loads(p.read_text())
def main():
 m=read('vision-feature01-manifest.json','fc3d729a74b8fcf81872e4a05144d51c1fd2c5d29338e464f2a6f4f9a10cf300')
 a=read('vision-feature01-inputs.json','97dc1a6fea0c37b4184c81ea76706c7644752ac3e76568b21953dcff53da0225')
 p=read('vision-feature01-preregistration.json','5f46e854b46a7aeb44288f43dfbaac83534a699eacf89776e1695b316fb6219c')
 assert m['preregistrationSha256']=='5f46e854b46a7aeb44288f43dfbaac83534a699eacf89776e1695b316fb6219c'
 assert a['manifestSha256']=='fc3d729a74b8fcf81872e4a05144d51c1fd2c5d29338e464f2a6f4f9a10cf300'
 assert len(m['contexts'])==20 and len(a['frames'])==80
 inputs={r['id']:r for r in a['frames']};verified=set();rules=0;pair=0;missing=0;acks=0
 for c,s in zip(m['contexts'],p['slots']):
  assert c['plannedSlot']==s and c['status']=='captured' and c['stream']['overflowEventCount']==0
  rule=c['rule'];x=ROOT/rule['path'];y=ROOT/rule['sourcePath'];assert sha(x)==rule['sha256'] and sha(y)==rule['sourceSha256']
  with Image.open(y) as im:
   assert im.size==(1280,900) and im.format=='PNG'
   b=io.BytesIO();im.convert('RGB').resize((960,675),Image.Resampling.LANCZOS).save(b,quality=90,format='JPEG')
   assert b.getvalue()==x.read_bytes()
  rules+=1
  good=[];last=-1;ev=c['receivedEvents'];first=ev[0]['receiptMonotonicNs'];prevreceipt=-1
  for e in ev:
   assert e['receiptMonotonicNs']>prevreceipt;prevreceipt=e['receiptMonotonicNs'];ts=e['sourceTimestampSeconds']
   if isinstance(ts,(int,float)) and ts>last:good.append((e['index'],(e['receiptMonotonicNs']-first)/1e6));last=ts
  for r,off in zip(c['pairs'],s['currentOffsetsMs']):
   i=inputs[r['id']];assert all(i[k]==r[k] for k in r)
   cur=next((v for v in good if off<=v[1]<=off+100),None)
   assert (r['current']['index'] if r['current'] else None)==(cur[0] if cur else None)
   eligible=[v for v in good if cur and v[0]<cur[0] and 80<=cur[1]-v[1]<=120]
   prev=min(eligible,key=lambda v:(abs(cur[1]-v[1]-100),v[0])) if eligible else None
   assert (r['previous']['index'] if r['previous'] else None)==(prev[0] if prev else None)
   if not cur or not prev:missing+=1
   else:pair+=1;assert 80<=r['actualPairDeltaMs']<=120
   for z in (r['current'],r['previous']):
    if not z or z['path'] in verified:continue
    x=ROOT/z['path'];y=ROOT/z['sourcePath'];assert sha(x)==sha(y)==z['sha256']==z['sourceSha256'];assert x.read_bytes()==y.read_bytes() and x.stat().st_size==z['bytes']==z['sourceBytes']
    with Image.open(x) as im:assert im.mode=='RGB' and im.size==(960,675) and im.format=='JPEG' and hashlib.sha256(im.tobytes()).hexdigest()==z['rgbSha256']
    assert z['ack']['ok'];acks+=1;verified.add(z['path'])
 assert pair==79 and missing==1 and rules==20
 print(json.dumps(dict(contexts=20,paired=pair,missing=missing,exactPayloadPairs=len(verified),acknowledgedSelectedPackets=acks,ruleReencodes=rules),indent=2))
if __name__=='__main__':main()
