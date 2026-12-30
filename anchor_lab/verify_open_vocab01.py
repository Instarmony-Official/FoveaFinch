"""Independent source verification; does not load any annotations."""
from pathlib import Path
from PIL import Image
import json,hashlib,io
ROOT=Path(__file__).resolve().parents[1];P=ROOT/'docs/anchor'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(n):return json.loads((P/n).read_text())
def main():
 pre=read('open-vocab01-preregistration.json');m=read('open-vocab01-manifest.json');a=read('open-vocab01-inputs.json')
 assert m['preregistrationSha256']==sha(P/'open-vocab01-preregistration.json') and a['manifestSha256']==sha(P/'open-vocab01-manifest.json')
 assert len(m['contexts'])==len(pre['slots'])==16 and len(a['frames'])==192
 rows={r['id']:r for r in a['frames']};frames=distinct=cp=prior=rules=acks=0
 for c,s in zip(m['contexts'],pre['slots']):
  assert c['plannedSlot']==s
  if c['rule']:
   r=c['rule'];x=ROOT/r['path'];y=ROOT/r['sourcePath'];assert sha(x)==r['sha256'] and sha(y)==r['sourceSha256']
   with Image.open(y) as im:
    assert im.format=='PNG' and im.size==(1280,900)
    b=io.BytesIO();im.convert('RGB').resize((960,675),Image.Resampling.LANCZOS).save(b,quality=90,format='JPEG');assert x.read_bytes()==b.getvalue()
   rules+=1
  last=-1;lastts=-1;seen=set();b={f['index']:f for f in c['frames']}
  for f in c['frames']:
   x=ROOT/f['path'];y=ROOT/f['sourcePath'];assert sha(x)==sha(y)==f['sha256']==f['sourceSha256'] and x.read_bytes()==y.read_bytes()
   with Image.open(x) as im:assert im.size==(960,675) and im.mode=='RGB' and hashlib.sha256(im.tobytes()).hexdigest()==f['rgbSha256']
   assert f['receiptMonotonicNs']>last;last=f['receiptMonotonicNs']
   ts=f['sourceTimestampSeconds'];fresh=isinstance(ts,(float,int)) and ts>lastts;assert fresh==f['sourceFresh']
   if fresh:lastts=ts
   assert f['distinctRGB']==(f['rgbSha256'] not in seen);seen.add(f['rgbSha256']);distinct+=bool(f['distinctRGB'])
   rev=s['revokeAtMs'] is not None and f['relativeMs']>=s['revokeAtMs'];assert f['goalAuthorized']==(not rev) and f['goalVersion']==(2 if rev else 1)
   acks+=bool(f['ack']['ok']);frames+=1
  prevcp=-1
  for ck,off in zip(c['checkpoints'],s['checkpointOffsetsMs']):
   r=rows[f'{c["id"]}-cp{ck["checkpointIndex"]:02}'];assert r['checkpoint']==ck
   f=next((f for f in c['frames'] if f['sourceFresh'] and f['index']>prevcp and off<=f['relativeMs']<=off+75),None)
   assert r['current']==f
   if f:
    cp+=1;prevcp=f['index']
   eligible=[v for v in c['frames'] if f and v['sourceFresh'] and v['index']<f['index'] and 65<=f['relativeMs']-v['relativeMs']<=100]
   prev=min(eligible,key=lambda v:(abs(f['relativeMs']-v['relativeMs']-82.5),v['index'])) if eligible else None
   assert r['previous']==prev
   prior+=prev is not None
 print(json.dumps(dict(contexts=16,actualPackets=frames,distinctRgb=distinct,selectedCurrent=cp,selectedPrevious=prior,ruleExactReencode=rules,ackOK=acks),indent=2))
if __name__=='__main__':main()
