"""Exact native source provenance and disjoint reference-only proposals."""
import io,json,hashlib
from pathlib import Path
from PIL import Image
import cv2,numpy as np
from .run04 import decode
from .vision_candidates01 import region_proposals
from .event_discovery01 import motion_regions,local_event_proposals
from .score import distribution
ROOT=Path(__file__).resolve().parents[1];D=ROOT/'docs/anchor'
PRIMARY='event-vision01';SUP='event-vision01-supplement'
PINS={'manifest':'31f691b1d46f996aa04b04215b6544d92af4f0776dc756c78b357d1648623dbe','inputs':'842f95d0a5d79a4caf19ac8526ccafa02586c53f0063c596681ad3e7a170ca81','preregistration':'01a961e34eaf9f05b4aeb7fc321f8f15068fc0f9fcd8f9192a5cd893169bee19'}
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(Path(p).read_bytes())
def digest(p):return sha(Path(p).read_bytes())
def write(p,o):Path(p).write_text(json.dumps(o,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf8')
def load(prefix,pins=None):
    paths={k:D/f'{prefix}-{k}.json' for k in ('manifest','inputs','preregistration')};hs={k:digest(p) for k,p in paths.items()}
    if pins:assert hs==pins,(prefix,hs)
    m,i,p=(read(paths[k]) for k in ('manifest','inputs','preregistration'));assert m['preregistrationSha256']==hs['preregistration'] and i['manifestSha256']==hs['manifest']
    contexts={c['id']:c for c in m['contexts']};assert len(contexts)==len(m['contexts'])
    for c in contexts.values():
        assert c['status']=='captured' and all(q['frameIndex'] is not None for q in c['checkpoints'])
        seen=set();last=-1;ts=-1
        for n,f in enumerate(c['frames']):
            assert f['index']==n and f['relativeMs']>last and f['sourceTimestampSeconds']>ts and f['sourceFresh'] and f['ack']['ok']
            assert f['distinctRGB']==(f['rgbSha256'] not in seen);seen.add(f['rgbSha256']);last=f['relativeMs'];ts=f['sourceTimestampSeconds']
        assert c['uniqueRgbFrames']==len(seen)
        c['scopeMode']='one_first_instance' if c['leaseMode']=='same_instance' else 'all_current_clear_instances'
    return contexts,i['frames'],hs
def packet(f,verify_rgb=False):
    p=ROOT/f['path'];b=p.read_bytes();assert sha(b)==f['sha256']==f['sourceSha256']
    if verify_rgb:
        with Image.open(io.BytesIO(b)) as im:assert im.mode=='RGB' and im.size==(960,675) and sha(im.tobytes())==f['rgbSha256']
    return b
def prior_for(row,context):
    f=row['current']
    if not f:return None
    if 'previous' in row:return row['previous'] 
    return next((x for x in reversed(context['frames'][:f['index']]) if f['relativeMs']-x['relativeMs']>=65.),None)
def sources(suppins):
    c,r,h=load(PRIMARY,PINS);c2,r2,h2=load(SUP,suppins);assert not c.keys()&c2.keys() and all(x['split']=='reference' for x in c2.values());cs=c|c2
    formal={k:v for k,v in c.items() if v['split']=='formal'};ref=[x for x in r+r2 if x['split']=='reference']
    assert len(formal)==16 and len(ref)==80
    return cs,formal,ref,{'primary':h,'supplement':h2}
def prepare(suppins,out):
    import time
    cv2.setNumThreads(1);cs,formal,ref,hashes=sources(suppins)
    hs={f['rgbSha256'] for c in formal.values() for f in c['frames']};allrefs=[];kept=[];timing=[]
    for r in ref:
        f=r['current'];p=prior_for(r,cs[r['contextId']]);overlap=[xx['rgbSha256'] for xx in (f,p) if xx and xx['rgbSha256'] in hs]
        reason='full_formal_stream_exact_decoded_overlap' if overlap else 'missing_actual_current_or_prior' if not f or not p else None
        record={'id':r['id'],'contextId':r['contextId'],'title':r['title'],'current':f,'previous':p,'excludedReason':reason,'formalOverlapRgbHashes':overlap,'candidates':[]}
        allrefs.append(record)
        if reason:continue
        rgb,old=decode(packet(f,True)),decode(packet(p,True));regions,_=motion_regions(rgb,old)
        t=time.perf_counter_ns()
        a,_=region_proposals(rgb,old);b,_=local_event_proposals(rgb,old,regions,'motion');c,_=local_event_proposals(rgb,old,[],'global')
        timing.append((time.perf_counter_ns()-t)/1e6)
        # Preserve equal representation of full and event paths for reference
        # calibration. Identical boxes are not double counted; masks aren't labels.
        for kind,rows in [('full',a),('motion',b),('global',c)]:
            for row in rows:
                if any(row['box']==q['box'] for q in record['candidates']):continue
                q={k:v for k,v in row.items() if k not in ('maskPngBase64',)};q['referenceProposalMethod']=kind;q['candidateId']=len(record['candidates']);record['candidates'].append(q)
        kept.append(record)
    totals={k:{'kept':sum(r['title']==k for r in kept),'excluded':sum(r['title']==k and r['excludedReason'] is not None for r in allrefs),'contexts':len({r['contextId'] for r in kept if r['title']==k})} for k in sorted({z['title'] for z in ref})}
    o={'schema':'event-vision01-frozen-reference-proposals-v1','sourceHashes':hashes,'allFormalUniqueSourceRgbHashes':len(hs),'referenceRows':allrefs,'totals':totals,'candidateGenerationMs':distribution(timing),'formalLabelsRead':False,'anyReferencePresentInAnyFormalRGB':False,'modelCalls':0}
    assert not out.exists();write(out,o);print(json.dumps({'referenceTotals':totals,'outputSha256':digest(out),'keptCandidates':sum(len(r['candidates']) for r in kept)},indent=2),flush=True)
