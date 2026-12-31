"""Frozen visible cue + generic action matcher, no actual input.
Run either current native RGB or replay of exact previously captured RGB; no
game score, future frames, hidden event identifiers, or schedule given to policy.
"""
import json,time,math,hashlib
from pathlib import Path
import numpy as np
from .badge import Badge,Events,load,now,ms
from .prototypes import Prototypes
ROOT=Path(__file__).resolve().parents[1];DOC=ROOT/'docs/arena38'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,z):Path(p).write_text(json.dumps(z,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf8')
def percentile(x,q):return round(float(np.percentile(x,q*100)),3) if x else None

def key_authorize(key,event,version,current,allowed,source_receipt_ns,ready_ns,used,focused=True,cancelled=False,terminal=False,play_visible=True,deadline_ms=100):
    """Actual admission boundary (here virtual): current real RGB and key scope."""
    if not focused or cancelled or terminal or version!=current or not play_visible:return False
    if key not in allowed or key not in {'1','2','3','4','5'} or event['eventId'] in used:return False
    if not event.get('confirmedReady') or event.get('barWidth',0)<=0:return False
    if ready_ns-source_receipt_ns<0 or ms(ready_ns-source_receipt_ns)>deadline_ms:return False
    if source_receipt_ns-event['onsetReceiptNs']<0 or ms(ready_ns-event['onsetReceiptNs'])>180:return False
    return True

class Policy:
    def __init__(self,level,protos=None,badge=None,cal=None):
        self.badge=badge or Badge();self.proto=protos or Prototypes();self.e=Events();self.cal=cal or json.loads((DOC/'dev-calibration.json').read_bytes());self.level=level
        self.allowed=set('123' if level==1 else '1234' if level==2 else '12345')
        self.hist=[];self.pending={};self.used=set();self.active_keys={};self.logs=[]
    def step(self,img,receipt,sourceSeq,operator_cancel=False):
        t=now();obs=self.badge.observe(img);birth=self.e.update(obs,receipt)
        active={e['eventId']:e for e in self.e.live if e['lastSeenNs']==receipt}
        # Same ongoing cue cannot emit a duplicate. Only a current distinct
        # observed Play now transition with prior actual Ready creates a ticket.
        for e in birth:
            # Baseline actual earlier frame, not expected chronology.
            prev=[x for x in self.hist if receipt-x[0]>=65e6]
            base=prev[-1] if prev else (self.hist[-1] if self.hist else None)
            self.pending[e['eventId']]={'event':dict(e),'baselineImage':base[1] if base else None,'baselineScores':None,'birthSeq':sourceSeq}
        self.hist.append((receipt,img));self.hist=[x for x in self.hist if receipt-x[0]<=260e6]
        self.active_keys={k:v for k,v in self.active_keys.items() if k in active}
        candidates=[];decisions=[]
        expired=[]
        for id,r in self.pending.items():
            age=ms(receipt-r['event']['onsetReceiptNs'])
            if id in self.used or id not in active or age>self.cal['decisionWindowMs'] or operator_cancel:expired.append(id)
        for id in expired:self.pending.pop(id,None)
        scores=None
        if self.pending:
            scores=self.proto.scores(img)
            for id,r in sorted(self.pending.items()):
                e=active.get(id)
                if e is None:continue
                if r['baselineScores'] is None:
                    if r['baselineImage'] is not None:r['baselineScores']=self.proto.scores(r['baselineImage'])
                    else:r['baselineScores']={}
                base=r['baselineScores'];metrics=[]
                for k,z in scores.items():
                    if k not in self.allowed:continue
                    baseline=base.get(k,{}).get('score')
                    if baseline is None:continue
                    th=self.cal['thresholds'][k];margin=z['score']-th;rise=z['score']-baseline
                    metrics.append({'key':k,'score':round(z['score'],5),'threshold':th,'excess':round(margin,5),'rise':round(rise,5),'matchedBox':z['matchedBox'],'referenceSha256':z['referenceSha256']})
                metrics.sort(key=lambda x:x['excess'],reverse=True)
                chosen=metrics[0] if metrics else None
                # Strong evidence must exceed its own disclosed negative
                # threshold, runner-up normalized margin and earlier score.
                distinct=chosen and (len(metrics)==1 or chosen['excess']-metrics[1]['excess']>=self.cal['minNormalizedMargin'])
                ok=bool(chosen and distinct and chosen['excess']>=0 and chosen['rise']>=self.cal['minFreshScoreRise'] and chosen['key'] not in self.active_keys.values())
                ready=now();actual_compute=ready-t;virtual_ready=receipt+actual_compute
                if ok and key_authorize(chosen['key'],e,1,1,self.allowed,receipt,virtual_ready,self.used,cancelled=operator_cancel):
                    row={'eventId':id,'sourceSeq':sourceSeq,'birthSeq':r['birthSeq'],'key':chosen['key'],'actualSourceReceiptNs':receipt,'observedOnsetReceiptNs':e['onsetReceiptNs'],'actualComputeMs':ms(actual_compute),'virtualCandidateNs':virtual_ready,'evidence':chosen,'actualPhysicalInputs':0}
                    candidates.append(row);self.used.add(id);self.active_keys[id]=chosen['key']
                decisions.append({'eventId':id,'sourceSeq':sourceSeq,'actualCueAgeMs':ms(receipt-e['onsetReceiptNs']),'scores':metrics,'emitted':bool(candidates and candidates[-1]['eventId']==id)})
        for id in list(self.pending):
            if id in self.used:self.pending.pop(id)
        return {'sourceSeq':sourceSeq,'actualSourceReceiptNs':receipt,'cueObservation':obs,'births':birth,'pendingEvents':len(self.pending),'virtualCandidates':candidates,'candidateDecisions':decisions,'actualReceiptToDecisionCpuMs':ms(now()-t),'actualPhysicalInputs':0}

def replay(level,src,out):
    out.mkdir(parents=True,exist_ok=False);src=Path(src);m=json.loads((src/'source-manifest.json').read_bytes())
    p=Policy(level);rows=[];candidates=[];birth=[]
    rs=[r for r in m['rows'] if r.get('file')]
    for r in rs:
        f=src/r['file'];assert sha(f)==r['jpegSHA']
        a=load(f);t=now();result=p.step(a,r['receiptNs'],r['seq']);result['actualJpegSha256']=r['jpegSHA'];result['elapsedMs']=r['elapsedMs'];result['file']=r['file']
        rows.append(result);birth.extend(result['births']);candidates.extend(result['virtualCandidates'])
    r={'schema':'arena38-fixed-policy-shadow-v1','level':level,'originalSourceManifestSha256':sha(src/'source-manifest.json'),'sourceBeforeResultsSha256':sha(src/'source-before-results.json'),'referenceManifestSha256':sha(DOC/'dev-reference-manifest.json'),'calibrationSha256':sha(DOC/'dev-calibration.json'),'badgeCodeSha256':sha(ROOT/'arena38_lab/badge.py'),'prototypeCodeSha256':sha(ROOT/'arena38_lab/prototypes.py'),'policyCodeSha256':sha(ROOT/'arena38_lab/policy.py'),'actualSourceFrames':len(rows),'actualDistinctSourceRgbHzAllWindow':m['allWindowDistinctHz'],'actualVirtualCandidates':len(candidates),'actualGameplayKeyInputs':0,'actualModelCalls':0,'allCurrentDecisionCpuP95Ms':percentile([x['actualReceiptToDecisionCpuMs'] for x in rows],.95),'activeCandidateDecisionCpuP95Ms':percentile([x['actualReceiptToDecisionCpuMs'] for x in rows if x['candidateDecisions']],.95),'births':birth,'candidates':candidates,'rows':rows,'timingNote':'Actual CPU replay of actual sampled receipt sequence; virtual candidate timestamp uses measured replay compute, no actual key or official score from replay.'}
    write(out/'raw.json',r);write(out/'lock.json',{'rawSha256':sha(out/'raw.json'),'controllerReadIndependentLabels':False,'actualPhysicalInputs':0,'modelCalls':0});print('L',level,'births',len(birth),'virtual emissions',len(candidates),'active p95',r['activeCandidateDecisionCpuP95Ms'],flush=True)
if __name__=='__main__':
    import argparse
    a=argparse.ArgumentParser();a.add_argument('--level',type=int,required=True);a.add_argument('--source',required=True);a.add_argument('--output',required=True);q=a.parse_args();replay(q.level,Path(q.source),Path(q.output))
