"""Separate post-lock independent picture-label quality audit. Never changes gate.
Same exact locked candidate points and clear-instance rules; no new predictions.
"""
import argparse,json
from pathlib import Path
from .class_gate01 import read,digest,write
from .score import inside

def score(pred_path,canonical_path,audit_path,expected_hash,out):
    p=Path(pred_path);c=Path(canonical_path);a=Path(audit_path);assert digest(a)==expected_hash;lock=json.loads((p.parent/'LOCKED.json').read_text('utf8'));assert lock['predictionsSha256']==digest(p) and lock['futureLabelsOpened'] is False;pred=json.loads(p.read_text('utf8'));canonical=json.loads(c.read_text('utf8'));assert canonical['predictionSha256']==digest(p);assert canonical['classGatePassedBothReferences'] is False
    # Predictions and old labels unchanged; the second author worked solely
    # from exact RGB input images, separately after the prediction lock.
    audit=json.loads(a.read_text('utf8'));old=read('validation-labels.json');inp=read('validation-inputs.json');oldby={r['id']:r for r in old['frames']};inby={r['id']:r for r in inp['frames']}
    def normalized(r):return r|{'instances':[{'class':x['classLabel'],'visibility':x['visibility'],'boxRepresentedPx':x['bbox'],'auditInstanceId':x['instanceId'],'auditReason':x['reason']} for x in r['instances']]}
    newby={r['id']:normalized(r) for r in audit['frames']};assert set(oldby)==set(inby)==set(newby) and len(newby)==48
    def clear(r):return [x for x in r['instances'] if x['class']=='normal' and x['visibility']=='full_clear']
    def sig(r):return sorted((x['class'],x['visibility'],tuple(x['boxRepresentedPx'])) for x in r['instances'])
    def cls_sig(r):return sorted((x['class'],x['visibility']) for x in r['instances'])
    def status(r):return {'clearNormalCount':len(clear(r)),'ordinaryInstances':sum(x['class']=='normal' for x in r['instances']),'friendlyInstances':sum(x['class']=='friendly_red_hat' for x in r['instances']),'ambiguousInstances':sum(x['class']=='ambiguous' for x in r['instances']),'empty':not r['instances']}
    label_disagreements=[]
    for i,r in newby.items():
        assert r['imageSha256']==inby[i]['image']['sha256']==oldby[i]['imageSha256']
        a0,a1=oldby[i],r
        if cls_sig(a0)!=cls_sig(a1) or status(a0)!=status(a1):label_disagreements.append({'id':i,'imageSha256':r['imageSha256'],'old':status(a0),'audit':status(a1),'oldInstances':a0['instances'],'auditInstances':a1['instances']})
    sets=[];refhash={r['image']['sha256'] for s in read('calibration-inputs.json')['sets'] for r in s['references']}
    refrows={r['id']:normalized(r) for r in audit.get('referenceRows',[])};assert len(refrows)==4
    for u,v in zip(pred['sets'],canonical['sets']):
        rows=[];refs=[]
        for q in v['references']:
            r=refrows.get(q['actualSelectedReference']);pt=q['point'];desired='normal' if q['role']=='positive' else 'friendly_red_hat';match=[x for x in r['instances'] if pt and inside(pt,x['boxRepresentedPx'])] if r else [];good=bool(len(match)==1 and match[0]['class']==desired and match[0]['visibility']=='full_clear');refs.append({'role':q['role'],'refId':q['actualSelectedReference'],'point':pt,'canonicalCorrect':q['correctActualPoint'],'auditCorrect':good if r is not None else None,'auditInstances':r['instances'] if r else []})
        for r,k in zip(u['frames'],v['rows']):
            assert r['id']==k['id'] and r['imageSha256']==newby[r['id']]['imageSha256'];truth=newby[r['id']];cs=clear(truth);forbidden=[x for x in truth['instances'] if x not in cs];okid=set();cand=[]
            for q0,q1 in zip(r['candidates'],k['candidates']):
                pt=q0['currentPoint'];assert pt==q1['point'];inside_clear=[i for i,x in enumerate(cs) if inside(pt,x['boxRepresentedPx'])];bad=any(inside(pt,x['boxRepresentedPx']) for x in forbidden);good=len(inside_clear)==1 and not bad and not r['expired'] and not q0['actualInputSent']
                if good:okid.add(inside_clear[0])
                cand.append({'point':pt,'canonicalCorrect':q1['correct'],'auditCorrect':good,'auditMatchedClasses':[{'class':x['class'],'visibility':x['visibility']} for x in truth['instances'] if inside(pt,x['boxRepresentedPx'])]})
            rows.append({'id':r['id'],'imageSha256':r['imageSha256'],'clearNormalCount':len(cs),'frameHasCorrect':bool(okid),'correctDistinctNormalInstances':len(okid),'auditInstances':truth['instances'],'canonicalInstances':k['truthInstances'],'canonicalClearNormalCount':k['clearNormalCount'],'candidates':cand,'referencePixelOverlap':r['imageSha256'] in refhash,'classLabelDisagrees':cls_sig(oldby[r['id']])!=cls_sig(truth),'status':status(truth)})
        def agg(rows):
            den=sum(r['clearNormalCount']>0 for r in rows);inst=sum(r['clearNormalCount'] for r in rows);n=sum(r['frameHasCorrect'] for r in rows);i=sum(r['correctDistinctNormalInstances'] for r in rows);wrong=sum(not q['auditCorrect'] for r in rows for q in r['candidates'])
            return {'frames':len(rows),'clearNormalFrames':den,'clearNormalInstances':inst,'correctNormalFrames':n,'correctNormalInstances':i,'frameRecall':n/den if den else None,'instanceRecall':i/inst if inst else None,'wrongCandidates':wrong,'allCandidates':sum(len(r['candidates']) for r in rows)}
        sets.append({'setId':u['setId'],'originalFrozenScore':v['aggregate'],'postLockIndependentAuditScore':agg(rows),'postLockNonReferencePixels':agg([r for r in rows if not r['referencePixelOverlap']]),'modelPointAudit':refs,'candidateJudgmentDisagreements':[{'id':r['id'],'candidates':r['candidates'],'canonicalInstances':r['canonicalInstances'],'auditInstances':r['auditInstances']} for r in rows if any(q['canonicalCorrect']!=q['auditCorrect'] for q in r['candidates'])],'rows':rows})
    o={'schema':'class-pixel-label-quality-audit-v1','scope':'Post-lock independent actual RGB re-annotation; original prospective score retained; NOT a new holdout, no admission change, no model recall/retry, actual input zero.','canonicalPredictionSha256':digest(p),'canonicalScoreSha256':digest(c),'independentAuditLabelSha256':digest(a),'originalClassGateStillFails':True,'actualInputs':0,'originalLabelClassOrVisibilityDisagreements':label_disagreements,'sets':sets};assert not Path(out).exists();write(out,o);print('Label class/visibility-disagreement frames:',len(label_disagreements));
    for s in sets:print(s['setId'],s['postLockIndependentAuditScore'],'changed candidate judgments',[(q['id'],q['candidates']) for q in s['candidateJudgmentDisagreements']])
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('predictions');p.add_argument('canonical');p.add_argument('audit');p.add_argument('hash');p.add_argument('out');q=p.parse_args();score(q.predictions,q.canonical,q.audit,q.hash,q.out)
