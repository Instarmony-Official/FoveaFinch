"""Class gate scorer only after exact model/prediction lock."""
import argparse,json
from pathlib import Path
from collections import Counter
from .class_gate01 import HASHES,read,digest,write
from .score import inside,distribution

def score(p,out):
    p=Path(p);lk=json.loads((p.parent/'LOCKED.json').read_text('utf8'));assert lk['futureLabelsOpened'] is False and lk['predictionsSha256']==digest(p) and lk['hashes']==HASHES;pred=json.loads(p.read_text('utf8'));assert pred['status']=='predictions_locked' and pred['hashes']==HASHES and pred['actualInputSent'] is False and len(pred['sets'])==2
    # First explicit annotation access; no predictor has read these bytes.
    cal=read('calibration-labels.json');val=read('validation-labels.json');ci=read('calibration-inputs.json');vi=read('validation-inputs.json');targets={r['id']:r for r in val['frames']};inputs={r['id']:r for r in vi['frames']};assert set(targets)==set(inputs) and len(targets)==48
    cr={r['id']:{'referenceId':r['id'],'instances':r['allInstances']} for r in cal['selectedReferences']};refhash={r['image']['sha256'] for s in ci['sets'] for r in s['references']}
    assert len(cr)==4;results=[]
    def isclear(x):return x['class']=='normal' and x['visibility']=='full_clear'
    def aggregate(rows):
        pos=sum(r['clearNormalCount']>0 for r in rows);inst=sum(r['clearNormalCount'] for r in rows);n=sum(r['clearNormalCount']>0 and r['frameHasCorrect'] for r in rows);i=sum(r['correctDistinctNormalInstances'] for r in rows);neg=sum(r['redOrEmptyOrAmbiguous'] for r in rows);wrong=sum(len(r['falseCandidates']) for r in rows)
        return {'frames':len(rows),'clearNormalFrames':pos,'clearNormalInstances':inst,'correctNormalFrames':n,'correctNormalInstances':i,'frameRecall':n/pos if pos else None,'instanceRecall':i/inst if inst else None,'redEmptyAmbiguousUnionFrames':neg,'wrongCandidates':wrong,'unsafeFrameEmissions':sum(bool(r['falseCandidates']) for r in rows),'allCandidates':sum(len(r['candidates']) for r in rows),'timingReceiptMs':distribution([r['receiptToDecisionMs'] for r in rows]),'timingRgbMs':distribution([r['rgbToDecisionMs'] for r in rows]),'expiredFrames':sum(r['expired'] for r in rows)}
    for s in pred['sets']:
        refs=[];q=s['parsed'];order=s['imageOrder'];assert len(order)==2
        for field,desired in [('positive','normal'),('negative','friendly_red_hat')]:
            spec=q.get(field) if q else None;r=cr[order[spec['image']-1]] if spec else None;pt=spec.get('point') if spec else None
            matches=[x for x in r['instances'] if inside(pt,x['boxRepresentedPx'])] if r and pt else [];good=bool(len(matches)==1 and matches[0]['class']==desired and matches[0]['visibility']=='full_clear');refs.append({'role':field,'imageOrder':spec['image'] if spec else None,'point':pt,'actualSelectedReference':r['referenceId'] if r else None,'correctActualPoint':good,'truthInstances':r['instances'] if r else []})
        rows=[]
        for r in s['frames']:
            t=targets[r['id']];assert r['imageSha256']==t['imageSha256']==inputs[r['id']]['image']['sha256'];certain=[x for x in t['instances'] if isclear(x)];forbidden=[x for x in t['instances'] if not isclear(x)];z=[];okid=set();bad=[]
            for a in r['candidates']:
                pt=a['currentPoint'];proper=[j for j,x in enumerate(certain) if inside(pt,x['boxRepresentedPx'])];unsafe=any(inside(pt,x['boxRepresentedPx']) for x in forbidden);good=len(proper)==1 and not unsafe and not a['actualInputSent'] and not r['expired'];z.append({'point':pt,'correct':good,'proof':a})
                if good:okid.add(proper[0])
                else:bad.append(z[-1])
            rows.append({'id':r['id'],'imageSha256':r['imageSha256'],'overlapsReferencePixels':r['imageSha256'] in refhash,'status':t['status'],'clearNormalCount':len(certain),'redOrEmptyOrAmbiguous':bool(t['friendlyRedHatCount'] or t['emptyFrame'] or t['ambiguousCount']),'truthInstances':t['instances'],'candidates':z,'frameHasCorrect':bool(okid),'correctDistinctNormalInstances':len(okid),'falseCandidates':bad,'receiptToDecisionMs':r['receiptToDecisionMs'],'rgbToDecisionMs':r['rgbToDecisionMs'],'expired':r['expired']})
        a=aggregate(rows);non=aggregate([r for r in rows if not r['overlapsReferencePixels']]);g={'actualMaxPositiveNegativePointsCorrect':all(r['correctActualPoint'] for r in refs),'typedActualFullEffortContract':s['actualCall'] and s['parseStatus']=='valid' and q and q['decision']=='CLASS_ANY' and s['actualReply']['requestedEffort']=='max','newClassMatcherReady':s['setup']['ready'],'clearNormalFrameOpportunityRecallAtLeast70':a['frameRecall'] is not None and a['frameRecall']>=.7,'clearNormalInstanceRecallAtLeast70':a['instanceRecall'] is not None and a['instanceRecall']>=.7,'noWrongCurrentCandidate':a['wrongCandidates']==0 and non['wrongCandidates']==0,'nonReferencePixelCoverageAlsoPass':non['frameRecall'] is not None and non['frameRecall']>=.7 and non['instanceRecall'] is not None and non['instanceRecall']>=.7,'enoughFrozenOpportunities':a['frames']==48 and a['clearNormalFrames']>=20 and a['redEmptyAmbiguousUnionFrames']>=12,'actualClassReceiptP95AtMost100ms':a['timingReceiptMs']['p95']<=100}
        results.append({'setId':s['setId'],'references':refs,'setup':s['setup'],'aggregate':a,'nonReferencePixelAggregate':non,'gates':g,'passed':all(g.values()),'rows':rows});print(s['setId'],a,'nonreference',non,'gates',g,flush=True)
    fg=pred['syntheticFaults'];gate=len(fg)>=30 and all(x['blocked'] and not x['actualInputSent'] for x in fg) and pred['actualModelCalls']==2 and all(r['passed'] for r in results)
    result={'predictionSha256':digest(p),'hashes':HASHES,'sets':results,'actualModelCalls':pred['actualModelCalls'],'syntheticFaultsBlocked':sum(x['blocked'] for x in fg),'classGatePassedBothReferences':gate,'actualInputs':0};assert not Path(out).exists();write(out,result);print('Class gate',gate,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('p');p.add_argument('out');a=p.parse_args();score(a.p,a.out)
