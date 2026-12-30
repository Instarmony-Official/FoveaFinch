"""Immutable new native RGB study; missing captures remain explicit failures."""
import hashlib,json
from pathlib import Path
from .event_data01 import ROOT,D,digest,read,packet
PREFIX='open-vocab01'
PINS={'preregistration':'c35d8302aaa86ae50432066ce60494de0dcd1da697b353e13ac6f0fb5847188d','manifest':'115399d33e3a3d4242a586da89cdb99a8ca8d8df051ba3993bcccb0f4ace734c','inputs':'80635e8e1d7eb2c1299c229f33155de146a48d4024c2873ee6b3d9a0c896f4dc'}
def load(verify_all=False):
    files={k:D/f'{PREFIX}-{k}.json' for k in PINS};assert {k:digest(v) for k,v in files.items()}==PINS
    m=read(files['manifest']);i=read(files['inputs']);assert m['preregistrationSha256']==PINS['preregistration'] and i['manifestSha256']==PINS['manifest']
    contexts={x['id']:x for x in m['contexts']};rows=i['frames'];assert len(contexts)==16 and len(rows)==192 and len({r['id'] for r in rows})==192
    allhash=set();frames=0;nonfresh=0
    for c in contexts.values():
        assert len(c['checkpoints'])==12
        for k,f in enumerate(c['frames']):
            assert f['index']==k and f['ack']['ok'];nonfresh+=not f['sourceFresh']
            if verify_all:packet(f,True)
            allhash.add(f['rgbSha256']);frames+=1
    for r in rows:
        c=contexts[r['contextId']];f=r['current'];p=r['previous'];assert r['title']==c['title'] and r['leaseMode']==c['leaseMode']
        assert r['checkpoint']==c['checkpoints'][r['checkpoint']['checkpointIndex']]
        if not f:assert r['checkpoint']['frameIndex'] is None and p is None;continue
        assert f==c['frames'][r['checkpoint']['frameIndex']] and f['sourceFresh']
        if p:
            assert p==c['frames'][p['index']] and p['sourceFresh'] and p['index']<f['index'] and 65<=f['relativeMs']-p['relativeMs']<=100
    return contexts,rows,allhash,{'sourcePackets':frames,'sourceNonFreshPacketsRetained':nonfresh,'plannedCheckpoints':len(rows),'actualCurrent':sum(r['current'] is not None for r in rows),'actualPrior':sum(r['previous'] is not None for r in rows),'allSourceHashesVerified':verify_all}
