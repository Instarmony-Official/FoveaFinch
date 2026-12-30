"""Offline viewer archive after both locked independent evaluations."""
import json
from .data import ROOT,digest

def main():
 base=ROOT/'docs/anchor/results05';track=base/'tracking';oracle=base/'oracle';model=base/'model'
 pred=json.loads((track/'predictions.json').read_text('utf8'));score=json.loads((track/'summary.json').read_text('utf8'));m=json.loads((ROOT/'docs/anchor/corpus05-manifest.json').read_text('utf8'));assert score['predictionsSha256']==digest(track/'predictions.json')
 methods=('old_full_v3','roi_incremental');clips=[];examples={}
 for j,(c,p,sc) in enumerate(zip(m['clips'],pred['clips'],score['clips'])):
  by={k:{r['index']:r for r in p['arms'][k]['rows']} for k in methods};truth={r['index']:r for r in sc['arms']['roi_incremental']['frames']};oldtruth={r['index']:r for r in sc['arms']['old_full_v3']['frames']};cps={k['frameIndex']:k['checkpointIndex'] for k in c['checkpoints'] if k['frameIndex'] is not None};fs=[]
  for f in c['frames']:
   i=f['index'];t=truth.get(i);o=oldtruth.get(i);g=sc['initialPointGeometry'];row={'i':i,'path':f['path'],'ms':f['relativeMs'],'distinct':f['distinctRGB'],'auth':f['goalAuthorized'],'checkpoint':cps.get(i),'truth':t['truthBbox'] if t else (g['truthBox'] if i==0 else None),'truthAvailable':bool(t or i==0),'truthReason':t['truthReason'] if t else ('Independent initial point/extent (unscored tracking)' if i==0 else ''),'retired':sc['retiredFromFrameIndex'] is not None and i>=sc['retiredFromFrameIndex'],'hold':t['holdRequired'] if t else None}
   for k in methods:
    r=by[k].get(i);row[k]=None if not r else {'box':(r['estimate'] or {}).get('box'),'candidate':r['candidate']['bbox'] if r['candidate'] else None,'guard':r['guardReason'],'policy':r['policyReason'],'total':r['receiptToDecisionMs'],'rgb':r['availableRgbToDecisionMs'],'active':r['activeTrackingAttempt']}
   if t and o and t['feasible'] and t['localizationSuccess'] and not o['localizationSuccess'] and 'roiGain' not in examples:examples['roiGain']=[j,i]
   if t and t['feasible'] and t['localizationSuccess'] and row['roi_incremental'] and row['roi_incremental']['active'] and 'roiSuccess' not in examples:examples['roiSuccess']=[j,i]
   if t and t['feasible'] and not t['localizationSuccess'] and 'roiMiss' not in examples:examples['roiMiss']=[j,i]
   if row['retired'] and row['roi_incremental'] and row['roi_incremental']['candidate'] and 'retirementError' not in examples:examples['retirementError']=[j,i]
   if t and t['holdRequired'] and row['retired'] and row['roi_incremental'] and not row['roi_incremental']['box'] and 'retirement' not in examples:examples['retirement']=[j,i]
   fs.append(row)
  clips.append({'id':c['id'],'title':c['title'],'sourceFPS':c['distinctRgbFpsByPlannedWindow'],'sourceCount':len(c['frames']),'sourceDistinct':c['uniqueRgbFrames'],'checkpoints':c['checkpoints'],'retiredFrom':sc['retiredFromFrameIndex'],'point':p['initialPoint'],'geometry':p['sharedGeometry'],'initialScore':sc['initialPointGeometry'],'old':sc['arms']['old_full_v3']['allFrameSafetyAndTiming'],'roi':sc['arms']['roi_incremental']['allFrameSafetyAndTiming'],'frames':fs})
 inp=json.loads((ROOT/'docs/anchor/point-geometry01-inputs.json').read_text('utf8'));tasks={x['id']:x for x in inp['tasks']}
 def semantic(folder):
  p=json.loads((folder/'predictions.json').read_text('utf8'));s=json.loads((folder/'summary.json').read_text('utf8'));assert s['predictionsSha256']==digest(folder/'predictions.json');rows=[]
  for r,q in zip(p['rows'],s['rows']):
   x=tasks[r['id']];assert r['id']==q['id'];rows.append({'id':r['id'],'title':q['title'],'goal':x['goal'],'scope':x['goalMode'],'image':'docs/anchor/'+x['image']['file'],'truth':q['truthBox'],'expected':q['expectedDecision'],'caseType':q['caseType'],'truthReason':q['truthReason'],'point':q['point'],'geometry':r['geometry'],'correct':q['correct'],'pointInside':q['pointInside'],'iou':q['geometryIoU'],'geometryReason':q['geometryReason'],'geometryMs':q['actualGeometryMs'],'modelElapsedMs':q['elapsedMs'],'usage':q['usage']})
  return {k:v for k,v in s.items() if k!='rows'},rows
 os,orr=semantic(oracle);ms,mr=semantic(model)
 t={'sourceFrames':score['actualSourceFrames'],'distinctFrames':score['actualDistinctRgbFrames'],'missing':score['missingSourceCheckpoints'],'summary':score['checkpointSummaries'],'performance':score['actualPacedPerformance'],'initialGeometry':score['sharedInitialPointGeometry'],'admitted':score['offlineJointCaptureTrackingAdmissionPassed'],'gates':score['gates'],'matched':score['matchedFeasibleTransitions']}
 v={'tracking':t,'oracle':os,'model':ms,'clips':clips,'examples':examples,'oracleRows':orr,'modelRows':mr}
 (base/'preview-data.js').write_bytes(('window.ANCHOR22_DATA='+json.dumps(v,ensure_ascii=False,separators=(',',':'))+';\n').encode('utf8'));print('All actual source frames, shared geometry and point tests:',len(clips),sum(len(c['frames']) for c in clips),len(orr),len(mr),'examples',examples)
if __name__=='__main__':main()
