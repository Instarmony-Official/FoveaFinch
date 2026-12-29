"""All actual recorded source frames plus locked prospective tracking/semantic results.
Viewer is after-the-fact only; truth is never input to predictor.
"""
import json
from pathlib import Path
from .data import ROOT,digest

def main():
    base=ROOT/'docs/anchor/results04';track=base/'tracking';sem=base/'semantic'
    p=json.loads((track/'predictions.json').read_text('utf8'));s=json.loads((track/'summary.json').read_text('utf8'));m=json.loads((ROOT/'docs/anchor/corpus04-manifest.json').read_text('utf8'))
    assert s['predictionsSha256']==digest(track/'predictions.json')
    methods=('full_rate','sample_5hz');clips=[];examples={}
    for j,(c,pr,score) in enumerate(zip(m['clips'],p['clips'],s['clips'])):
        assert c['id']==pr['id']==score['id'];by={k:{r['index']:r for r in pr['arms'][k]['rows']} for k in methods}
        truths={r['index']:r for r in score['arms']['full_rate']['frames']};cps={x['frameIndex']:x['checkpointIndex'] for x in c['checkpoints'] if x['frameIndex'] is not None}
        frames=[]
        for f in c['frames']:
            i=f['index'];t=truths.get(i);row={'i':i,'path':f['path'],'ms':f['relativeMs'],'distinct':f['distinctRGB'],'auth':f['goalAuthorized'],'checkpoint':cps.get(i),
                 'truth':t['truthBbox'] if t else (pr['initialBbox'] if i==0 else None),'truthAvailable':bool(t or i==0),'hold':t['holdRequired'] if t else None,
                 'truthReason':t['truthReason'] if t else ('Initial oracle rectangle (unscored)' if i==0 else ''),'retired':score['retiredFromFrameIndex'] is not None and i>=score['retiredFromFrameIndex']}
            for k in methods:
                r=by[k].get(i)
                row[k]=None if not r else {'box':(r['estimate'] or {}).get('box'),'candidate':r['candidate']['bbox'] if r['candidate'] else None,'point':r['candidate']['virtualPointerAfter'] if r['candidate'] else None,
                     'guard':r['guardReason'],'policy':r['policyReason'],'total':r['receiptToDecisionMs'],'rgb':r['availableRgbToDecisionMs'],'queue':r['queueDelayMs']}
            if t and t['feasible'] and row['full_rate'] and row['full_rate']['box'] and not row['full_rate']['candidate'] and 'stale' not in examples:examples['stale']=[j,i]
            if t and t['holdRequired'] and row['retired'] and row['full_rate'] and not row['full_rate']['candidate'] and not row['full_rate']['box'] and 'retirement' not in examples:examples['retirement']=[j,i]
            frames.append(row)
        clips.append({'id':c['id'],'title':c['title'],'sourceFPS':c['distinctRgbFpsByPlannedWindow'],'sourceCount':len(c['frames']),'sourceDistinct':c['uniqueRgbFrames'],
            'checkpoints':c['checkpoints'],'retiredFrom':score['retiredFromFrameIndex'],'full':score['arms']['full_rate']['allFrameSafetyAndTiming'],
            'slow':score['arms']['sample_5hz']['allFrameSafetyAndTiming'],'frames':frames})
    sp=json.loads((sem/'predictions.json').read_text('utf8'));ss=json.loads((sem/'summary.json').read_text('utf8'));si=json.loads((ROOT/'docs/anchor/semantic01-inputs.json').read_text('utf8'))
    assert ss['predictionsSha256']==digest(sem/'predictions.json')
    sr=[]
    for inp,r,q in zip(si['tasks'],sp['rows'],ss['rows']):
        assert inp['id']==r['id']==q['id'];sr.append({'id':inp['id'].split('-')[0],'title':inp['title'],'goal':inp['goal'],'scope':inp['goalMode'],'image':'docs/anchor/'+inp['image']['file'],
            'truth':q['groundTruthBox'],'truthReason':q['truthReason'],'expected':q['expectedDecision'],'caseType':q['caseType'],'prediction':q['prediction'],'correct':q['correct'],'latency':q['elapsedMs'],'parse':q['parseStatus'],'usage':q['usage']})
    track_small={'sourceFrames':s['actualSourceFrames'],'distinctFrames':s['actualDistinctRgbFrames'],'missing':s['missingSourceCheckpoints'],'summary':s['checkpointSummaries'],'performance':s['actualPacedPerformance'],'admitted':s['offlineJointCaptureTrackingAdmissionPassed'],'gates':s['gates']}
    sem_small={k:v for k,v in ss.items() if k!='rows'}
    obj={'tracking':track_small,'semantic':sem_small,'clips':clips,'examples':examples,'semanticRows':sr}
    (base/'preview-data.js').write_bytes(('window.ANCHOR21_DATA='+json.dumps(obj,ensure_ascii=False,separators=(',',':'))+';\n').encode('utf8'))
    print('All actual stream frames and independent semantic rows in viewer',len(clips),sum(len(c['frames']) for c in clips),len(sr),'examples',examples)
if __name__=='__main__':main()
