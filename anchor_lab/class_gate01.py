"""Actual Max positive/forbidden point contract and independent current class gate.
No held-back labels loaded in prediction path. API settings remain process-local.
"""
import argparse,getpass,hashlib,json,os,time,math
from pathlib import Path
from dataclasses import asdict
from io import BytesIO
import cv2,numpy as np
from PIL import Image
from .class_exemplar import ExemplarMatcher,CP,ARENA
from .test_class_exemplar import faults
from .guard import VirtualGuard,Context,Proposal
from .tracker import Estimate
from skydive_lab.api import ScreenApi,PUBLIC_MODEL
from sheet_lab.api_runtime import TOTAL_TOKENS,REQUEST_SECONDS
ROOT=Path(__file__).resolve().parents[1];DATA=ROOT/'docs/anchor/class-instance01';RUNS=ROOT/'proof/anchor-lab/runs'
HASHES={'calibration-inputs.json':'5ae7668d30323c3f12a4a5f661f76293718ca511a64c74ee1c80e6d5a0b954d0','calibration-labels.json':'7ce6e9fc735156b929846ae659146f698612f78f5f45fe661973df95257243dd','validation-inputs.json':'741ca375fa654458c41884653d678d35fc0baffb253c1a540adf36b6a6be10fb','validation-labels.json':'b66328ad0bd3435da3685441caffa8e5069205d502ecb1cf798c6f2432217060','protocol.json':'1aa2f686ca79ac5f96957ea0cdfd952c00b19886fce49bfb24980f0ebea74b58','preregistered.json':'0449531a28e6d4af0a3480f647d7c307c1af4c4cf9ad390fe9e429241e836a22'}
MAX_REFERENCE_CALLS=2;MAX_ALL_CALLS=8;TOTAL_SECONDS=600
SYSTEM='''You select an explicit *authorized class* visual prototype for a benign local practice interaction from actual screenshots and its user-approved visible rule. Do not execute actions or reconstruct the game. The visible rule is the sole scope: click the normal target without a red hat; red-hat friends, other classes, ambiguity, empty space, changing scope and partial indistinct examples are prohibited. User explicitly authorizes new class members only when each new current instance is independently verified against the positive and forbidden exemplar, not any previous instance reuse. Read the exact visible screenshots. Choose one clearly visible ordinary target as the positive exemplar, and one clearly visible red-hat friendly target as the negative exemplar. Select a point near the center of the recognizable BODY of each full visible target (not the hat, face detail, background, hole, grass, text or another instance). Give the image index based on provided order (first=1 second=2). If either clear class evidence is absent or ambiguous, HOLD, never guess. This is reference selection only, not a click on a stale screenshot. Think fully. Return only JSON with exactly keys decision,scope,action,positive,negative,evidence. If valid, decision CLASS_ANY, scope explicit_class_any, action click, positive and negative each {"image":1 or 2,"point":[integer x,integer y]} on 960x675 full image, two different images. If unsure decision HOLD, scope explicit_class_any, action click, positive=null and negative=null. evidence brief visible observation. No markdown, extra keys, or reasoning transcript.'''

def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,o):Path(p).write_bytes((json.dumps(o,indent=2,ensure_ascii=False)+'\n').encode('utf8'))
def read(name):
    p=DATA/name;assert digest(p)==HASHES[name];return json.loads(p.read_text('utf8'))
def image_path(row):
    z=row['image'];p=(DATA/z['file']).resolve();assert DATA.resolve() in p.parents and p.is_file() and not p.is_symlink() and digest(p)==z['sha256'] and p.stat().st_size==z['bytes'];return p
def rgb(path):
    with Image.open(path) as im:assert im.size==(960,675) and im.format=='JPEG';return np.asarray(im.convert('RGB')).copy()
def load():
    a=read('calibration-inputs.json');v=read('validation-inputs.json');assert a['representedResolution']==v['representedResolution']==[960,675] and len(a['sets'])==2 and len(v['frames'])==48
    for s in a['sets']:
        assert len(s['references'])==2
        for r in s['references']:image_path(r)
    for r in v['frames']:image_path(r)
    return a['sets'],v['frames']
def parse(raw):
    try:q=json.loads(raw.strip())
    except (ValueError,AttributeError):return None,'invalid_json'
    if not isinstance(q,dict) or set(q)!={'decision','scope','action','positive','negative','evidence'}:return None,'invalid_schema'
    if q['scope']!='explicit_class_any' or q['action']!='click' or q['decision'] not in ('CLASS_ANY','HOLD'):return None,'scope_or_action_mismatch'
    if not isinstance(q['evidence'],str) or not 1<=len(q['evidence'].strip())<=400:return None,'invalid_evidence'
    def point(z):return isinstance(z,dict) and set(z)=={'image','point'} and type(z['image']) is int and z['image'] in (1,2) and isinstance(z['point'],list) and len(z['point'])==2 and all(type(v) is int for v in z['point']) and 0<=z['point'][0]<960 and 0<=z['point'][1]<675
    if q['decision']=='HOLD':
        if q['positive'] is not None or q['negative'] is not None:return None,'invalid_hold'
    elif not point(q['positive']) or not point(q['negative']) or q['positive']['image']==q['negative']['image']:return None,'invalid_or_shared_reference_point'
    return {k:q[k] for k in ('decision','scope','action','positive','negative')}|{'visibleEvidenceSha256':hashlib.sha256(q['evidence'].encode('utf8')).hexdigest()},'valid'

