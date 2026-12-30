"""Actual event experiment execution. Future labels not opened; digest-only locks."""
import argparse,time,json,hashlib
from pathlib import Path
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import cv2,numpy as np
from .event_data01 import ROOT,D,PRIMARY,SUP,PINS,digest,read,write,sources,packet
from .event_runtime01 import Episode,METHODS
from .vision_tower01 import FrozenVision,square_crop,development_crops
from .vision_heads01 import fit_with_reference_context_calibration
from .vision_label_rule01 import match_candidate
from .run04 import decode
from .test_event01 import fault_matrix
from .score import distribution
PP_SHA='ba26b6e6394e6f544b4a53df22efd9c365c8fcc57e5cf6f042c2b7350c405ed6'
SUP_PINS={'manifest':'7296555a608ae9d1643485f7e3c7b1e5ffb08e0131408debd58ea7ca3ada0580','inputs':'e8fb02e7a402ce34c4fd705f92447d64e5d5b6bf0a1c9f435aba833f4f191f95','preregistration':'b28e234afad0af3cfa3f3978d3d383774bb718601249098ae0b810bca048a8a0'}
PROPOSALS=D/'event-vision01-reference-proposals.json'
def label_rows(path,expected):
    a=read(path);assert a.get('split') in ('reference',None)
    rows=a.get('frames', a.get('rows',None));assert isinstance(rows,list)
    idx={q['id']:q for q in rows}
    # Supplement independent labels may additionally include prior image rows.
    assert set(expected)<=set(idx)
    for k,f in expected.items():
        q=idx[k];actual=q.get('currentSha256',q.get('currentImageSha256',q.get('currentFrameSha256')))
        if actual is None and isinstance(q.get('current'),dict):actual=q['current'].get('sha256')
        assert actual==f['current']['sha256'],(k,actual)
        assert isinstance(q['instances'],list) and q.get('split','reference')=='reference'
    return idx
def train(v,files,refs):
    source=read(PROPOSALS);assert digest(PROPOSALS)==PP_SHA
    expected={r['id']:r for r in refs}
    primary={k:r for k,r in expected.items() if 'supp' not in k}
    # Source prefix membership for supplement (ids may not contain 'supp').
    prim_ids={x['id'] for x in read(D/(PRIMARY+'-inputs.json'))['frames'] if x['split']=='reference'}
    a={k:r for k,r in expected.items() if k in prim_ids};b={k:r for k,r in expected.items() if k not in prim_ids}
    assert len(a)==48 and len(b)==32
    p=label_rows(files[0],a)|label_rows(files[2],b);s=label_rows(files[1],a)|label_rows(files[3],b)
    all_titles=sorted({r['title'] for r in refs});ds={k:{'X':[],'y':[],'groups':[],'assignments':[]} for k in all_titles};rr=[];t0=time.perf_counter()
    for row in source['referenceRows']:
        id=row['id'];d=ds[row['title']]
        if row['excludedReason']:
            rr.append({'id':id,'status':row['excludedReason']});continue
        rgb=decode(packet(row['current'],True));cand=row['candidates'];accepted=[];assigned=[];excluded=[]
        for c in cand:
            pa=match_candidate(c['box'],c['point'],p[id]);sa=match_candidate(c['box'],c['point'],s[id])
            if pa['legitimate']!=sa['legitimate']:
                excluded.append({'candidateId':c['candidateId'],'primary':pa,'review':sa});continue
            accepted.append(c);assigned.append(int(pa['legitimate']))
        times=[]
        for start in range(0,len(accepted),8):
            chunk=accepted[start:start+8];x,t=v.embed([square_crop(rgb,c['box']) for c in chunk]);times.append(t)
            for f,c,y in zip(x,chunk,assigned[start:start+8]):
                d['X'].append(f);d['y'].append(y);d['groups'].append(row['contextId']);d['assignments'].append({'id':id,'candidateId':c['candidateId'],'label':y,'method':c['referenceProposalMethod']})
        rr.append({'id':id,'status':'fit_dual_agreement','candidateCount':len(cand),'included':len(accepted),'positive':sum(assigned),'disagreements':excluded,'featureTiming':times})
    heads={};meta={}
    for title,d in ds.items():
        if not d['X']:raise RuntimeError('No independently agreed training examples')
        h,t,m=fit_with_reference_context_calibration('08b_linear',np.asarray(d['X']),d['y'],d['groups']);heads[title]=(h,t);meta[title]=m|{'assignments':d['assignments']}
    return heads,{'referenceLabelsSha256':[digest(f) for f in files],'referenceRows':rr,'heads':meta,'trainingWallSeconds':time.perf_counter()-t0,'referenceVisualForwards':v.actual_forwards}
