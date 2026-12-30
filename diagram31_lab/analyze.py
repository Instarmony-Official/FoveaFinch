"""After-lock descriptive real timings, tokens, physical mutations and API overlap."""
from pathlib import Path
import argparse,json,hashlib,statistics
from anchor_lab.score import distribution

def read(p):return json.loads(Path(p).read_bytes())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,o):Path(p).write_text(json.dumps(o,indent=2,ensure_ascii=False,allow_nan=False)+'\n','utf8')
def analyze(root):
    root=Path(root);lock=read(root/'run-lock.json');score=read(root/'score.json');assert score['lockSha256']==sha(root/'run-lock.json');scores={(x['taskId'],x['mode']):x for x in score['trials']};rows=[]
    for row in lock['trials']:
        task,mode=row['taskId'],row['mode'];s=scores[(task,mode)]
        r={'taskId':task,'mode':mode,'status':row['status'],'strictPass':s['pass'],'nativeArtifact':s['availableNativeArtifact'],'failureReasons':s['failureReasons'],'actualModelCalls':0,'knownUsageCalls':0,'reportedTotalTokens':0,'verifiedOperations':0,'actualPhysicalOperationsStarted':0,'actualWorkWallMs':None,'actualTotalWallMs':None,'actualModelWallMs':0,'actualFirstInputFromTrialMs':None,'successfulOverlapOperations':0,'overlapMs':0.,'actualVerifiedEditMs':[],'observationToGuardMs':[],'actualRevisionToMutationMs':[],'actualTransportFailures':[]}
        if row['status']!='not_run':
            p=root/task/mode/'trial.json';assert sha(p)==row['trialSha256'];t=read(p);r.update(actualModelCalls=t['actualApiCalls'],knownUsageCalls=sum(isinstance(c['response'].get('usage',{}).get('total_tokens'),int) for c in t['modelCalls']),reportedTotalTokens=sum(c['response'].get('usage',{}).get('total_tokens',0) for c in t['modelCalls']),verifiedOperations=t.get('verifiedEdits',0),actualPhysicalOperationsStarted=t.get('actualPhysicalOperationsStarted',0),actualUndoKeys=t.get('actualUndoKeys',0),actualWorkWallMs=t.get('actualWorkWallMs'),actualTotalWallMs=t.get('actualTotalWallMs'),actualModelWallMs=sum(c['response'].get('elapsedMs',0) for c in t['modelCalls']),actualFirstInputFromTrialMs=t.get('actualFirstInputFromTrialMs'),successfulOverlapOperations=sum(x['verified'] and x['actualWallOverlapMs']>0 and x['actualFirstInputDuringRequest'] for x in t['concurrentWork']),overlapMs=sum(x['actualWallOverlapMs'] for x in t['concurrentWork'] if x['verified']),actualVerifiedEditMs=[z['actualElapsedMs'] for z in t['edits'] if z['ok']],observationToGuardMs=[(z['guardReadyNs']-z['before']['actualReceiptNs'])/1e6 for z in t['edits'] if z.get('guardReadyNs') and z.get('before')],actualTransportFailures=[{k:c['response'].get(k) for k in ('elapsedMs','errorType','httpStatus')} for c in t['modelCalls'] if c['response']['finish']=='transport_error'])
            for ev in t['actualEventReceiptAndRevocations']:
                after=[z['actualFirstInputNs'] for z in t['edits'] if z.get('ok') and z.get('actualFirstInputNs',0)>=ev['actualReceivedNs']]
                r['actualRevisionToMutationMs'].append({'actualFirstLegalMutationMs':(min(after)-ev['actualReceivedNs'])/1e6 if after else None,'runtimeInvalidationMs':ev['actualReactionMs'],'revoked':ev['revoked'],'actualVerifiedMutationsAfterEvent':len(after),'stablePriorActualModelActionsReticketed':len(ev.get('stablePriorActualModelActionsReticketed',[]))})
            r['actualReason']=t.get('reason',t.get('failureReason',t.get('failureType')))
            r['actualUncutVideo']=t.get('actualUncutVideo')
        rows.append(r)
    modes={}
    for m in ('direct_coordinates','layered_contract'):
        rr=[x for x in rows if x['mode']==m]
        modes[m]={'planned':len(rr),'actualTrials':sum(x['status']!='not_run' for x in rr),'nativeArtifacts':sum(x['nativeArtifact'] for x in rr),'strictPasses':sum(x['strictPass'] for x in rr),'actualModelCalls':sum(x['actualModelCalls'] for x in rr),'knownUsageCalls':sum(x['knownUsageCalls'] for x in rr),'reportedTotalTokens':sum(x['reportedTotalTokens'] for x in rr),'actualVerifiedOperations':sum(x['verifiedOperations'] for x in rr),'actualStartedOperations':sum(x['actualPhysicalOperationsStarted'] for x in rr),'actualUndoKeys':sum(x.get('actualUndoKeys',0) for x in rr),'trueOverlapVerifiedOperations':sum(x['successfulOverlapOperations'] for x in rr),'trueVerifiedOverlapMs':sum(x['overlapMs'] for x in rr),'actualWorkWallMs':sum(x['actualWorkWallMs'] or 0 for x in rr),'actualTotalWallMs':sum(x['actualTotalWallMs'] or 0 for x in rr),'observedVerifiedEditWallMs':distribution([a for x in rr for a in x['actualVerifiedEditMs']]),'observedPixelReceiptToGuardMs':distribution([a for x in rr for a in x['observationToGuardMs']])}
    pairs=[]
    for task in dict.fromkeys(x['taskId'] for x in rows):
        two={r['mode']:r for r in rows if r['taskId']==task}
        pairs.append({'taskId':task,'bothStrictPass':all(r['strictPass'] for r in two.values()),'bothCompleted':all(r['status']=='completed_trial' for r in two.values()),'direct':two['direct_coordinates'],'layered':two['layered_contract']})
    subset=[x for x in pairs if x['bothStrictPass']]
    return {'schema':'diagram31-descriptive-actual-postlock-metrics','scoreSha256':sha(root/'score.json'),'runLockSha256':sha(root/'run-lock.json'),'actualDollarCostsKnown':False,'noInternalModelInferenceTrace':True,'allPlannedTrialMetrics':rows,'modes':modes,'pairs':pairs,'bothStrictPassSubset':{'n':len(subset),'taskIds':[x['taskId'] for x in subset],'totals':{m:{k:sum(x[m][k] or 0 for x in subset) for k in ('reportedTotalTokens','knownUsageCalls','actualModelCalls','actualWorkWallMs','actualTotalWallMs','verifiedOperations')} for m in ('direct','layered')}}}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',required=True);a=p.parse_args();rt=Path(a.root);assert not (rt/'metrics.json').exists();x=analyze(rt);write(rt/'metrics.json',x);print(json.dumps(x['modes'],indent=2),flush=True)
