"""Preserve exact policy-visible evidence without committing 82.8 MiB raw JPEGs.

All original source JPEGs remain in ignored local proof. Publish full original
uncut video, complete per-frame receipt/hash manifest, every independent event
and query evidence frame, exact whole JPEG frames within +/-250ms of each
observed badge birth, plus *lossless* actual RGB badge ROI for every sampled
source frame. This suffices to replay the frozen policy's exact pixel inputs.
Projection outside the badge ROI on non-action frames is never claimed an
actual screenshot; patch matching is prohibited on projected-only images.
"""
import json,hashlib,struct,zlib,shutil
from pathlib import Path
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];D=ROOT/'docs/arena38'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def digest(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(Path(p).read_bytes())
def write(p,z):Path(p).write_text(json.dumps(z,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf8')
def rgb(p):return np.asarray(Image.open(p).convert('RGB'))
ROI=(155,158,1115,213);SHAPE=(55,960,3)
def archive(level):
    src=ROOT/'proof'/f'arena38-admission-l{level}-play';shadow=ROOT/'proof'/f'arena38-shadow-l{level}';out=D/'native-sources'/f'l{level}';out.mkdir(exist_ok=False,parents=True)
    m=read(src/'source-manifest.json');raw=read(shadow/'raw.json');ls=read(D/'blind-event-labels.json');w=next(z for z in ls['windows'] if z['level']==level)
    # Full actual originals (not screenshots of logs). All label-grid frames and
    # all possible causal prototype/baseline frames around observed cue births.
    wanted=set(q['seq'] for q in w['negativeGrid'] if q.get('seq') is not None)
    for q in ls['events']:
        if q['level']==level:
            wanted.add(q['lastNotPlaySeq']);wanted.add(q['firstPlaySeq'])
    for name in ('lastCountdown','firstActiveFilm','lastActiveFilm','firstTerminalResultsCue'):
        if w.get(name):wanted.add(w[name]['seq'])
    times=[x['onsetReceiptNs'] for x in raw['births']];rlist=[x for x in m['rows'] if x.get('file')]
    for r in rlist:
        if any(abs(r['receiptNs']-t)<=250e6 for t in times):wanted.add(r['seq'])
    fd=out/'frames';fd.mkdir();rows=[];prev=np.zeros(SHAPE,dtype=np.uint8)
    with (out/'badge-roi-delta.bin').open('wb') as fh:
        for r in rlist:
            f=src/r['file'];assert sha(f)==r['jpegSHA'];a=rgb(f);assert digest(a.tobytes())==r['rgbSHA'];x,y,b,d=ROI;z=np.ascontiguousarray(a[y:d,x:b]);assert z.shape==SHAPE
            diff=np.bitwise_xor(prev,z);body=zlib.compress(diff.tobytes(),level=5);offset=fh.tell();fh.write(struct.pack('<I',len(body)));fh.write(body);prev=z
            item={'seq':r['seq'],'receiptNs':r['receiptNs'],'sourceTimestamp':r['sourceTimestamp'],'elapsedMs':r['elapsedMs'],'jpegSHA':r['jpegSHA'],'rgbSHA':r['rgbSHA'],'roiSha256':digest(z.tobytes()),'offset':offset,'zlibBytes':len(body),'originalFile':r['file'],'fullOriginal':r['seq'] in wanted}
            rows.append(item)
            if item['fullOriginal']:shutil.copyfile(f,out/r['file'])
    # Copy actual native captures/official score screen and source locks. Raw
    # official export has deterministic judge event details; keep local only
    # to separate from control; independent sanctioned summary is public.
    for p in ('settings.png','prep.png','reel-ready.png','end.png','native-results.png','export-coordinate.json','source-before-results.json','source-lock-before-results.json','source-manifest.json','actual-browser.webm'):
        if (src/p).is_file():shutil.copyfile(src/p,out/p)
    (out/'shadow').mkdir();shutil.copyfile(shadow/'raw.json',out/'shadow/raw.json');shutil.copyfile(shadow/'lock.json',out/'shadow/lock.json')
    pack={'schema':'arena38-lossless-actual-badge-input-projection-v1','level':level,'roiFullNativeXYXY':ROI,'shape':SHAPE,'compression':'per-sampled-frame previous-RGB XOR, zlib, length u32 little endian; exact source decoded RGB','actualSourceManifestSha256':sha(out/'source-manifest.json'),'badgeArchiveSha256':sha(out/'badge-roi-delta.bin'),'shadowRawSha256':sha(out/'shadow/raw.json'),'allSampledSourceFrames':len(rows),'completeOriginalJpegFrames':sum(r['fullOriginal'] for r in rows),'completeOriginalsCondition':'all observed birth +/-250ms + every actual independent fixed-grid sample/onset/terminal bound; exact full original JPEG','allFullOriginalsPreservedLocally':True,'rows':rows}
    write(out/'compact-index.json',pack)
    # Verify independent decode byte-for-byte original ROI and original full JPEG.
    prev=np.zeros(SHAPE,np.uint8);c=0
    with (out/'badge-roi-delta.bin').open('rb') as fh:
        for r in rows:
            assert fh.tell()==r['offset'];n=struct.unpack('<I',fh.read(4))[0];assert n==r['zlibBytes'];diff=np.frombuffer(zlib.decompress(fh.read(n)),np.uint8).reshape(SHAPE);z=np.bitwise_xor(prev,diff);prev=z;assert digest(z.tobytes())==r['roiSha256']
            if r['fullOriginal']:
                f=out/r['originalFile'];assert sha(f)==r['jpegSHA'];a=rgb(f);assert digest(a.tobytes())==r['rgbSHA'];x,y,b,d=ROI;assert np.array_equal(a[y:d,x:b],z);c+=1
        assert fh.read(1)==b''
    print('L',level,'exact cue ROI frames',len(rows),'exact full original JPEGs',c,'ROI archive bytes',(out/'badge-roi-delta.bin').stat().st_size,flush=True)
def dev():
    m=read(D/'dev-reference-manifest.json');cal=read(D/'dev-calibration.json');out=D/'dev-sources'
    for lv in (1,5):
        src=ROOT/'proof'/f'arena38-dev-l{lv}-play';dst=out/f'l{lv}';(dst/'frames').mkdir(parents=True,exist_ok=False)
        paths={q['file'] for q in m['references'] if q['level']==lv}|{q['file'] for q in cal['negatives'] if q['level']==lv}|{q['file'] for q in cal['leaveOneFrameOutPositives'] if q['level']==lv}
        if lv==1:paths|={'frames/000381.jpg','frames/000504.jpg','frames/001174.jpg','frames/001248.jpg','frames/000441.jpg','frames/000123.jpg','frames/000256.jpg','frames/000671.jpg','frames/001006.jpg'}
        for p in paths:shutil.copyfile(src/p,dst/p)
        for p in ('settings.png','prep.png','reel-ready.png','end.png','source-manifest.json','badge-dev-births.json','actual-browser.webm'):
            if (src/p).is_file():shutil.copyfile(src/p,dst/p)
    # Preserve genuine no-play first navigation failure without 30 seconds of
    # intentionally unstarted static footage in the active admission metrics.
    for name in ('arena38-dev-l1','arena38-admission-l2'):
        src=ROOT/'proof'/name;dst=out/('navigation-failure-'+name);dst.mkdir()
        for p in ('settings.png','prep.png','reel-ready.png','end.png','source-manifest.json','actual-browser.webm'):
            if (src/p).is_file():shutil.copyfile(src/p,dst/p)
if __name__=='__main__':
    dev()
    for l in (2,3):archive(l)