def run(reference_files,heldout_files,output):
    assert len(reference_files)==4 and len(heldout_files)==2 and all(Path(p).is_file() for p in reference_files+heldout_files)
    out=Path(output);assert not out.exists()
    held_sha=[digest(f) for f in heldout_files] # SHA only, never opened for policy.
    cv2.setNumThreads(1);faults=fault_matrix();assert all(r['passed'] for r in faults) and len(faults)>=30
    cs,formal,ref,hashes=sources(SUP_PINS)
    v=FrozenVision('08b');base=v.meta_row();warm=[]
    try:
        with ThreadPoolExecutor(max_workers=1,thread_name_prefix='event-real-vision') as ex:
            crops,_=development_crops()
            for b in (1,4,8):
                _,r=v.embed(crops[:b]);_,s=ex.submit(v.embed,crops[:b]).result(timeout=15);warm.append({'batch':b,'main':r,'worker':s})
            heads,training=train(v,reference_files,ref);before=v.actual_forwards
            print('Reference heads',json.dumps({k:{x:m[x] for x in ('positiveCandidates','negativeCandidates','threshold','referenceOOFPositiveAccepted','referenceOOFPositiveCount','insufficientContextFolds')} for k,m in training['heads'].items()}),flush=True)
            episodes=[]
            for n,(id,c) in enumerate(formal.items()):
                # Packet validation and readback preloading excluded from actual
                # wall pacing identically for all arms. No decoded frame cache.
                packets={f['index']:packet(f,True) for f in c['frames']};h,t=heads[c['title']]
                order=list(METHODS[n%3:]+METHODS[:n%3]);runs={}
                for arm in order:
                    e=Episode(c,arm,v,h,t,packets,ex);q=e.run();runs[arm]=q
                    print(id,arm,q['status'],'frames',len(q['rows']),'jobs',len(q['jobs']),'admissions',q['actualAdmittedTracks'],'virtual',len(q['commits']),'error',q['errorType'],'distinct',q['actualProcessedDistinctRgb'],flush=True)
                episodes.append({'id':id,'title':c['title'],'scopeMode':c['scopeMode'],'order':order,'arms':runs})
            o={'schema':'foveafinch-event-vision01-real-paced-predictions-v1','sourceHashes':hashes,'protocolSha256':digest(ROOT/'anchor_lab/PROTOCOL_EVENT01.md'),'referenceProposalsSha256':PP_SHA,'heldoutLabelSha256sHashOnly':held_sha,'formalLabelsOpened':False,'model':base,'warmup':warm,'referenceTraining':training,'formalVisualForwards':v.actual_forwards-before,'totalVisionForwards':v.actual_forwards,'faults':faults,'episodes':episodes,'actualGameInputs':0,'actualModelApiCalls':0,'actualTextGeneration':0}
            write(out,o);print('Frozen predictions SHA',digest(out),flush=True)
    finally:v.close()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--reference',nargs=4,required=True);p.add_argument('--heldout',nargs=2,required=True);p.add_argument('--output',required=True);a=p.parse_args();run(a.reference,a.heldout,a.output)
