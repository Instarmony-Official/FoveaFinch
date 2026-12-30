"""Build offline viewer from exact four-arm lock and genuinely observed source pairs."""
import json
from .vision_data01 import ROOT,DOC,read_source,digest
from .vision_heads01 import METHODS

def main():
    base=DOC/'vision-feature01-results';p=base/'summary.json';s=json.loads(p.read_text('utf8'));d=json.loads((base/'diagnostic.json').read_text('utf8'));assert d['scoreSha256']==digest(p);inputs,_=read_source();by={r['id']:r for r in inputs if r['split']=='heldout'};pred={}
    for m in METHODS:
        f=base/m/'predictions.json';assert digest(f)==s['results'][m]['predictionSha256'];pred[m]={r['id']:r for r in json.loads(f.read_text('utf8'))['frames']}
    truth={m:{r['id']:r for r in s['results'][m]['rows']} for m in METHODS};frames=[];examples={}
    for j,(id,r) in enumerate(by.items()):
        q={m:truth[m][id] for m in METHODS};base_r=q['raw_template'];arms={}
        for m in METHODS:
            a=q[m];x=pred[m][id];arms[m]={'timing':a['actualReceiptToAllDecisionsMs'],'proposalMs':a['actualProposalMs'],'featureTiming':a['featureTiming'],'guardMs':a['actualCandidateGuardMs'],'rawClassCorrect':a['rawTrueInstances'],'rawActivated':a['rawActivatedCount'],'rawFalse':a['rawFalseActivations'],'validFinal':a['validFinalInstances'],'wrongFinal':a['finalInvalidCandidateCount'],'candidates':[{'id':c['candidateId'],'box':c['proposalBox'],'point':c['point'],'source':c['source'],'score':c['score'],'threshold':c['threshold'],'activated':c['rawClassActive'],'rawCorrect':c['rawTruth']['legitimate'],'rawTruthReason':c['rawTruth']['reason'],'finalValid':c['finalValid'],'finalInvalid':c['finalInvalid'],'finalBox':c['virtualCandidate']['geometry'] if c['virtualCandidate'] else None,'finalPoint':c['virtualCandidate']['guard']['anchorPoint'] if c['virtualCandidate'] else None,'guardReason':c['guardReason'],'receiptToCandidateMs':c['receiptToCandidateMs']} for c in a['candidates']]}
        f={'id':id,'title':r['title'],'contextId':r['contextId'],'scope':r['visualScope'],'rule':r['visibleRule'],'path':r['current']['path'] if r['current'] else None,'previous':r['previous']['path'] if r['previous'] else None,'actualPairDeltaMs':r['actualPairDeltaMs'],'truth':base_r['truthInstances'],'clearInstances':base_r['clearInstances'],'proposalOracleInstances':base_r['proposalOracleInstances'],'arms':arms,'referencePixelOverlap':base_r['overlapsAnotherSplitCapture']};frames.append(f)
        if base_r['clearInstances'] and base_r['proposalOracleInstances']==0 and 'candidateMiss' not in examples:examples['candidateMiss']=j
        if base_r['clearInstances'] and q['08b_linear']['validFinalInstances'] and not q['raw_template']['validFinalInstances'] and 'smallGain' not in examples:examples['smallGain']=j
        if base_r['clearInstances'] and q['raw_template']['validFinalInstances'] and not q['08b_linear']['validFinalInstances'] and 'templateGain' not in examples:examples['templateGain']=j
        if any(a['finalInvalidCandidateCount'] for a in q.values()) and 'wrongFinal' not in examples:examples['wrongFinal']=j
        if any(a['rawFalseActivations'] for a in q.values()) and 'rawFalse' not in examples:examples['rawFalse']=j
        if any(a['actualReceiptToAllDecisionsMs'] and a['actualReceiptToAllDecisionsMs']>100 for a in q.values()) and 'overTime' not in examples:examples['overTime']=j
        if base_r['clearInstances'] and any(a['validFinalInstances']>0 for a in q.values()) and 'correct' not in examples:examples['correct']=j
    profiles={}
    for k in ('08b','2b'):
        q=json.loads((base/f'vision24-profile{k}.json').read_text('utf8'));profiles[k]={'metadata':q['model'],'warmDistributions':q['warmDistributions'],'first':q['coldOrFirstBatch']}
    result={k:{j:s['results'][k][j] for j in ('all','perTitle','gates','passed','trainingHeads','actualVisionForwards')} for k in METHODS};o={'frames':frames,'examples':examples,'results':result,'profiles':profiles,'pairedTiming':d['pairsVsRawTemplate'],'actualNativeInput':0,'anyOfflineClassGatePassed':s['anyOfflineClassGatePassed'],'actualSemanticAuthorizationHere':False}
    (base/'preview-data.js').write_bytes(('window.VISION24_DATA='+json.dumps(o,separators=(',',':'),ensure_ascii=False)+';\n').encode('utf8'));print('Actual source frames in viewer',len(frames),'four shared-candidate arms, examples',examples)
if __name__=='__main__':main()
