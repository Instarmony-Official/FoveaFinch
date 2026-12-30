"""Recorded real-source/real-compute event research viewer, no runtime input."""
import argparse,json
from pathlib import Path
from .event_data01 import ROOT,D,read,digest,sources
from .run_event01 import SUP_PINS
from .event_runtime01 import METHODS

def build(pred,summary):
    p=read(pred);s=read(summary);assert s['predictionSha256']==digest(pred)
    _,formal,_,_=sources(SUP_PINS);rows=[];examples={}
    for j,e in enumerate(p['episodes']):
        c=formal[e['id']];f={z['index']:z for z in c['frames']}
        aa=[]
        for a in s['authors']:
            aa.append({arm:a['results'][arm]['rows'][j] for arm in METHODS})
        for k,cp in enumerate(c['checkpoints']):
            ix=cp['frameIndex'];arms={};truth=[]
            for arm in METHODS:
                raw=e['arms'][arm];checks=[a[arm]['checkpointRows'][k] for a in aa]
                q=next((x for x in raw['rows'] if x['index']==ix),None);receipt=next(x['deliveredRelativeMs'] for x in raw['deliveryRows'] if x['index']==ix)
                jobs=[x for x in raw['jobs'] if x.get('workerStartedRelativeMs',1e9)<=receipt+100 and x.get('workerFinishedRelativeMs',-1e9)>=receipt-100]
                arms[arm]={'frame':q,'receipt':receipt,'authors':checks,'jobs':[{'id':x['jobId'],'mode':x['mode'],'start':x.get('workerStartedRelativeMs'),'end':x.get('workerFinishedRelativeMs'),'visionStart':x.get('visionStartedRelativeMs'),'visionEnd':x.get('visionFinishedRelativeMs'),'sourceIndex':x.get('sourceIndex'),'disposition':x.get('disposition'),'crops':len(x['candidates']),'rawClass':sum(y['rawClassActive'] for y in x['candidates'])} for x in jobs]}
                if q and q['activeTracksAtFast'] and q['pendingWorkerAtFast'] and arm=='async_event' and 'activeOverlap' not in examples:examples['activeOverlap']=len(rows)
                if any(x['checks'] and not all(y['correct'] for y in x['checks']) for x in checks) and 'wrong' not in examples:examples['wrong']=len(rows)
            if any(a['async_event']['checkpointRows'][k]['allRequired'] for a in aa) and 'allRequired' not in examples:examples['allRequired']=len(rows)
            if any(a['async_event']['checkpointRows'][k]['requiredEventIds'] and not a['async_event']['checkpointRows'][k]['allRequired'] for a in aa) and 'miss' not in examples:examples['miss']=len(rows)
            if not f[ix]['goalAuthorized'] and 'revoke' not in examples:examples['revoke']=len(rows)
            rows.append({'id':f"{c['id']}-cp{k:02}",'contextId':c['id'],'title':c['title'],'scope':c['visualScope'],'rule':c['visibleRule'],'sourceIndex':ix,'sourceRelativeMs':f[ix]['relativeMs'],'path':f[ix]['path'],'authorized':f[ix]['goalAuthorized'],'arms':arms})
    obj={'schema':'event-vision01-actual-viewer','rows':rows,'examples':examples,'bothGates':s['bothIndependentGates'],'results':[{m:{k:a['results'][m][k] for k in ('all','gate','passed')} for m in METHODS} for a in s['authors']],'predSha256':digest(pred),'summarySha256':digest(summary),'sourceIdentical':True,'nativeInputs':0}
    out=D/'event-vision01-results'/'preview-data.js';out.parent.mkdir(exist_ok=True);out.write_text('window.EVENT25='+json.dumps(obj,separators=(',',':'),ensure_ascii=False,allow_nan=False)+';\n',encoding='utf8');print('Viewer',len(rows),'exact native checkpoints',examples)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--predictions',required=True);a.add_argument('--summary',required=True);x=a.parse_args();build(x.predictions,x.summary)
