"""Post-lock descriptive metrics, never fed to actual model."""
import argparse,collections,hashlib,json
from pathlib import Path
from anchor_lab.score import distribution

def read(x):return json.loads(Path(x).read_bytes())
def sha(x):return hashlib.sha256(Path(x).read_bytes()).hexdigest()
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',required=True);a=p.parse_args();root=Path(a.root);s=read(root/'summary.json');l=read(root/'run-lock.json');assert sha(root/'run-lock.json')==s['actualRunLockSha256'];o={'schema':'diagram30-post-lock-matched-metrics-v1','scoreSha256':sha(root/'summary.json'),'actualDollarCostKnown':False,'allPaidOrFailedModelUsageKnown':False};paired=[];per=collections.defaultdict(lambda:collections.defaultdict(list));transport=[];revision=[];tokens={'direct_coordinates':collections.Counter(),'layered_contract':collections.Counter()}
 for pair in s['pairs']:
  two={q['mode']:q for q in s['rows'] if q['taskId']==pair['taskId']};d=two['direct_coordinates'];y=two['layered_contract'];paired.append({'taskId':pair['taskId'],'bothRubricPass':d['passed'] and y['passed'],'bothActualTrials':pair['bothActuallyExecuted'],'direct':{k:d.get(k) for k in ('passed','actualModelCalls','actualReportedTotalTokens','actualCallsWithTokenUsage','actualWorkWallMs','actualTotalWallMs','modelElapsedMs','verifiedEdits')},'layered':{k:y.get(k) for k in ('passed','actualModelCalls','actualReportedTotalTokens','actualCallsWithTokenUsage','actualWorkWallMs','actualTotalWallMs','modelElapsedMs','verifiedEdits')}})
 for row in l['trials']:
  if row['status']=='not_run':continue
  f=root/row['taskId']/row['mode']/'trial.json';assert sha(f)==row['trialSha256'];t=read(f);m=row['mode']
  for c in t['modelCalls']:
   r=c['response'];tokens[m]['actualCalls']+=1;tokens[m]['actualReasoningReturned']+=bool(r.get('reasoningReturned'));tokens[m]['actualReportedUsageCalls']+=bool(r.get('usage'))
   for k,v in (r.get('usage') or {}).items():
    if isinstance(v,int):tokens[m][k]+=v
    elif k=='completion_tokens_details' and isinstance(v,dict):tokens[m]['reasoning_tokens_details']+=v.get('reasoning_tokens',0)
   per[m]['actualModelWallMs'].append(r.get('elapsedMs',0))
   if r.get('finish')=='transport_error':transport.append({'taskId':row['taskId'],'mode':m,'errorType':r.get('errorType'),'httpStatus':r.get('httpStatus'),'elapsedMs':r.get('elapsedMs'),'usageKnown':bool(r.get('usage'))})
  for z in t.get('edits',[]):
   per[m]['allActualMoveAttemptWallMs'].append(z['actualElapsedMs'])
   if z.get('ok') and z.get('pointerDragSent'):
    per[m]['verifiedMoveEndToEndMs'].append(z['actualElapsedMs']);per[m]['currentScreenshotReceiptToPointerDownMs'].append((z['actualFirstInputNs']-z['before']['actualReceiptNs'])/1e6);per[m]['pointerDownToVerificationCompleteMs'].append((z['actualCompletedNs']-z['actualFirstInputNs'])/1e6);per[m]['freshRecognitionMs'].append(z['before']['actualObservationMs'])
  for ev in t.get('actualEventReceiptAndRevocations',[]):
   after=[z for z in t.get('edits',[]) if z.get('pointerDragSent') and z.get('actualFirstInputNs',0)>=ev['actualReceivedNs']];revision.append({'taskId':row['taskId'],'mode':m,'actualRuntimeVersionReactionMs':ev['actualReactionMs'],'userRevokedAll':ev['revoked'],'discardedOldBlockMoves':ev['discardedOldBlockMoves'],'postEventActualDrags':len(after),'actualEventToNextAuthorizedPointerMs':(after[0]['actualFirstInputNs']-ev['actualReceivedNs'])/1e6 if after else None})
 both=[p for p in paired if p['bothRubricPass']];bothdata={}
 for arm in ('direct','layered'):
  bothdata[arm]={k:sum(q[arm].get(k) or 0 for q in both) for k in ('actualModelCalls','actualReportedTotalTokens','actualWorkWallMs','actualTotalWallMs','modelElapsedMs','verifiedEdits','actualCallsWithTokenUsage')}
 o|={'pairsEveryFrozenTask':paired,'bothRubricPassedSubsetExplicit':{'n':len(both),'tasks':[p['taskId'] for p in both],'totals':bothdata},'perModeActualComponentTiming':{m:{k:distribution(v) for k,v in a.items()} for m,a in per.items()},'actualReportedUsage':{m:dict(c) for m,c in tokens.items()},'actualTransportFailures':transport,'actualAuthRevisionEvents':revision};f=root/'metrics.json';assert not f.exists();f.write_text(json.dumps(o,indent=2)+'\n',encoding='utf8');print('METRICS',sha(f),'matched',bothdata,'local',o['perModeActualComponentTiming'],'transport',transport,'revision',revision)
