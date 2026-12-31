"""Generic visible RGB reference patch matcher; no event times/hidden score.
The five allowed keys derive solely from official visible rule text and actual
independent developer-confirmed action patches in the disclosed dev source.
"""
import json,hashlib,time
from pathlib import Path
import numpy as np,cv2
from PIL import Image
from .badge import load,now,ms
ROOT=Path(__file__).resolve().parents[1];DOC=ROOT/'docs/arena38'
SCENE=[14,115,626,291] # half-size visible film, excluding badge/score/progress/pads
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def feat(img):
    a=cv2.resize(img,(640,400),interpolation=cv2.INTER_AREA)
    g=cv2.cvtColor(a,cv2.COLOR_RGB2GRAY).astype(np.float32)
    edge=g-cv2.GaussianBlur(g,(5,5),0)
    return a,edge
class Prototypes:
    def __init__(self,manifest=None,root=None):
        cv2.setNumThreads(1);self.refs=[];m=manifest or json.loads((DOC/'dev-reference-manifest.json').read_bytes())
        for q in m['references']:
            p=(root/q['file']) if root else ROOT/'proof'/f'arena38-dev-l{q["level"]}-play'/q['file']
            if root and not p.exists():p=root/f'l{q["level"]}'/q['file']
            assert sha(p)==q['sourceSha256'];im=load(p);a,e=feat(im);x,y,r,b=q['box'];x//=2;y//=2;r=(r+1)//2;b=min(291,(b+1)//2)
            z=a[y:b,x:r].copy();edge=e[y:b,x:r].copy()
            assert z.shape[0]>=8 and z.shape[1]>=8
            self.refs.append({'key':q['key'],'file':q['file'],'level':q['level'],'rgb':z,'edge':edge,'box':q['box'],'sourceSha256':q['sourceSha256']})
    def scores(self,im,exclude=None):
        a,e=feat(im);x,y,r,b=SCENE;scene=np.ascontiguousarray(a[y:b,x:r]);edge=np.ascontiguousarray(e[y:b,x:r]);allr={}
        for q in self.refs:
            if exclude==(q['level'],q['file']):continue
            rr=cv2.matchTemplate(scene,q['rgb'],cv2.TM_CCOEFF_NORMED)
            ee=cv2.matchTemplate(edge,q['edge'],cv2.TM_CCOEFF_NORMED)
            rr=.72*rr+.28*ee;_,v,_,(u,t)=cv2.minMaxLoc(rr)
            key=q['key'];row={'key':key,'score':float(v),'matchedBox':[2*(x+u),2*(y+t),2*(x+u+q['rgb'].shape[1]),2*(y+t+q['rgb'].shape[0])],'referenceSha256':q['sourceSha256']}
            if key not in allr or v>allr[key]['score']:allr[key]=row
        return allr
def quant(x,p):return float(np.quantile(x,p))
def calibrate():
    from .badge import Badge
    b=Badge();p=Prototypes();m=json.loads((DOC/'dev-reference-manifest.json').read_bytes())
    negatives=[];positives=[]
    # Predeclared deterministic sample every 1250ms from each actual disclosed
    # dev movie, only non-Play-now frames. Not a holdout score.
    for lv in (1,5):
        q=ROOT/'proof'/f'arena38-dev-l{lv}-play';z=json.loads((q/'source-manifest.json').read_bytes())
        fr=[r for r in z['rows'] if r.get('file')]
        for t in range(3500,int(fr[-1]['elapsedMs']),1250):
            a=next((r for r in fr if r['elapsedMs']>=t),None)
            if a is None:continue
            im=load(q/a['file']);badge=b.observe(im)
            if badge['play']:continue
            negatives.append({'level':lv,'file':a['file'],'sourceSha256':a['jpegSHA'],'scores':p.scores(im)})
    for q in m['references']:
        im=load(ROOT/'proof'/f'arena38-dev-l{q["level"]}-play'/q['file'])
        positives.append({'level':q['level'],'file':q['file'],'key':q['key'],'sourceSha256':q['sourceSha256'],'temporalRole':q['temporalRole'],'scores':p.scores(im,exclude=(q['level'],q['file']))})
    # Thresholds fixed from independent disclosed negative scenes: 95th
    # percentile + .015, minimum correlation .55. More evidence than a maximum
    # correlation alone: require unique margin and fresh score rise at birth.
    th={k:round(max(.55,quant([r['scores'][k]['score'] for r in negatives],.95)+.015),5) for k in '12345'}
    c={'schema':'arena38-dev-calibration-v1','referenceManifestSha256':sha(DOC/'dev-reference-manifest.json'),'actualModelCalls':0,'thresholds':th,'minNormalizedMargin':.035,'minFreshScoreRise':.025,'decisionWindowMs':140,'negatives':negatives,'leaveOneFrameOutPositives':positives}
    (DOC/'dev-calibration.json').write_text(json.dumps(c,indent=2)+'\n',encoding='utf8')
    print('thresholds',th,'negative scenes',len(negatives));print('dev LOO positives',[(r['key'],r['file'],round(r['scores'][r['key']]['score'],3),max(r['scores'],key=lambda k:r['scores'][k]['score'])) for r in positives])
if __name__=='__main__':calibrate()
