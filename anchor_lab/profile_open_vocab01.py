"""Label-free precision comparison on four previously disclosed current RGBs."""
import argparse,json,time,hashlib
from pathlib import Path
from .open_vocab_detector01 import OmDet,dev_sources
from .vision_candidates01 import ARENA
from .geometry05 import iou
from .score import distribution
from .event_data01 import digest,write,ROOT
def match(a,b):
    used=set();n=0
    for q in a:
        matches=[(iou(q['box'],p['box']),i) for i,p in enumerate(b) if i not in used and p['classLabel']==q['classLabel']]
        if matches:
            z,i=max(matches)
            if z>=.70:used.add(i);n+=1
    return n
def selection(p):
    a=p['fp32'];b=p.get('autocast_bf16')
    if not b or b.get('status')!='completed':return 'fp32',None
    pairs=[]
    for title in sorted(a['warmRows']):
        x=a['warmRows'][title][0]['detections'];y=b['warmRows'][title][0]['detections'];n=match(x,y)
        pairs.append({'title':title,'fp32Count':len(x),'bf16Count':len(y),'sameClassIou70Matches':n,'symmetricAgreement':2*n/(len(x)+len(y)) if x or y else 1.})
    acc=sum(r['symmetricAgreement'] for r in pairs)/len(pairs)
    return ('autocast_bf16' if acc>=.80 and b['actualWarmTotalMs']['p95']<=a['actualWarmTotalMs']['p95'] else 'fp32'),{'perTitle':pairs,'meanAgreement':acc}
def run(out):
    out=Path(out);assert not out.exists();source=dev_sources();a,b,c,d=ARENA;P={}
    for mode in ('fp32','autocast_bf16'):
        v=None
        try:
            v=OmDet(mode);meta=v.metadata();cold={};warm={};alltime=[]
            for title,path,rgb in source:
                rgb=rgb[b:d,a:c];x,t=v.detect(rgb,title);cold[title]={'path':path,'sha256':digest(ROOT/path),'detections':x,'timing':t}
                print(mode,title,'cold',round(t['actualTotalMs'],2),'detections',len(x),flush=True)
                warm[title]=[]
                for i in range(4):
                    y,z=v.detect(rgb,title);warm[title].append({'detections':y,'timing':z});alltime.append(z['actualTotalMs'])
            P[mode]={'status':'completed','metadata':meta,'coldRows':cold,'warmRows':warm,'actualForwards':v.actual_forwards,'actualWarmTotalMs':distribution(alltime),'actualWarmForwardMs':distribution([r['timing']['actualGpuModelForwardMs'] for rr in warm.values() for r in rr])}
            print(mode,P[mode]['actualWarmTotalMs'],flush=True)
        except Exception as e:
            P[mode]={'status':'failed','errorType':type(e).__name__}
            print(mode,'development precision failed',type(e).__name__,str(e)[:220],flush=True)
            if mode=='fp32':raise
        finally:
            if v:v.close()
    chosen,agreement=selection(P);o={'sourceIsDisclosedBeforePhase26':True,'formalLabelsOpened':False,'protocolSha256':digest(ROOT/'anchor_lab/PROTOCOL_OPEN_VOCAB01.md'),'modes':P,'chosenMode':chosen,'agreement':agreement,'actualNativeInputs':0,'actualModelApiCalls':0}
    write(out,o);print('Locked precision',chosen,'SHA',digest(out),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);z=p.parse_args();run(z.output)
