"""Independent dual-author quality comparison, no model or prediction inputs.
Comparison prints only mismatch IDs/counts. Third reviewer adjudicates actual
images before any heldout prediction; consensus source and audit remain separate.
"""
import argparse,json
from pathlib import Path
from collections import Counter
from .vision_data01 import ROOT,DOC,INPUT_SHA,MAN_SHA,digest,write,read_source
from .geometry05 import iou

def rows_for(p):
 d=json.loads(Path(p).read_text('utf8'));r=d.get('frames',d.get('rows'))
 assert isinstance(r,list) and len({x['id'] for x in r})==len(r);return {x['id']:x for x in r},d

def normalized(x):
 x=x.copy();x['bbox']=list(x.get('bbox',x.get('boxRepresentedPx',[])));assert len(x['bbox'])==4 and 0<=x['bbox'][0]<x['bbox'][2]<=960 and 0<=x['bbox'][1]<x['bbox'][3]<=675
 # Actionability and forbidden/partial visibility are the material agreement;
 # class label spellings may differ without changing the authorized category.
 assert type(x.get('actionable')) is bool and type(x.get('forbidden')) is bool
 return x

def bind(x,r):
 sha=x.get('currentSha256',x.get('currentImageSha256',x.get('imageSha256',x.get('sha256'))));expected=r['current']['sha256'] if r['current'] else None
 assert sha==expected,(r['id'],'source binding mismatch')
 if r['current'] is None:assert not x['instances']
 out=x.copy();out['instances']=[normalized(z) for z in x['instances']];out['currentSha256']=expected;return out

def agree(a,b):
 aa=a['instances'];bb=b['instances'];used=set();matches=[]
 for x in aa:
    hits=[(iou(x['bbox'],y['bbox']),j,y) for j,y in enumerate(bb) if j not in used and x['actionable']==y['actionable'] and x['forbidden']==y['forbidden'] and x['visibility']==y['visibility']];best=max(hits,key=lambda q:q[0]) if hits else None
    if not best or best[0]<.70:return False,[]
    used.add(best[1]);matches.append(best[0])
 if len(used)!=len(bb):return False,[]
 return True,matches

def comparison(primary,secondary,output):
 expected,_=read_source();p,_=rows_for(primary);s,_=rows_for(secondary);split='heldout' if 'heldout' in Path(primary).name else 'reference';want=[r for r in expected if r['split']==split];assert set(p)==set(s)=={x['id'] for x in want};bad=[];match=[]
 for r in want:
    a=bind(p[r['id']],r);b=bind(s[r['id']],r);ok,ious=agree(a,b)
    if ok:match.append({'id':r['id'],'instanceCount':len(a['instances']),'matchedMinIoU':min(ious) if ious else None})
    else:bad.append({'id':r['id'],'title':r['title'],'currentSha256':a['currentSha256'],'primaryInstanceCount':len(a['instances']),'secondaryInstanceCount':len(b['instances'])})
 o={'schema':'vision-two-blind-label-disagreement-v1','inputSha256':INPUT_SHA,'manifestSha256':MAN_SHA,'split':split,'primarySha256':digest(primary),'secondarySha256':digest(secondary),'matched':match,'needsIndependentAdjudication':bad};assert not Path(output).exists();write(output,o);print(split,'agreement',len(match),'adjudicate',len(bad),'IDs',[r['id'] for r in bad],flush=True)

def consensus(primary,secondary,compare,adjudication,out):
 expected,_=read_source();p,_=rows_for(primary);s,_=rows_for(secondary);cmp=json.loads(Path(compare).read_text('utf8'));assert cmp['primarySha256']==digest(primary) and cmp['secondarySha256']==digest(secondary) and cmp['inputSha256']==INPUT_SHA;need={r['id'] for r in cmp['needsIndependentAdjudication']};ad,admeta=rows_for(adjudication) if adjudication else ({},None);assert set(ad)==need;final=[]
 for r in expected:
    if r['split']!=cmp['split']:continue
    a=bind(p[r['id']],r);b=bind(s[r['id']],r);ok,_=agree(a,b);assert ok==(r['id'] not in need)
    z=bind(ad[r['id']],r) if not ok else a
    final.append({'id':r['id'],'contextId':r['contextId'],'split':r['split'],'title':r['title'],'currentSha256':z['currentSha256'],'instances':z['instances'],'status':r['status'],'adjudication':'third_blind_actual_rgb_review' if not ok else 'both_independent_agree_primary_bbox','backgroundImplicitHardNegative':True})
 o={'schema':'vision-dual-blind-consensus-v1','inputSha256':INPUT_SHA,'manifestSha256':MAN_SHA,'split':cmp['split'],'primaryLabelSha256':digest(primary),'secondaryLabelSha256':digest(secondary),'comparisonSha256':digest(compare),'thirdAdjudicationSha256':digest(adjudication) if adjudication else None,'independentBeforeEvaluation':True,'rows':final};assert not Path(out).exists();write(out,o);print(cmp['split'],'consensus exact output SHA',digest(out),'rows',len(final),'adjudicated',len(need),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();sub=p.add_subparsers(dest='mode',required=True);c=sub.add_parser('compare');c.add_argument('primary');c.add_argument('secondary');c.add_argument('out');z=sub.add_parser('consensus');z.add_argument('primary');z.add_argument('secondary');z.add_argument('compare');z.add_argument('adjudication');z.add_argument('out');a=p.parse_args();comparison(a.primary,a.secondary,a.out) if a.mode=='compare' else consensus(a.primary,a.secondary,a.compare,a.adjudication if a.adjudication!='NONE' else None,a.out)
