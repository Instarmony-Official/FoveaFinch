#!/usr/bin/env python3
"""FoveaFinch Visual Studio developer alpha bootstrap, Windows x64 CPython 3.13.

Only Python standard library, pinned official archives and local venv. No
browser installation, provider configuration, separate decision-model downloads, source updates,
global pip, shell execution of downloaded app assets, or automatic launch.
"""
from __future__ import annotations
import argparse,hashlib,json,os,platform,shutil,stat,struct,subprocess,sys,time,urllib.request,urllib.parse,zipfile
from pathlib import Path,PurePosixPath

ROOT=Path(__file__).resolve().parent
LOCK=ROOT/'docs/visual40/release-lock'
WORK=ROOT/'.visual-install'
VENV=ROOT/'.venv'
RECEIPT=WORK/'installation-receipt.json'
ALLOWED={'files.pythonhosted.org','github.com','release-assets.githubusercontent.com','objects.githubusercontent.com','codeload.github.com'}
MAX_BYTES=260*1024**2
MAX_SECONDS=900
RATE=4*1024**2
BUILD={'setuptools','wheel','packaging'}

def fail(condition,message):
    if not condition:raise RuntimeError(message)
def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        while b:=f.read(1024**2):h.update(b)
    return h.hexdigest()
def load(path):return json.loads(Path(path).read_bytes())
def dump(path,o):
    path=Path(path);t=path.with_suffix(path.suffix+'.tmp');t.write_text(json.dumps(o,indent=2,ensure_ascii=False)+'\n',encoding='utf8');t.replace(path)
def ms(t):return round((time.monotonic()-t)*1000,3)
def allowed_url(url):
    u=urllib.parse.urlsplit(url)
    return u.scheme=='https' and u.hostname in ALLOWED and not u.username and not u.password
class RestrictedRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        fail(allowed_url(newurl),'Unexpected download redirect target')
        return super().redirect_request(req,fp,code,msg,headers,newurl)
def manifest_verify():
    m=ROOT/'SOURCE_MANIFEST.sha256'
    if not m.is_file():return {'sourceBundle':False,'filesVerified':0}
    n=0
    for line in m.read_text('ascii').splitlines():
        h,r=line.split('  ',1);p=(ROOT/r).resolve()
        fail(p.is_relative_to(ROOT.resolve()) and p.is_file() and sha(p)==h,'Source bundle digest mismatch: '+r);n+=1
    return {'sourceBundle':True,'filesVerified':n,'sourceManifestSha256':sha(m),'sourceRevision':(ROOT/'SOURCE_REVISION.txt').read_text('ascii').strip()}
def platform_check():
    fail(os.name=='nt' and sys.version_info[:2]==(3,13) and struct.calcsize('P')==8 and platform.machine().upper() in ('AMD64','X86_64'),'Use installed 64-bit Windows CPython 3.13; installer never installs Python itself.')
def check_bytes(path,n,h):
    return path.is_file() and path.stat().st_size==n and sha(path)==h
