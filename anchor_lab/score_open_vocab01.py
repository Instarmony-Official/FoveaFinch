"""Independent post-lock open-vocabulary diagnostic scoring; never select labels."""
import argparse,json,math,collections
from pathlib import Path
from .open_vocab_data01 import ROOT,D,load,PINS
from .run_open_vocab01 import METHODS,PROP,PROP_SHA
from .event_data01 import read,digest,write
from .vision_label_rule01 import match_candidate,eligible
from .score import distribution,rate

def labels(path,rows):
    raw=read(path);rr=raw.get('frames',raw.get('rows'));assert isinstance(rr,list)
    by={x['id']:x for x in rr};assert len(by)==192 and set(by)=={r['id'] for r in rows}
    for r in rows:
        q=by[r['id']];f=r['current'];h=q.get('currentSha256',q.get('currentImageSha256',q.get('currentFrameSha256')))
        if f:
            assert h==f['sha256'],(r['id'],h)
            assert q.get('frameIndex',q.get('sourceIndex'))==f['index']
            assert q['goalAuthorized']==f['goalAuthorized']
        else:assert h is None
        assert isinstance(q['instances'],list)
    return by
def score_row(src,pred,truth,method,overlap):
    f=src['current'];x=pred['methods'][method];scope=src['leaseMode'];id=src['id'];title=src['title']
    if not f:
        assert x['status']=='missing_current' and not x['raw'] and not x['selectedCandidateIds']
        return {'id':id,'title':title,'scope':scope,'status':'missing_current','authorized':None,'overlapPriorRef':overlap,'truth':truth['instances'],'raw':[],'checks':[], 'required':0,'oracle':0,'rawActive':0,'selected':0,'timely':0,'complete':False,'timelyComplete':False,'rawFalse':0,'wrongSelected':0,'duplicateSelected':0,'naturalHold':False,'correctHold':False,'revoked':False,'holdAfterRevoke':False,'rawCount':0,'rawPositiveCount':0,'actualProcessingMs':None}
    assert f['sha256']==pred['currentSha256'] and x['status']=='completed'
    actual=bool(f['goalAuthorized']);required={i for i,z in enumerate(truth['instances']) if eligible(z)}
    seen=set();oracle=set();rawactive=set();timely=set();rawfalse=0;wrong=0;duplicate=0;out=[];selected=set(x['selectedCandidateIds']);positive=0;seen_ids=set()
    for c in x['raw']:
        k=c['candidateId'];assert k not in seen_ids;seen_ids.add(k);m=match_candidate(c['box'],c['point'],truth);valid=bool(m['legitimate']);i=m['instanceIndex'];active=c['rawClassActive'];pick=k in selected
        assert not pick or (active and actual)
        if valid:oracle.add(i)
        if active:
            positive+=1
            if valid:rawactive.add(i)
            elif actual:rawfalse+=1
        dup=False
        if pick:
            if not valid:wrong+=1
            elif i in seen:duplicate+=1;dup=True
            else:
                seen.add(i)
                if x['actualTotalProcessingMs']<=100:timely.add(i)
        out.append({'candidate':c,'truthMatch':m,'selected':pick,'duplicateSelected':dup,'strictExtent':valid and m['iou']>=.5})
    assert selected<=seen_ids
    return {'id':id,'title':title,'scope':scope,'status':'completed','authorized':actual,'overlapPriorRef':overlap,'sourceIndex':f['index'],'sourceRelativeMs':f['relativeMs'],'currentSha256':f['sha256'],'truth':truth['instances'],'required':len(required),'requiredIndices':sorted(required),'oracle':len(oracle),'rawActive':len(rawactive),'selected':len(seen),'timely':len(timely),'strictExtentSelected':len({q['truthMatch']['instanceIndex'] for q in out if q['selected'] and q['strictExtent'] and q['truthMatch']['legitimate']}),'complete':bool(required and seen==required and wrong==0 and duplicate==0),'timelyComplete':bool(required and timely==required and wrong==0 and duplicate==0),'rawFalse':rawfalse,'wrongSelected':wrong,'duplicateSelected':duplicate,'naturalHold':bool(actual and not required),'correctHold':not selected,'revoked':not actual,'holdAfterRevoke':not actual and not selected,'rawCount':len(x['raw']),'rawPositiveCount':positive,'actualProcessingMs':x['actualTotalProcessingMs'],'checks':out,'dispositions':x['dispositions'],'timing':{k:v for k,v in x.items() if k.startswith('actual') or k in ('featureTiming','detectorTiming')}} 
