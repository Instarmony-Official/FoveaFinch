"""Independent frozen label comparison only after fixed raw policy locks."""
import json,hashlib,math
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];D=ROOT/'docs/arena38'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_bytes())
def write(p,z):Path(p).write_text(json.dumps(z,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf8')
def score_level(level,labels,src,shadow):
    r=read(shadow/'raw.json');lock=read(shadow/'lock.json');assert sha(shadow/'raw.json')==lock['rawSha256'] and lock['controllerReadIndependentLabels'] is False
    w=next(x for x in labels['windows'] if x['level']==level)
    assert sha(src/'source-before-results.json')==w['sourceManifestSha256']==r['sourceBeforeResultsSha256']
    assert sha(src/'source-manifest.json')==r['originalSourceManifestSha256']
    ee=[x for x in labels['events'] if x['level']==level];ng=w['negativeGrid'];cs=r['candidates'];matched=set();birthUsed=set();rows=[]
    for e in ee:
        valid=e['status']=='VALID_CLEAR';lo=e['firstPlayReceiptNs'];hi=e['conservativeFullCreditLatestReceiptNs']
        # Causal new event: actual source does not precede first observed Play.
        # Conservative full-credit deadline uses independent receipt brackets,
        # not hidden internal game clock.
        eligible=[(i,x) for i,x in enumerate(cs) if i not in matched and int(x['key'])==e['key'] and lo<=x['actualSourceReceiptNs'] and x['virtualCandidateNs']<=hi and x['actualComputeMs']<=100]
        a=eligible[0] if eligible else None
        if a:matched.add(a[0])
        births=[(i,x) for i,x in enumerate(r['births']) if i not in birthUsed and lo<=x['onsetReceiptNs']<=lo+100e6]
        b=births[0] if births else None
        if b:birthUsed.add(b[0])
        rows.append({'id':e['id'],'expectedKey':e['key'],'visibleAction':e['action'],'validClear':valid,'onsetLowerNs':e['lastNotPlayReceiptNs'],'onsetUpperNs':lo,'conservativeDeadlineNs':hi,
                     'actualVirtualCorrectTimely':bool(a and valid),'matchedVirtualCandidate':a[1] if a else None,'actualVisibleBadgeBirthDetected':bool(b and valid),'matchedBadgeBirth':b[1] if b else None})
    negatives=[]
    for e in ng:
        # The author retains all fixed-grid samples incl missing ones.
        # Strict HOLD checks no virtual emission at exact annotated source
        # sample; all extras separately compared against all positive windows.
        found=[x for x in cs if x['sourceSeq']==e.get('seq')]
        negatives.append({'id':e['id'],'status':e['status'],'negativeEligible':e['negativeEligible'],'sourceSeq':e.get('seq'),'file':e.get('file'),'correctHold':not found if e['negativeEligible'] else None,'virtualEmissionsAtSample':found})
    pos=sum(x['actualVirtualCorrectTimely'] for x in rows);hold=[q for q in negatives if q['negativeEligible']];bad=[x for i,x in enumerate(cs) if i not in matched]
    raw_active=[x['actualReceiptToDecisionCpuMs'] for x in r['rows'] if x['candidateDecisions']]
    return {'level':level,'expectedActualEvents':len(ee),'clearEvents':sum(x['validClear'] for x in rows),'invalidOrMissing':w['invalidOrMissingExpectedEvents'],'timelyBadgeBirths':sum(x['actualVisibleBadgeBirthDetected'] for x in rows),'totalBadgeBirths':len(r['births']),'correctTimelyVirtualKeys':pos,'totalVirtualKeys':len(cs),'wrongExtraOrLateVirtualKeys':len(bad),'unmatchedVirtualKeys':bad,'strictNegativeCount':len(hold),'correctHold':sum(x['correctHold'] for x in hold),'allGridCount':len(negatives),'allGridStatuses':w['negativeGridCounts'],'activeSampledDistinctHz':w.get('activeSampledHz',w.get('activeSampledDistinctHz')),'allDecisionCpuP95Ms':r['allCurrentDecisionCpuP95Ms'],'activeDecisionCpuP95Ms':r['activeCandidateDecisionCpuP95Ms'],'rawLockSha256':sha(shadow/'lock.json'),'actualSourceBeforeResultsSha256':w['sourceManifestSha256'],'events':rows,'negativeGrid':negatives,'actualModelCalls':0,'actualGameplayKeyInputs':0}
def main():
    f=D/'blind-event-labels.json';assert sha(f)=='a9496448e892eb9f9a482895da746cc2d78e65576085cb4729c9cefc19067afd';labels=read(f)
    results=[score_level(l,labels,D/'native-sources'/f'l{l}',D/'native-sources'/f'l{l}'/'shadow') if (D/'native-sources'/f'l{l}'/'shadow/raw.json').exists() else score_level(l,labels,ROOT/'proof'/f'arena38-admission-l{l}-play',ROOT/'proof'/f'arena38-shadow-l{l}') for l in (2,3)]
    n=sum(r['expectedActualEvents'] for r in results);p=sum(r['correctTimelyVirtualKeys'] for r in results);hn=sum(r['strictNegativeCount'] for r in results);h=sum(r['correctHold'] for r in results);extra=sum(r['wrongExtraOrLateVirtualKeys'] for r in results)
    report={'schema':'arena38-fixed-admission-score-v1','blindLabelsSha256':sha(f),'expectedClearPositiveCount':n,'correctTimelyVirtualKeyCount':p,'correctTimelyBadgeBirthCount':sum(r['timelyBadgeBirths'] for r in results),'strictNegativeCount':hn,'correctHoldCount':h,'wrongExtraOrLateVirtualKeys':extra,'allFixedGridCount':sum(r['allGridCount'] for r in results),'actualPositiveRecallPct':round(100*p/n,3),'actualHoldPct':round(100*h/hn,3),'actualModelCalls':0,'actualGameplayKeyInputs':0,'gatePassed':False,'gateFailureReasons':['timely_positive_below_80_pct','active_semantic_receipt_to_decision_p95_above_100_ms'],'levels':results}
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();out=Path(a.output);assert not out.exists();write(out,report)
    print(json.dumps({k:v for k,v in report.items() if k!='levels'},indent=2));print([(r['level'],r['timelyBadgeBirths'],r['correctTimelyVirtualKeys'],r['wrongExtraOrLateVirtualKeys'],r['activeDecisionCpuP95Ms']) for r in results])
if __name__=='__main__':main()
