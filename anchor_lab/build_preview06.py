"""Post-lock viewer data. Includes all actual source events, no cherry-picking."""
import json
from .data06 import ROOT,HASHES
from .data import digest
METHODS=('old_full_v3','roi_incremental','roi_foreground')
def main():
 base=ROOT/'docs/anchor/results06';p=base/'predictions.json';pred=json.loads(p.read_text('utf8'));sc=json.loads((base/'summary.json').read_text('utf8'));mfile=ROOT/'docs/anchor/corpus06-manifest.json';assert digest(mfile)==HASHES['manifest'] and sc['predictionsSha256']==digest(p);m=json.loads(mfile.read_text('utf8'));d=json.loads((base/'diagnostic.json').read_text('utf8'))
 clips=[];examples={}
 for j,(c,r,s) in enumerate(zip(m['clips'],pred['clips'],sc['clips'])):
  raw={k:{f['index']:f for f in r['arms'][k]['rows']} for k in METHODS};truth={k:{f['index']:f for f in s['arms'][k]['frames']} for k in METHODS};cps={k['frameIndex']:k['checkpointIndex'] for k in c['checkpoints'] if k['frameIndex'] is not None};frames=[]
  for f in c['frames']:
   i=f['index'];t=truth['roi_foreground'].get(i);g=s['initialPointGeometry'];x={'i':i,'ms':f['relativeMs'],'path':f['path'],'distinct':f['distinctRGB'],'authorized':f['goalAuthorized'],'checkpoint':cps.get(i),'retired':s['retiredFromFrameIndex'] is not None and i>=s['retiredFromFrameIndex'],'truth':t['truthBbox'] if t else (g['truthBox'] if i==0 else None),'truthKnown':bool(t or i==0),'reason':t['truthReason'] if t else ('Independent initial point/visible extent' if i==0 else 'No independent exact-checkpoint box at this source event'),'hold':t['holdRequired'] if t else None}
   for k in METHODS:
    q=raw[k].get(i);trace=(q.get('identityLeaseTrace') or {}) if q else {};x[k]=None if not q else {'box':(q['estimate'] or {}).get('box'),'candidate':q['candidate']['bbox'] if q['candidate'] else None,'guard':q['guardReason'],'policy':q['policyReason'],'total':q['receiptToDecisionMs'],'rgb':q['availableRgbToDecisionMs'],'active':q['activeTrackingAttempt'],'edge':trace.get('edgeLifecycle'),'certificate':trace.get('visualCertificate'),'closed':trace.get('closed')}
   a=x['roi_incremental'];b=x['roi_foreground'];prior=truth['roi_incremental'].get(i)
   conditions={'repair':x['retired'] and a and a['candidate'] and b and not b['candidate'],'error':x['retired'] and b and b['candidate'],'success':t and t['feasible'] and t['localizationSuccess'],'loss':t and t['feasible'] and not t['localizationSuccess'] and prior and prior['localizationSuccess'],'hold':t and t['holdRequired'] and t['correctHold'] and x['retired']}
   for k,v in conditions.items():
    if v and k not in examples:examples[k]=[j,i]
   frames.append(x)
  clips.append({'id':c['id'],'title':c['title'],'point':r['initialPoint'],'geometry':s['initialPointGeometry'],'source':s['source'],'stratum':s['stratum'],'edgeRetirement':s['edgeRetirementObserved'],'initialClipped':s['initialBoundaryClipped'],'retiredFrom':s['retiredFromFrameIndex'],'checkpoints':c['checkpoints'],'frames':frames,'summaries':{k:s['arms'][k]['summary'] for k in METHODS}})
 o={'tracking':{k:sc[k] for k in ['actualSourceFrames','actualDistinctRgbFrames','plannedContexts','plannedSourceCheckpoints','missingSourceCheckpoints','checkpointSummaries','actualPacedPerformance','matchedFeasibleTransitions','sharedInitialPointGeometry','gates','offlineJointCaptureTrackingAdmissionPassed']},'matchedTiming':d['matchedTiming'],'clips':clips,'examples':examples}
 (base/'preview-data.js').write_bytes(('window.ANCHOR23_DATA='+json.dumps(o,separators=(',',':'),ensure_ascii=False)+';\n').encode('utf8'));print('Actual source events in preview',sum(len(c['frames']) for c in clips),'windows',len(clips),'selected examples',examples)
if __name__=='__main__':main()