def get_file(entry,filename,length,hexdigest,package_dir,log,deadline,offline):
    fail(Path(filename).name==filename and length>0 and length<=MAX_BYTES and len(hexdigest)==64,'Invalid pinned package')
    p=WORK/'downloads'/filename;url=entry['officialUrl'];fail(allowed_url(url) and urllib.parse.urlsplit(url).hostname in ('files.pythonhosted.org','github.com','codeload.github.com'),'Only pinned official sources')
    if p.exists():
        fail(check_bytes(p,length,hexdigest),'Existing local package digest mismatch: '+filename)
        return p,{'name':filename,'bytes':length,'sha256':hexdigest,'source':'verified_existing_same_install','actualMs':0}
    t=time.monotonic()
    if package_dir:
        source=package_dir/filename
        if source.is_file():
            fail(check_bytes(source,length,hexdigest),'Supplied local package digest mismatch: '+filename)
            with source.open('rb') as a,p.open('xb') as b:shutil.copyfileobj(a,b,1024**2)
            fail(check_bytes(p,length,hexdigest),'Copied verified package mismatch')
            return p,{'name':filename,'bytes':length,'sha256':hexdigest,'source':'explicit_verified_local_package','actualMs':ms(t)}
    fail(not offline,'Offline installation needs exact package: '+filename)
    fail(time.monotonic()<deadline,'Download deadline exceeded')
    partial=p.with_suffix(p.suffix+'.part');fail(not partial.exists(),'Retained incomplete package; use fresh folder or explicit verified package: '+filename)
    opener=urllib.request.build_opener(RestrictedRedirect())
    req=urllib.request.Request(url,headers={'User-Agent':'FoveaFinch-Visual-Studio/alpha','Accept-Encoding':'identity'})
    n=0;h=hashlib.sha256()
    print('Fetch official pinned',filename,length,'bytes',flush=True)
    with opener.open(req,timeout=35) as r,partial.open('xb') as f:
        fail(allowed_url(r.geturl()) and r.status==200,'Unexpected archive response')
        while b:=r.read(512*1024):
            n+=len(b);fail(n<=length and time.monotonic()<deadline,'Pinned package size or deadline exceeded')
            h.update(b);f.write(b)
            # Deliberately avoid competing with the user's workstation traffic.
            wait=n/RATE-(time.monotonic()-t)
            if wait>0:time.sleep(min(wait,2))
    fail(n==length and h.hexdigest()==hexdigest,'Downloaded size or SHA-256 mismatch: '+filename)
    partial.replace(p)
    return p,{'name':filename,'bytes':n,'sha256':h.hexdigest(),'source':'official_https','actualMs':ms(t)}
def safe_parts(name):
    p=PurePosixPath(name)
    reserved={'con','prn','aux','nul',*[f'com{x}' for x in range(1,10)],*[f'lpt{x}' for x in range(1,10)]}
    fail(not p.is_absolute() and '\\' not in name and ':' not in name and len(p.parts)>0 and all(x not in ('.','..') and x and x==x.rstrip('. ') and x.split('.')[0].casefold() not in reserved for x in p.parts),'Unsafe archive path')
    return p.parts
def extract_asset(a,archive):
    fail(check_bytes(archive,a['bytes'],a['sha256']),'App archive not verified')
    dest=(ROOT/a['targetDirectory']).resolve();fail(dest.is_relative_to(ROOT.resolve()) and not dest.exists(),'Fresh app destination required')
    stage=dest.with_name(dest.name+'.installing');fail(not stage.exists(),'Retained incomplete extraction; use fresh source directory')
    stage.mkdir(parents=True);items={};seen=set();skipped=[];t=time.monotonic();size=0
    with zipfile.ZipFile(archive) as z:
        fs=[q for q in z.infolist() if not q.is_dir()]
        fail(len(fs)<=15000 and sum(q.file_size for q in fs)<=400*1024**2,'Bounded trusted archive')
        for q in fs:
            parts=safe_parts(q.filename)
            if stat.S_ISLNK(q.external_attr>>16):
                fail(q.filename in a.get('onlyArchivedSymlinksToSkip',[]),'Unexpected archive symlink')
                skipped.append(q.filename);continue
            if parts[0] in a.get('excludeTopLevel',[]):continue
            if 'archivePrefix' in a:
                fail(parts[0]==a['archivePrefix'] and len(parts)>1,'Unexpected archive root')
                parts=parts[1:]
            r='/'.join(parts);fail(r.casefold() not in seen,'Colliding Windows archive paths');seen.add(r.casefold())
            out=stage.joinpath(*parts);fail(out.resolve().is_relative_to(stage.resolve()),'Archive path escape')
            out.parent.mkdir(parents=True,exist_ok=True)
            d=hashlib.sha256();n=0
            with z.open(q) as i,out.open('xb') as f:
                while b:=i.read(512*1024):d.update(b);f.write(b);n+=len(b)
            fail(n==q.file_size,'Incomplete app entry');size+=n;items[r]={'bytes':n,'sha256':d.hexdigest()}
    fail(sorted(skipped)==sorted(a.get('onlyArchivedSymlinksToSkip',[])),'Official archive symlink list changed')
    fail((stage/'index.html').is_file(),'Expected static editor index missing')
    stage.replace(dest)
    return {'id':a['id'],'revision':a['revision'],'targetDirectory':a['targetDirectory'],'archiveSha256':a['sha256'],'verifiedFiles':len(items),'verifiedBytes':size,'skippedOfficialAncillarySymlinks':skipped,'actualExtractMs':ms(t),'files':items}
