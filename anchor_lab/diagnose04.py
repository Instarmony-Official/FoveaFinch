"""Post-lock diagnostic: raw uncommitted box accuracy and active processing cost.
Does not change the prospective gate, authorize stale outputs, or rerun policy.
"""
import argparse,json
from pathlib import Path
from collections import Counter
from .data import digest
from .score import iou,inside,distribution
from .data04 import ROOT,HASHES

def main(pred_path,score_path,out_path):
    p=Path(pred_path);s=Path(score_path);pred=json.loads(p.read_text('utf8'));score=json.loads(s.read_text('utf8'));assert score['predictionsSha256']==digest(p)
    mp=ROOT/'docs/anchor/corpus04-manifest.json';assert digest(mp)==HASHES['manifest'];m=json.loads(mp.read_text('utf8'))
    sr=[];sg=[];ack=[];by_method={};raw_cases={}
    for c in m['clips']:
        arr=c['frames'];sr.extend((b['receiptMonotonicNs']-a['receiptMonotonicNs'])/1e6 for a,b in zip(arr,arr[1:]));sg.extend((b['sourceTimestampSeconds']-a['sourceTimestampSeconds'])*1000 for a,b in zip(arr,arr[1:]));ack.extend((f['ack']['ackEndMonotonicNs']-f['receiptMonotonicNs'])/1e6 for f in arr)
    for method in ('full_rate','sample_5hz'):
        cases=[];attempted=[];raw_correct_rows=[];future_candidates=[];timing_retired=[];dropped_holds=[];actual_initial=[]
        for c,sc,mc in zip(pred['clips'],score['clips'],m['clips']):
            rows=c['arms'][method]['rows'];by={r['index']:r for r in rows};ret=sc['retiredFromFrameIndex'];rt=mc['frames'][ret]['relativeMs'] if ret is not None else None
            for r in rows:
                if r['index']==0:actual_initial.append(r)
                elif r['estimate'] is not None:attempted.append(r)
                if r['index']>0 and r['candidate'] is not None:
                    future_candidates.append({'id':c['id'],'index':r['index'],'guardReason':r['guardReason'],'sourceRelativeMs':r['sourceRelativeMs'],'decisionRelativeMs':r['decisionRelativeMs'],'knownRetirementRelativeMs':rt,'receiptToDecisionMs':r['receiptToDecisionMs']})
                    if rt is not None and r['decisionRelativeMs']>=rt and r['index']<ret:timing_retired.append({'id':c['id'],'index':r['index'],'decisionRelativeMs':r['decisionRelativeMs'],'knownRetirementRelativeMs':rt})
            for z in sc['arms'][method]['frames']:
                r=by.get(z['index'])
                if z['holdRequired'] and not r:dropped_holds.append({'id':c['id'],'index':z['index'],'truthLifecycle':z['truthLifecycle']})
                if not z['feasible']:continue
                est=r.get('estimate') if r else None;box=est['box'] if est else None;gt=z['truthBbox'];ok=bool(box and (inside(((box[0]+box[2])/2,(box[1]+box[3])/2),gt) or iou(box,gt)>=.5))
                cases.append({'id':c['id'],'index':z['index'],'rawCorrect':ok,'estimatePresent':bool(box),'validCandidateCorrect':z['localizationSuccess'],'policyReason':r['policyReason'] if r else 'checkpoint_missing_consumer','guardReason':r['guardReason'] if r else 'checkpoint_missing_consumer','receiptToDecisionMs':r['receiptToDecisionMs'] if r else None})
                if ok:raw_correct_rows.append(r)
        raw_cases[method]=cases
        by_method[method]={'rawUncommittedCorrect':sum(x['rawCorrect'] for x in cases),'feasibleCheckpoints':len(cases),'rawEstimateCoverage':sum(x['estimatePresent'] for x in cases),
            'guardReasonForCorrectUncommittedEstimates':dict(Counter(x['guardReason'] for x in cases if x['rawCorrect'])),'correctRawReceiptToDecisionMs':distribution([r['receiptToDecisionMs'] for r in raw_correct_rows]),'correctRawRgbToDecisionMs':distribution([r['availableRgbToDecisionMs'] for r in raw_correct_rows]),
            'allFutureEstimatePositiveFrames':len(attempted),'estimatePositiveReceiptToDecisionMs':distribution([r['receiptToDecisionMs'] for r in attempted]),'estimatePositiveRgbToDecisionMs':distribution([r['availableRgbToDecisionMs'] for r in attempted]),
            'initialRgbToDecisionMs':distribution([r['availableRgbToDecisionMs'] for r in actual_initial]),'futureActualScopedCandidatesOutsideInitial':len(future_candidates),'allFutureCandidates':future_candidates,'candidatesFromPreRetirementFrameCommittedAfterRetirementReceipt':timing_retired,'requiredHoldCheckpointsDroppedByConsumer':dropped_holds,'rawCases':cases}
    pair={'both':0,'only5Hz':0,'onlyFull':0,'neither':0}
    for a,b in zip(raw_cases['sample_5hz'],raw_cases['full_rate']):
        assert (a['id'],a['index'])==(b['id'],b['index']);pair['both' if a['rawCorrect'] and b['rawCorrect'] else 'only5Hz' if a['rawCorrect'] else 'onlyFull' if b['rawCorrect'] else 'neither']+=1
    obj={'schema':'foveafinch-compositor-postlock-diagnostic-v1','predictionsSha256':digest(p),'scoringSha256':digest(s),'scope':'Analysis of existing uncommitted tracker estimate boxes, not accepted virtual candidates or real control. No gate changes, no rerun.','allSourceReceiptGapMs':distribution(sr),'allActualSourceTimestampGapMs':distribution(sg),'allRealAckReceiptToAckEndMs':distribution(ack),'rawMatchedCheckpointTransitions':pair,'methods':by_method}
    out=Path(out_path)
    if out.exists():raise FileExistsError('No overwrite')
    out.write_bytes((json.dumps(obj,ensure_ascii=False,indent=2)+'\n').encode('utf8'))
    print('Source actual receipt gap',obj['allSourceReceiptGapMs'],'source timestamp gap',obj['allActualSourceTimestampGapMs'],'ACK receipt→end',obj['allRealAckReceiptToAckEndMs'],'raw paired',pair)
    for k,v in by_method.items():print(k,v['rawUncommittedCorrect'],v['feasibleCheckpoints'],'uncommitted raw estimate positive RGB p95',v['estimatePositiveRgbToDecisionMs'].get('p95'),'all future usable candidates',v['futureActualScopedCandidatesOutsideInitial'],'dropped holds',len(v['requiredHoldCheckpointsDroppedByConsumer']))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('predictions');p.add_argument('score');p.add_argument('output');a=p.parse_args();main(a.predictions,a.score,a.output)
