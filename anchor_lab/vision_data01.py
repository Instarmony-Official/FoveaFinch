"""Pinned Phase24 model-facing source pairs and class-blind proposal freeze."""
import json,hashlib,time,collections,base64
from pathlib import Path
import cv2,numpy as np
from PIL import Image
from .vision_candidates01 import region_proposals,PP
from dataclasses import asdict
from .run04 import decode
ROOT=Path(__file__).resolve().parents[1];DOC=ROOT/'docs/anchor'
INPUT=DOC/'vision-feature01-inputs.json';MAN=DOC/'vision-feature01-manifest.json';PRE=DOC/'vision-feature01-preregistration.json';PROP=DOC/'vision-feature01-proposals.json'
INPUT_SHA='97dc1a6fea0c37b4184c81ea76706c7644752ac3e76568b21953dcff53da0225';MAN_SHA='fc3d729a74b8fcf81872e4a05144d51c1fd2c5d29338e464f2a6f4f9a10cf300';PRE_SHA='5f46e854b46a7aeb44288f43dfbaac83534a699eacf89776e1695b316fb6219c'
TITLES=('mole-patrol','fruit-slicer','road-crossing','table-tennis')

def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,o):Path(p).write_bytes((json.dumps(o,indent=2,ensure_ascii=False)+'\n').encode('utf8'))
def file_for(rec):
 r=Path(rec['path']);p=(ROOT/r).resolve();assert (DOC/'vision-feature01').resolve() in p.parents and p.is_file() and not p.is_symlink() and digest(p)==rec['sha256'];return p

def read_source():
    assert digest(INPUT)==INPUT_SHA and digest(MAN)==MAN_SHA and digest(PRE)==PRE_SHA
    inputs=json.loads(INPUT.read_text('utf8'));manifest=json.loads(MAN.read_text('utf8'));pre=json.loads(PRE.read_text('utf8'));assert inputs['manifestSha256']==MAN_SHA and manifest['preregistrationSha256']==PRE_SHA and inputs['representationSize']==[960,675]
    rows=inputs['frames'];assert len(rows)==80 and len({r['id'] for r in rows})==80 and len(pre['slots'])==len(manifest['contexts'])==20 and set(r['title'] for r in rows)==set(TITLES)
    context_by={x['id']:x for x in manifest['contexts']};train=set();test=set();seen={};n=0
    for r in rows:
        c=context_by[r['contextId']];assert c['split']==r['split'] and c['title']==r['title'] and r['split'] in ('reference','heldout');rule=file_for(r['rule']);
        if not r['current'] or not r['previous']:
            assert r['status']!='paired';continue
        p,v=r['current'],r['previous'];delta=(p['receiptMonotonicNs']-v['receiptMonotonicNs'])/1e6;assert 80<=delta<=120 and abs(delta-r['actualPairDeltaMs'])<1e-5 and p['sourceTimestampSeconds']>v['sourceTimestampSeconds'] and p['eventSequence']>v['eventSequence']
        for z in (p,v):
            path=file_for(z);key=z['sha256'];
            if key not in seen:
                with Image.open(path) as im:
                    assert im.size==(960,675) and im.format=='JPEG';h=hashlib.sha256(im.convert('RGB').tobytes()).hexdigest()
                assert h==z['rgbSha256'];seen[key]=h
            assert seen[key]==z['rgbSha256']
            assert z['ack']['ok'] and z['sha256']==z['sourceSha256']
            (train if r['split']=='reference' else test).add(z['rgbSha256'])
        n+=1
    overlaps=train&test;excluded=[r['id'] for r in rows if r['split']=='reference' and r['current'] and r['previous'] and any(r[z]['rgbSha256'] in overlaps for z in ('current','previous'))]
    # Duplicates removed only from reference fitting, before labels. All
    # scheduled heldout inputs and actual opportunities remain in evaluation.
    assert n==79 and len(overlaps)==3
    return rows,{'plannedFrames':len(rows),'actualPairs':n,'missingPairs':len(rows)-n,'actualContexts':len(context_by),'referenceContextCount':len({r['contextId'] for r in rows if r['split']=='reference'}),'heldoutContextCount':len({r['contextId'] for r in rows if r['split']=='heldout'}),'crossSplitExactRgbHashes':sorted(overlaps),'referenceRowsExcludedFromFittingByExactRgbOverlap':excluded,'heldoutRowsWithOverlap': [r['id'] for r in rows if r['split']=='heldout' and r['current'] and r['previous'] and any(r[z]['rgbSha256'] in overlaps for z in ('current','previous'))]}

def freeze_proposals():
    cv2.setNumThreads(1);rows,scope=read_source();out={'schema':'class-blind-real-pixel-proposal-v1','inputSha256':INPUT_SHA,'manifestSha256':MAN_SHA,'preregistrationSha256':PRE_SHA,'algorithm':asdict(PP),'scope':scope,'futureAnnotationsOpened':False,'frames':[]};start=time.perf_counter()
    for r in rows:
        q={'id':r['id'],'split':r['split'],'title':r['title'],'contextId':r['contextId'],'status':r['status'],'currentSha256':r['current']['sha256'] if r['current'] else None,'previousSha256':r['previous']['sha256'] if r['previous'] else None,'candidates':[]}
        if r['current'] and r['previous']:
            cb=file_for(r['current']).read_bytes();pb=file_for(r['previous']).read_bytes();t=time.perf_counter_ns();a=decode(cb);b=decode(pb);s=time.perf_counter_ns();c,meta=region_proposals(a,b);e=time.perf_counter_ns();q.update(candidates=c,proposalMeta=meta,actualDecodeMs=round((s-t)/1e6,3),actualProposalMs=round((e-s)/1e6,3))
        out['frames'].append(q)
    out['totalWallSeconds']=round(time.perf_counter()-start,3);assert not PROP.exists();write(PROP,out);print('Frozen pixel proposals before reading any labels',digest(PROP),'source scope',scope,'candidates',sum(len(x['candidates']) for x in out['frames']),flush=True)
if __name__=='__main__':freeze_proposals()
