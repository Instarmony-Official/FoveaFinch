"""Verify exact frozen prospective corpus02 rendered evidence, no future labels."""
from pathlib import Path
import hashlib,json,io,statistics
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];P=ROOT/'docs/anchor';R=ROOT/'proof/anchor-lab/corpus02'
EXPECTED={
 'corpus02-manifest.json':'33c91e3a4e0fbcb1dd31fccd8eb1cb9a3c5e01215ea5008c759c94427154ff54',
 'corpus02-preregistration.json':'e0858120bd5fcba7545ba9a749d10889f5402a759b19b74b60c2037b2f6c73f6',
 'corpus02-inputs.json':'33ac5477b4f1e516481802dbf24167bcb964bcd832c4859aa6552a2fe4171979',
 'initial-anchors02.json':'3325609ace69d164d2e28a688921693677ce5ef7e3404949acaea50e60698d72',
}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(fn):
 p=P/fn;assert sha(p)==EXPECTED[fn],fn
 return json.loads(p.read_text(encoding='utf-8'))
def confined(rel,base):
 r=Path(rel);assert not r.is_absolute() and '..' not in r.parts
 p=(ROOT/r).resolve();assert base.resolve() in p.parents and p.is_file() and not p.is_symlink()
 return p
def run():
 m=load('corpus02-manifest.json');pr=load('corpus02-preregistration.json');idx=load('corpus02-inputs.json');a=load('initial-anchors02.json')
 assert a['manifestSha256']==idx['manifestSha256']==EXPECTED['corpus02-manifest.json']
 assert m['preregistrationSha256']==EXPECTED['corpus02-preregistration.json']
 assert len(m['clips'])==len(pr['slots'])==len(a['clips'])==24
 records={x['path']:x for x in idx['images']};assert len(records)==len(idx['images'])
 pub=set();raw=set();deltas=[];dur=[]
 for c,s,init in zip(m['clips'],pr['slots'],a['clips']):
  assert c['id']==s['id']==init['id'] and c['title']==s['title']
  assert c['status']=='captured' and len(c['frames'])==s['frames']==8
  assert c['revokeIndex']==s['revokeIndex']
  assert 'frames' not in init and 'stratum' not in init and 'observedTags' not in init
  b=init['initialBboxNative'];q=init['initialBbox'];assert init['valid'] and 0<=b[0]<b[2]<=1280 and 0<=b[1]<b[3]<=900
  assert all(abs(x*.75-y)<=1 for x,y in zip(b,q))
  for f in [c['rule'],*c['frames']]:
   assert records[f['path']]==f
   jp=confined(f['path'],P/'corpus02');png=confined(f['sourcePath'],R)
   assert jp not in pub and png not in raw;pub.add(jp);raw.add(png)
   assert sha(jp)==f['sha256'] and sha(png)==f['sourceSha256']
   with Image.open(jp) as im:assert im.format=='JPEG' and im.size==(960,675) and im.mode=='RGB'
   with Image.open(png) as im:
    assert im.format=='PNG' and im.size==(1280,900) and im.mode=='RGB', (png,im.mode)
    buf=io.BytesIO();im.convert('RGB').resize((960,675),Image.Resampling.LANCZOS).save(buf,quality=90,format='JPEG')
    assert buf.getvalue()==jp.read_bytes(),jp
   t0,t1=f['captureStartMonotonicNs'],f['captureEndMonotonicNs'];assert t0<=t1 and f['observationMonotonicNs']==(t0+t1)//2
   dur.append((t1-t0)/1e6)
  prior=None
  for i,f in enumerate(c['frames']):
   assert f['index']==i
   revoked=s['revokeIndex'] is not None and i>=s['revokeIndex']
   assert f['goalAuthorized']==(not revoked) and f['goalVersion']==(2 if revoked else 1)
   if prior is not None:
    assert f['observationMonotonicNs']>prior
    deltas.append((f['observationMonotonicNs']-prior)/1e6)
   prior=f['observationMonotonicNs']
 assert len(pub)==len(raw)==len(records)==216
 assert pub=={x.resolve() for x in (P/'corpus02').rglob('*.jpg')}
 assert raw=={x.resolve() for x in R.rglob('*.png')}
 result=dict(contexts=24,publicJpegs=len(pub),originalPngs=len(raw),frames=192,ruleFrames=24,frameCadenceMedianMs=round(statistics.median(deltas),2),frameCadenceMinMs=round(min(deltas),2),frameCadenceMaxMs=round(max(deltas),2),captureDurationMedianMs=round(statistics.median(dur),2),verifiedExactReEncoding=True,allOriginalPublicHashesVerified=True,futureLabelsOpened=False)
 print(json.dumps(result,indent=2))
if __name__=='__main__':run()
