"""All-frame offline visualization after formal scoring; no policy inputs."""
import json
from . import data03
METHODS=('static','old_tracker','new_tracker','identity_tracker')

def main():
    d=data03.ROOT/'docs/anchor/results03/formal';pred=json.loads((d/'predictions.json').read_text('utf8'));score=json.loads((d/'summary.json').read_text('utf8'))
    assert score['predictionsSha256']==data03.digest(d/'predictions.json')
    m,a=data03.load_tracking();assert [x['id'] for x in m['clips']]==[x['id'] for x in pred['clips']]==[x['id'] for x in score['clips']]
    clips=[];examples={}
    for j,(c,init,raw,result) in enumerate(zip(m['clips'],a['clips'],pred['clips'],score['clips'])):
        frames=[]
        for f in c['frames']:
            i=f['index'];truth=None if i==0 else result['arms']['identity_tracker']['frames'][i-1]
            row={'index':i,'path':f['path'],'initialOracle':i==0,'authorized':f['goalAuthorized'],
                 'observedMs':round((f['observationMonotonicNs']-c['frames'][0]['observationMonotonicNs'])/1e6,3),
                 'captureMs':round((f['captureEndMonotonicNs']-f['captureStartMonotonicNs'])/1e6,3),
                 'truth':init['initialBbox'] if truth is None else truth['truthBbox'],
                 'holdRequired':False if truth is None else truth['holdRequired'],
                 'truthReason':'Independent initial oracle rect (unscored)' if truth is None else truth['truthReason'],
                 'lifecycle':'initial_anchor' if truth is None else truth['truthLifecycle'],
                 'replacementVisible':False if truth is None else truth['replacementVisible'],
                 'observedTags':[] if truth is None else truth['observedFrameTags']}
            for k in METHODS:
                q=next((x for x in raw['arms'][k]['rows'] if x['index']==i),None);r=None if i==0 else result['arms'][k]['frames'][i-1]
                row[k]={'candidate':q['candidate'] if q else None,'estimate':q['estimate'] if q else None,'policyReason':q['policyReason'] if q else 'missing_evaluation',
                        'guardReason':q['guardReason'] if q else 'missing_evaluation','latencyMs':q['availableRgbToDecisionMs'] if q else None,
                        'identityLeaseTrace':q.get('identityLeaseTrace') if q else None,
                        'localized':None if not r else r['localizationSuccess'],'correctHold':None if not r else r['correctHold']}
            if i>0:
                v=row['identity_tracker'];t=row['new_tracker']
                if c['leaseMode']=='same_instance':
                    if row['holdRequired'] and row['lifecycle']=='original_retired' and row['replacementVisible'] and t['candidate'] and v['correctHold'] and 'identitySuccess' not in examples:
                        examples['identitySuccess']=[j,i]
                    if v['localized'] and not row['old_tracker']['localized'] and any('fast' in f for f in row['observedTags']) and 'fast' not in examples:
                        examples['fast']=[j,i]
                    if (row['holdRequired'] and v['candidate'] or not row['holdRequired'] and not v['localized']) and 'failure' not in examples:
                        examples['failure']=[j,i]
                    if not row['holdRequired'] and not v['localized'] and 'edge_partial' in row['observedTags'] and 'partialMiss' not in examples:
                        examples['partialMiss']=[j,i]
                if c['leaseMode']=='class_any' and row['lifecycle']=='class_replacement_visible' and v['localized'] and v['identityLeaseTrace'] and v['identityLeaseTrace']['evidence']=='explicit_class_replacement_confirmed' and 'classRebind' not in examples:
                    examples['classRebind']=[j,i]
                if c['leaseMode']=='class_any' and row['holdRequired'] and v['candidate'] and 'classAmbiguityFailure' not in examples:
                    examples['classAmbiguityFailure']=[j,i]
            frames.append(row)
        clips.append({'id':c['id'],'title':c['title'],'stratum':result['stratum'],'leaseMode':c['leaseMode'],'authorizationPhrase':init['authorizationPhrase'],'frames':frames})
    view={'sha':score['predictionsSha256'],'metrics':score['methodSummariesByLease'],'primaryGate':score['offlineSameInstanceAdmissionPassed'],
          'supplementalGate':score['offlineClassAnySupplementalAdmissionPassed'],'primaryClips':score['primaryClips'],'classAnyClips':score['classAnyClips'],
          'capture':score['actualCaptureBracketMsSeparate'],'clips':clips,'examples':examples}
    (d/'preview-data.js').write_bytes(('window.ANCHOR20_DATA='+json.dumps(view,separators=(',',':'),ensure_ascii=False)+';\n').encode('utf8'))
    print('All new locked clip overlays, example shortcuts:',examples)
if __name__=='__main__':main()
