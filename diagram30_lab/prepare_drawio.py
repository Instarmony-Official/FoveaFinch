"""Optional explicit official pinned asset preparation; no global install."""
import argparse,hashlib,pathlib,zipfile,stat,shutil,time,urllib.request
from .host import APP,WAR,PIN
URL='https://github.com/jgraph/drawio/releases/download/v32.3.0/draw.war';SIZE=48556259
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--download',action='store_true');a=p.parse_args();WAR.parent.mkdir(parents=True,exist_ok=True)
 if not WAR.exists():
  if not a.download:raise SystemExit('Supply the exact verified official draw.war to .tools/diagram30 or choose --download.')
  part=WAR.with_suffix('.war.part');assert not part.exists(),'Retain existing partial; no overwrite';s=time.monotonic();n=0;sha=hashlib.sha256()
  with urllib.request.urlopen(URL,timeout=18) as resp,part.open('xb') as f:
   while True:
    b=resp.read(1024**2)
    if not b:break
    n+=len(b);assert n<=SIZE and time.monotonic()-s<240;sha.update(b);f.write(b)
  assert n==SIZE and sha.hexdigest()==PIN;part.replace(WAR)
 assert WAR.stat().st_size==SIZE and hashlib.sha256(WAR.read_bytes()).hexdigest()==PIN
 if APP.exists():assert (APP/'index.html').is_file() and (APP/'js/app.min.js').is_file();print('Already extracted exact package');raise SystemExit(0)
 APP.mkdir(exist_ok=False)
 with zipfile.ZipFile(WAR) as z:
  fs=[x for x in z.infolist() if not x.is_dir() and pathlib.PurePosixPath(x.filename).parts[0] not in ('META-INF','WEB-INF')];assert len(fs)<15000 and sum(x.file_size for x in fs)<400*1024**2
  for x in fs:
   q=pathlib.PurePosixPath(x.filename);assert not q.is_absolute() and '..' not in q.parts and not stat.S_ISLNK(x.external_attr>>16) and chr(92) not in x.filename
   out=APP.joinpath(*q.parts);assert out.resolve().is_relative_to(APP.resolve());out.parent.mkdir(exist_ok=True,parents=True)
   with z.open(x) as i,out.open('xb') as f:shutil.copyfileobj(i,f,1024**2)
 assert (APP/'index.html').is_file() and (APP/'js/app.min.js').is_file();print('Verified official static app ready',len(fs),'files',sum(x.file_size for x in fs),'bytes')