def ag(rows):
    keys=('required','oracle','rawActive','selected','timely','rawFalse','wrongSelected','duplicateSelected','rawCount','rawPositiveCount')
    z={k:sum(r[k] for r in rows) for k in keys}
    z|={'strictExtentSelected':sum(r.get('strictExtentSelected',0) for r in rows),'plannedRows':len(rows),'actualRows':sum(r['status']=='completed' for r in rows),'missingCurrentRows':sum(r['status']=='missing_current' for r in rows),'positiveFrames':sum(r['required']>0 for r in rows),'allRequiredCompleteFrames':sum(r['complete'] for r in rows),'timelyAllRequiredCompleteFrames':sum(r['timelyComplete'] for r in rows),'naturalHoldFrames':sum(r['naturalHold'] for r in rows),'correctNaturalHolds':sum(r['naturalHold'] and r['correctHold'] for r in rows),'revokedFrames':sum(r['revoked'] for r in rows),'correctRevokedHolds':sum(r['holdAfterRevoke'] for r in rows),'actualProcessingMs':distribution([r['actualProcessingMs'] for r in rows if r['actualProcessingMs'] is not None])}
    for name,n,d in [('candidateOracleInstanceRecall','oracle','required'),('rawActiveInstanceRecall','rawActive','required'),('selectedInstanceRecall','selected','required'),('strictExtentInstanceRecall','strictExtentSelected','required'),('timelyInstanceRecall','timely','required'),('allRequiredFrameRecall','allRequiredCompleteFrames','positiveFrames'),('timelyAllRequiredFrameRecall','timelyAllRequiredCompleteFrames','positiveFrames'),('naturalHoldRate','correctNaturalHolds','naturalHoldFrames')]:z[name]=rate(z[n],z[d])
    return z
def run(predfile,heldout,out):
    P=read(predfile);assert P['formalLabelsOpened'] is False and [digest(f) for f in heldout]==P['heldoutLabelSha256HashOnly'] and P['sourceHashes']==PINS
    contexts,rows,_,_=load(False);by={r['id']:r for r in P['rows']};assert len(by)==192;assert digest(PROP)==PROP_SHA
    previous=read(PROP)['referenceRows'];priorhash={z['rgbSha256'] for r in previous for z in (r['current'],r['previous']) if z}
    overlap={r['id'] for r in rows if any(z and z['rgbSha256'] in priorhash for z in (r['current'],r['previous']))}
    authors=[]
    for f in heldout:
        truth=labels(f,rows);res={}
        for method in METHODS:
            result=[score_row(r,by[r['id']],truth[r['id']],method,r['id'] in overlap) for r in rows]
            z=ag(result);titles={k:ag([x for x in result if x['title']==k]) for k in sorted({r['title'] for r in result})};scopes={k:ag([x for x in result if x['scope']==k]) for k in sorted({r['scope'] for r in result})};ind=ag([x for x in result if not x['overlapPriorRef']])
            valid=lambda x,k,p:x.get(k) is not None and x[k]>=p
            gates={'all192FreshCurrentSources':z['actualRows']==z['plannedRows']==192,'eligibleTargetEachTitle':all(x['required']>0 for x in titles.values()),'selectedScopeInstanceRecall70Overall':valid(z,'selectedInstanceRecall',.7),'selectedScopeInstanceRecall70EachTitle':all(valid(x,'selectedInstanceRecall',.7) for x in titles.values()),'allRequiredCheckpointRecall70':valid(z,'allRequiredFrameRecall',.7),'naturalHold90':valid(z,'naturalHoldRate',.9),'actualCurrentProcessingP95AtMost100':z['actualProcessingMs'].get('p95',math.inf)<=100,'zeroSelectedAfterRevoke':z['correctRevokedHolds']==z['revokedFrames'],'stillNoActualNativeInputOrAPI':P['actualModelApiCalls']==P['actualNativeInputs']==0}
            res[method]={'all':z,'perTitle':titles,'perScope':scopes,'nonExactPriorReferenceSubset':ind,'gates':gates,'staticPreconditionPassed':all(gates.values()),'rows':result}
            print(Path(f).name,method,'oracle',z['oracle'],'/',z['required'],'raw',z['rawActive'],'selected',z['selected'],'timely',z['timely'],'complete',z['allRequiredCompleteFrames'],'/',z['positiveFrames'],'natural',z['correctNaturalHolds'],'/',z['naturalHoldFrames'],'wrong',z['wrongSelected'],'duplicate',z['duplicateSelected'],'p95',z['actualProcessingMs'].get('p95'),'pass',res[method]['staticPreconditionPassed'],flush=True)
        authors.append({'labelSha256':digest(f),'results':res})
    o={'schema':'open-vocab01-independent-dual-current-detection-score-v1','predictionSha256':digest(predfile),'sourceHashes':PINS,'authors':authors,'exactOldReferenceCheckpointOverlapRows':sorted(overlap),'bothIndependentStaticGates':{m:all(a['results'][m]['staticPreconditionPassed'] for a in authors) for m in METHODS},'nativeInputs':0,'actualModelApiCalls':0,'actualMaxClassAuthorizationVerified':False,'nativeEventDeadlineVerified':False}
    assert not Path(out).exists();write(out,o)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--predictions',required=True);p.add_argument('--heldout',nargs=2,required=True);p.add_argument('--output',required=True);a=p.parse_args();run(a.predictions,a.heldout,a.output)
