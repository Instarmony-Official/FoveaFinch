from pathlib import Path
import json, hashlib, datetime, io
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
D=ROOT/'docs/anchor'; RAW=ROOT/'proof/anchor-lab/corpus01'
def sha_bytes(s):return hashlib.sha256(s).hexdigest()
def sha(path):return sha_bytes(path.read_bytes())
inputs=json.loads((D/'corpus01-inputs.json').read_text())['images']
verified=[]
for i in inputs:
 p=ROOT/i['sourcePath']; q=ROOT/i['path']
 image=Image.open(p)
 out=io.BytesIO()
 image.convert('RGB').resize((960,675),Image.Resampling.LANCZOS).save(out,quality=90,format='JPEG')
 assert sha(p)==i['sourceSha256']
 assert sha(q)==i['sha256']==sha_bytes(out.getvalue())
 assert q.read_bytes()==out.getvalue()
 verified.append(dict(path=i['path'],sourceBytes=p.stat().st_size,sourceSha256=sha(p),publicBytes=q.stat().st_size,publicSha256=sha(q),exactRerenderMatch=True))
actual={p.relative_to(ROOT).as_posix() for p in (D/'corpus01').rglob('*.jpg')}
assert actual=={i['path'] for i in inputs}
data=dict(schema='anchor.corpus01-image-proof.v1',verifiedUtc=datetime.datetime.now(datetime.timezone.utc).isoformat(),manifestSha256=sha(D/'corpus01-manifest.json'),inputsSha256=sha(D/'corpus01-inputs.json'),exactRerenderMatches=len(verified),uniquePublicHashes=len({i['publicSha256'] for i in verified}),uniqueSourceHashes=len({i['sourceSha256'] for i in verified}),pillowVersion=Image.__version__,images=verified)
p=RAW/'exact-image-verification.json';p.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
print({k:v for k,v in data.items() if k!='images'});print(sha(p))
