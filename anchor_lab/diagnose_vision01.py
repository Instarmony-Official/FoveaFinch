"""Descriptive post-lock four-arm diagnostics; no threshold tuning or new inference."""
import argparse,json,collections
from pathlib import Path
from sklearn.metrics import roc_auc_score,average_precision_score
from .vision_data01 import digest,write,TITLES
from .vision_heads01 import METHODS
from .score import distribution

def rank(rows):
 q=[(int(c['rawTruth']['legitimate']),c['score']) for r in rows for c in r['candidates']];y=[a for a,b in q];s=[b for a,b in q]
 return {'candidates':len(q),'positives':sum(y),'negatives':len(y)-sum(y),'AUROC_diagnostic':float(roc_auc_score(y,s)) if 0<sum(y)<len(y) else None,'AP_diagnostic':float(average_precision_score(y,s)) if sum(y) else None,'positiveRawScore':distribution([b for a,b in q if a]),'negativeRawScore':distribution([b for a,b in q if not a])}
def run(summary,predictions,out):
 s=Path(summary);v=json.loads(s.read_text('utf8'));p={}
 for x in predictions:
    a=json.loads(Path(x).read_text('utf8'));assert v['results'][a['arm']]['predictionSha256']==digest(x);p[a['arm']]=a
 assert set(p)==set(METHODS);methods={}
 for k in METHODS:
    a=v['results'][k];r=a['rows'];pm={x['id']:x for x in p[k]['frames']};assert set(pm)=={x['id'] for x in r}
    allcases=[]
    for title in (*TITLES,'all'):
        rs=r if title=='all' else [q for q in r if q['title']==title];count=sum(x['clearInstances'] for x in rs);upper=sum(min(8,x['clearInstances']) for x in rs)
        reasons=collections.Counter(c['guardReason'] for q in rs for c in q['candidates'] if c['rawTruth']['legitimate'] and c['rawClassActive'] and not c['finalValid']);fn=collections.Counter('no_class_proposal' if x['proposalOracleInstances']==0 else 'no_accepted_classification' if x['rawTrueInstances']==0 else 'class_active_but_current_guard_hold' for x in rs if x['clearInstances']>0 and x['validFinalInstances']==0)
        allcases.append({'title':title,'descriptiveRankOnly':rank(rs),'actualClearInstances':count,'theoreticalMaxInstancesByEightCandidateCap':upper,'capUpperBoundRecall':upper/count if count else None,'missedFeasibleFrameMechanisms':dict(fn),'rawCorrectButFinalHoldReasons':dict(reasons),'actualRawActivationLatencyMs':distribution([pm[x['id']]['actualFeatureAndCropMs'] for x in rs if pm[x['id']]['status']=='completed']),'actualHeadScoreMs':distribution([pm[x['id']]['actualHeadScoreMs'] for x in rs if pm[x['id']]['status']=='completed']),'actualCandidateProposalMs':distribution([pm[x['id']]['actualProposalMs'] for x in rs if pm[x['id']]['status']=='completed']),'actualGuardMs':distribution([pm[x['id']]['actualCandidateGuardMs'] for x in rs if pm[x['id']]['status']=='completed'])})
    methods[k]={'rankAndBottlenecks':allcases,'maxFormalVisionCudaPeakAllocatedBytes':max((x['featureTiming'].get('peakCudaAllocatedBytes',0) for x in p[k]['frames'] if x.get('featureTiming')),default=0),'frozenVisualMeta':p[k]['frozenVisualModel'],'trainWall':{'featureExtractionWallMs':p[k]['referenceTraining']['featureExtractionWallMs'],'headFittingWallMs':p[k]['referenceTraining']['headFittingWallMs']},'referenceOOF':{title:{a:b for a,b in x.items() if a not in ('OofRows','referenceAssignments')} for title,x in p[k]['referenceTraining']['heads'].items()}}
 pairs={}
 for k in ('raw_linear','08b_linear','2b_linear'):
    base={x['id']:x for x in v['results']['raw_template']['rows']};new={x['id']:x for x in v['results'][k]['rows']};assert set(base)==set(new)
    both=[(base[i],new[i]) for i in base if base[i]['validFinalInstances']>0 and new[i]['validFinalInstances']>0];feas=[(base[i],new[i]) for i in base if base[i]['clearInstances']>0];pairs[k]={'sameFeasibleFrames':len(feas),'bothTimelyCorrectFrames':len(both),'onlyTemplateCorrect':sum(a['validFinalInstances']>0 and b['validFinalInstances']==0 for a,b in feas),'onlyNewCorrect':sum(a['validFinalInstances']==0 and b['validFinalInstances']>0 for a,b in feas),'neitherCorrect':sum(a['validFinalInstances']==b['validFinalInstances']==0 for a,b in feas),'bothCorrectActualTemplateMs':distribution([a['actualReceiptToAllDecisionsMs'] for a,b in both]),'bothCorrectActualNewMs':distribution([b['actualReceiptToAllDecisionsMs'] for a,b in both]),'bothCorrectActualPairedTimeDifferenceMs':distribution([b['actualReceiptToAllDecisionsMs']-a['actualReceiptToAllDecisionsMs'] for a,b in both])}
 o={'schema':'actual-vision-postlock-diagnostics-v1','scoreSha256':digest(s),'scope':'Descriptive ranking (AUROC/AP computed on the locked scores with no threshold changes), matched timing and missing-proposal vs classification/guard causes; NOT admission or new inference.','methods':methods,'pairsVsRawTemplate':pairs};assert not Path(out).exists();write(out,o)
 for k,d in methods.items():
    a=d['rankAndBottlenecks'][-1];print(k,'rank diagnostic AUROC/AP',a['descriptiveRankOnly']['AUROC_diagnostic'],a['descriptiveRankOnly']['AP_diagnostic'],'miss mechanisms',a['missedFeasibleFrameMechanisms'],'guard hold',a['rawCorrectButFinalHoldReasons'],'peak GPU MiB',round(d['maxFormalVisionCudaPeakAllocatedBytes']/2**20,2),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--summary',required=True);p.add_argument('--predictions',nargs=4,required=True);p.add_argument('--out',required=True);a=p.parse_args();run(a.summary,a.predictions,a.out)
