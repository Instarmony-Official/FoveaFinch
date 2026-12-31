"""Verify exact public compact source evidence; no model, no physical inputs.
Optionally rerun the unchanged shadow policy to a new external output directory.
Projection-only images must never enter semantic classification.
"""
import argparse,hashlib,json,struct,zlib,shutil
from pathlib import Path
import numpy as np
from PIL import Image
from .badge import Badge,Events,load
from .policy import Policy
ROOT=Path(__file__).resolve().parents[1];D=ROOT/'docs/arena38'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def digest(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(Path(p).read_bytes())
def write(p,z):Path(p).write_text(json.dumps(z,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf8')
def prepare_refs():
    for lv in (1,5):
        src=D/'dev-sources'/f'l{lv}/frames';dst=ROOT/'proof'/f'arena38-dev-l{lv}-play/frames';dst.mkdir(parents=True,exist_ok=True)
        for p in src.glob('*.jpg'):
            q=dst/p.name
            if q.exists():assert sha(q)==sha(p)
            else:shutil.copyfile(p,q)
class Frame(np.ndarray):pass
def frames(level):
    src=D/'native-sources'/f'l{level}';ix=read(src/'compact-index.json');assert sha(src/'badge-roi-delta.bin')==ix['badgeArchiveSha256']
    prev=np.zeros(tuple(ix['shape']),np.uint8);x,y,r,b=ix['roiFullNativeXYXY']
    with (src/'badge-roi-delta.bin').open('rb') as fh:
        for f in ix['rows']:
            assert fh.tell()==f['offset'];n=struct.unpack('<I',fh.read(4))[0];assert n==f['zlibBytes'];delta=np.frombuffer(zlib.decompress(fh.read(n)),np.uint8).reshape(prev.shape);a=np.bitwise_xor(prev,delta);prev=a
            assert digest(a.tobytes())==f['roiSha256']
            if f['fullOriginal']:
                p=src/f['originalFile'];assert sha(p)==f['jpegSHA'];im=load(p);assert digest(im.tobytes())==f['rgbSHA'] and np.array_equal(im[y:b,x:r],a)
            else:
                # Actual crop only. Outside zeros are a computational carrier,
                # not an invented full-screen observation or a score answer.
                im=np.zeros((800,1280,3),np.uint8);im[y:b,x:r]=a
            im=im.view(Frame);im.actualFullNative=bool(f['fullOriginal']);yield f,im
        assert fh.read(1)==b''
def audit(level,replay_out=None):
    src=D/'native-sources'/f'l{level}';raw=read(src/'shadow/raw.json');ix=read(src/'compact-index.json')
    assert sha(src/'shadow/raw.json')==ix['shadowRawSha256'];expected=raw['rows'];b=Badge();e=Events();birth=[];fulls={q['seq'] for q in ix['rows'] if q['fullOriginal']};rr=[];pol=Policy(level) if replay_out else None
    if pol:
        orig=pol.proto.scores
        def checked(im,*a,**kw):
            assert getattr(im,'actualFullNative',False),'No semantic classification on a projected-only image';return orig(im,*a,**kw)
        pol.proto.scores=checked
    for (f,im),want in zip(frames(level),expected,strict=True):
        assert f['seq']==want['sourceSeq']
        z=b.observe(im);assert z==want['cueObservation'],'Exact badge crop replay mismatch'
        acts=e.update(z,f['receiptNs']);assert acts==want['births'],'Exact badge event continuity replay mismatch';birth.extend(acts)
        if want['candidateDecisions']:assert f['seq'] in fulls
        if pol:rr.append(pol.step(im,f['receiptNs'],f['seq']))
    for q in raw['births']:
        # Every possible causal action/baseline observation in this bounded
        # event is retained as full exact JPEG, not just successful emissions.
        for f in ix['rows']:
            if abs(f['receiptNs']-q['onsetReceiptNs'])<=250e6:assert f['fullOriginal']
    assert len(birth)==len(raw['births'])
    res={'level':level,'allExactBadgeInputFrames':len(expected),'exactFullOriginalFrames':len(fulls),'actualVisibleCueBirthsExactlyReproduced':len(birth),'cueObservationAndContinuityExactlyEqual':True,'allActualCandidateSceneFramesAndBirthWindowsExactFull':True,'actualGameplayKeyInputs':0,'actualModelCalls':0}
    if replay_out:
        out=Path(replay_out)/f'l{level}-new-shadow.json';write(out,{'level':level,'note':'New actual CPU timing from exact visible archived inputs; not original locked result or physical input.', 'rows':rr})
        res['newVirtualEmissions']=sum(len(x['virtualCandidates']) for x in rr)
    return res
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);p.add_argument('--new-shadow',action='store_true');a=p.parse_args();out=Path(a.output);out.mkdir(parents=True,exist_ok=False);prepare_refs()
    result=[audit(l,out if a.new_shadow else None) for l in (2,3)];write(out/'archive-verification.json',{'schema':'arena38-compact-exact-proof-audit-v1','rows':result});print(json.dumps(result,indent=2))