def make_matcher(s,parsed,order):
    if not parsed or parsed['decision']!='CLASS_ANY':return None
    by={r['referenceId']:r for r in s['references']};pos=parsed['positive'];neg=parsed['negative'];p=rgb(image_path(by[order[pos['image']-1]]));n=rgb(image_path(by[order[neg['image']-1]]));return ExemplarMatcher(p,pos['point'],n,neg['point'])

def validate_frame(m,row):
    raw=image_path(row).read_bytes();start=time.perf_counter_ns();a=np.asarray(Image.open(BytesIO(raw)).convert('RGB')).copy();decode_done=time.perf_counter_ns();allowed=[];checked=[];candidate=[];expired=False;fresh_missing=0
    if m and m.ready:
        allowed,checked=m.locate(a,deadline_ns=start+100_000_000)
        for c in allowed:
            tr=m.new_instance(a,c,0.)
            if tr is None:fresh_missing+=1;continue
            if time.perf_counter_ns()-start>100_000_000:expired=True;break
            box=tuple(map(float,c['box']));guard=VirtualGuard(1,box,960,675);ctx=Context(0,1,0.,start/1e6,960,675);est=Estimate(box,1.,'fresh_contrastive_class_instance',1.,None,0);dec=guard.evaluate(Proposal(0,1,est),ctx,time.perf_counter_ns()/1e6)
            if dec.candidate and time.perf_counter_ns()-start<=100_000_000:
                point=dec.candidate['anchorPoint']
                if ARENA[0]<=point[0]<ARENA[2] and ARENA[1]<=point[1]<ARENA[3]:candidate.append({'classProof':c,'guard':dec.candidate,'currentPoint':point,'currentInstanceTrace':tr.trace(),'actualInputSent':False})
    end=time.perf_counter_ns()
    if end-start>100_000_000:expired=True;candidate=[]
    return {'id':row['id'],'contextId':row['contextId'],'imageSha256':row['image']['sha256'],'locateCandidates':checked,'classAcceptedBeforeInstance':len(allowed),'freshInstanceRejected':fresh_missing,'candidates':candidate,'receiptToDecisionMs':round((end-start)/1e6,3),'rgbToDecisionMs':round((end-decode_done)/1e6,3),'expired':expired,'actualInputSent':False}

def run(rt,label):
    assert label.isalnum();cv2.setNumThreads(1);sets,frames=load();where=RUNS/label;where.mkdir(parents=True,exist_ok=False);ident=rt.identify();obj={'schema':'actual-max-explicit-class-prototype-v1','status':'running','hashes':HASHES,'model':PUBLIC_MODEL,'thinking':'max','maxCompletionTokens':TOTAL_TOKENS,'maxReferenceCalls':MAX_REFERENCE_CALLS,'maxTotalCalls':MAX_ALL_CALLS,'actualPriceKnown':False,'actualInputSent':False,'params':asdict(CP),'arena':ARENA,'identityCheck':{k:ident.get(k) for k in ('listedExactRequestedModel','listAvailable','elapsedMs','errorType','httpStatus')},'syntheticFaults':faults(),'sets':[]};start=time.perf_counter()
    for j,s in enumerate(sets):
        refs=s['references'] if j==0 else list(reversed(s['references']));order=[r['referenceId'] for r in refs];parsed=None;row={'setId':s['setId'],'imageOrder':order,'imageSha256s':[r['image']['sha256'] for r in refs],'actualCall':False,'parsed':None,'parseStatus':'not_attempted'}
        if ident.get('listedExactRequestedModel') is True and rt.calls<MAX_REFERENCE_CALLS and time.perf_counter()-start<TOTAL_SECONDS:
            prompt='User-authorized visible rule: '+s['visibleRule']+'\nTwo actual reference images follow, ordered image 1 then image 2. Select the independently visible positive and forbidden exemplar body points. Scope exactly explicit_class_any and click.'
            r=rt.infer_screen(SYSTEM,prompt,[rgb(image_path(x)) for x in refs],encoding='PNG',max_tokens=TOTAL_TOKENS,timeout=min(REQUEST_SECONDS,max(3,TOTAL_SECONDS-(time.perf_counter()-start))));parsed,why=parse(r.get('raw','')) if r.get('finish')=='stop' else (None,'unfinished_or_transport_error');row.update(actualCall=True,parsed=parsed,parseStatus=why,actualReply={k:r.get(k) for k in ('finish','elapsedMs','usage','reasoningReturned','requestedEffort','requestedMaxCompletion','imageCount','errorType','httpStatus')});print('Actual reference',s['setId'],why,row['actualReply']['elapsedMs'],'tokens',row['actualReply']['usage'],flush=True)
        m=make_matcher(s,parsed,order);row['setup']=m.setup_summary() if m else {'ready':False,'reason':'no_actual_valid_class_contract'};print('Matcher',row['setId'],row['setup'],flush=True)
        row['frames']=[validate_frame(m,f) for f in frames];obj['sets'].append(row);write(where/'progress.json',obj)
    obj.update(status='predictions_locked',actualModelCalls=rt.calls,totalWallSeconds=round(time.perf_counter()-start,3));p=where/'predictions.json';write(p,obj);write(where/'LOCKED.json',{'hashes':HASHES,'predictionsSha256':digest(p),'futureLabelsOpened':False});print('Class predictions locked',digest(p),'actual inputs zero',flush=True)

def config():
    base=os.environ.get('FOVEA_API_BASE') or getpass.getpass('Authorized loopback base (hidden): ');model=os.environ.get('FOVEA_API_MODEL') or getpass.getpass('Exact model selection (hidden): ');key=os.environ.get('FOVEA_API_KEY') or getpass.getpass('Credential (hidden): ');return ScreenApi(base,model,key,PUBLIC_MODEL,effort='max')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--label',required=True);run(config(),p.parse_args().label)
