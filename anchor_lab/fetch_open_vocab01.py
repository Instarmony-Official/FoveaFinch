"""Bounded public bytes from official mainland listing, pinned official hashes."""
import argparse,hashlib,json,os,requests,shutil,subprocess,sys,time
from pathlib import Path
from vla_lab.fetch import hash_file
ROOT=Path(__file__).resolve().parents[1];MAN=ROOT/'anchor_lab/open_vocab_model01.json';META=json.loads(MAN.read_text('utf-8-sig'))
CACHE=ROOT/'.tools/open-vocab01';DEPS=ROOT/'.tools/open-vocab-deps'
def sha256(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(4*1024**2),b''):h.update(b)
    return h.hexdigest()
def verify(p,name):
    return p.is_file() and hash_file(p,META['files'][name]) and sha256(p)==META['mirrorFileSha256'][name]
def download(s,url,p,spec,deadline,params=None):
    n,kind,h=spec
    if p.exists():
        if not hash_file(p,spec):raise RuntimeError('Existing pinned file mismatch')
        return {'name':p.name,'bytes':n,'verified':True,'cached':True}
    part=p.with_suffix(p.suffix+'.part');off=part.stat().st_size if part.exists() else 0
    if off>n:raise ValueError('partial exceeds pinned byte count')
    begin=time.monotonic();last=begin
    if off<n:
        headers={'Range':f'bytes={off}-{n-1}','Accept-Encoding':'identity'}
        with s.get(url,params=params,headers=headers,stream=True,timeout=(15,25)) as r:
            if r.status_code in (401,403,429):raise RuntimeError('Permission/rate-limit response; stop')
            if r.status_code not in (200,206):raise RuntimeError('Unexpected public HTTP status '+str(r.status_code))
            if r.status_code==200 and off:raise RuntimeError('Resume unsupported; partial retained')
            if r.status_code==206 and r.headers.get('Content-Range')!=f'bytes {off}-{n-1}/{n}':raise RuntimeError('Exact public range mismatch')
            with part.open('ab' if off else 'wb') as f:
                for b in r.iter_content(chunk_size=2*1024**2):
                    if not b:continue
                    if time.monotonic()>deadline:raise TimeoutError('bounded model transfer deadline')
                    off+=len(b)
                    if off>n:raise RuntimeError('pinned public byte limit exceeded')
                    f.write(b)
                    if time.monotonic()-last>20:print(p.name,off,n,flush=True);last=time.monotonic()
    if not hash_file(part,spec):raise RuntimeError('Pinned official blob mismatch; partial retained')
    part.replace(p);print('Verified',p.name,n,'seconds',round(time.monotonic()-begin,2),flush=True)
    return {'name':p.name,'bytes':n,'verified':True,'seconds':round(time.monotonic()-begin,3)}
def run(seconds):
    assert 30<=seconds<=900;CACHE.mkdir(exist_ok=True);DEPS.mkdir(exist_ok=True);need=sum(spec[0] for k,spec in META['files'].items() if not (CACHE/k).exists())
    if shutil.disk_usage(CACHE).free < need+18*1024**3:raise RuntimeError('Insufficient disk reserve for this bounded model')
    s=requests.Session();s.auth=lambda r:r;s.headers.update({'User-Agent':'FoveaFinch-public-verified-model/0.3'});d=time.monotonic()+seconds;log=[]
    try:
        # Exact official manifest has already been recorded; public mirror
        # listing matched byte sizes and every pinned content SHA.
        base=f"https://modelscope.cn/api/v1/models/{META['mirror']}/repo"
        for name,spec in META['files'].items():
            p=CACHE/name
            log.append(download(s,base,p,spec,d,{'Revision':'master','FilePath':name}))
            if not verify(p,name):raise RuntimeError('Official Git and mirror SHA do not agree')
        dep=META['dependency'];wheel=CACHE/dep['filename'];log.append(download(s,dep['url'],wheel,(dep['size'],'sha256',dep['sha256']),d))
        if not (DEPS/'timm'/'__init__.py').exists():
            # Exact verified wheel only, no resolver, dependencies, scripts from
            # third-party repo, or environment-global package changes.
            p=subprocess.run([sys.executable,'-m','pip','install','--no-index','--no-deps','--target',str(DEPS),str(wheel)],capture_output=True,timeout=90)
            if p.returncode:raise RuntimeError('Project-only verified timm wheel install failed')
        print('All pinned bytes verified; project-only dependency ready',flush=True)
    except Exception as e:
        log.append({'stopped':True,'errorType':type(e).__name__})
        print('Download stopped',type(e).__name__,flush=True)
        raise RuntimeError('Bounded safe model preparation stopped') from None
    finally:(CACHE/'fetch-log.json').write_text(json.dumps(log,indent=2),encoding='utf8')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--seconds',type=int,default=600);a=p.parse_args();run(a.seconds)