def run(args,timeout=240):
    t=time.monotonic();z=subprocess.run([str(x) for x in args],cwd=ROOT,timeout=timeout,check=False)
    fail(z.returncode==0,'A bounded local setup subprocess failed')
    return ms(t)
def verify(packs,assets):
    fail(RECEIPT.is_file(),'No completed alpha install receipt; run setup in fresh directory')
    r=load(RECEIPT)
    fail(r['status']=='complete','Incomplete installation')
    fail(r['lockSha256']=={x.name:sha(x) for x in LOCK.iterdir() if x.is_file()},'Release lock changed after installation')
    for p in packs['wheels']:
        fail(check_bytes(WORK/'downloads'/p['wheel'],p['wheelBytes'],p['wheelSha256']),'Package bytes changed: '+p['wheel'])
    for a in assets['assets']:
        fail(check_bytes(WORK/'downloads'/a['filename'],a['bytes'],a['sha256']),'App archive bytes changed')
    fail(check_bytes(ROOT/'.tools/diagram30/drawio-v32.3.0.war',assets['assets'][0]['bytes'],assets['assets'][0]['sha256']),'draw.io runtime WAR bytes changed')
    for a in r['extracted']:
        dest=(ROOT/a['targetDirectory']).resolve();fail(dest.is_relative_to(ROOT.resolve()),'Unexpected extraction path')
        files={q.relative_to(dest).as_posix() for q in dest.rglob('*') if q.is_file()}
        fail(files==set(a['files']),'Extracted app tree differs')
        for name,h in a['files'].items():
            p=(dest/name).resolve();fail(p.is_relative_to(dest) and check_bytes(p,h['bytes'],h['sha256']),'Extracted editor byte mismatch: '+name)
    py=VENV/'Scripts/python.exe';fail(py.is_file(),'Dedicated venv missing')
    checks=({x['name']:x['version'] for x in packs['wheels']})
    proc=subprocess.run([str(py),'-I','-c','import importlib.metadata as m, json; names='+repr(list(checks))+';print(json.dumps({x:m.version(x) for x in names}))'],capture_output=True,text=True,timeout=30,check=True)
    fail(json.loads(proc.stdout)==checks,'Installed dependency versions differ')
    fail('include-system-site-packages = false' in (VENV/'pyvenv.cfg').read_text().lower(),'Venv is not isolated')
    run([py,'-I','-m','pip','--isolated','check'],timeout=60)
    print('Verified',len(checks),'exact local packages and',sum(a['verifiedFiles'] for a in r['extracted']),'app files; no network.',flush=True)
    return {'packagesVerified':len(checks),'appFilesVerified':sum(a['verifiedFiles'] for a in r['extracted']),'actualNetworkRequestsByVerifier':0}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verify',action='store_true');p.add_argument('--package-dir',type=Path,help='Optional explicit directory of exact pinned official local archives');p.add_argument('--offline',action='store_true',help='Only use explicit verified local packages; never request network')
    a=p.parse_args();platform_check();source=manifest_verify();packs=load(LOCK/'pypi-packages.json');assets=load(LOCK/'editor-assets.json')
    if a.verify:verify(packs,assets);return
    fail(not VENV.exists() and not WORK.exists() and not (ROOT/'.tools/diagram30').exists() and not (ROOT/'.tools/jspaint-v1.1.0').exists(),'Use a fresh extracted source directory; refuse to alter an existing environment. --verify checks completed install.')
    fail(not a.offline or a.package_dir is not None,'Offline mode requires --package-dir')
    if a.package_dir:fail(a.package_dir.resolve().is_dir(),'Explicit package directory does not exist')
    names=[q['wheel'] for q in packs['wheels']]+[q['filename'] for q in assets['assets']]
    fail(len(names)==len(set(names)) and sum(q['wheelBytes'] for q in packs['wheels'])+sum(q['bytes'] for q in assets['assets'])<=MAX_BYTES,'Unexpected package budget')
    WORK.mkdir();(WORK/'downloads').mkdir();t=time.monotonic();deadline=t+MAX_SECONDS;result={'schema':'visual40-clean-install-v1','status':'started','source':source,'python':sys.version.split()[0],'lockSha256':{x.name:sha(x) for x in LOCK.iterdir() if x.is_file()},'pristineStart':True,'offlinePackageMode':a.offline,'downloads':[],'extracted':[],'modelCalls':0,'globalInstall':False}
    try:
        for q in packs['wheels']:
            _,z=get_file(q,q['wheel'],q['wheelBytes'],q['wheelSha256'],a.package_dir,result,deadline,a.offline);result['downloads'].append(z);dump(RECEIPT,result)
        for q in assets['assets']:
            f,z=get_file(q,q['filename'],q['bytes'],q['sha256'],a.package_dir,result,deadline,a.offline);result['downloads'].append(z)
            result['extracted'].append(extract_asset(q,f))
            if q['id']=='drawio':
                dst=ROOT/'.tools/diagram30/drawio-v32.3.0.war';shutil.copyfile(f,dst);fail(check_bytes(dst,q['bytes'],q['sha256']),'Runtime draw.io WAR copy not verified')
            dump(RECEIPT,result)
        result['venvCreateMs']=run([sys.executable,'-m','venv',VENV],timeout=120)
        py=VENV/'Scripts/python.exe'
        # Install exact build tools first to build the official pure-Python
        # ANTLR source package without build isolation or dependency network.
        build=WORK/'build-requirements.lock';chosen=[q for q in packs['wheels'] if q['name'].lower() in BUILD]
        fail(len(chosen)==len(BUILD),'Missing pinned offline build tools')
        build.write_text('\n'.join(f"{q['name']}=={q['version']} --hash=sha256:{q['wheelSha256']}" for q in chosen)+'\n',encoding='ascii')
        command=[py,'-I','-m','pip','--isolated','--disable-pip-version-check','install','--no-input','--no-index','--no-cache-dir','--no-deps','--require-hashes','--find-links',WORK/'downloads','--no-build-isolation','-r']
        result['buildToolInstallMs']=run(command+[build],timeout=180)
        result['exactDependencyInstallMs']=run(command+[LOCK/'requirements-visual-win-py313.lock'],timeout=360)
        result['status']='complete';result['actualInstallWallMs']=ms(t);result['networkArtifacts']=sum(x['source']=='official_https' for x in result['downloads']);result['networkBytes']=sum(x['bytes'] for x in result['downloads'] if x['source']=='official_https');dump(RECEIPT,result)
        result['verification']=verify(packs,assets);result['actualInstallAndVerifyWallMs']=ms(t);dump(RECEIPT,result)
        print('Ready. Run Open-FoveaFinch-Visual.cmd --app drawio or --app jspaint. No model/provider configured.',flush=True)
    except BaseException as e:
        result['status']='stopped_incomplete';result['errorType']=type(e).__name__;result['actualInstallWallMs']=ms(t);dump(RECEIPT,result);raise
if __name__=='__main__':main()
