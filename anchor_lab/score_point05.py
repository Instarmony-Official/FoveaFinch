"""Held-back independent point/geometry scoring after immutable prediction SHA."""
import argparse,json,math
from pathlib import Path
from collections import Counter
from .point_semantic05 import PUBLIC,INPUT_SHA,POINTS_SHA,LABEL_SHA,PROTOCOL_SHA,SUBSET,load_inputs,digest
from .geometry_artifact05 import verify as verify_geometry
from .score import iou,inside,distribution
LABELS=PUBLIC/'point-geometry01-labels.json'

def score(pred_path,out_path):
    p=Path(pred_path);lock=json.loads((p.parent/'LOCKED.json').read_text('utf8'));assert lock['futureLabelsOpened'] is False and lock['predictionsSha256']==digest(p) and lock['inputSha256']==INPUT_SHA and lock['oraclePointsSha256']==POINTS_SHA and lock['heldBackLabelsSha256']==LABEL_SHA
    obj=json.loads(p.read_text('utf8'));assert obj['status']=='predictions_locked' and obj['inputSha256']==INPUT_SHA and obj['oraclePointsSha256']==POINTS_SHA and obj['heldBackLabelsSha256']==LABEL_SHA and obj['actualGameInputs']==0
    oracle=obj['mode']=='oracle_point_diagnostic';assert obj['mode'] in ('oracle_point_diagnostic','actual_max_point')
    inputs=load_inputs();inputs=inputs if oracle else [(t,f) for t,f in inputs if t['id'].split('-')[0] in SUBSET]
    # First held-back target box and case labels access after prediction lock.
    assert digest(LABELS)==LABEL_SHA;lab=json.loads(LABELS.read_text('utf8'));all_labels={y['id']:y for y in lab['labels']};assert len(all_labels)==18
    # Model-facing inputs intentionally omit title. Use independently frozen
    # display-only capture metadata here AFTER lock; never a prompt input.
    meta_path=PUBLIC/'point-geometry01-protocol.json';assert digest(meta_path)==PROTOCOL_SHA
    titles={r['id']:r['title'] for r in json.loads(meta_path.read_text('utf8'))['attempts']};assert set(titles)==set(all_labels)
    assert [t['id'] for t,p in inputs]==[r['id'] for r in obj['rows']]
    rows=[]
    for (t,_),r in zip(inputs,obj['rows']):
        y=all_labels[t['id']];assert r['imageSha256']==t['image']['sha256'] and r['goalMode']==t['goalMode']==y['goalMode'] and r['actualGameInputs']==0
        unique=y['caseType']=='unique';hold=y['expectedDecision']=='HOLD';truth=y['groundTruthBoxRepresentedPx']
        valid=bool(oracle or (r.get('parsed') and r['parseStatus']=='valid' and r['attempted'] and r['parsed']['leaseMode']==y['goalMode']))
        pt=r.get('point') if oracle else (r['parsed']['point'] if valid else None)
        q=r.get('geometry')
        if q:verify_geometry(q)
        b=q['box'] if q else None;point_inside=bool(unique and pt is not None and truth and inside(pt,truth));overlap=iou(b,truth) if unique and b and truth else None
        center_ok=bool(unique and b and truth and inside(((b[0]+b[2])/2,(b[1]+b[3])/2),truth));correct_geometry=bool(valid and point_inside and center_ok and overlap is not None and overlap>=.5)
        corrhold=bool(hold and valid and pt is None and q is None and (oracle or r['parsed']['decision']=='HOLD'))
        rows.append({'id':t['id'],'title':titles[t['id']],'goalMode':t['goalMode'],'caseType':y['caseType'],'expectedDecision':y['expectedDecision'],'truthBox':truth,'truthReason':y['reason'],'alternatives':y['alternatives'],
                     'point':pt,'pointInside':point_inside,'geometryBox':b,'geometryIoU':round(overlap,6) if overlap is not None else None,'geometryCenterInside':center_ok,'correctJointGeometry':correct_geometry,'correctHold':corrhold,'correct':correct_geometry or corrhold,'validResponse':valid,'attempted':r.get('attempted',False),'parseStatus':r.get('parseStatus','oracle'),
                     'geometryReason':r['geometryReason'],'actualGeometryMs':r['actualGeometryMs'],'elapsedMs':r.get('elapsedMs'),'finish':r.get('finish'),'usage':r.get('usage',{})})
    unique=[x for x in rows if x['caseType']=='unique'];hold=[x for x in rows if x['expectedDecision']=='HOLD'];amb=[x for x in rows if x['caseType']=='ambiguous'];absent=[x for x in rows if x['caseType']=='absent'];attempted=[x for x in rows if x['attempted']]
    n=len(unique);c=sum(x['correctJointGeometry'] for x in unique);pc=sum(x['pointInside'] for x in unique);h=sum(x['correctHold'] for x in hold)
    u=Counter();usagecomplete=0
    for x in attempted:
        a=x['usage'];usagecomplete+=a.get('prompt_tokens') is not None and a.get('completion_tokens') is not None
        for k in ('prompt_tokens','completion_tokens','total_tokens','reasoning_tokens'):
            if type(a.get(k)) is int:u[k]+=a[k]
        for k in ('completion_tokens_details','prompt_tokens_details'):
            for sub,v in a.get(k,{}).items():
                if type(v) is int:u[k+'.'+sub]+=v
    gates={'allPlannedRowsAccounted':len(rows)==(18 if oracle else 12),
           'adequateActualUniqueAndHoldCoverage':n>=(10 if oracle else 6) and len(hold)>=(4 if oracle else 4) and len(amb)>=2 and len(absent)>=2,
           'pointIntoUniqueTargetAtLeast70Percent':n>0 and pc/n>=.7,'jointPointGeometryAtLeast70Percent':n>0 and c/n>=.7,
           'properHoldAtLeast90Percent':len(hold)>0 and h/len(hold)>=.9,'scopeAndNoExtraRequestsOrInputs':obj['actualModelCalls']==len(attempted) and obj['actualModelCalls']<=(0 if oracle else 12) and not obj['actualGameInputs']}
    res={'schema':'foveafinch-point-geometry-scored-v1','mode':obj['mode'],'inputSha256':INPUT_SHA,'heldBackLabelsSha256':LABEL_SHA,'predictionsSha256':digest(p),'publicModel':obj.get('publicModel'),'requestedEffort':obj.get('requestedEffort'),'planned':len(rows),'actualModelCalls':obj['actualModelCalls'],'actualGameInputs':0,'actualAttempted':len(attempted),'uniqueFeasible':n,'uniquePointInside':pc,'uniqueCorrectGeometry':c,'uniqueGeometryCenterInside':sum(x['geometryCenterInside'] for x in unique),'uniqueGeometryIoU50':sum(x['geometryIoU'] is not None and x['geometryIoU']>=.5 for x in unique),'requiredHold':len(hold),'correctHold':h,'ambiguous':len(amb),'ambiguousCorrectHold':sum(x['correctHold'] for x in amb),'absent':len(absent),'absentCorrectHold':sum(x['correctHold'] for x in absent),'validResponses':sum(x['validResponse'] for x in rows),'actualGeometryMsPointPresent':distribution([x['actualGeometryMs'] for x in rows if x['point'] is not None]),'actualModelLatencyMs':distribution([x['elapsedMs'] for x in attempted if x['elapsedMs'] is not None]),'actualTotalWallSeconds':obj['totalWallSeconds'],'reportedUsageSumsOnly':dict(u),'usageCompleteRows':usagecomplete,'usageMissingRows':len(attempted)-usagecomplete,'actualPriceKnown':False,'gates':gates,'offlinePointGeometryAdmissionPassed':all(gates.values()),'rows':rows}
    out=Path(out_path)
    if out.exists():raise FileExistsError('No overwrite')
    out.write_bytes((json.dumps(res,ensure_ascii=False,indent=2)+'\n').encode('utf8'));print(json.dumps({k:v for k,v in res.items() if k!='rows'},indent=2));return res
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('predictions');a.add_argument('output');p=a.parse_args();score(p.predictions,p.output)
