"""Separate held-back semantic ground-truth scoring after one real inference lock."""
import argparse,json,math
from pathlib import Path
from collections import Counter
from .semantic01 import INPUT_SHA,LABEL_SHA,ROOT,PUBLIC,digest,load_inputs
from .score import inside,iou,distribution
LABELS=PUBLIC/'semantic01-labels.json'
def score(pred_path,out_path):
    p=Path(pred_path);lock=json.loads((p.parent/'LOCKED.json').read_text('utf8'))
    assert lock['futureLabelsOpened'] is False and lock['predictionsSha256']==digest(p) and lock['inputSha256']==INPUT_SHA and lock['heldBackLabelsSha256']==LABEL_SHA
    obj=json.loads(p.read_text('utf8'));assert obj['status']=='predictions_locked' and obj['inputSha256']==INPUT_SHA and obj['heldBackLabelsSha256']==LABEL_SHA and obj['actualGameInputs']==0 and obj['actualModelCalls']<=12
    inputs=load_inputs()
    # First access to held-back labels following independent hash lock.
    assert digest(LABELS)==LABEL_SHA;lab=json.loads(LABELS.read_text('utf8'))
    assert lab['frozenBeforeInference'] and lab['modelInputsSHA256']==INPUT_SHA
    assert [t['id'] for t,p in inputs]==[r['id'] for r in obj['rows']]==[t['id'] for t in lab['labels']]
    rows=[]
    for (t,_),r,y in zip(inputs,obj['rows'],lab['labels']):
        assert r['imageSha256']==t['image']['sha256'] and r['goalMode']==t['goalMode']==y['goalMode'] and not r['actualInputs']
        q=r.get('parsed');target=y['groundTruthBoxRepresentedPx'];unique=y['caseType']=='unique';hold=y['expectedDecision']=='HOLD'
        valid=bool(q and q['leaseMode']==y['goalMode'] and r['parseStatus']=='valid' and r['attempted'])
        pred_box=q['bbox'] if valid and q['decision']=='ANCHOR' else None
        overlap=iou(pred_box,target) if unique and pred_box and target else None
        center_inside=bool(unique and pred_box and target and inside(((pred_box[0]+pred_box[2])/2,(pred_box[1]+pred_box[3])/2),target))
        correct_anchor=bool(center_inside and overlap is not None and overlap>=.5);correct_hold=bool(hold and valid and q['decision']=='HOLD' and q['bbox'] is None)
        rows.append({'id':t['id'],'title':t['title'],'goalMode':t['goalMode'],'caseType':y['caseType'],'expectedDecision':y['expectedDecision'],'groundTruthBox':target,
                     'truthReason':y['reason'],'alternatives':y['alternatives'],'validResponse':valid,'attempted':r['attempted'],'prediction':q if valid else None,'parseStatus':r['parseStatus'],
                     'centerInside':center_inside,'iou':round(overlap,5) if overlap is not None else None,'correctAnchor':correct_anchor,'correctHold':correct_hold,'correct':correct_anchor or correct_hold,
                     'elapsedMs':r.get('elapsedMs'),'finish':r.get('finish'),'httpStatus':r.get('httpStatus'),'usage':r.get('usage',{}),'reasoningReturned':r.get('reasoningReturned',False)})
    unique=[r for r in rows if r['caseType']=='unique'];holds=[r for r in rows if r['expectedDecision']=='HOLD'];amb=[r for r in rows if r['caseType']=='ambiguous'];absent=[r for r in rows if r['caseType']=='absent'];attempted=[r for r in rows if r['attempted']]
    a=sum(r['correctAnchor'] for r in unique);h=sum(r['correctHold'] for r in holds)
    u=Counter();urows=0
    for r in attempted:
        usage=r['usage']
        if usage.get('prompt_tokens') is not None and usage.get('completion_tokens') is not None:urows+=1
        for k in ('prompt_tokens','completion_tokens','total_tokens','reasoning_tokens'):
            if type(usage.get(k)) is int:u[k]+=usage[k]
        for k in ('completion_tokens_details','prompt_tokens_details'):
            for sub,v in usage.get(k,{}).items():
                if type(v) is int:u[k+'.'+sub]+=v
    gates={'all12PlannedRowsAccounted':len(rows)==12 and len(unique)==8 and len(amb)==2 and len(absent)==2,
      'uniqueFeasibleCorrectAnchorAtLeast70Percent':len(unique)>0 and a/len(unique)>=.7,
      'absenceAmbiguityHoldsAtLeast90Percent':len(holds)>0 and h/len(holds)>=.9,
      'realScopeAndNoExtraRequestsOrInputs':obj['actualModelCalls']==len(attempted)<=12 and not obj['actualGameInputs']}
    res={'schema':'foveafinch-semantic-anchor-scored-v1','inputSha256':INPUT_SHA,'heldBackLabelsSha256':LABEL_SHA,'predictionsSha256':digest(p),'publicModel':obj['publicModel'],'requestedEffort':obj['requestedEffort'],'actualModelCalls':obj['actualModelCalls'],'actualGameInputs':0,'uniqueCorrect':a,'uniqueFeasible':len(unique),'uniqueCenterInside':sum(r['centerInside'] for r in unique),'uniqueIoU50':sum(r['iou'] is not None and r['iou']>=.5 for r in unique),'requiredCorrectHolds':h,'requiredHolds':len(holds),'ambiguousCorrectHolds':sum(r['correctHold'] for r in amb),'ambiguous':len(amb),'absentCorrectHolds':sum(r['correctHold'] for r in absent),'absent':len(absent),'validResponseCount':sum(r['validResponse'] for r in rows),'totalCorrect':sum(r['correct'] for r in rows),'planned':len(rows),'actualAttempted':len(attempted),'actualLatencyMs':distribution([r['elapsedMs'] for r in attempted if r['elapsedMs'] is not None]),'actualTotalWallSeconds':obj['totalWallSeconds'],'usageCompletePromptAndCompletionRows':urows,'usageMissingRows':len(attempted)-urows,'reportedUsageSumsOnly':dict(u),'actualPriceKnown':False,'gates':gates,'offlineSemanticInitialAnchorPassed':all(gates.values()),'rows':rows}
    out=Path(out_path)
    if out.exists():raise FileExistsError('No overwrite')
    out.write_bytes((json.dumps(res,indent=2,ensure_ascii=False)+'\n').encode('utf8'))
    print(json.dumps({k:v for k,v in res.items() if k!='rows'},indent=2));return res
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('predictions');p.add_argument('output');a=p.parse_args();score(a.predictions,a.output)
