"""Verify frozen corpus03 rendered bytes and initial-only mode/authority schema."""
from pathlib import Path
import hashlib,json,io,statistics
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];P=ROOT/'docs/anchor';R=ROOT/'proof/anchor-lab/corpus03'
EXPECTED={
'corpus03-manifest.json':'cf7e3d27aa7efe626ebefecefad05a3edf65011e2b9a4053a2e4fbdc0ae552e5',
'corpus03-preregistration.json':'d46ee208aceb96455c1d4c8aa112da0eac685f51333d05a846635f470ab4cac8',
'corpus03-inputs.json':'dc35cee2f0364d3596cfd443bebe71033d463362d45dafd7e5d902bf6784bb93',
'initial-anchors03.json':'871bc0d9f688bd2ecbfbafda94b606ca2055bd0c8d4dfbf6e0497118898704f2',
}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(fn):
 p=P/fn;assert sha(p)==EXPECTED[fn],fn
 return json.loads(p.read_text(encoding='utf-8'))
def confined(rel,base):
 r=Path(rel);assert not r.is_absolute() and '..' not in r.parts
 p=(ROOT/r).resolve();assert base.resolve() in p.parents and p.is_file() and not p.is_symlink()
 return p
def main():
 m=load('corpus03-manifest.json');pr=load('corpus03-preregistration.json');idx=load('corpus03-inputs.json');a=load('initial-anchors03.json')
 assert a['manifestSha256']==idx['manifestSha256']==EXPECTED['corpus03-manifest.json']
 assert m['preregistrationSha256']==EXPECTED['corpus03-preregistration.json']
 assert len(m['clips'])==len(pr['slots'])==len(a['clips'])==30
 records={x['path']:x for x in idx['images']};assert len(records)==len(idx['images'])
 pub=set();raw=set();deltas=[];dur=[];modes=[]
 for c,s,init in zip(m['clips'],pr['slots'],a['clips']):
  assert c['id']==s['id']==init['id'] and c['title']==s['title']
  assert c['status']=='captured' and len(c['frames'])==s['frames']==10
  assert c['revokeIndex']==s['revokeIndex']
  assert c['leaseMode']==s['leaseMode']==init['leaseMode'] in ('same_instance','class_any');modes.append(init['leaseMode'])
  assert set(init)=={'id','valid','initialBbox','initialBboxNative','leaseMode','authorizationPhrase','targetDescription'}
  assert init['authorizationPhrase'] and init['targetDescription']
  b=init['initialBboxNative'];q=init['initialBbox'];assert init['valid'] and 0<=b[0]<b[2]<=1280 and 0<=b[1]<b[3]<=900
  assert all(abs(x*.75-y)<=1 for x,y in zip(b,q))
  for f in [c['rule'],*c['frames']]:
   assert records[f['path']]==f
   jp=confined(f['path'],P/'corpus03');png=confined(f['sourcePath'],R)
   assert jp not in pub and png not in raw;pub.add(jp);raw.add(png)
   assert sha(jp)==f['sha256'] and sha(png)==f['sourceSha256']
   with Image.open(jp) as im:assert im.format=='JPEG' and im.size==(960,675) and im.mode=='RGB'
   with Image.open(png) as im:
    assert im.format=='PNG' and im.size==(1280,900) and im.mode=='RGB'
    buf=io.BytesIO();im.resize((960,675),Image.Resampling.LANCZOS).save(buf,quality=90,format='JPEG')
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
 assert modes.count('same_instance')==24 and modes.count('class_any')==6
 assert len(pub)==len(raw)==len(records)==330
 assert pub=={x.resolve() for x in (P/'corpus03').rglob('*.jpg')}
 assert raw=={x.resolve() for x in R.rglob('*.png')}
 print(json.dumps(dict(contexts=30,sameInstanceClips=24,classAnyClips=6,publicJpegs=len(pub),originalPngs=len(raw),frames=300,ruleFrames=30,frameCadenceMedianMs=round(statistics.median(deltas),2),frameCadenceMinMs=round(min(deltas),2),frameCadenceMaxMs=round(max(deltas),2),captureDurationMedianMs=round(statistics.median(dur),2),verifiedExactReEncoding=True,allOriginalPublicHashesVerified=True,futureLabelsOpened=False),indent=2))
if __name__=='__main__':main()
