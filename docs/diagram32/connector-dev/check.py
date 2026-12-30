"""Replay only captured RGB/scene evidence; no native graph in verifier tests."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/"foveafinch_sdk"))
import numpy as np
from PIL import Image
from connector_evidence import verify_selected_add

root=Path(__file__).parent
P=root/'capture'; N=root/'negative'
def im(path):return np.array(Image.open(path).convert('RGB'))
def frames(k):return tuple(im(P/(k+'-'+n+'.png')) for n in ('before','selected','after'))
def args(row,a,b,c):return (a,b,c,row['beforeScene'],row['afterScene'],row['source'],row['target'],row['sourceGreen'],row['targetBlue'])
rows=json.loads((P/'capture.json').read_text());f0,f1=rows
cases=[]
def check(name,want,*a):
    got=verify_selected_add(*a)
    cases.append({'name':name,'expectedOk':want,'verifier':got,'pass':got['ok']==want})
    print(name,got['ok'],got['reason'],flush=True)
    assert got['ok']==want,name
check('actual first edge',True,*args(f0,*frames('first')))
a,b,c=frames('cross')
base=args(f1,a,b,c)
check('actual four-card crossing',True,*base)
check('zero pre-drop source evidence',False,*base[:-2],0,base[-1])
check('zero pre-drop target evidence',False,*base[:-1],0)
check('actual deselected frame instead of selected',False,*args(f1,a,c,c))
check('wrong named destination',False,*base[:6],'Dahlia',*base[-2:])
check('wrong named source',False,*base[:5],'Birch',*base[6:])
check('actual previously existing edge selected',False,*args(f1,a,im(N/'wrong-selected.png'),c))
check('actual two edges selected',False,*args(f1,a,im(N/'ambiguous-selected.png'),c))
check('actual prior ink deletion',False,a,im(N/'prior-removed-selected.png'),im(N/'prior-removed-after.png'),f1['beforeScene'],json.loads((N/'prior-removed-scene.json').read_text()),*base[5:])
check('no new ink despite correct selection',False,c,b,c,f1['afterScene'],f1['afterScene'],*base[5:])
det=json.loads((N/'cases.json').read_text())[0];det_args=args(det,*(im(N/f'detached-{n}.png') for n in ('before','selected','after')))
check('actual detached edge and missing blue',False,*det_args)
check('actual detached edge even if live counts incorrectly passed',False,*det_args[:-1],base[-1])
(root/'verification.json').write_text(json.dumps(cases,indent=2)+'\n',encoding='utf8')
