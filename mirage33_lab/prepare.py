"""Explicit optional verified official artifact preparation, project-local only."""
import argparse,hashlib,json,pathlib,urllib.request,zipfile,time
ROOT=pathlib.Path(__file__).resolve().parents[1];CACHE=ROOT/'.tools/mirage33'
PY_VERSION='4.4.2';PY_WHEEL='cactus_compute-4.4.2-py3-none-any.whl';PY_SIZE=184699;PY_SHA='58a512d6a1b3bfabe4d170c1d9db37667b8d4f1b468fad17105029e5219ec6ae'
ENGINE='4.2.2';ENGINE_REV='7a7cdaecce37d83bea9060a1b8be81daba02c00c';MANIFEST_SHA='bf121e6c66e933b0a310d39e36606509aff1e1aa4ff63aa7544683ee32b5e1a7';ENGINE_WHEEL='cactus_runtime-4.2.2-py3-none-win_amd64.whl';ENGINE_SIZE=980129;ENGINE_SHA='cedadc582783275ca081971b3d83881bb4636d6e22e6c6311d4f37172f5ff4e2';DLL_SHA='b0e7cdb1258a7463c450376f642ca235fc630e2472ba1b6bf5585a31f86c5841';DLL_SIZE=2068480
MODEL_REV='76c1e9e53381aca8fc3843c636216c96ff220122';MODEL_SIZE=21611043;MODEL_SHA='4249a0f7515272ff76b9414bec17d7e7daf84b15b66c7fb4f17fce1e66f9f237'
ENGINE_BASE='https://huggingface.co/Cactus-Compute/cactus/resolve/'+ENGINE_REV+'/releases/'+ENGINE+'/'
MODEL_BASE='https://huggingface.co/Cactus-Compute/mirage/resolve/'+MODEL_REV+'/'
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def verify(p,size,digest):return p.is_file() and (size is None or p.stat().st_size==size) and sha(p)==digest
def checked(p,size,digest):
 if not verify(p,size,digest):raise RuntimeError('Pinned project artifact missing/mismatch: '+p.name)
 return p
def fetch(url,p,size,digest,download=False):
 if verify(p,size,digest):return p
 if not download:raise RuntimeError('Run explicit --download after reviewing pins: '+p.name)
 if p.exists():raise RuntimeError('Existing artifact mismatch; do not overwrite automatically')
 a=hashlib.sha256();n=0;part=p.with_suffix(p.suffix+'.partial');t=time.monotonic()
 if part.exists():raise RuntimeError('Existing partial retained; explicit inspection required')
 with urllib.request.urlopen(url,timeout=25) as r,part.open('xb') as f:
  while True:
   if time.monotonic()-t>180:raise TimeoutError('bounded transfer timeout')
   b=r.read(256*1024)
   if not b:break
   n+=len(b)
   if n>(size or 2*1024**2):raise ValueError('artifact hard size cap exceeded')
   a.update(b);f.write(b)
 if (size is not None and n!=size) or a.hexdigest()!=digest:raise ValueError('artifact SHA mismatch, retain partial')
 part.replace(p);return p
def prepare(download=False):
 CACHE.mkdir(exist_ok=True,parents=True)
 p=CACHE/PY_WHEEL
 if not verify(p,PY_SIZE,PY_SHA):
  if not download:raise RuntimeError('Official PyPI wrapper missing; use --download explicitly')
  j=json.load(urllib.request.urlopen('https://pypi.org/pypi/cactus-compute/'+PY_VERSION+'/json',timeout=20));q=next(x for x in j['urls'] if x['filename']==PY_WHEEL)
  assert q['size']==PY_SIZE and q['digests']['sha256']==PY_SHA
  fetch(q['url'],p,PY_SIZE,PY_SHA,True)
 m=fetch(ENGINE_BASE+'manifest.json',CACHE/'engine-manifest.json',None,MANIFEST_SHA,download)
 meta=json.loads(m.read_bytes());q=meta['files']['python/'+ENGINE_WHEEL];assert meta['version']==ENGINE and q['size']==ENGINE_SIZE and q['sha256']==ENGINE_SHA
 e=fetch(ENGINE_BASE+'python/'+ENGINE_WHEEL,CACHE/ENGINE_WHEEL,ENGINE_SIZE,ENGINE_SHA,download)
 w=fetch(MODEL_BASE+'mirage.cact',CACHE/'mirage.cact',MODEL_SIZE,MODEL_SHA,download)
 dll=CACHE/'libcactus.dll'
 if not verify(dll,DLL_SIZE,DLL_SHA):
  if dll.exists():raise RuntimeError('Existing DLL mismatch; do not overwrite')
  with zipfile.ZipFile(e) as z:b=z.read('cactus/libcactus.dll')
  assert len(b)==DLL_SIZE and hashlib.sha256(b).hexdigest()==DLL_SHA
  dll.write_bytes(b)
 out=CACHE/'client'
 if not out.exists():out.mkdir()
 with zipfile.ZipFile(p) as z:
  for f in z.infolist():
   if f.is_dir():continue
   t=(out/f.filename).resolve();assert t.is_relative_to(out.resolve())
   b=z.read(f)
   if t.exists():
    if t.read_bytes()!=b:raise RuntimeError('Existing client file differs from verified official wheel')
   else:t.parent.mkdir(exist_ok=True,parents=True);t.write_bytes(b)
 return {'client':'cactus-compute '+PY_VERSION,'clientWheelBytes':PY_SIZE,'clientWheelSha256':PY_SHA,'engineVersion':ENGINE,'engineRevision':ENGINE_REV,'engineManifestSha256':MANIFEST_SHA,'engineWheelBytes':ENGINE_SIZE,'engineWheelSha256':ENGINE_SHA,'dllBytes':DLL_SIZE,'dllSha256':DLL_SHA,'modelRevision':MODEL_REV,'weightBytes':MODEL_SIZE,'weightSha256':MODEL_SHA,'runtime':'Windows x64 native ctypes engine','sourceLicense':'Apache-2.0 (official model card and runtime repository)','officialWeightsOnly':True,'localProjectOnly':True}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--download',action='store_true');a=p.parse_args()
 print(json.dumps(prepare(a.download),indent=2))
