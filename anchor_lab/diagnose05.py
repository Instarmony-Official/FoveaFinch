"""Post-lock diagnostic on matching truth and actual guarded proposals only."""
import argparse,json,collections
from pathlib import Path
from .data05 import ROOT,HASHES
from .data import digest
from .score import distribution,inside,iou

def run(pred_path,score_path,out_path):
 p=Path(pred_path);s=Path(score_path);pred=json.loads(p.read_text('utf8'));score=json.loads(s.read_text('utf8'));assert score['predictionsSha256']==digest(p)
 mp=ROOT/'docs/anchor/corpus05-manifest.json';assert digest(mp)==HASHES['manifest'];m=json.loads(mp.read_text('utf8'));receipt=[];source=[];ack=[]
 for c in m['clips']:
  a=c['frames'];receipt.extend((y['receiptMonotonicNs']-x['receiptMonotonicNs'])/1e6 for x,y in zip(a,a[1:]));source.extend((y['sourceTimestampSeconds']-x['sourceTimestampSeconds'])*1000 for x,y in zip(a,a[1:]));ack.extend((r['ack']['ackEndMonotonicNs']-r['receiptMonotonicNs'])/1e6 for r in a)
 methods={}
 for method in ('old_full_v3','roi_incremental'):
  clusters=[];old_precommit=[];active=0;estimate_positive=0;future_candidates=0;raw=[]
  for c,pr,sc in zip(m['clips'],pred['clips'],score['clips']):
   by={z['index']:z for z in pr['arms'][method]['rows']};ret=sc['retiredFromFrameIndex'];rt=c['frames'][ret]['relativeMs'] if ret is not None else None;errors=[]
   for i,z in by.items():
    if z['activeTrackingAttempt']:active+=1;estimate_positive+=z['estimate'] is not None
    cand=z['candidate'];future_candidates+=i>0 and cand is not None
    if cand and ret is not None and i>=ret:errors.append({'index':i,'sourceRelativeMs':z['sourceRelativeMs'],'decisionRelativeMs':z['decisionRelativeMs'],'box':cand['bbox'],'confidence':z['estimate']['confidence'],'policyReason':z['policyReason'],'receiptToDecisionMs':z['receiptToDecisionMs']})
    if cand and ret is not None and i<ret and z['decisionRelativeMs']>=rt:old_precommit.append({'id':c['id'],'index':i,'decisionRelativeMs':z['decisionRelativeMs'],'retirementSourceRelativeMs':rt})
   if errors:clusters.append({'id':c['id'],'title':c['title'],'retiredFromFrameIndex':ret,'retirementSourceRelativeMs':rt,'wrongCandidates':len(errors),'first':errors[0],'last':errors[-1],'confidence':distribution([e['confidence'] for e in errors]),'initialGeometry':sc['initialPointGeometry'],'rows':errors})
   for q in sc['arms'][method]['frames']:
    if not q['feasible']:continue
    z=by.get(q['index']);estimate=z.get('estimate') if z else None;b=estimate['box'] if estimate else None;gt=q['truthBbox'];ok=bool(b and (inside(((b[0]+b[2])/2,(b[1]+b[3])/2),gt) or iou(b,gt)>=.5));raw.append({'id':c['id'],'index':q['index'],'rawCorrect':ok,'usableCorrect':q['localizationSuccess'],'guardReason':z['guardReason'] if z else 'not_processed'})
  methods[method]={'retirementWrongClusters':clusters,'preRetirementFrameCandidateCommittedAfterRetirementReceipt':old_precommit,'activeAttempts':active,'estimatePositiveActiveAttempts':estimate_positive,'actualFutureScopedCandidates':future_candidates,'rawCorrectFeasible':sum(x['rawCorrect'] for x in raw),'usableCorrectFeasible':sum(x['usableCorrect'] for x in raw),'feasible':len(raw),'rawCheckpointRows':raw}
 matched_active=[];matched_correct=[]
 for pr,sc in zip(pred['clips'],score['clips']):
  old={r['index']:r for r in pr['arms']['old_full_v3']['rows']};new={r['index']:r for r in pr['arms']['roi_incremental']['rows']}
  for i,a in old.items():
   b=new.get(i)
   if a['activeTrackingAttempt'] and b and b['activeTrackingAttempt']:matched_active.append((a,b))
  for a,b in zip(sc['arms']['old_full_v3']['frames'],sc['arms']['roi_incremental']['frames']):
   assert a['index']==b['index']
   if a['localizationSuccess'] and b['localizationSuccess']:matched_correct.append((old[a['index']],new[b['index']]))
 def paired_distribution(rows):return {'n':len(rows),'oldReceiptMs':distribution([a['receiptToDecisionMs'] for a,b in rows]),'roiReceiptMs':distribution([b['receiptToDecisionMs'] for a,b in rows]),'oldRgbMs':distribution([a['availableRgbToDecisionMs'] for a,b in rows]),'roiRgbMs':distribution([b['availableRgbToDecisionMs'] for a,b in rows]),'pairedReceiptSavingMs':distribution([a['receiptToDecisionMs']-b['receiptToDecisionMs'] for a,b in rows])}
 matched={'bothActuallyActiveSameSourceFrame':paired_distribution(matched_active),'bothTimelyCorrectSameCheckpoint':paired_distribution(matched_correct)}
 o={'schema':'foveafinch-roi-postlock-v5','predictionsSha256':digest(p),'scoreSha256':digest(s),'scope':'Derived post-lock rows, no retune or new inference. Source receipt and source metadata not physical display latency.','allActualSourceReceiptGapMs':distribution(receipt),'allActualSourceTimestampGapMs':distribution(source),'allRealAckReceiptToAckEndMs':distribution(ack),'methods':methods,'matchedTiming':matched}
 out=Path(out_path);assert not out.exists();out.write_bytes((json.dumps(o,indent=2,ensure_ascii=False)+'\n').encode('utf8'))
 print('source actual receipt',o['allActualSourceReceiptGapMs'],'ACK p95',o['allRealAckReceiptToAckEndMs']['p95'])
 for method,v in methods.items(): print(method,'raw',v['rawCorrectFeasible'],'usable',v['usableCorrectFeasible'],'active',v['activeAttempts'],'future scoped',v['actualFutureScopedCandidates'],'clusters',[(x['id'],x['wrongCandidates'],x['first']['index'],x['last']['index'],x['confidence']) for x in v['retirementWrongClusters']],'older frames committed after retirement receipt',len(v['preRetirementFrameCandidateCommittedAfterRetirementReceipt']))
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('predictions');a.add_argument('score');a.add_argument('output');v=a.parse_args();run(v.predictions,v.score,v.output)
