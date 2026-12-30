"""Pinned actual compositor corpus05; predictor never reads future identity labels."""
import hashlib,json,math
from pathlib import Path
from PIL import Image
from .data import ROOT,digest
PUBLIC=ROOT/'docs/anchor'
HASHES={
 'manifest':'6851f45d889cfbed29a0409c34b79485c8cbff5a2d4872065d243bfa92505b82',
 'initial':'442143e24cac16108bfc7f491503d4d8e7a6937a5941047f72586fc163a69ad0',
 'inputs':'963505874adef7e3930f3ca89266171ab254e454062e25a6862530d9a280acb1',
 'preregistered':'0ccb6c954a6a2a35adc4123f0d6eb688ad414728fb97028e223b368a06e7fb95',
 'labels':'b7e3f434e3f57a7f2cd97f186ec176fcc6a24ebda562c6f64e878c6b25004da3'
}
FILES={'manifest':'corpus05-manifest.json','initial':'initial-points05.json','inputs':'corpus05-inputs.json','preregistered':'corpus05-preregistration.json','labels':'labels05.json'}

def load_bytes(kind):
    p=PUBLIC/FILES[kind]
    if digest(p)!=HASHES[kind]:raise ValueError('Frozen corpus05 hash mismatch: '+kind)
    return json.loads(p.read_text('utf8'))
def public_frame_path(relative):
    r=Path(relative)
    if r.is_absolute() or '..' in r.parts:raise ValueError('Frame path escaped corpus')
    p=(ROOT/r if r.parts[0]=='docs' else PUBLIC/r).resolve()
    if (PUBLIC/'corpus05').resolve() not in p.parents or not p.is_file() or p.is_symlink():raise ValueError('Expected exact public corpus05 frame')
    return p

def load_tracking():
    m=load_bytes('manifest');a=load_bytes('initial');idx=load_bytes('inputs');pre=load_bytes('preregistered')
    assert m['representationSize']==[960,675] and m['nativeViewportSize']==[1280,900]
    assert m['preregistrationSha256']==HASHES['preregistered'] and a['manifestSha256']==idx['manifestSha256']==HASHES['manifest']
    assert len(m['clips'])==len(a['clips'])==len(pre['slots'])>=12
    assert [c['id'] for c in m['clips']]==[c['id'] for c in a['clips']]==[c['id'] for c in pre['slots']]
    records={x['path']:x for x in idx['images']};assert len(records)==len(idx['images'])
    expecting={f['path'] for c in m['clips'] for f in ([c['rule']] if c.get('rule') else [])+c.get('frames',[])};assert set(records)==expecting
    for c,init,slot in zip(m['clips'],a['clips'],pre['slots']):
        assert c['leaseMode']==slot['leaseMode']=='same_instance' and c['revokeAtMs']==slot['revokeAtMs']
        assert type(init['valid']) is bool and init.get('leaseMode','same_instance')=='same_instance'
        if c['status']!='captured':continue
        frames=c['frames'];assert frames and len(c['checkpoints'])==12
        assert len({f['index'] for f in frames})==len(frames)
        first=frames[0]['receiptMonotonicNs'];prior=-1;seen=set()
        for i,f in enumerate(frames):
            assert f['index']==i and f['source']=='actual_cdp_screencast'
            assert f['receiptMonotonicNs']==f['observationMonotonicNs'] and f['receiptMonotonicNs']>prior
            prior=f['receiptMonotonicNs'];relative=(prior-first)/1e6
            assert abs(relative-f['relativeMs'])<=1e-5 and records[f['path']]==f
            p=public_frame_path(f['path']);assert digest(p)==f['sha256']
            with Image.open(p) as im:
                assert im.format=='JPEG' and im.size==(960,675)
                rgbsha=hashlib.sha256(im.convert('RGB').tobytes()).hexdigest()
            assert rgbsha==f['rgbSha256'] and f['distinctRGB']==(rgbsha not in seen)
            seen.add(rgbsha)
            revoked=c['revokeAtMs'] is not None and relative>=c['revokeAtMs']
            assert f['goalAuthorized']==(not revoked) and f['goalVersion']==(2 if revoked else 1)
        assert len(seen)==c['uniqueRgbFrames'];r=c['rule'];assert records[r['path']]==r and digest(public_frame_path(r['path']))==r['sha256']
        prior=-1
        for n,checkpoint in enumerate(c['checkpoints']):
            ms=n*200;assert checkpoint['checkpointIndex']==n and checkpoint['offsetMs']==ms
            f=next((f for f in frames if f['index']>prior and f['relativeMs']>=ms and isinstance(f['sourceTimestampSeconds'],(int,float))),None)
            if f and f['relativeMs']-ms>100:f=None
            assert checkpoint['frameIndex']==(f['index'] if f else None)
            if f:prior=f['index'];assert checkpoint['relativeMs']==f['relativeMs']
        assert 'initialBbox' not in init and 'bbox' not in init and 'frames' not in init
        if init['valid']:
            from .geometry05 import finite_point
            assert finite_point(init['initialPoint'],(675,960,3)) and c['checkpoints'][0]['frameIndex']==0
    print('Verified exact actual compositor packet representations and point-only initial scope; future labels unopened.',flush=True)
    return m,a,pre

def load_score_only():
    m,a,pre=load_tracking();lab=load_bytes('labels');assert lab['manifestSha256']==HASHES['manifest'] and lab['frozenBeforeTrackerEvaluation']
    assert [x['id'] for x in lab['clips']]==[x['id'] for x in a['clips']]
    for x,c,y in zip(a['clips'],m['clips'],lab['clips']):
        assert x['valid']==y['valid'] and x['initialPoint']==y['initialPoint']
        # The independent freeze represents absent slots in an explicit
        # separate missingCheckpointIndices array, not fabricated truth rows.
        present=[r for r in c['checkpoints'] if r['frameIndex'] is not None]
        missing=[r['checkpointIndex'] for r in c['checkpoints'] if r['frameIndex'] is None]
        assert y['missingCheckpointIndices']==missing
        assert [(r['checkpointIndex'],r['index']) for r in y['frames']]==[(r['checkpointIndex'],r['frameIndex']) for r in present]
        if y.get('retiredFromFrameIndex') is not None:assert 0<=y['retiredFromFrameIndex']<len(c['frames'])
    return m,a,pre,lab
