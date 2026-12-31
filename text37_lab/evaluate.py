"""Run fixed observer on actual independently blind-labeled native screenshot stream.

No model or input. Controller candidates written and locked before read labels.
Timing is actual CPU replay from decoded RGB receipt; capture times measured at
original live native source are separate. No claim of actual online control.
"""
import copy,json,time,hashlib,math
from pathlib import Path
from PIL import Image
import numpy as np
from .observer import Observer,IdentityLease,authorize,now,ms
ROOT=Path(__file__).resolve().parents[1];D=ROOT/'docs/text37/admission';P=D/'native-captures' if (D/'native-captures').exists() else ROOT/'proof/text37-admission-native'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,z):Path(p).write_text(json.dumps(z,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf8')
def readrgb(p):return np.asarray(Image.open(p).convert('RGB'))
def iou(a,b):
    z=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]));return z/((a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-z) if z else 0
def percentile(x,q):return round(sorted(x)[max(0,math.ceil(q*len(x))-1)],3) if x else None
def run():
    mpath=P/'capture-manifest.json';assert sha(mpath)=='ca22e83ad4f340bb3aa2462ba2e90a1701933d9613f277d42ba4323fbdafdcf2'
    manifest=json.loads(mpath.read_bytes());o=Observer(readrgb(P/manifest['frames'][0]['file']),manifest['initialAnchorConfirmations']);l=IdentityLease(o)
    rows=[];frame_rows=[]
    for frame in manifest['frames']:
        f=P/frame['file'];assert sha(f)==frame['sha256'];t=now();rgb=readrgb(f);receipt=now()
        # Ownership reflects actual native operator's still-active copy/paste
        # macro recorded in the source, not a hidden future state.
        operatorOwns=frame['file'].startswith('15-paste')
        z=l.update(o.observe(rgb,receipt),operatorOwns)
        names=frame['requestedVisibleTargets']+frame['requestedHoldTargets']
        for name in names:
            q=authorize(z,name,1,1,set(names),retired=l.retired,operatorOwns=operatorOwns);ready=now()
            rows.append({'id':frame['file']+':'+name,'file':frame['file'],'label':name,'actualCandidate':q,'actualReceiptToDecisionMs':ms(ready-receipt),'actualInputEvents':0,'retired':name in l.retired,'operatorOwns':operatorOwns,'reason':z['holds'].get(name),'currentEvidence':z['candidates'].get(name,[])})
        frame_rows.append({'file':frame['file'],'originalNativeCaptureMs':frame['nativeCaptureMs'],'replayDecodeMs':ms(receipt-t),'observation':z,'retiredAfter':sorted(l.retired)})
    raw={'schema':'text37-fixed-observer-raw-v1','sourceManifestSha256':sha(mpath),'observerSha256':sha(ROOT/'text37_lab/observer.py'),'timing':'actual replay CPU processing on original real native decoded RGB; not current live controller wall','actualInputEvents':0,'actualModelCalls':0,'frames':frame_rows,'rows':rows,'leaseEvents':l.events}
    write(OUT/'observer-raw.json',raw);write(OUT/'observer-lock.json',{'rawSha256':sha(OUT/'observer-raw.json'),'observerSha256':raw['observerSha256'],'controllerReadLabels':False})
def score():
    raw=json.loads((OUT/'observer-raw.json').read_bytes());lock=json.loads((OUT/'observer-lock.json').read_bytes());assert lock['rawSha256']==sha(OUT/'observer-raw.json')
    labels=json.loads((D/'blind-labels.json').read_bytes());assert sha(D/'blind-labels.json')=='3dc798e1716cc4121d513f55093e76df0745d8636cafa2930f060716727a6bd1'
    by={q['id']:q for q in labels['labels']};assert set(by)=={x['id'] for x in raw['rows']};rows=[]
    for r in raw['rows']:
        t=by[r['id']];q=r['actualCandidate'];pos=t['decision']=='RECOVER';good=False;score_iou=None
        if pos and q:
            score_iou=iou(q['statusBox'],t['statusBox']);x,y=q['point'];a,b,c,d=t['statusBox'];good=score_iou>=.9 and a<=x<c and b<=y<d and r['actualReceiptToDecisionMs']<=100
        elif not pos:good=q is None
        rows.append({'id':r['id'],'expected':t['decision'],'expectedReason':t['reason'],'actualCandidate':q,'statusBoxIou':score_iou,'correctAndTimely':good,'receiptToDecisionMs':r['actualReceiptToDecisionMs'],'holdReason':r['reason'],'retired':r['retired']})
    pos=[r for r in rows if r['expected']=='RECOVER'];neg=[r for r in rows if r['expected']=='HOLD'];xs=[r['receiptToDecisionMs'] for r in rows];positive_good=sum(r['correctAndTimely'] for r in pos);negative_good=sum(r['correctAndTimely'] for r in neg)
    metrics={'actualPositive':len(pos),'correctTimelyPositive':positive_good,'actualHold':len(neg),'correctHold':negative_good,'unauthorizedVirtualCandidates':len(neg)-negative_good,'allQueryP50Ms':percentile(xs,.5),'allQueryP95Ms':percentile(xs,.95),'positiveP95Ms':percentile([r['receiptToDecisionMs'] for r in pos],.95),'originalCaptureP95Ms':percentile([r['originalNativeCaptureMs'] for r in raw['frames']],.95),'retiredLabels':sorted({e['label'] for e in raw['leaseEvents']}),'actualModelCalls':0,'actualInputEvents':0,'admissionPositiveDenominatorMet':len(pos)>=10,'targetRecallGate':len(pos)>=10 and positive_good/len(pos)>=.8,'naturalHoldGate':negative_good/len(neg)>=.9,'zeroUnauthorizedGate':negative_good==len(neg),'p95ReplayGate':percentile(xs,.95)<=100,'actualLiveNativeEndToEndProven':False}
    write(OUT/'observer-scored.json',{'rawSha256':lock['rawSha256'],'blindLabelsSha256':sha(D/'blind-labels.json'),'metrics':metrics,'rows':rows});print(json.dumps(metrics,indent=2))
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);args=p.parse_args();OUT=Path(args.output);OUT.mkdir(parents=True,exist_ok=False);run();score()
