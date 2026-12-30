"""Offline evidence viewer from locked two-arm scores and source manifests."""
import argparse,json
from pathlib import Path
from .event_data01 import read,digest,ROOT,D
from .open_vocab_data01 import load
from .run_open_vocab01 import METHODS,PROFILE
def run(predpath,scorepath):
    p=read(predpath);s=read(scorepath);assert s['predictionSha256']==digest(predpath)
    _,rr,_,_=load(False);frames=[];byp={x['id']:x for x in p['rows']};examples={}
    for k,r in enumerate(rr):
        id=r['id'];f=r['current'];q=byp[id];row={'id':id,'title':r['title'],'scope':r['visualScope'],'visibleRule':r['visibleRule'],'path':f['path'] if f else None,'relativeMs':f['relativeMs'] if f else None,'goalAuthorized':f['goalAuthorized'] if f else None,'arms':{}}
        for method in METHODS:
            x=q['methods'][method];truth=[a['results'][method]['rows'][k] for a in s['authors']]
            row['arms'][method]={'status':x['status'],'raw':x['raw'],'selectedIds':x['selectedCandidateIds'],'actualProcessingMs':x.get('actualTotalProcessingMs'),'timing':{k:v for k,v in x.items() if k.startswith('actual') or k in ('featureTiming','detectorTiming')},'authors':truth}
        if not f and 'missing' not in examples:examples['missing']=k
        if f and not f['goalAuthorized'] and 'revoke' not in examples:examples['revoke']=k
        if f:
            t=row['arms']['omdet_open_vocab']['authors'][0]
            if t['complete'] and 'detectorCorrect' not in examples:examples['detectorCorrect']=k
            if t['wrongSelected'] and 'detectorWrong' not in examples:examples['detectorWrong']=k
            if t['required'] and not t['complete'] and 'miss' not in examples:examples['miss']=k
            if t['complete'] and not row['arms']['prior_event_head']['authors'][0]['complete'] and 'newOverOld' not in examples:examples['newOverOld']=k
        frames.append(row)
    obj={'schema':'open-vocab01-viewer','frames':frames,'examples':examples,'results':[{m:{k:a['results'][m][k] for k in ('all','perTitle','gates','staticPreconditionPassed')} for m in METHODS} for a in s['authors']],'bothGates':s['bothIndependentStaticGates'],'predictionSha256':digest(predpath),'scoreSha256':digest(scorepath),'profile':{k:read(PROFILE)[k] for k in ('chosenMode','agreement')},'actualNativeInputs':0}
    dest=D/'open-vocab01-results'/'preview-data.js';dest.write_bytes(('window.OV26='+json.dumps(obj,ensure_ascii=False,separators=(',',':'),allow_nan=False)+';\n').encode('utf8'));print('Actual offline viewer',len(frames),examples)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--predictions',required=True);a.add_argument('--summary',required=True);x=a.parse_args();run(x.predictions,x.summary)
